"""Stage the archive as it should look in Google Drive: the original PDFs, plus a DGML folder.

    python3 -I src/letters/stage_drive.py

Writes dist/drive/Dominican Order Letters/:

  <Master folder>/<letter>.pdf          the original PDFs, copied as the archive keeps them
  DGML/README.md                        for the archivist
  DGML/Corpus pack/                     what Claude reads: guide, catalog, tags, documents, manifest
  DGML/Letters in DGML/<Master folder>/<letter>.dgml.xml
                                        each letter's reviewed DGML, with page positions,
                                        named after its PDF
  DGML/Schema and review/               vocabulary, grammar, quotation review, letter dates

Run build_index.py and build_skill.py first. Then drag the staged folder's contents into
the Drive folder. build_package.py uses write_dgml() to build the same DGML folder without
the PDFs. Standard library only.
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
HERE = Path(__file__).resolve().parent
INDEX = REPO / "data" / "index"
SOURCE = REPO / "data" / "source"
PACK = REPO / "dist" / "corpus" / "letters-of-the-masters"
OUT = REPO / "dist" / "drive" / "Dominican Order Letters"
DGML = OUT / "DGML"
SCHEMA_AND_REVIEW = {
    "vocabulary.json": HERE / "letters-schema.json",
    "dgml-schema.rnc": REPO / "data" / "dgml-workspace" / "docsets" / "letters-masters-op-1" / "full-schema.rnc",
    "quote-review.json": REPO / "data" / "quote-review.json",
    "letter-dates.json": HERE / "letter-dates.json",
}

README = """\
# DGML

This folder holds what DGML added to the archive "Dominican Order Letters". The six Master folders beside it hold the original PDFs: {letters} letters of the Masters of the Order of Preachers, {first} to {last}. Nothing in them was changed.

[DGML](https://github.com/dgml-io/dgml-spec), the Document Graph Markup Language, is an open XML format for documents. It marks what each part of a text is: a title, a story, an exhortation, a quotation and who speaks it, a Scripture reference, a saint, a place, a date. Every passage keeps its page.

## What is here

- `Corpus pack/` is what Claude reads.
  - `guide.md` explains the corpus and its tags. Claude reads it first.
  - `catalog.md` lists every letter with its date, author, title, words, languages, and the path of its original PDF. Its notes name the letters that hold others' words or repeat text.
  - `tags/` holds one file per tag, such as every quotation of a pope, each entry with its citation.
  - `documents/` holds one file per letter, passage by passage.
  - `manifest.json` gives the build time, the counts, and the file list.
- `Letters in DGML/` holds each letter as DGML. Each file sits in the same Master folder as its PDF and has the same name, ending in `.dgml.xml`.
- `Schema and review/` holds the records behind the tags.
  - `vocabulary.json` names and defines the tags.
  - `dgml-schema.rnc` is the grammar the DGML files follow.
  - `quote-review.json` records who speaks in each quotation, as a second pass checked it.
  - `letter-dates.json` records dates read from the letters' text, for letters whose file name gives none.

## How it was made

1. DGML read each PDF page and wrote its text as DGML. Each word was checked against the page.
2. A model tagged each passage from the vocabulary.
3. A second pass checked the speaker of every quotation and tagged quotations the first pass missed.
4. A script wrote the corpus pack from the DGML. Every entry in it carries its citation: author, title, date, page, and passage id.

A model assigned the tags. They are precise but not complete. Before you rely on a quotation, open the PDF at the cited page.

## How to use it with an AI assistant

With Claude:

1. Turn on the Google Drive connector, or the connector for wherever this archive is kept.
2. Upload the `dgml-retrieval` skill once, under Settings > Capabilities > Skills.
3. Start a new chat and ask, for example, "Which popes do the Masters quote?"

Claude searches the drive for "DGML corpus guide", reads the guide, opens the tag files the question needs, and answers with exact quotations and page citations. It names the original PDF, so you can open the page yourself.

With another assistant, give it access to this folder and add the same skill, if it reads skills in the SKILL.md format. If it does not, paste the skill's instructions into its custom instructions. The skill knows only the method. Everything about these letters is in this folder.

## How it is kept current

1. Put a new letter's PDF in its Master's folder.
2. Run the DGML pipeline. It writes the new letter's DGML and rebuilds this folder.
3. Replace the contents of this `DGML` folder with the new build.

The skill never changes. Only this folder does.

Built {built}.
"""


def write_dgml(dgml: Path) -> list[str]:
    """Write the DGML folder: README, corpus pack, each letter's DGML named after its PDF, schema and review."""
    letters = json.loads((INDEX / "letters.json").read_text(encoding="utf-8"))
    manifest = json.loads((PACK / "manifest.json").read_text(encoding="utf-8"))
    dgml.mkdir(parents=True)
    problems = []
    for l in letters:
        rel = Path(l["source_file"].split("/", 1)[1])  # <Master folder>/<letter>.pdf
        full = INDEX / "full" / f"{l['file_id']}.xml"
        if not full.is_file():
            problems.append(f"missing {full}")
            continue
        out = dgml / "Letters in DGML" / rel.parent / f"{rel.stem}.dgml.xml"
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(full, out)
    shutil.copytree(PACK, dgml / "Corpus pack")
    (dgml / "Schema and review").mkdir()
    for name, src in SCHEMA_AND_REVIEW.items():
        shutil.copy2(src, dgml / "Schema and review" / name)
    years = sorted(l["date"][:4] for l in letters if l["date"])
    (dgml / "README.md").write_text(README.format(
        letters=len(letters), first=years[0], last=years[-1], built=manifest["built"]), encoding="utf-8")
    return problems


def main() -> int:
    letters = json.loads((INDEX / "letters.json").read_text(encoding="utf-8"))
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    problems = []
    for l in letters:
        pdf = SOURCE / l["source_file"]
        if not pdf.is_file():
            problems.append(f"missing {pdf}")
            continue
        rel = Path(l["source_file"].split("/", 1)[1])
        (OUT / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(pdf, OUT / rel)
    problems += write_dgml(DGML)

    # Every PDF has its DGML under the same name, and nothing else.
    pdfs = {p.relative_to(OUT).with_suffix("") for p in OUT.glob("*/*.pdf")}
    xmls = {Path(str(p.relative_to(DGML / "Letters in DGML"))[: -len(".dgml.xml")])
            for p in (DGML / "Letters in DGML").glob("*/*.dgml.xml")}
    if pdfs != xmls:
        problems.append(f"names differ: {sorted(map(str, pdfs ^ xmls))}")
    size = sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file())
    print(json.dumps({"out": str(OUT), "pdfs": len(pdfs), "dgml": len(xmls),
                      "pack_files": sum(1 for p in (DGML / "Corpus pack").rglob("*") if p.is_file()),
                      "mb": round(size / 1e6, 1), "problems": problems}, indent=1))
    return 1 if problems or len(pdfs) != len(letters) else 0


if __name__ == "__main__":
    sys.exit(main())
