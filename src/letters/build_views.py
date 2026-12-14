"""Write a DGML corpus pack: the letters as plain files a model reads directly.

    python3 -I src/letters/build_views.py OUT_DIR [--flat | --compact]

A pack is the data side. The dgml-retrieval skill is the method side, and it knows
nothing about this corpus beyond the layout every pack shares:

  guide.md          "# DGML corpus guide: <title>", with fixed sections: About this corpus,
                    Notes for answering, How the files are laid out, From question to tags,
                    The tags, Reading a passage
  catalog.md        every document with date, author, title, and id
  tags/<Tag>.md     every use of one tag, grouped by value, each entry with its citation
  documents/<id>.md one document, passage by passage, each with id, citation, role, and DGML
  manifest.json     build time, counts, and the file list, for tools that sync the pack

--flat writes the same files in one folder with readable names, for a Claude Project:
"00 DGML corpus guide.md", "01 Catalog.md", "Tag <Tag>.md", "Letter <date> <author> - <title> [id].md".

--compact writes the whole pack in a few large files, for an assistant that takes only a few
uploads: the guide, the catalog, three files of tags, two or three files of documents, and the manifest.

Rebuild the pack whenever letters are added or fixed. The skill does not change.
Corpus-specific wording lives in corpus.json. Run build_index.py first. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import re
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
HERE = Path(__file__).resolve().parent
INDEX = REPO / "data" / "index"
CORPUS = json.loads((HERE / "corpus.json").read_text(encoding="utf-8"))

FAMILIES = {
    "The document's frame: who, when, where": [
        "LetterTitle", "LetterDate", "PlaceOfWriting", "ProtocolNumber", "Addressees", "Salutation",
        "Signatory", "SignatoryOffice", "Valediction"],
    "The shape of the argument": [
        "ThematicSection", "Introduction", "Reflection", "Anecdote", "HistoricalNarrative", "Exhortation",
        "ReflectionQuestion", "Conclusion", "Prayer", "Blessing"],
    "Sources and quotations": [
        "ScriptureQuotation", "ScriptureReference", "MagisterialQuotation", "ChurchDocumentReference",
        "DominicanSourceQuotation", "ConstitutionsReference", "GeneralChapterReference",
        "OtherAuthorQuotation", "UnattributedQuotation"],
    "People, places, and dates": [
        "SaintOrBlessed", "PersonReference", "DominicanHouseOrEntity", "PlaceMentioned", "MentionedDate",
        "AnniversaryOrJubilee"],
    "Notes": ["Footnote", "WebReference"],
}
# The compact layout: tag families combined into three files, and the documents into at most three.
COMPACT_TAGS = {
    "Tags - frame, argument, and notes": ["The document's frame: who, when, where", "The shape of the argument", "Notes"],
    "Tags - sources and quotations": ["Sources and quotations"],
    "Tags - people, places, and dates": ["People, places, and dates"],
}
COMPACT_DOCUMENT_FILES = 3
SPEAKER_TAGS = {"MagisterialQuotation", "DominicanSourceQuotation", "OtherAuthorQuotation",
                "UnattributedQuotation", "ScriptureQuotation"}
# Reflection is most of the corpus and footnotes belong with their document, so neither gets a tag file.
NO_TAG_FILE = {"Reflection", "Footnote"}
SHORT = {"Gerard Francisco Timoner III": "Timoner", "Carlos A. Azpiroz Costa": "Azpiroz Costa",
         "Vincent de Couesnongle": "Couesnongle"}
MONTHS = "January February March April May June July August September October November December".split()
LANGUAGES = {"en": "English", "es": "Spanish", "fr": "French", "it": "Italian", "la": "Latin", "de": "German",
             "pt": "Portuguese", "pl": "Polish"}
LETTER_NOTES = {k: v for k, v in json.loads((HERE / "letter-notes.json").read_text(encoding="utf-8")).items()
                if not k.startswith("_")}
SHARED_MIN_WORDS = 15   # a passage this long found word for word in another letter is a shared passage
SHARED_MIN = 3          # note a pair of letters that share at least this many
BASIS = {"text": "named in the text", "footnote": "named in a footnote",
         "recognized": "recognized by the reviewing model only, so verify", "none": "speaker unclear", "": ""}

# Kinds of questions this corpus gets, and the tags that answer them.
QUESTIONS = [
    ("Which popes, councils, or Vatican offices are quoted", "MagisterialQuotation. Popes quoted as Church Fathers, such as Gregory the Great, are under the Pope headings of OtherAuthorQuotation"),
    ("Everything quoted from one person, such as Aquinas or Simone Weil", "that speaker's heading in DominicanSourceQuotation, OtherAuthorQuotation, and MagisterialQuotation. Then PersonReference or SaintOrBlessed for words reported without quotation marks"),
    ("What the Masters ask the brothers and sisters to do", "Exhortation"),
    ("Passages to preach or teach from on a theme", "Exhortation and Conclusion, then the Reflection passages around them"),
    ("Stories the Masters tell", "Anecdote"),
    ("The Order's history as the Masters tell it", "HistoricalNarrative"),
    ("Questions for a community or a retreat", "ReflectionQuestion"),
    ("Prayers and blessings", "Prayer and Blessing"),
    ("Where a Scripture verse is quoted or cited", "ScriptureReference, headed by reference such as \"Lk 1:38\", and ScriptureQuotation"),
    ("Saints, people, places, houses", "SaintOrBlessed, PersonReference, PlaceMentioned, DominicanHouseOrEntity"),
    ("Church documents, the Constitutions, General Chapters", "ChurchDocumentReference, ConstitutionsReference, GeneralChapterReference"),
    ("Anniversaries, jubilees, dates", "AnniversaryOrJubilee and MentionedDate"),
    ("How emphases differ across Masters or decades", "the tag for the theme, since block tags are grouped by author and date. Use the catalog's word counts for how much each wrote, and its notes on particular letters"),
    ("Which letters exist, by whom, when", "the catalog"),
    ("A topic no tag names", "no tag: search the documents for the words"),
]


def fold(text: str) -> str:
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()


def nice_date(date: str) -> str:
    if not date:
        return "undated"
    parts = date.split("-")
    if len(parts) == 3:
        return f"{int(parts[2])} {MONTHS[int(parts[1]) - 1]} {parts[0]}"
    if len(parts) == 2:
        return f"{MONTHS[int(parts[1]) - 1]} {parts[0]}"
    return parts[0]


def short(author: str) -> str:
    return SHORT.get(author, author.split()[-1])


def pages(p: dict) -> str:
    pp = p.get("pages") or []
    if not pp:
        return "page unknown"
    return f"p. {pp[0]}" if len(pp) == 1 else f"pp. {pp[0]}-{pp[-1]}"


def original(l: dict) -> str:
    """The source PDF's path from the archive's top folder, such as "<Master folder>/<file>.pdf"."""
    return l.get("source_file", "").split("/", 1)[-1]


def cite(p: dict, l: dict) -> str:
    return f"{short(l['master'])}, {l['title']}, {nice_date(l['date'])}, {pages(p)}"


def window(text: str, part: str, before: int = 260, after: int = 220) -> str:
    """The words around one element, with the element in bold."""
    i = text.find(part[:80]) if part else -1
    if i < 0:
        return text if len(text) <= before + after + 200 else text[: before + after + 200] + " ..."
    j = i + len(part)
    start, end = max(0, i - before), min(len(text), j + after)
    if start > 0 and text.find(" ", start, i) != -1:
        start = text.find(" ", start, i) + 1
    if end < len(text) and text.rfind(" ", j, end) != -1:
        end = text.rfind(" ", j, end)
    head = ("... " if start > 0 else "") + text[start:i]
    tail = text[j:end] + (" ..." if end < len(text) else "")
    return f"{head}**{text[i:j]}**{tail}"


def speaker_line(items: list[dict]) -> str:
    who = []
    for c in items:
        if "speaker" in c:
            extra = ", tagged by the quotation review" if c.get("added_by") else ""
            who.append(f"{c['speaker'] or 'unclear'} ({c['concept']}, {BASIS.get(c.get('basis', ''), c.get('basis'))}{extra})")
    return "Quotations: " + "; ".join(who) if who else ""


def load() -> tuple[list[dict], dict[str, dict], dict]:
    with (INDEX / "passages.jsonl").open(encoding="utf-8") as f:
        passages = [json.loads(line) for line in f]
    letters = {l["file_id"]: l for l in json.loads((INDEX / "letters.json").read_text(encoding="utf-8"))}
    concepts = json.loads((INDEX / "concepts.json").read_text(encoding="utf-8"))
    for l in letters.values():
        l["notes"] = []
    # A date known only to the year or month takes the letter's own LetterDate when that is more exact.
    for p in passages:
        l = letters[p["file_id"]]
        for c in p["concepts"]:
            v = c.get("value") or ""
            if (c["concept"] == "LetterDate" and l["date"] and len(l["date"].split("-")) < 3
                    and re.fullmatch(r"\d{4}-\d{2}-\d{2}", v) and v.startswith(l["date"])):
                l["date"] = v
    # Passages found word for word in another letter.
    norm = lambda t: re.sub(r"\W+", " ", t.lower()).strip()
    where: dict[str, set] = defaultdict(set)
    for p in passages:
        if len(norm(p["text"]).split()) >= SHARED_MIN_WORDS:
            where[norm(p["text"])].add(p["file_id"])
    shared: Counter = Counter()
    for p in passages:
        for other in where.get(norm(p["text"]), set()) - {p["file_id"]}:
            shared[(p["file_id"], other)] += 1
    for l in letters.values():
        fid = l["file_id"]
        if fid in LETTER_NOTES:
            l["notes"].append(LETTER_NOTES[fid]["note"])
        langs = [LANGUAGES.get(x, x) for x in l.get("languages") or []]
        if len(langs) > 1:
            listed = f"{langs[0]} and {langs[1]}" if len(langs) == 2 else f"{', '.join(langs[:-1])}, and {langs[-1]}"
            l["notes"].append(f"Printed in {listed}. The text in each language is tagged.")
        for (a, b), n in sorted(shared.items()):
            if a == fid and n >= SHARED_MIN:
                o = letters[b]
                l["notes"].append(f"Shares {n} passages word for word with {o['title']} ({nice_date(o['date'])}, "
                                  f"letter {b}).")
        end = (l.get("master_term") or "").split("-")[-1].strip()
        if l["date"] and end.isdigit() and int(l["date"][:4]) > int(end):
            l["notes"].append(f"Dated after the end of its author's term as Master, {l['master_term']}.")
    return passages, letters, concepts


def order(letters: dict[str, dict]) -> list[dict]:
    return sorted(letters.values(), key=lambda l: (l["date"] or l["master_term"][:4], l["title"]))


def document_file(l: dict, passages: list[dict]) -> str:
    noun = CORPUS["document"]
    out = [f"# {l['title']}", "", f"Original: {original(l)}", "",
           f"{noun.capitalize()} id {l['file_id']}, in the DGML corpus \"{CORPUS['title']}\". "
           f"By {l['master']}, Master of the Order {l['master_term']}. {nice_date(l['date'])}. "
           f"{l['page_count']} pages, {l.get('word_count', 0):,} words. "
           f"Language: {', '.join(LANGUAGES.get(x, x) for x in l['languages'])}.", ""]
    out += [f"Note: {n}" for n in l.get("notes", [])] + ([""] if l.get("notes") else [])
    out += [
           "Each passage starts with its id, citation, and role. The DGML under it marks what each part "
           "of the text is: the outer tag is the passage's role, inner tags mark quotations, references, "
           "people, places, and dates. A Quotations line gives each quotation's checked speaker.", ""]
    if l.get("outline"):
        out += ["## Outline", ""] + [f"- {h}" for h in l["outline"]] + [""]
    out += ["## Passages", ""]
    for p in passages:
        out.append(f"### {p['id']} | {cite(p, l)} | {p.get('role') or p['kind']}")
        if p["section_path"]:
            out.append(f"Section: {' > '.join(p['section_path'])}")
        line = speaker_line(p["concepts"])
        if line:
            out.append(line)
        out += [p["xml"], ""]
    return "\n".join(out)


def tag_kinds(passages: list[dict]) -> tuple[Counter, Counter]:
    blocks, inline = Counter(), Counter()
    for p in passages:
        for c in p["concepts"]:
            (blocks if c["concept"] == p.get("role") else inline)[c["concept"]] += 1
    return blocks, inline


def tag_file(name: str, desc: str, kind: str, passages: list[dict], letters: dict[str, dict]) -> str:
    hits = [(p, c) for p in passages for c in p["concepts"] if c["concept"] == name]
    n_docs = len({p["file_id"] for p, _ in hits})
    when = lambda pc: (letters[pc[0]["file_id"]]["date"] or "9999", pc[0]["seq"])
    out = [f"# {name}", "", f"A tag of the DGML corpus \"{CORPUS['title']}\". {desc}", "",
           f"{len(hits)} uses in {n_docs} {CORPUS['document']}s. Each entry gives the tag, its value, the "
           "citation, and the passage id. The passage id's part before the colon is the document id.", ""]
    if kind == "block" and name not in SPEAKER_TAGS:
        by_author: dict[str, list] = defaultdict(list)
        for pc in sorted(hits, key=when):
            by_author[letters[pc[0]["file_id"]]["master"]].append(pc)
        terms = {l["master"]: l["master_term"] for l in letters.values()}
        for author in sorted(by_author, key=lambda m: terms[m]):
            n_pass = len({p["id"] for p, _ in by_author[author]})
            out += [f"## {author} ({terms[author]}), {len(by_author[author])} uses in {n_pass} passages", ""]
            for p, c in by_author[author]:
                out.append(f"### {name} | {cite(p, letters[p['file_id']])} | {p['id']}")
                if p["section_path"]:
                    out.append(f"Section: {' > '.join(p['section_path'])}")
                inner = sorted({x["concept"] for x in p["concepts"] if x["concept"] != name})
                if inner:
                    out.append(f"Tags inside: {', '.join(inner)}")
                line = speaker_line(p["concepts"])
                if line:
                    out.append(line)
                out += [p["text"], ""]
        return "\n".join(out)

    groups: dict[str, list] = defaultdict(list)
    for p, c in hits:
        groups[c.get("key") or c.get("value") or c["text"]].append((p, c))
    ranked = sorted(groups.items(), key=lambda kv: (-len(kv[1]), fold(kv[0]).lower()))
    out += ["## Values, most used first", "", "; ".join(f"{v} ({len(items)})" for v, items in ranked), ""]
    for value, items in ranked:
        out += [f"## {value}", f"{len(items)} uses in {len({p['file_id'] for p, _ in items})} {CORPUS['document']}s.", ""]
        for p, c in sorted(items, key=when):
            basis = ""
            if "speaker" in c:
                basis = f" | {BASIS.get(c.get('basis', ''), c.get('basis'))}"
                basis += ", tagged by the quotation review" if c.get("added_by") else ""
            out.append(f"- {name} | {value} | {cite(p, letters[p['file_id']])} | {p['id']}{basis}")
            if c["concept"] == p.get("role"):
                text = p["text"] if len(p["text"]) <= 900 else p["text"][:900] + " ..."
                out.append(f"  Whole passage: {text}")
            else:
                out.append(f"  In context: {window(p['text'], c['text'])}")
        out.append("")
    return "\n".join(out)


def catalog(letters: dict[str, dict], passages: list[dict]) -> str:
    quotes = Counter(p["file_id"] for p in passages for c in p["concepts"] if c["concept"] in SPEAKER_TAGS)
    out = [f"# Catalog: {CORPUS['title']}", "",
           f"{len(letters)} {CORPUS['document']}s. Dates are as printed or as stated in the text. Words counts every "
           "word of the text, in every language it is printed in.", "",
           "Original PDF is the source file's path from the archive's top folder.", "",
           "| Date | Author | Title | Pages | Words | Languages | Quotations | Document id | Original PDF |",
           "|---|---|---|---|---|---|---|---|---|"]
    for l in order(letters):
        out.append(f"| {nice_date(l['date'])} | {l['master']} | {l['title'].replace('|', '/')} | "
                   f"{l['page_count']} | {l.get('word_count', 0)} | {', '.join(l.get('languages') or [])} | "
                   f"{quotes[l['file_id']]} | {l['file_id']} | {original(l).replace('|', '/')} |")
    noted = [l for l in order(letters) if l.get("notes")]
    if noted:
        out += ["", f"## Notes on particular {CORPUS['document']}s", "",
                f"Allow for these {CORPUS['document']}s when you count or compare by author: they hold others' "
                "words, repeat text, are printed in several languages, or are dated outside their author's term.", ""]
        for l in noted:
            out.append(f"- **{nice_date(l['date'])}, {short(l['master'])}, {l['title']}** ({l['file_id']}): "
                       + " ".join(l["notes"]))
    return "\n".join(out) + "\n"


def layout_section(layout: str, compact: list[str] | None = None) -> list[str]:
    noun = CORPUS["document"]
    search = ("Search with the tag name and the value together, such as \"MagisterialQuotation Pope Paul VI\". "
              "Every entry and every passage carries its own citation, so a retrieved piece can be cited as it stands.")
    originals = ("Each document's Original line, and the catalog's Original PDF column, give the original file's "
                 "path from the archive's top folder, so an answer can send the reader to the original itself.")
    if layout == "flat":
        return ["## How the files are laid out", "",
                "This copy is flat, for a Claude Project. The files are:", "",
                "- `00 DGML corpus guide.md`: this guide.",
                "- `01 Catalog.md`: every document with date, author, title, and id.",
                "- `Tag <Tag>.md`: every use of one tag, such as `Tag MagisterialQuotation.md`.",
                f"- `{noun.capitalize()} <date> <author> - <title> [<id>].md`: one document, passage by passage.",
                "", f"In project knowledge: {search} {originals}", ""]
    if layout == "compact":
        return ["## How the files are laid out", "",
                "This copy is compact: the whole pack in a few large files, for an assistant that takes only a "
                "few uploaded files. The files are:", "",
                "- `00 DGML corpus guide.md`: this guide.",
                "- `01 Catalog.md`: every document with date, author, title, id, and original file.",
                *(compact or []),
                "- `manifest.json`: build time, counts, and the file list.", "",
                "In a tags file, each tag starts with a level-one heading of its name, such as "
                f"`# MagisterialQuotation`. In a {noun}s file, each {noun} starts with a level-one heading of its "
                f"title, then its Original line. {search} {originals}", ""]
    return ["## How the files are laid out", "",
            "- `guide.md`: this guide.",
            "- `catalog.md`: every document with date, author, title, and id.",
            "- `tags/<Tag>.md`: every use of one tag, such as `tags/MagisterialQuotation.md`.",
            "- `documents/<id>.md`: one document, passage by passage.",
            "- `manifest.json`: build time, counts, and the file list.", "",
            "In an archive, such as a shared drive, the pack sits in `DGML/Corpus pack/`. The original "
            f"files stay where the archive keeps them, beside the `DGML` folder. {originals}", ""]


def guide(concepts: dict, passages: list[dict], letters: dict[str, dict], layout: str, built: str,
          compact: list[str] | None = None) -> str:
    table = concepts["concepts"]
    vocab = json.loads((HERE / "letters-schema.json").read_text(encoding="utf-8"))
    blocks, inline = tag_kinds(passages)
    ns = concepts.get("namespaces", {})
    dates = sorted(l["date"][:4] for l in letters.values() if l["date"])
    out = [f"# DGML corpus guide: {CORPUS['title']}", "",
           "## About this corpus", "",
           f"{CORPUS['about']} {len(letters)} {CORPUS['document']}s, {dates[0]} to {dates[-1]}, in "
           f"{len(passages)} citable passages, tagged with {len(table)} tags. Built {built}. The pack is "
           "rebuilt as documents are added or corrected, so counts and values here are the current ones.", "",
           "## Notes for answering", ""]
    out += [f"- {n}" for n in CORPUS["notes"]]
    out += ["- A model assigned the tags and a second pass checked the quotations. Words reported without "
            "quotation marks carry no quotation tag, so for \"every\" or \"which\" questions also check "
            "PersonReference or SaintOrBlessed and search the documents for the name.", ""]
    out += layout_section(layout, compact)
    out += ["## From question to tags", "", "| The question | Tags |", "|---|---|"]
    out += [f"| {q} | {t} |" for q, t in QUESTIONS]
    out += ["", "## The tags", "",
            "A **block** tag is the role of a whole paragraph; its tag file is grouped by author and date. "
            "An **inline** tag marks words inside a paragraph; its tag file is grouped by value. For "
            "quotation tags the value is the checked speaker.", ""]
    for family, names in FAMILIES.items():
        out += [f"### {family}", "", "| Tag | Kind | Uses | Documents | Meaning |", "|---|---|---|---|---|"]
        for name in names:
            c = table.get(name, {"occurrences": 0, "letters": 0})
            kind = "block" if blocks[name] >= inline[name] else "inline"
            desc = (c.get("description") or vocab.get(name, "")).replace("|", "/")
            note = " No tag file: read it in the documents." if name in NO_TAG_FILE else ""
            out.append(f"| `{name}` | {kind} | {c['occurrences']} | {c['letters']} | {desc}{note} |")
        out.append("")
    out += ["## Reading a passage", "", "In a document file each passage looks like this:", "", "```",
            "### jdklbjyqlbvx:0008 | Radcliffe, The Wellspring of Hope ..., 21 November 1995, p. 2 | Reflection",
            "Section: <the headings above it>",
            "Quotations: Simone Weil (OtherAuthorQuotation, named in the text)",
            "<docset:Reflection>... <docset:OtherAuthorQuotation>the words</docset:OtherAuthorQuotation> ...</docset:Reflection>",
            "```", "",
            f"`docset:` is the namespace {ns.get('docset', '')}. `dg:chunk` marks text no tag fits. "
            "`dg:value` gives a normalized value, for a date or a reference.", ""]
    return "\n".join(out)


def document_groups(docs: list[tuple[dict, str]], parts: int = COMPACT_DOCUMENT_FILES) -> list[tuple[list[str], list]]:
    """Split the documents into a few files of similar size, keeping each author's documents together."""
    by_author: dict[str, list] = defaultdict(list)
    for l, text in docs:
        by_author[l["master"]].append((l, text))
    authors = sorted(by_author, key=lambda a: by_author[a][0][0]["master_term"])
    total = sum(len(text) for _, text in docs)
    groups, current, size = [], [], 0
    for i, author in enumerate(authors):
        current.append(author)
        size += sum(len(text) for _, text in by_author[author])
        last = i == len(authors) - 1
        if last or (size >= total / parts and len(groups) < parts - 1):
            groups.append(current)
            current, size = [], 0
    return [(g, [d for a in g for d in by_author[a]]) for g in groups]


def write(out: Path, layout: str = "folders") -> dict:
    """Write the pack as folders, flat for a Claude Project, or compact for a few uploads."""
    passages, letters, concepts = load()
    built = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    out.mkdir(parents=True, exist_ok=True)
    by_doc: dict[str, list] = defaultdict(list)
    for p in passages:
        by_doc[p["file_id"]].append(p)
    blocks, inline = tag_kinds(passages)
    noun = CORPUS["document"].capitalize()
    title = CORPUS["title"]
    docs = [(l, document_file(l, by_doc[l["file_id"]])) for l in order(letters)]
    vocab = json.loads((HERE / "letters-schema.json").read_text(encoding="utf-8"))
    tags = {}
    for tag, info in concepts["concepts"].items():
        if tag in NO_TAG_FILE:
            continue
        kind = "block" if blocks[tag] >= inline[tag] else "inline"
        tags[tag] = tag_file(tag, info.get("description") or vocab.get(tag, ""), kind, passages, letters)

    pieces: dict[str, str] = {}
    compact: list[str] = []
    if layout == "compact":
        n = 2
        groups = {g: [t for f in fams for t in FAMILIES[f] if t in tags] for g, fams in COMPACT_TAGS.items()}
        placed = {t for names in groups.values() for t in names}
        groups[next(iter(groups))] += [t for t in tags if t not in placed]
        for group, names in groups.items():
            name = f"{n:02d} {group}.md"
            pieces[name] = "\n".join([f"# {group}", "",
                                      f"Tag files of the DGML corpus \"{title}\", one after another: "
                                      f"{', '.join(names)}.", ""] + [tags[t] for t in names])
            compact.append(f"- `{name}`: {', '.join(names)}.")
            n += 1
        for authors, group in document_groups(docs):
            names = ", ".join(short(a) for a in authors)
            name = f"{n:02d} {noun}s - {names}.md"
            pieces[name] = "\n".join([f"# {noun}s by {', '.join(authors)}", "",
                                      f"{len(group)} {noun.lower()}s of the DGML corpus \"{title}\", in date order. "
                                      f"Each starts with a level-one heading of its title.", ""]
                                     + [text for _, text in group])
            compact.append(f"- `{name}`: {len(group)} {noun.lower()}s by {', '.join(authors)}, passage by passage.")
            n += 1
    else:
        for l, text in docs:
            if layout == "flat":
                name = fold(f"{noun} {l['date'] or 'undated'} {short(l['master'])} - {l['title']}")
                name = re.sub(r"[^\w .,()'-]+", " ", name)[:90].strip() + f" [{l['file_id']}].md"
            else:
                name = f"documents/{l['file_id']}.md"
            pieces[name] = text
        for tag, text in tags.items():
            pieces[f"Tag {tag}.md" if layout == "flat" else f"tags/{tag}.md"] = text
    readable = layout != "folders"
    pieces["01 Catalog.md" if readable else "catalog.md"] = catalog(letters, passages)
    pieces["00 DGML corpus guide.md" if readable else "guide.md"] = guide(concepts, passages, letters, layout, built, compact)
    for name, text in pieces.items():
        (out / name).parent.mkdir(parents=True, exist_ok=True)
        (out / name).write_text(text, encoding="utf-8")
    manifest = {"corpus": CORPUS["id"], "title": title, "built": built, "layout": layout,
                "documents": len(letters), "passages": len(passages),
                "tags": {k: v["occurrences"] for k, v in concepts["concepts"].items()}, "files": sorted(pieces)}
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    size = sum(p.stat().st_size for p in out.rglob("*") if p.is_file())
    return {"out": str(out), "files": len(pieces) + 1, "mb": round(size / 1e6, 1)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("out", type=Path)
    shape = parser.add_mutually_exclusive_group()
    shape.add_argument("--flat", action="store_true", help="One flat folder with readable names, for a Claude Project.")
    shape.add_argument("--compact", action="store_true", help="A few large files, for an assistant that takes few uploads.")
    args = parser.parse_args()
    print(json.dumps(write(args.out, "flat" if args.flat else "compact" if args.compact else "folders"), indent=1))
