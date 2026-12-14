"""Query the DGML letters index.

    python3 src/letters/query.py letters
    python3 src/letters/query.py search "study and preaching" --master Radcliffe
    python3 src/letters/query.py concept --list
    python3 src/letters/query.py concept ScriptureReference --value "Lk 1"
    python3 src/letters/query.py context "What do the Masters say about itinerant preaching?" > pack.xml
    python3 src/letters/query.py ask "What do the Masters say about itinerant preaching?"

`context` prints a self-contained pack (instructions, vocabulary, passages as DGML)
that any language model can read. `ask` sends that pack to Claude through
starter/ask.py and needs ANTHROPIC_API_KEY in .env.

Standard library only, except `ask`, which runs starter/ask.py with uv.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

REPO = Path(__file__).resolve().parent.parent.parent
HERE = Path(__file__).resolve().parent


def find_index() -> Path:
    """LETTERS_INDEX, else a data/ folder beside this script's folder (the skill), else the repo's index."""
    if os.environ.get("LETTERS_INDEX"):
        return Path(os.environ["LETTERS_INDEX"])
    bundled = HERE.parent / "data"
    return bundled if (bundled / "passages.jsonl").is_file() else REPO / "data" / "index"


INDEX = find_index()
STOP = set("""
a an and are as at be but by for from had has have he her his i if in into is it its me my no not
of on or our ours she so that the their them then there these they this those to us was we were
what when where which who whom why will with would you your do does did can could should may
must about also all any more most such than too very one own same how
""".split())

# Words that frame a question about this corpus but say nothing about its subject.
QUERY_STOP = set("""
master masters order letter letters say says said write writes wrote think thinks teach teaches
differ differs difference differences across decade decades era eras emphasis emphases compare
comparison over time years year dominican dominicans tell explain describe view views
""".split())

INSTRUCTIONS = """\
You are answering a question from passages of letters written by Masters of the Order of Preachers
(the Dominicans) to their Order. The passages are DGML: XML whose docset: tags say what each piece
of text is. The vocabulary section explains the tags used here.
- Answer only from these passages. If they do not answer the question, say so plainly.
- Cite every claim with the passage id and page, like [hfx2k3:0012, p. 3].
- Name the letter, its Master, and its date when you draw on it.
- Paraphrase. Quote only short phrases.
- These letters are the counsel of a religious superior to his Order. They are not magisterial
  teaching. When a letter quotes a pope, council, or Scripture, say whose words they are.
- A model assigned the tags. A second pass checked each quotation and wrote its speaker in a
  <speaker> element, with basis "text" or "footnote" when the letter names the speaker and
  "recognized" when only the model knew it. Say so when you rely on a "recognized" attribution.
  When the speaker is unclear, say the source is unclear.
- When Masters from different eras speak to the question, show how their emphases compare."""


def fold(text: str) -> str:
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()


def stem(word: str) -> str:
    for suffix in ("ations", "ation", "ings", "ing", "ers", "ies", "ed", "es", "er", "ly", "s"):
        if len(word) > len(suffix) + 3 and word.endswith(suffix):
            return word[: -len(suffix)] + ("y" if suffix == "ies" else "")
    return word


def tokens(text: str) -> list[str]:
    return [stem(w) for w in re.findall(r"[a-z0-9]+", fold(text)) if w not in STOP and len(w) > 1]


def load() -> tuple[dict[str, dict], list[dict], dict]:
    if not (INDEX / "passages.jsonl").is_file():
        sys.exit("No index yet. Run: python3 src/letters/build_index.py")
    letters = {l["file_id"]: l for l in json.loads((INDEX / "letters.json").read_text(encoding="utf-8"))}
    with (INDEX / "passages.jsonl").open(encoding="utf-8") as f:
        passages = [json.loads(line) for line in f]
    concepts = json.loads((INDEX / "concepts.json").read_text(encoding="utf-8"))
    return letters, passages, concepts


def year_of(letter: dict) -> int | None:
    m = re.match(r"(\d{4})", letter.get("date") or "")
    return int(m.group(1)) if m else None


def in_scope(p: dict, letter: dict, args: argparse.Namespace) -> bool:
    """The Master, letter, language, and year filters."""
    if args.master and fold(args.master) not in fold(letter["master"]):
        return False
    if args.letter and p["file_id"] != args.letter:
        return False
    if args.lang and p.get("lang") != args.lang:
        return False
    year = year_of(letter)
    if args.since and (year is None or year < args.since):
        return False
    if args.until and (year is None or year > args.until):
        return False
    return True


def keep(p: dict, letter: dict, args: argparse.Namespace) -> bool:
    if not in_scope(p, letter, args):
        return False
    if args.has:
        wanted = set(args.has.split(","))
        if not any(c["concept"] in wanted for c in p["concepts"]):
            return False
    # Headings and short fragments (title blocks, page furniture) are context, not answers.
    return p["kind"] != "heading" and len(p["text"].split()) >= 12


class BM25:
    def __init__(self, docs: list[list[str]], k1: float = 1.4, b: float = 0.75):
        self.docs, self.k1, self.b = docs, k1, b
        self.avg = sum(map(len, docs)) / max(len(docs), 1)
        df = Counter(t for d in docs for t in set(d))
        n = len(docs)
        self.idf = {t: math.log(1 + (n - c + 0.5) / (c + 0.5)) for t, c in df.items()}
        self.tf = [Counter(d) for d in docs]

    def score(self, query: list[str], i: int) -> float:
        tf, length, s = self.tf[i], len(self.docs[i]), 0.0
        for t in set(query):
            f = tf.get(t)
            if f:
                s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * length / self.avg))
        return s


def bm25_order(pool: list[dict], letters: dict, question: str) -> list[tuple[float, dict]]:
    docs = []
    for p in pool:
        letter = letters[p["file_id"]]
        values = " ".join(c.get("value") or "" for c in p["concepts"])
        docs.append(tokens(p["text"]) + tokens(" ".join(p["section_path"])) * 2
                    + tokens(letter["title"]) + tokens(values))
    bm = BM25(docs)
    framing = {stem(w) for w in QUERY_STOP}
    q = [t for t in tokens(question) if t not in framing] or tokens(question)
    return sorted(((bm.score(q, i), p) for i, p in enumerate(pool)), key=lambda x: -x[0])


def rank(question: str, args: argparse.Namespace) -> tuple[list[tuple[float, dict]], dict, dict]:
    letters, passages, concepts = load()
    pool = [p for p in passages if keep(p, letters[p["file_id"]], args)]
    scored = bm25_order(pool, letters, question)
    hits, per_letter = [], Counter()
    for score, p in scored:
        if score <= 0 or len(hits) >= args.k:
            break
        if per_letter[p["file_id"]] >= args.per_letter:
            continue
        per_letter[p["file_id"]] += 1
        hits.append((score, p))
    return hits, letters, concepts


def pages_label(pages: list[int]) -> str:
    if not pages:
        return "?"
    return str(pages[0]) if len(pages) == 1 else f"{pages[0]}-{pages[-1]}"


def cmd_letters(args: argparse.Namespace) -> None:
    letters, _, _ = load()
    for l in sorted(letters.values(), key=lambda l: (l["date"] or l["master_term"], l["title"])):
        print(f"{l['file_id']}  {l['date'] or '----':10}  {l['master'][:24]:24}  {l['title'][:70]}")
    print(f"\n{len(letters)} letters", file=sys.stderr)


def cmd_search(args: argparse.Namespace) -> None:
    hits, letters, _ = rank(args.question, args)
    for score, p in hits:
        l = letters[p["file_id"]]
        section = " > ".join(s[:60] for s in p["section_path"][-2:])
        print(f"[{p['id']}, p. {pages_label(p['pages'])}] {score:5.1f}  {l['date'] or '----'}  "
              f"{l['master']}: {l['title']}")
        if section:
            print(f"    section: {section}")
        snippet = p["text"] if len(p["text"]) < 260 else p["text"][:257] + "..."
        print(f"    {snippet}\n")
    if not hits:
        print("No passages matched.", file=sys.stderr)


def context_pack(question: str, args: argparse.Namespace) -> str:
    hits, letters, concepts = rank(question, args)
    ns = concepts.get("namespaces", {})
    used = Counter(c["concept"] for _, p in hits for c in p["concepts"])
    used.update(p["role"] for _, p in hits if p.get("role"))
    by_letter: dict[str, list[dict]] = defaultdict(list)
    for _, p in hits:
        by_letter[p["file_id"]].append(p)

    out = [f"<dgml-context corpus=\"Letters of the Masters of the Order of Preachers\""
           f" xmlns:dg={quoteattr(ns.get('dg', ''))} xmlns:docset={quoteattr(ns.get('docset', ''))}"
           f" xmlns:xsi=\"http://www.w3.org/2001/XMLSchema-instance\">",
           f"<instructions>\n{escape(INSTRUCTIONS)}\n</instructions>",
           "<vocabulary>"]
    for name, _ in used.most_common():
        desc = concepts["concepts"].get(name, {}).get("description", "")
        out.append(f"  <concept name=\"docset:{name}\">{escape(desc)}</concept>")
    out.append("</vocabulary>")
    for file_id, items in by_letter.items():
        l = letters[file_id]
        out.append(f"<letter id={quoteattr(file_id)} title={quoteattr(l['title'])} master={quoteattr(l['master'])}"
                   f" term={quoteattr(l['master_term'])} date={quoteattr(l['date'] or 'undated')}"
                   f" source={quoteattr(l['source_file'])}>")
        for p in sorted(items, key=lambda p: p["seq"]):
            section = " > ".join(p["section_path"])
            out.append(f"  <passage id={quoteattr(p['id'])} pages={quoteattr(pages_label(p['pages']))}"
                       f" section={quoteattr(section)} lang={quoteattr(p.get('lang', ''))}>")
            out.append(f"    {p['xml']}")
            for c in p["concepts"]:
                if "speaker" in c:
                    who = c["speaker"] or "unclear"
                    out.append(f"    <speaker of={quoteattr('docset:' + c['concept'])} basis={quoteattr(c.get('basis', ''))}"
                               f" quote={quoteattr(c['text'][:60])}>{escape(who)}</speaker>")
            out.append("  </passage>")
        out.append("</letter>")
    out.append(f"<question>{escape(question)}</question>")
    out.append("</dgml-context>")
    return "\n".join(out)


def cmd_context(args: argparse.Namespace) -> None:
    print(context_pack(args.question, args))


def cmd_ask(args: argparse.Namespace) -> int:
    pack = context_pack(args.question, args)
    command = ["uv", "run", "--quiet", str(REPO / "starter" / "ask.py"), "--model", args.model,
               "--effort", args.effort]
    if args.system:
        command += ["--system", str(args.system)]
    command.append("-")
    print(f"[{pack.count('<passage ')} passages, about {len(pack) // 4} tokens -> {args.model}]\n",
          file=sys.stderr)
    return subprocess.run(command, input=pack, text=True, cwd=REPO).returncode


def cmd_concept(args: argparse.Namespace) -> None:
    letters, passages, concepts = load()
    table = concepts["concepts"]
    if args.list or not args.name:
        for name, c in table.items():
            desc = f"  {c['description'][:70]}" if c["description"] else ""
            print(f"{c['occurrences']:5}  {c['letters']:3} letters  {name}{desc}")
        return
    c = table.get(args.name)
    if not c:
        close = [n for n in table if fold(args.name) in fold(n)]
        sys.exit(f"No concept {args.name}. Close matches: {', '.join(close) or 'none'}")
    by_id = {p["id"]: p for p in passages}
    print(f"docset:{args.name}  {c['occurrences']} uses in {c['letters']} letters")
    if c["description"]:
        print(f"  {c['description']}")
    print()
    shown = 0
    for value, ids in c["values"].items():
        if args.value and fold(args.value) not in fold(value):
            continue
        titles = sorted({letters[i.split(':')[0]]["title"][:40] for i in ids})
        print(f"{len(ids):4}  {value[:90]}")
        if args.value:
            for pid in ids:
                p, l = by_id[pid], letters[pid.split(":")[0]]
                print(f"        [{pid}, p. {pages_label(p['pages'])}] {l['date'] or '----'} "
                      f"{l['master']}: {l['title'][:60]}")
        else:
            print(f"        in: {'; '.join(titles[:4])}{' ...' if len(titles) > 4 else ''}")
        shown += 1
        if shown >= args.limit:
            break


def cite(p: dict, l: dict) -> str:
    return f"[{p['id']}, p. {pages_label(p['pages'])}] {l['date'] or 'undated'}  {l['master']}: {l['title'][:70]}"


def cmd_schema(args: argparse.Namespace) -> None:
    """The vocabulary as a map: what each tag means, whether it marks a block or a phrase, how common it is."""
    letters, passages, concepts = load()
    blocks, inline = Counter(), Counter()
    for p in passages:
        for c in p["concepts"]:
            (blocks if c["concept"] == p.get("role") else inline)[c["concept"]] += 1
    print(f"{len(letters)} letters, {len(passages)} passages. Namespace docset = "
          f"{concepts.get('namespaces', {}).get('docset', '')}\n")
    for name, c in concepts["concepts"].items():
        kind = "block" if blocks[name] >= inline[name] else "inline"
        print(f"{name}  [{kind}, {c['occurrences']} uses in {c['letters']} letters]")
        print(f"    {c['description']}")
        if args.values:
            top = [v for v in list(c["values"])[: args.values] if len(v) < 60]
            if top and kind == "inline":
                print(f"    e.g. {'; '.join(top)}")


def cmd_find(args: argparse.Namespace) -> None:
    """Every element with the given tags, filtered and optionally ranked by topic."""
    letters, passages, _ = load()
    tags = set(args.tags.split(","))
    pool = []
    for p in passages:
        if not in_scope(p, letters[p["file_id"]], args):
            continue
        hits = [c for c in p["concepts"] if c["concept"] in tags]
        if args.value:
            hits = [c for c in hits if fold(args.value) in fold(" ".join(
                str(c.get(k) or "") for k in ("key", "value", "speaker", "text")))]
        if hits:
            p = dict(p, _hits=hits)
            pool.append(p)
    ordered = bm25_order(pool, letters, args.about) if args.about else [(0.0, p) for p in pool]
    if args.about:
        ordered = [(s, p) for s, p in ordered if s > 0]
    else:
        ordered.sort(key=lambda sp: (letters[sp[1]["file_id"]]["date"] or "9999", sp[1]["seq"]))
    print(f"{len(ordered)} passage(s) with {', '.join(sorted(tags))}"
          f"{' matching ' + repr(args.value) if args.value else ''}"
          f"{', ranked for ' + repr(args.about) if args.about else ''}\n")
    for _, p in ordered[: args.limit]:
        l = letters[p["file_id"]]
        print(cite(p, l))
        if p["section_path"]:
            print(f"    section: {' > '.join(s[:60] for s in p['section_path'][-2:])}")
        for c in p["_hits"][:6]:
            who = f"  speaker: {c['speaker'] or 'unclear'} ({c.get('basis')})" if "speaker" in c else ""
            who += ", tagged by the quotation review" if c.get("added_by") else ""
            text = c["text"] if c["concept"] != p.get("role") else p["text"]
            text = text if len(text) <= args.width else text[: args.width - 3] + "..."
            print(f"    {c['concept']}{who}: {text}")
        print()


def cmd_outline(args: argparse.Namespace) -> None:
    """A letter's structure: each passage with its tag, section, and page."""
    letters, passages, _ = load()
    l = letters.get(args.letter) or next((x for x in letters.values() if fold(args.letter) in fold(x["title"])), None)
    if not l:
        sys.exit(f"No letter {args.letter!r}. Run: letters")
    print(f"{l['file_id']}  {l['title']}\n  {l['master']} ({l['master_term']}), {l['date'] or 'undated'}, "
          f"{l['page_count']} pages, languages {', '.join(l['languages'])}\n")
    last = None
    for p in (p for p in passages if p["file_id"] == l["file_id"]):
        section = " > ".join(p["section_path"])
        if section != last:
            print(f"  § {section or '(top)'}")
            last = section
        inner = sorted({c["concept"] for c in p["concepts"] if c["concept"] != p.get("role")})
        print(f"    {p['id']}  p.{pages_label(p['pages']):5} {p.get('role') or p['kind']:22} "
              f"{p['text'][:70]}{'  +' + ','.join(inner[:4]) if inner else ''}")


def cmd_read(args: argparse.Namespace) -> None:
    """One passage, with neighbours, as model-ready DGML."""
    letters, passages, _ = load()
    by_id = {p["id"]: i for i, p in enumerate(passages)}
    if args.passage not in by_id:
        sys.exit(f"No passage {args.passage!r}. Ids look like hfx2k3:0012.")
    i = by_id[args.passage]
    fid = passages[i]["file_id"]
    l = letters[fid]
    print(f"<letter id={quoteattr(fid)} title={quoteattr(l['title'])} master={quoteattr(l['master'])}"
          f" date={quoteattr(l['date'] or 'undated')}>")
    for p in passages[max(0, i - args.around): i + args.around + 1]:
        if p["file_id"] != fid:
            continue
        print(f"  <passage id={quoteattr(p['id'])} pages={quoteattr(pages_label(p['pages']))}"
              f" section={quoteattr(' > '.join(p['section_path']))}>\n    {p['xml']}\n  </passage>")
    print("</letter>")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)

    def filters(p: argparse.ArgumentParser, k: int, per_letter: int) -> None:
        p.add_argument("question")
        p.add_argument("-k", type=int, default=k, help="How many passages to return.")
        p.add_argument("--per-letter", type=int, default=per_letter, help="Most passages from one letter.")
        p.add_argument("--master", help="Only letters by this Master (part of the name).")
        p.add_argument("--letter", help="Only this letter (file id).")
        p.add_argument("--since", type=int, help="Only letters from this year on.")
        p.add_argument("--until", type=int, help="Only letters up to this year.")
        p.add_argument("--lang", help="Only passages in this language: en, es, fr, it, la.")
        p.add_argument("--has", help="Only passages that contain one of these tags, comma-separated.")

    sub.add_parser("letters", help="List the letters.")
    schema = sub.add_parser("schema", help="The DGML vocabulary: tags, meaning, block or inline, counts.")
    schema.add_argument("--values", type=int, default=0, help="Show this many sample values per inline tag.")
    find = sub.add_parser("find", help="Every element with given tags, e.g. MagisterialQuotation.")
    find.add_argument("tags", help="One or more tags, comma-separated.")
    find.add_argument("--value", help="Only elements whose value, speaker, or text contains this.")
    find.add_argument("--about", help="Rank the passages by this topic.")
    find.add_argument("--limit", type=int, default=25)
    find.add_argument("--width", type=int, default=400, help="Characters of each element to show.")
    for name in ("master", "letter", "lang"):
        find.add_argument(f"--{name}")
    find.add_argument("--since", type=int)
    find.add_argument("--until", type=int)
    outline = sub.add_parser("outline", help="A letter's structure with passage ids.")
    outline.add_argument("letter", help="File id, or part of the title.")
    read = sub.add_parser("read", help="A passage and its neighbours as DGML.")
    read.add_argument("passage", help="Passage id, like hfx2k3:0012.")
    read.add_argument("--around", type=int, default=1, help="Neighbouring passages on each side.")
    filters(sub.add_parser("search", help="Ranked passages for a question."), 10, 3)
    filters(sub.add_parser("context", help="A context pack any LLM can read."), 12, 3)
    ask = sub.add_parser("ask", help="Answer with Claude, citing passages.")
    filters(ask, 12, 3)
    ask.add_argument("--model", default="claude-sonnet-5-5")
    ask.add_argument("--effort", default="low", choices=["low", "medium", "high", "xhigh", "max"])
    ask.add_argument("--system", type=Path, help="System prompt file, e.g. the Catholic Faith and Morals skill.")
    concept = sub.add_parser("concept", help="Look up a DGML concept and its values.")
    concept.add_argument("name", nargs="?")
    concept.add_argument("--value", help="Only values containing this text; lists the passages.")
    concept.add_argument("--list", action="store_true", help="List all concepts.")
    concept.add_argument("--limit", type=int, default=40)

    args = parser.parse_args()
    handler = {"letters": cmd_letters, "search": cmd_search, "context": cmd_context,
               "ask": cmd_ask, "concept": cmd_concept, "schema": cmd_schema, "find": cmd_find,
               "outline": cmd_outline, "read": cmd_read}[args.command]
    return handler(args) or 0


if __name__ == "__main__":
    sys.exit(main())
