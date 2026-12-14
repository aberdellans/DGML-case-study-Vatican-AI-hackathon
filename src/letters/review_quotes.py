# /// script
# requires-python = ">=3.10"
# dependencies = ["anthropic", "python-dotenv"]
# ///
"""Check who is speaking in every quotation the labeler tagged, one Claude call per letter.

    uv run src/letters/review_quotes.py
    uv run src/letters/review_quotes.py --force      # review letters already reviewed
    uv run src/letters/review_quotes.py --untagged   # find quotations the labeler did not tag

The labeler sees one block at a time, so it often misses who is speaking when the
name sits in the sentence before or in a footnote. This pass gives the model each
quotation with its neighbouring paragraphs and the letter's footnotes, and asks for
the speaker, the right category, and the evidence.

With --untagged, the pass looks instead for words in quotation marks, 8 words or more,
that carry no quotation tag. The labeler left about 500 such passages untagged. Each one
goes to the model the same way, and the answer says whether it is a quotation at all.

Writes data/quote-review.json. build_index.py applies it: it corrects the tag and
records the speaker, so the index can answer "every quotation from Pope Francis".
It tags the untagged quotations in the index and in the model-ready copies.
The DGML files themselves are left as DGML generated them.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import anthropic
from dotenv import load_dotenv

REPO = Path(__file__).resolve().parent.parent.parent
WORKSPACE = REPO / "data" / "dgml-workspace"
OUT = REPO / "data" / "quote-review.json"
QUOTE_TAGS = ("MagisterialQuotation", "DominicanSourceQuotation", "OtherAuthorQuotation", "UnattributedQuotation")
TAGGED = QUOTE_TAGS + ("ScriptureQuotation",)
BLOCKS = ("p", "li", "header", "td")
MIN_WORDS = 8
BATCH = 40
# Curly quotes and guillemets open and close with different marks. A single closing
# quote followed by a letter is an apostrophe, as in "Order’s".
PAIRED = [re.compile(r"“([^“”]{10,1500}?)”"), re.compile(r"«\s*([^«»]{10,1500}?)\s*»"),
          re.compile(r"„([^„“”]{10,1500}?)[“”]"),
          re.compile(r"‘([^‘]{10,1500}?)’(?![^\W\d_])")]

SYSTEM = """\
You check quotations in letters by Masters of the Order of Preachers (the Dominicans).
For each numbered quotation, decide who is speaking and which category the words belong to.

Categories:
- Magisterium: a pope, an ecumenical council, a synod of bishops, a Vatican dicastery,
  congregation, or other office of the Roman Curia, the Code of Canon Law, or a Catholic
  bishop or bishops' conference teaching as such. Name which one as the speaker.
- Dominican: the Constitutions or General Chapters of the Order, or any Dominican saint,
  friar, nun, sister, or lay Dominican. Thomas Aquinas, Catherine of Siena, Jordan of Saxony,
  Lagrange, Chenu, Congar, and Lacordaire are Dominicans. The Acts of a General Chapter are
  cited by place and number, such as "Oakland No 109", "ACG Providence 2001", or "ACG Bogota".
  Name the Chapter as the speaker, such as "General Chapter of Oakland 1989".
- Scripture: words of the Bible.
- Other: anyone else. Church Fathers who were not Dominicans (Augustine), other theologians,
  leaders of other Churches, writers, poets, and public figures.
- Author: the letter's own author speaking, or a phrase in quotation marks that quotes no one.
- Unclear: the words are quoted, but neither the text nor the footnotes say whose they are,
  and you do not recognize them with certainty.

Some quotations are marked "not tagged". They were found only by their quotation marks.
If the marks hold a title of a book or document, a slogan, or the author's own words,
the category is Author.

Rules:
- Name the speaker as precisely as the evidence allows, such as "Pope Francis",
  "Second Vatican Council, Gaudium et Spes", "Thomas Aquinas", or "Simone Weil".
- Name every pope as Pope, such as "Pope Gregory the Great", even when he is quoted as a
  Church Father and the category is Other.
- basis is "text" when the letter names the speaker near the quotation, "footnote" when a
  footnote does, "recognized" when only your own certain knowledge does, and "none" otherwise.
- Use "recognized" only for words you are certain of. Otherwise answer Unclear.
- evidence is a short phrase, at most 12 words, from the letter or footnote that shows it.

Reply with JSON only, in this form:
{"quotes": [{"n": 1, "category": "Magisterium", "speaker": "Pope Paul VI", "basis": "text", "evidence": "Paul VI reminds us"}]}"""


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def quote_key(text: str) -> str:
    """The key build_index.py uses to find this quotation again."""
    return hashlib.sha1(norm(text)[:240].rstrip().encode("utf-8")).hexdigest()[:16]


def local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def letter_quotes(xml_path: Path) -> tuple[list[dict], str, str]:
    root = ET.parse(xml_path).getroot()
    dg = root.tag.split("}")[0].lstrip("{")
    parent = {c: p for p in root.iter() for c in p}
    blocks = [el for el in root.iter() if el.get(f"{{{dg}}}structure") in BLOCKS]
    index = {id(el): i for i, el in enumerate(blocks)}
    footnotes = [norm("".join(el.itertext())) for el in root.iter() if local(el.tag) == "Footnote"]
    title = next((norm("".join(el.itertext())) for el in root.iter() if local(el.tag) == "LetterTitle"), xml_path.stem)
    quotes = []
    for el in root.iter():
        if local(el.tag) not in QUOTE_TAGS or el.tag.startswith(f"{{{dg}}}"):
            continue
        text = norm("".join(el.itertext()))
        if not text:
            continue
        node = el
        while node is not None and id(node) not in index:
            node = parent.get(node)
        i = index.get(id(node), -1) if node is not None else -1
        around = [norm("".join(b.itertext()))[:900] for b in blocks[max(0, i - 1): i + 2]] if i >= 0 else []
        quotes.append({"tag": local(el.tag), "text": text, "key": quote_key(text), "context": around})
    return quotes, title, "\n".join(f"- {f[:500]}" for f in footnotes)[:8000]


def quoted_spans(text: str) -> list[str]:
    """Stretches in quotation marks of MIN_WORDS words or more. Straight quotes pair in order."""
    found = [m.group(1) for pat in PAIRED for m in pat.finditer(text)]
    marks = [i for i, ch in enumerate(text) if ch == '"']
    found += [text[a + 1:b] for a, b in zip(marks[0::2], marks[1::2])]
    return [norm(s).strip(" ,;:") for s in found if len(s.split()) >= MIN_WORDS and "\0" not in s]


def untagged_quotes(xml_path: Path) -> tuple[list[dict], str, str]:
    """Quotations in quotation marks that sit outside every quotation tag."""
    root = ET.parse(xml_path).getroot()
    dg = root.tag.split("}")[0].lstrip("{")
    parent = {c: p for p in root.iter() for c in p}
    blocks = [el for el in root.iter() if el.get(f"{{{dg}}}structure") in BLOCKS]
    footnotes = [norm("".join(el.itertext())) for el in root.iter() if local(el.tag) == "Footnote"]
    title = next((norm("".join(el.itertext())) for el in root.iter() if local(el.tag) == "LetterTitle"), xml_path.stem)

    def is_quote(node: ET.Element) -> bool:
        return local(node.tag) in TAGGED and not node.tag.startswith(f"{{{dg}}}")

    def masked(node: ET.Element, hidden: bool, out: list[str]) -> None:
        # Text already inside a quotation tag is blanked, so it is never found twice.
        hidden = hidden or is_quote(node)
        out.append(("\0" * len(node.text)) if hidden and node.text else node.text or "")
        for child in node:
            masked(child, hidden, out)
            out.append(("\0" * len(child.tail)) if hidden and child.tail else child.tail or "")

    quotes, seen = [], set()
    for i, block in enumerate(blocks):
        above, node = False, parent.get(block)
        while node is not None and not above:
            above, node = is_quote(node), parent.get(node)
        parts: list[str] = []
        masked(block, above, parts)
        for span in quoted_spans("".join(parts)):
            key = quote_key(span)
            if key in seen:
                continue
            seen.add(key)
            around = [norm("".join(b.itertext()))[:900] for b in blocks[max(0, i - 1): i + 2]]
            quotes.append({"tag": "not tagged", "text": span, "key": key, "context": around})
    return quotes, title, "\n".join(f"- {f[:500]}" for f in footnotes)[:8000]


def ask(client: anthropic.Anthropic, model: str, prompt: str) -> tuple[dict, dict]:
    for attempt in range(4):
        try:
            response = client.beta.messages.create(
                model=model, max_tokens=12000, system=SYSTEM,
                messages=[{"role": "user", "content": prompt}],
                output_config={"effort": "low"},
            )
            text = "".join(b.text for b in response.content if b.type == "text")
            match = re.search(r"\{.*\}", text, re.S)
            usage = {"in": response.usage.input_tokens, "out": response.usage.output_tokens}
            return json.loads(match.group(0)) if match else {"quotes": []}, usage
        except (anthropic.RateLimitError, anthropic.APIConnectionError, anthropic.InternalServerError):
            time.sleep(5 * (attempt + 1))
        except json.JSONDecodeError:
            continue
    return {"quotes": []}, {"in": 0, "out": 0}


def review_letter(client, model: str, xml_path: Path, master: str, untagged: bool = False) -> tuple[list[dict], dict]:
    quotes, title, footnotes = (untagged_quotes if untagged else letter_quotes)(xml_path)
    rows, usage = [], {"in": 0, "out": 0}
    # Long letters go in batches, so each answer stays well inside the output limit.
    for start in range(0, len(quotes), BATCH):
        batch = quotes[start:start + BATCH]
        parts = [f"Letter: {title}", f"Author: {master}", "", "Footnotes:", footnotes or "(none)", ""]
        for n, q in enumerate(batch, start=1):
            label = "not tagged" if untagged else f"tagged {q['tag']}"
            parts += [f"Quotation {n} ({label}): {q['text'][:1200]}", "Context:"]
            parts += [f"  {c}" for c in q["context"]] + [""]
        result, used = ask(client, model, "\n".join(parts))
        usage = {k: usage[k] + used[k] for k in usage}
        by_n = {r.get("n"): r for r in result.get("quotes", []) if isinstance(r, dict)}
        for n, q in enumerate(batch, start=1):
            r = by_n.get(n, {})
            row = {"key": q["key"], "tag": q["tag"], "text": q["text"][:160],
                   "category": r.get("category", ""), "speaker": r.get("speaker", ""),
                   "basis": r.get("basis", ""), "evidence": r.get("evidence", "")}
            if untagged:
                row["full"] = q["text"]
            rows.append(row)
    return rows, usage


def master_of(file_id: str) -> str:
    meta = WORKSPACE / "files" / file_id / "file.json"
    if not meta.is_file():
        return ""
    folder = Path(json.loads(meta.read_text(encoding="utf-8")).get("original_path", "")).parent.name
    return re.sub(r"^Bro\.\s*", "", folder)


def main() -> int:
    load_dotenv(REPO / ".env")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--model", default="claude-sonnet-5-5")
    parser.add_argument("--parallel", type=int, default=8)
    parser.add_argument("--force", action="store_true", help="Review letters already in the review file.")
    parser.add_argument("--only", nargs="*", default=[], help="Review only these file ids.")
    parser.add_argument("--untagged", action="store_true",
                        help="Review quotations in quotation marks that carry no quotation tag.")
    args = parser.parse_args()

    done = json.loads(OUT.read_text(encoding="utf-8")) if OUT.is_file() else {"letters": {}}
    section = "untagged" if args.untagged else "letters"
    done.setdefault(section, {})
    files = [p for p in sorted(WORKSPACE.glob("docsets/*/files/*/*.dgml.xml"))
             if (args.force or p.parent.name not in done[section])
             and (not args.only or p.parent.name in args.only)]
    client = anthropic.Anthropic()
    totals = {"in": 0, "out": 0}

    def work(path: Path):
        return path.parent.name, review_letter(client, args.model, path, master_of(path.parent.name), args.untagged)

    with ThreadPoolExecutor(max_workers=args.parallel) as pool:
        for file_id, (rows, usage) in pool.map(work, files):
            done[section][file_id] = rows
            totals["in"] += usage["in"]
            totals["out"] += usage["out"]
            if rows and args.untagged:
                found = sum(1 for r in rows if CATEGORY_TAG.get(r["category"]))
                print(f"{file_id}: {len(rows)} quoted span(s), {found} quotation(s)", flush=True)
            elif rows:
                changed = sum(1 for r in rows if r["category"] and r["tag"] != CATEGORY_TAG.get(r["category"]))
                print(f"{file_id}: {len(rows)} quotation(s), {changed} retagged", flush=True)

    done["model"] = args.model
    OUT.write_text(json.dumps(done, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    rows = [r for rs in done[section].values() for r in rs]
    print(json.dumps({"letters": len(done[section]), "quotations": len(rows),
                      "tokens": totals, "out": str(OUT)}, indent=1))
    return 0


CATEGORY_TAG = {
    "Magisterium": "MagisterialQuotation",
    "Dominican": "DominicanSourceQuotation",
    "Scripture": "ScriptureQuotation",
    "Other": "OtherAuthorQuotation",
    "Unclear": "UnattributedQuotation",
    "Author": None,
}

if __name__ == "__main__":
    sys.exit(main())
