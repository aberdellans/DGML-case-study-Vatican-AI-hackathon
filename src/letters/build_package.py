"""Build the package to send with the letters: the DGML folder, the skill, an upload edition, and the documents to show it.

    python3 -I src/letters/build_package.py

Writes dist/package/Letters of the Masters - DGML package/ and a zip of it beside it:

  README.txt       what is in the package and the quick setup, in plain text
  Start here.pdf   what is in the package, setup, and a demonstration in five questions
  DGML/            copy beside the six Master folders: README, corpus pack, each letter in DGML,
                   schema and review. The same folder as in the Drive demo.
  Skill/           dgml-retrieval.zip for Claude, the dgml-retrieval folder for any agent that reads
                   SKILL.md, and the same method as plain instructions, full and short
  For upload/      the corpus pack in a few large files, for an assistant that takes uploads
  For sharing/     Briefing.pdf and the two films

The letters' PDFs are not included: the archive already has them. Run build_index.py and
build_skill.py first. The PDFs are printed with headless Chrome; without Chrome the
documents are written as HTML. Standard library only.
"""

from __future__ import annotations

import getpass
import json
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from datetime import date
from pathlib import Path
from string import Template

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # python3 -I leaves the script's own folder off the path
import build_skill  # noqa: E402
import build_views  # noqa: E402
import stage_drive  # noqa: E402

REPO = HERE.parent.parent
DOCS = HERE / "package"
NAME = "Letters of the Masters - DGML package"
OUT = REPO / "dist" / "package" / NAME
CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
FILMS = {
    "Film 1 - From letters to a schema (90 seconds).html": REPO / "demo" / "schema-motion" / "index.html",
    "Film 2 - Beyond chat with your documents (165 seconds).html": REPO / "demo" / "dgml-vs-chat" / "index.html",
}
# Nothing personal or secret may leave in the package.
FORBIDDEN = re.compile(r"/Users/|/home/|sk-ant-|ANTHROPIC_API_KEY|\.env\b|" + re.escape(getpass.getuser()))

INSTRUCTIONS_NOTE = """\
DGML instructions for any AI assistant

Paste everything below the line into your assistant's custom instructions, project
instructions, or system prompt. It is the dgml-retrieval skill as plain text, for an
assistant that does not read skills. It teaches the method only. The letters' data is
in the DGML folder or in the uploaded files.

----------------------------------------------------------------------------------------

These instructions tell you how to answer from document collections prepared with DGML.
Use them whenever the user asks about such a collection, or whenever a file titled
"DGML corpus guide" is available to you, even when the user does not say "DGML".

"""

SHORT_INSTRUCTIONS = """\
My document archive is prepared with DGML. Before you answer a question about it, find and read the file titled "DGML corpus guide": in my connected drive, usually in a DGML folder beside the originals, or among uploaded files as "00 DGML corpus guide.md". Use its "From question to tags" table to choose tags, then open those tag files or sections. Each entry gives the value, the citation, and the passage id. Read a passage in its document only when you need more context, and search the documents for words only when no tag fits. For "every" or "which" questions, also check the person tags and search for the name. For comparisons across authors or years, gather the evidence first, allow for how much each author wrote, and mark your conclusions as your own. Cite each claim with the document, author, date, page, and passage id, and name the original file. Quote exactly, say whose words they are, follow the guide's notes for answering, and say plainly when the archive does not address the question.
"""

ABOUT_FILMS = """\
Two short films for a talk. Open one in Chrome or another browser. It needs no internet.

  F                      full screen on or off
  Space or right arrow   next scene
  Left arrow             previous scene
  R                      restart
  P                      pause and resume
  H                      show or hide the key hint

Film 1, 90 seconds: how the 98 letters became a vocabulary of 36 tags, and how one
question becomes a tag lookup with a cited answer.

Film 2, 165 seconds: how DGML differs from a usual "chat with your documents" tool. Its
numbers are from 7 November 2026. No chat tool was measured: the film shows how such
tools typically work. Its token figures are estimates.
"""


README = """\
The letters of the Masters of the Order, prepared with DGML

Open "Start here.pdf" first. It explains the package, three ways to set it up, and a
demonstration in five questions with what a good answer contains.


WHAT IS IN THIS FOLDER

  Start here.pdf   setup and the demonstration
  DGML/            Copy this folder beside the six Master folders that hold the letters'
                   PDFs. The assistant reads DGML/Corpus pack/. DGML/README.md explains
                   each part.
  Skill/           dgml-retrieval.zip: upload it once to Claude, under Settings,
                   Capabilities, Skills.
                   dgml-retrieval/: the same skill, for any assistant that reads skills
                   in the SKILL.md format.
                   Instructions for any AI assistant.txt: the same method, to paste into
                   an assistant that does not read skills. Short instructions.txt is a
                   short form for small fields.
  For upload/      The same corpus pack in {upload_count} files, for an assistant that cannot
                   reach the folder, such as a Claude Project or a custom GPT.
  For sharing/     Briefing.pdf, two pages for peers, and two short films. Open a film in
                   a browser. It needs no internet.


THE QUICK WAY: CLAUDE WITH GOOGLE DRIVE

  1. In Google Drive, put the six Master folders and the DGML folder side by side in
     one folder.
  2. In Claude, open Settings. Under Connectors, connect Google Drive.
  3. Under Settings, Capabilities, turn on code execution. Then upload
     Skill/dgml-retrieval.zip under Skills, and turn the skill on.
  4. Start a new chat and ask: "Which popes do the Masters of the Order quote, and
     which do they only mention?"


GOOD TO KNOW

  - The letters' PDFs are not in this package. Keep them where they are.
  - The skill holds only the method. Everything about the letters is in the DGML
    folder. When letters are added, only that folder changes.
  - A model assigned the tags. They are precise but not complete. Check the cited page
    before you rely on a quotation.
  - Only Claude was tested with this package.

Package made {packaged}. Corpus pack built {built}.
"""


def facts() -> dict[str, str]:
    letters = json.loads((build_views.INDEX / "letters.json").read_text(encoding="utf-8"))
    manifest = json.loads((build_skill.PACK / "manifest.json").read_text(encoding="utf-8"))
    years = sorted(l["date"][:4] for l in letters if l["date"])
    today = date.today()
    return {"letters": str(len(letters)), "first": years[0], "last": years[-1],
            "pages": str(sum(l["page_count"] for l in letters)), "passages": f"{manifest['passages']:,}",
            "tags": str(len(manifest["tags"])), "built": manifest["built"],
            "packaged": f"{today.day} {today.strftime('%B %Y')}"}


def render(page: str, values: dict[str, str], pdf: Path, work: Path) -> Path:
    """Fill a document template and print it to PDF. Falls back to HTML without Chrome."""
    html = work / page
    html.write_text(Template((DOCS / page).read_text(encoding="utf-8")).substitute(values), encoding="utf-8")
    if CHROME.is_file():
        cmd = [str(CHROME), "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
               "--no-pdf-header-footer", f"--user-data-dir={work / 'chrome'}", f"--print-to-pdf={pdf}", html.as_uri()]
        subprocess.run(cmd, check=False, capture_output=True, timeout=120)
        if pdf.is_file() and pdf.stat().st_size > 0:
            return pdf
    fallback = pdf.with_suffix(".html")
    shutil.copy(DOCS / "style.css", fallback.parent / "style.css")
    shutil.copy(html, fallback)
    return fallback


def skill_body() -> str:
    text = (build_skill.SKILL_SRC / "SKILL.md").read_text(encoding="utf-8")
    return text.split("---", 2)[2].strip() + "\n"


def zip_folder(folder: Path) -> Path:
    archive = folder.with_suffix(".zip")
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        for path in sorted(folder.rglob("*")):
            if path.is_file() and path.name != ".DS_Store":
                z.write(path, Path(folder.name) / path.relative_to(folder))
    return archive


def main() -> int:
    if not (build_skill.PACK / "manifest.json").is_file():
        sys.exit("No corpus pack. Run build_index.py, then build_skill.py.")
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    values = facts()
    problems = stage_drive.write_dgml(OUT / "DGML")

    upload = build_views.write(OUT / "For upload", "compact")
    values["upload_count"] = str(upload["files"])

    skill = OUT / "Skill"
    skill.mkdir()
    shutil.copy(build_skill.zip_skill(), skill / "dgml-retrieval.zip")
    shutil.copytree(build_skill.SKILL_SRC, skill / "dgml-retrieval")
    (skill / "Instructions for any AI assistant.txt").write_text(INSTRUCTIONS_NOTE + skill_body(), encoding="utf-8")
    (skill / "Short instructions.txt").write_text(SHORT_INSTRUCTIONS, encoding="utf-8")

    (OUT / "README.txt").write_text(README.format(**values), encoding="utf-8")

    sharing = OUT / "For sharing"
    sharing.mkdir()
    for name, src in FILMS.items():
        shutil.copy(src, sharing / name)
    (sharing / "About the films.txt").write_text(ABOUT_FILMS, encoding="utf-8")
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        shutil.copy(DOCS / "style.css", work / "style.css")
        docs = [render("start-here.html", values, OUT / "Start here.pdf", work),
                render("briefing.html", values, sharing / "Briefing.pdf", work)]

    # Checks: one DGML file per letter, nothing personal or secret, documents printed.
    letters = int(values["letters"])
    dgml_files = list((OUT / "DGML" / "Letters in DGML").glob("*/*.dgml.xml"))
    if len(dgml_files) != letters:
        problems.append(f"{len(dgml_files)} DGML files for {letters} letters")
    for path in OUT.rglob("*"):
        if path.is_file() and path.suffix in {".md", ".txt", ".json", ".xml", ".html", ".rnc", ".css"}:
            hit = FORBIDDEN.search(path.read_text(encoding="utf-8", errors="ignore"))
            if hit:
                problems.append(f"{path.relative_to(OUT)}: contains {hit.group(0)!r}")
    problems += [f"not printed to PDF: {d.name}" for d in docs if d.suffix != ".pdf"]

    archive = zip_folder(OUT)
    size = sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file())
    print(json.dumps({"out": str(OUT), "zip": str(archive), "mb": round(size / 1e6, 1),
                      "zip_mb": round(archive.stat().st_size / 1e6, 1), "dgml_files": len(dgml_files),
                      "upload_files": upload["files"], "documents": [d.name for d in docs],
                      "problems": problems}, indent=1))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
