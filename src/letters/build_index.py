"""Build an AI-ready index from the DGML letters.

Reads every generated <stem>.dgml.xml in the workspace and writes, under data/index/:

  letters.json    one record per letter: title, Master, term, date, language, pages
  passages.jsonl  one record per paragraph-level element, with its section path,
                  pages, the DGML concepts inside it, and a model-ready DGML fragment
  concepts.json   every docset concept, its description, and where each value occurs
  model/<id>.xml  each letter as model-ready DGML (layout attributes stripped)
  full/<id>.xml   each letter as reviewed DGML, with its page positions kept
  llms.txt        a plain guide to the corpus for any language model

    python3 src/letters/build_index.py
    python3 src/letters/build_index.py --workspace path/to/dgml-workspace --out path/to/index

Standard library only.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
XML_NS = "http://www.w3.org/XML/1998/namespace"
XSI_NS = "http://www.w3.org/2001/XMLSchema-instance"
LAYOUT_ATTRS = ("origin", "structure", "style")
BLOCKS = {"p", "li", "tr"}
LISTS = {"ol", "ul", "table"}
SHORT_LIST_WORDS = 120

STOPWORDS = {
    "en": "the and of to in is that for with as this our we are be by it his not on from".split(),
    "es": "el la de que y en los las del se por con para una su es al como".split(),
    "fr": "le la les de des et en du que est pour dans une qui au par sur nous".split(),
    "it": "il la di che e in del della per una sono non con gli le dei come".split(),
    "la": "et in est ad non cum quod sed ut qui quae nos per ordinis fratres".split(),
}


def norm_space(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


# review_quotes.py checks who speaks in each quotation and may correct its tag.
QUOTE_TAGS = {"MagisterialQuotation", "DominicanSourceQuotation", "OtherAuthorQuotation",
              "UnattributedQuotation", "ScriptureQuotation"}
CATEGORY_TAG = {"Magisterium": "MagisterialQuotation", "Dominican": "DominicanSourceQuotation",
                "Scripture": "ScriptureQuotation", "Other": "OtherAuthorQuotation",
                "Unclear": "UnattributedQuotation", "Author": None}


def quote_key(text: str) -> str:
    """Same key as review_quotes.py: the first 240 characters of the quotation, hashed."""
    return hashlib.sha1(norm_space(text)[:240].rstrip().encode("utf-8")).hexdigest()[:16]


def apply_quote_review(root: ET.Element, rows: list[dict], dg: str, docset_ns: str) -> dict[str, dict]:
    """Retag reviewed quotations in this tree. "Author" means no quotation, so it becomes dg:chunk."""
    by_key = {r["key"]: r for r in rows if r.get("category") in CATEGORY_TAG}
    applied = {}
    for node in root.iter():
        if ns_of(node.tag) != docset_ns or local(node.tag) not in QUOTE_TAGS:
            continue
        review = by_key.get(quote_key("".join(node.itertext())))
        if review:
            new = CATEGORY_TAG[review["category"]]
            node.tag = f"{{{docset_ns}}}{new}" if new else f"{{{dg}}}chunk"
            applied[review["key"]] = review
    return applied


def wrap_untagged(root: ET.Element, rows: list[dict], docset_ns: str) -> tuple[dict[str, dict], list[dict]]:
    """Tag the quotations the labeler missed, found by review_quotes.py --untagged.

    A quotation that sits in one run of text gets its own element, so it shows in the DGML.
    One that crosses another element, such as a Scripture reference inside it, cannot be
    wrapped. Those come back in the second list, and the index adds them by their text.
    """
    parent = {c: p for p in root.iter() for c in p}

    def in_quote(node: ET.Element | None) -> bool:
        while node is not None:
            if ns_of(node.tag) == docset_ns and local(node.tag) in QUOTE_TAGS:
                return True
            node = parent.get(node)
        return False

    def wrap(el: ET.Element, words: re.Pattern, tag: str) -> bool:
        if in_quote(el):
            return False
        slots = [(None, el.text)] + [(child, child.tail) for child in el]
        for child, text in slots:
            m = words.search(text or "")
            if not m:
                continue
            q = ET.Element(f"{{{docset_ns}}}{tag}")
            q.text, q.tail = m.group(0), text[m.end():]
            if child is None:
                el.text = text[:m.start()]
                el.insert(0, q)
            else:
                child.tail = text[:m.start()]
                el.insert(list(el).index(child) + 1, q)
            return True
        return False

    applied, loose = {}, []
    for row in rows:
        tag = CATEGORY_TAG.get(row.get("category"))
        span = row.get("full") or row.get("text", "")
        if not tag or not span:
            continue
        row = dict(row, untagged=True)
        words = re.compile(r"\s+".join(re.escape(w) for w in span.split()))
        if any(wrap(el, words, tag) for el in list(root.iter())):
            applied[row["key"]] = row
        else:
            loose.append(row)
    return applied, loose


# Values the labeler or the transcription got wrong, as found by reading the index.
VALUE_FIXES = {"Pope Paui VI": "Pope Paul VI"}
# Quotations the review marked as named only in a footnote, though the sentence itself names the speaker,
# as in "Simone Weil wrote in April 1942 ...". Checked by reading each passage.
BASIS_FIXES = {("jdklbjyqlbvx:0012", "Simone Weil"): "text",
               ("jdklbjyqlbvx:0017", "Marie-Joseph Lagrange"): "text",
               ("uaxkj9yr7bqk:0041", "Tarsicius Van Bavel OSA"): "text"}
NAME_TAGS = QUOTE_TAGS | {"PersonReference"}


def squash(value: str) -> str:
    """The form two spellings share: "St. Dominic" and "Saint Dominic", "Blessed Pope Paul VI" and "Pope Paul VI"."""
    v = re.sub(r"[^\w]+", " ", value.lower()).strip()
    v = re.sub(r"\bst\b", "saint", v)
    v = re.sub(r"^(?:blessed|saint) (?=pope )", "", v)
    return re.sub(r"^pope (?:saint|blessed) ", "pope ", v)


def normalize_values(passages: list[dict]) -> None:
    """Give each value one spelling within its tag, so a lookup by value finds every use.

    Spellings that differ only in case, spacing, or punctuation ("St. Dominic", "St Dominic")
    take the most common form. A pope named without his title ("Leo the Great") gets "Pope",
    as the quotation review names popes, unless the name is one word, since "Francis" alone
    may be the saint.
    """
    items = [c for p in passages for c in p["concepts"]]
    popes = set()
    for c in items:
        m = re.match(r"Pope ([^,(]+)", c.get("key") or "") if c["concept"] in QUOTE_TAGS else None
        if m and " " in m.group(1).strip():
            popes.add(m.group(1).strip())
    for c in items:
        key = VALUE_FIXES.get(c.get("key") or "", c.get("key") or "")
        bare = re.sub(r"^(?:St\.?|Saint|Blessed) ", "", key)
        if c["concept"] in NAME_TAGS and bare in popes:
            key = f"Pope {bare}"
        c["key"] = key
    forms: dict[tuple, Counter] = defaultdict(Counter)
    for c in items:
        forms[(c["concept"], squash(c["key"]))][c["key"]] += 1
    for c in items:
        seen = forms[(c["concept"], squash(c["key"]))]
        best = max(seen, key=lambda f: (seen[f], not f.isupper(), f[:1].isupper()))
        c["key"] = best
        if c["concept"] in QUOTE_TAGS and "speaker" in c and c.get("speaker"):
            c["speaker"] = c["value"] = best


BOOKS = {
    "genesis": "Gn", "gen": "Gn", "gn": "Gn", "exodus": "Ex", "ex": "Ex", "exod": "Ex",
    "deuteronomy": "Dt", "deut": "Dt", "dt": "Dt", "psalm": "Ps", "psalms": "Ps", "ps": "Ps", "pss": "Ps",
    "proverbs": "Prv", "prov": "Prv", "isaiah": "Is", "isa": "Is", "is": "Is", "jeremiah": "Jer", "jer": "Jer",
    "ezekiel": "Ez", "ezek": "Ez", "ez": "Ez", "hosea": "Hos", "hos": "Hos", "micah": "Mi", "mic": "Mi",
    "matthew": "Mt", "matt": "Mt", "mt": "Mt", "mark": "Mk", "mk": "Mk", "luke": "Lk", "lk": "Lk",
    "john": "Jn", "jn": "Jn", "jo": "Jn", "acts": "Acts", "romans": "Rom", "rom": "Rom",
    "corinthians": "Cor", "cor": "Cor", "galatians": "Gal", "gal": "Gal", "ephesians": "Eph", "eph": "Eph",
    "philippians": "Phil", "phil": "Phil", "colossians": "Col", "col": "Col",
    "thessalonians": "Thes", "thess": "Thes", "thes": "Thes", "timothy": "Tm", "tim": "Tm", "tm": "Tm",
    "hebrews": "Heb", "heb": "Heb", "james": "Jas", "jas": "Jas", "peter": "Pt", "pet": "Pt", "pt": "Pt",
    "revelation": "Rv", "rev": "Rv", "rv": "Rv", "apoc": "Rv", "sirach": "Sir", "sir": "Sir",
    "wisdom": "Wis", "wis": "Wis", "song": "Sg", "sg": "Sg", "samuel": "Sm", "sam": "Sm", "kings": "Kgs",
    "act": "Acts", "leviticus": "Lv", "lev": "Lv", "lv": "Lv", "numbers": "Nm", "num": "Nm",
    "luk": "Lk", "jhn": "Jn", "mat": "Mt", "mrk": "Mk", "philemon": "Phlm", "jude": "Jude",
}
ROMAN = {"i": "1", "ii": "2", "iii": "3"}


MONTHS = {m: i for i, m in enumerate(
    "january february march april may june july august september october november december".split(), 1)}


def parse_date_text(text: str) -> str:
    """'September, 1978' -> '1978-09'; '21st November 1995' -> '1995-11-21'; else ''."""
    t = fold_ascii(text).lower()
    year = re.search(r"\b(1[89]\d\d|20\d\d)\b", t)
    if not year:
        return ""
    month = next((n for name, n in MONTHS.items() if re.search(rf"\b{name[:3]}[a-z]*\b", t)), None)
    if not month:
        return year.group(1)
    day = re.search(r"\b([0-3]?\d)(?:st|nd|rd|th)?\b(?!\d)", re.sub(year.group(1), "", t))
    if day and 1 <= int(day.group(1)) <= 31:
        return f"{year.group(1)}-{month:02d}-{int(day.group(1)):02d}"
    return f"{year.group(1)}-{month:02d}"


def fold_ascii(text: str) -> str:
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()


def canonical(concept: str, text: str) -> str:
    """A grouping key for the concept index. The DGML keeps the printed form."""
    t = norm_space(text).strip(" .,;:()[]\"'")
    if concept == "ScriptureReference":
        m = re.match(r"^(?:(I{1,3}|[1-3])\s*)?([A-Za-z]+)\.?\s*(\d+)\s*[,:.]?\s*(\d+[a-z]?(?:\s*[-–]\s*\d+)?)?", t)
        if m and m.group(2).lower() in BOOKS:
            num = ROMAN.get((m.group(1) or "").lower(), m.group(1) or "")
            verse = re.sub(r"\s+", "", m.group(4) or "").replace("–", "-")
            ref = f"{num + ' ' if num else ''}{BOOKS[m.group(2).lower()]} {m.group(3)}"
            return ref + (f":{verse}" if verse else "")
    if concept == "SaintOrBlessed":
        t = re.sub(r"^(St|S|Sto|Sta|San|Santa|Saint)\.?\s+", "Saint ", t)
        t = re.sub(r"^(Bl|Blessed|Beato|Beata)\.?\s+", "Blessed ", t)
    return t


def local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def ns_of(tag: str) -> str:
    return tag[1:].split("}", 1)[0] if tag.startswith("{") else ""


def detect_language(text: str) -> str:
    words = re.findall(r"[a-zà-ÿ]+", text.lower())
    if len(words) < 8:
        return "und"
    counts = Counter(words)
    scores = {lang: sum(counts[w] for w in sw) for lang, sw in STOPWORDS.items()}
    best = max(scores, key=scores.get)
    return best if scores[best] >= 2 else "und"


def parse_master(folder: str) -> tuple[str, str]:
    """'Bro. Timothy Radcliffe, OP (1992-2001)' -> ('Timothy Radcliffe', '1992-2001')."""
    term = ""
    m = re.search(r"\(([^)]*)\)", folder)
    if m:
        years = re.findall(r"\d{4}", m.group(1))
        term = "-".join(years) + ("-" if len(years) == 1 else "")
    name = re.sub(r"\([^)]*\)", "", folder)
    name = re.sub(r"^\s*(Bro|Fr|Br)\.?\s+", "", name)
    name = re.sub(r",?\s*O\.?\s*P\.?\s*$", "", name.strip())
    return norm_space(name).strip(", "), term


def parse_filename(stem: str) -> tuple[str, str]:
    """'2013.02 Mary Contemplation...' -> ('2013-02', 'Mary Contemplation...')."""
    date = ""
    m = re.match(r"^(\d{4})(?:[._-](\d{2}))?(?:[._-](\d{2}))?[\s._-]*", stem)
    title = stem
    if m and 1900 < int(m.group(1)) < 2100:
        date = "-".join(p for p in m.groups() if p)
        title = stem[m.end():]
    title = re.sub(r"[_]+", " ", title)
    title = re.sub(r"\b(EN|ENG|EN ES FR( IT)?)\b\.?$", "", title.strip())
    title = re.sub(r"[-.\s]+(EN|ENG)$", "", title.strip())
    return date, norm_space(title).strip(" .-")


def page_list(el: ET.Element, dg: str) -> list[int]:
    """Pages from dg:origin. An element's own boxes span its subtree; else ask the children."""
    key = f"{{{dg}}}origin"
    nodes = [el] if el.get(key) else list(el.iter())
    pages: set[int] = set()
    for node in nodes:
        for box in (node.get(key) or "").split(";"):
            parts = box.split()
            if parts and parts[0].isdigit():
                pages.add(int(parts[0]))
    return sorted(pages)


def model_ready(el: ET.Element, dg: str) -> ET.Element:
    clone = copy.deepcopy(el)
    for node in clone.iter():
        for name in LAYOUT_ATTRS:
            node.attrib.pop(f"{{{dg}}}{name}", None)
    return clone


def serialize(el: ET.Element) -> str:
    """Compact XML for a passage. Namespace declarations live once on the context pack root."""
    text = ET.tostring(el, encoding="unicode")
    text = re.sub(r'\s+xmlns:\w+="[^"]*"', "", text)
    return re.sub(r"\n\s*", " ", text).strip()


def concepts_in(el: ET.Element, docset_ns: str) -> list[dict]:
    found = []
    for node in el.iter():
        if ns_of(node.tag) != docset_ns:
            continue
        item = {"concept": local(node.tag), "text": norm_space("".join(node.itertext()))[:240]}
        for attr, val in node.attrib.items():
            name = local(attr)
            if name in ("value", "itemprop", "href", "inputs", "method"):
                item[name] = val
            elif attr == f"{{{XSI_NS}}}type":
                item["type"] = val
            elif attr == f"{{{XML_NS}}}id":
                item["xml_id"] = val
        found.append(item)
    return found


class LetterWalker:
    """Walks one DGML tree in document order and yields paragraph-level passages."""

    def __init__(self, root: ET.Element, dg: str, docset_ns: str):
        self.root, self.dg, self.docset_ns = root, dg, docset_ns
        self.passages: list[dict] = []
        self.headings: list[list[str]] = []

    def structure(self, el: ET.Element) -> str | None:
        return el.get(f"{{{self.dg}}}structure")

    def emit(self, el: ET.Element, path: list[str], kind: str) -> None:
        text = norm_space("".join(el.itertext()))
        if not text:
            return
        role = local(el.tag) if ns_of(el.tag) == self.docset_ns else None
        self.passages.append({
            "kind": kind,
            "role": role,
            "section_path": [p for p in path if p],
            "text": text,
            "pages": page_list(el, self.dg),
            "concepts": concepts_in(el, self.docset_ns),
            "xml": serialize(model_ready(el, self.dg)),
        })

    def walk(self, el: ET.Element, path: list[str]) -> None:
        children = list(el)
        if self.structure(el) == "section":
            head = next((c for c in children if self.structure(c) == "header"), None)
            if head is not None:
                heading = norm_space("".join(head.itertext()))
                path = path + [heading]
                self.headings.append(path)
        local_heading: str | None = None
        for child in children:
            s = self.structure(child)
            here = path + ([local_heading] if local_heading else [])
            if s == "header":
                if self.structure(el) == "section" and child is children[0]:
                    continue
                local_heading = norm_space("".join(child.itertext()))
                self.headings.append(path + [local_heading])
                self.emit(child, path, "heading")
            elif s in BLOCKS:
                self.emit(child, here, "paragraph")
            elif s in LISTS:
                words = len(norm_space("".join(child.itertext())).split())
                if words <= SHORT_LIST_WORDS:
                    self.emit(child, here, "list")
                else:
                    self.walk(child, here)
            elif s in ("span", "lim", "td"):
                self.emit(child, here, "fragment")
            elif len(child) == 0:
                self.emit(child, here, "fragment")
            else:
                self.walk(child, here)


def load_descriptions(docset_dir: Path, schema_files: list[Path]) -> dict[str, str]:
    """Concept descriptions from the authored schema and the docset's derived schema.json."""
    out: dict[str, str] = {}
    for path in schema_files:
        if path.is_file():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                continue
            if isinstance(data, dict) and all(isinstance(v, str) for v in data.values()):
                out.update(data)
    schema = docset_dir / "schema.json"
    if schema.is_file():
        try:
            data = json.loads(schema.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            data = {}
        entries = data.get("concepts") or data.get("tags") or data.get("roles") or data
        if isinstance(entries, dict):
            entries = [dict(v, name=k) if isinstance(v, dict) else {"name": k, "description": v}
                       for k, v in entries.items()]
        if isinstance(entries, list):
            for entry in entries:
                if isinstance(entry, dict):
                    name = entry.get("name") or entry.get("tag") or entry.get("role")
                    desc = entry.get("description") or entry.get("role_description") or ""
                    if name and desc and name not in out:
                        out[str(name)] = str(desc)
    return out


def load_curated_dates() -> dict[str, dict]:
    """letter-dates.json maps "<Master folder>/<file name>" to a date and the evidence for it."""
    path = Path(__file__).resolve().parent / "letter-dates.json"
    if not path.is_file():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return {unicodedata.normalize("NFC", k): v for k, v in data.items() if isinstance(v, dict)}


CURATED_DATES = load_curated_dates()


def letter_record(ws: Path, file_id: str, root: ET.Element, docset_ns: str, passages: list[dict]) -> dict:
    meta_path = ws / "files" / file_id / "file.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.is_file() else {}
    original = Path(meta.get("original_path") or meta.get("original_filename") or file_id)
    master, term = parse_master(original.parent.name)
    date, title = parse_filename(original.stem)
    date_source = "filename" if date else ""

    found = [c for p in passages for c in p["concepts"]]
    title = next((c["text"] for c in found if c["concept"] == "LetterTitle" and len(c["text"]) > 3), title)
    # The first LetterDate sits in the title block. Later ones are often dates the body mentions.
    first = next((c for c in found if c["concept"] == "LetterDate" and c["text"]), None)
    dated = (first.get("value") or parse_date_text(first["text"])) if first else ""
    # Take the DGML date when the filename has none, or when it refines the filename's month.
    if dated and (not date or (dated.startswith(date) and len(dated) > len(date))):
        date, date_source = dated, "dgml"
    if not date:
        head = " ".join(p["text"] for p in passages[:6])
        years = [int(y) for y in re.findall(r"\b(19[5-9]\d|20[0-3]\d)\b", head)]
        lo, hi = (int(term[:4]) if term[:4].isdigit() else 0), (int(term[5:9]) if term[5:9].isdigit() else 2100)
        in_term = [y for y in years if lo <= y <= hi]
        if in_term:
            date, date_source = str(in_term[0]), "text"
    # Dates a person read from the letter, for letters the rules above miss.
    curated = CURATED_DATES.get(f"{original.parent.name}/{original.name}", {})
    if curated.get("date"):
        date, date_source = curated["date"], "curated"

    full_text = " ".join(p["text"] for p in passages)
    langs = Counter(detect_language(p["text"]) for p in passages if len(p["text"].split()) > 15)
    langs.pop("und", None)
    total = sum(langs.values()) or 1
    languages = [lang for lang, n in langs.most_common() if n / total >= 0.15]
    return {
        "file_id": file_id,
        "title": title,
        "master": master,
        "master_term": term,
        "date": date,
        "date_source": date_source,
        "date_note": curated.get("evidence", ""),
        "languages": languages or [detect_language(full_text)],
        "page_count": meta.get("page_count"),
        "word_count": len(full_text.split()),
        "passage_count": len(passages),
        "source_file": str(original).replace("../source/", "", 1),
        "sha256": meta.get("sha256"),
        "docset_namespace": docset_ns,
    }


def build(ws: Path, out: Path, schema_files: list[Path]) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    (out / "model").mkdir(exist_ok=True)
    (out / "full").mkdir(exist_ok=True)
    letters, all_passages = [], []
    concept_values: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    descriptions: dict[str, str] = {}
    namespaces: dict[str, str] = {}
    review_path = ws.parent / "quote-review.json"
    review_file = json.loads(review_path.read_text(encoding="utf-8")) if review_path.is_file() else {}
    quote_review = review_file.get("letters", {})
    untagged_review = review_file.get("untagged", {})

    for xml_path in sorted(ws.glob("docsets/*/files/*/*.dgml.xml")):
        if xml_path.name.endswith((".grounded.xml", ".m.xml")):
            continue
        docset_dir = xml_path.parents[2]
        file_id = xml_path.parent.name
        try:
            root = ET.parse(xml_path).getroot()
        except ET.ParseError as e:
            print(f"skip {xml_path}: {e}", file=sys.stderr)
            continue
        dg = ns_of(root.tag)
        docset_ns = next((ns_of(n.tag) for n in root.iter() if ns_of(n.tag) not in (dg, "")), "")
        namespaces.update({"dg": dg, "docset": docset_ns})
        for prefix, uri in (("dg", dg), ("docset", docset_ns), ("xsi", XSI_NS)):
            if uri:
                ET.register_namespace(prefix, uri)
        descriptions.update({k: v for k, v in load_descriptions(docset_dir, schema_files).items()
                             if k not in descriptions})

        reviewed = apply_quote_review(root, quote_review.get(file_id, []), dg, docset_ns)
        wrapped, loose = wrap_untagged(root, untagged_review.get(file_id, []), docset_ns)
        reviewed.update(wrapped)
        reviewed.update({r["key"]: r for r in loose})
        walker = LetterWalker(root, dg, docset_ns)
        walker.walk(root, [])
        letter = letter_record(ws, file_id, root, docset_ns, walker.passages)
        letter["docset_id"] = docset_dir.name
        letter["dgml_file"] = str(xml_path.relative_to(ws))
        letter["outline"] = [" > ".join(h) for h in walker.headings][:60]
        letters.append(letter)

        # The reviewed tree with its page positions, for the archive's "Letters in DGML" folder.
        (out / "full" / f"{file_id}.xml").write_text(
            "<?xml version='1.0' encoding='utf-8'?>\n" + ET.tostring(root, encoding="unicode"), encoding="utf-8")
        (out / "model" / f"{file_id}.xml").write_text(
            "<?xml version='1.0' encoding='utf-8'?>\n" + ET.tostring(model_ready(root, dg), encoding="unicode"),
            encoding="utf-8")

        for seq, passage in enumerate(walker.passages):
            pid = f"{file_id}:{seq:04d}"
            passage.update({"id": pid, "file_id": file_id, "seq": seq,
                            "lang": detect_language(passage["text"])})
            all_passages.append(passage)
            for row in loose:
                span = norm_space(row.get("full") or row["text"])
                if span in passage["text"]:
                    passage["concepts"].append({"concept": CATEGORY_TAG[row["category"]], "text": span[:240]})
            for item in passage["concepts"]:
                review = reviewed.get(quote_key(item["text"])) if item["concept"] in QUOTE_TAGS else None
                if review:
                    item.update(speaker=review.get("speaker", ""), basis=review.get("basis", ""))
                    item["basis"] = BASIS_FIXES.get((pid, item["speaker"]), item["basis"])
                    item["value"] = review.get("speaker") or "(speaker unclear)"
                    if review.get("untagged"):
                        item["added_by"] = "quote-review"
                key = (item.get("value") or canonical(item["concept"], item["text"]))[:160]
                item["key"] = key

    normalize_values(all_passages)
    for p in all_passages:
        for item in p["concepts"]:
            if item["key"]:
                concept_values[item["concept"]][item["key"]].append(p["id"])

    letters.sort(key=lambda r: (r["date"] or r["master_term"], r["title"]))
    (out / "letters.json").write_text(json.dumps(letters, ensure_ascii=False, indent=1), encoding="utf-8")
    with (out / "passages.jsonl").open("w", encoding="utf-8") as f:
        for p in all_passages:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")

    concepts = {}
    for name, values in sorted(concept_values.items(), key=lambda kv: -sum(map(len, kv[1].values()))):
        concepts[name] = {
            "description": descriptions.get(name, ""),
            "occurrences": sum(map(len, values.values())),
            "letters": len({pid.split(":")[0] for ids in values.values() for pid in ids}),
            "values": {v: sorted(set(ids)) for v, ids in sorted(values.items(), key=lambda kv: -len(kv[1]))},
        }
    (out / "concepts.json").write_text(json.dumps(
        {"namespaces": namespaces, "concepts": concepts}, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "llms.txt").write_text(llms_txt(letters, concepts, namespaces, len(all_passages)), encoding="utf-8")
    return {"letters": len(letters), "passages": len(all_passages), "concepts": len(concepts), "out": str(out)}


def llms_txt(letters: list[dict], concepts: dict, namespaces: dict, n_passages: int) -> str:
    masters = Counter((l["master"], l["master_term"]) for l in letters)
    lines = [
        "# Letters of the Masters of the Order of Preachers (DGML corpus)",
        "",
        f"> {len(letters)} letters by Masters of the Dominican Order, encoded in DGML "
        "(Document Graph Markup Language, https://github.com/dgml-io/dgml-spec) and split into "
        f"{n_passages} citable passages.",
        "",
        "## How to read this corpus",
        "",
        "- Each letter is a DGML XML tree. Tags in the `docset:` namespace name what a piece of text is "
        "(a salutation, a Scripture reference, an exhortation). `dg:chunk` marks structure with no domain name.",
        "- `dg:value` holds a normalized value next to the printed text, for example an ISO date.",
        "- `dg:itemprop` and `dg:href` link one element to another by `xml:id`.",
        "- Every passage has an id `<file_id>:<seq>` and the source page numbers. Cite passages by id and page.",
        "- The full DGML keeps `dg:origin` page boxes for verification. The model copies drop them to save tokens.",
        "- Paraphrase the letters. Quote only short phrases. Name the letter, its Master, and its date.",
        "",
        f"Namespaces: dg = {namespaces.get('dg', '')}, docset = {namespaces.get('docset', '')}",
        "",
        "## Masters represented",
        "",
    ]
    for (name, term), n in sorted(masters.items(), key=lambda kv: kv[0][1]):
        lines.append(f"- {name} ({term}): {n} letters")
    lines += ["", "## Letters", ""]
    for l in letters:
        lines.append(f"- [{l['file_id']}] {l['date'] or 'undated'}, {l['master']}: {l['title']} "
                     f"({l['page_count']} pp., {', '.join(l['languages'])})")
    lines += ["", "## Vocabulary (most used concepts)", ""]
    for name, c in list(concepts.items())[:60]:
        desc = f": {c['description']}" if c["description"] else ""
        lines.append(f"- `docset:{name}` ({c['occurrences']} uses in {c['letters']} letters){desc}")
    lines += [
        "",
        "## Querying",
        "",
        "- Full-text search: `python3 src/letters/query.py search \"study and preaching\"`",
        "- Context pack for any LLM: `python3 src/letters/query.py context \"question\"`",
        "- Structured lookup: `python3 src/letters/query.py concept ScriptureReference`",
        "- Ask Claude with citations: `python3 src/letters/query.py ask \"question\"`",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--workspace", type=Path, default=REPO / "data" / "dgml-workspace")
    parser.add_argument("--out", type=Path, default=REPO / "data" / "index")
    parser.add_argument("--schema", type=Path, action="append",
                        default=[Path(__file__).with_name("letters-schema.json")],
                        help="Authored schema (form B JSON) for concept descriptions.")
    args = parser.parse_args()
    if not (args.workspace / "docsets").is_dir():
        print(f"No docsets in {args.workspace}. Run DGML generation first.", file=sys.stderr)
        return 1
    print(json.dumps(build(args.workspace, args.out, args.schema), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
