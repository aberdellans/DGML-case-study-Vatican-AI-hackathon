"""Package the method and the data separately: the dgml-retrieval skill, and the letters' corpus pack.

    python3 -I src/letters/build_skill.py

Writes:
  dist/dgml-retrieval.zip               the skill. Upload once under Settings > Capabilities > Skills.
  dist/dgml-retrieval.skill             the same archive, under the name Claude gives skills
  dist/corpus/letters-of-the-masters/   the corpus pack in folders, for a repository or Claude Code
  dist/letters-project/                 the same pack, flat, for a Claude Project's knowledge
  dist/letters-project-instructions.md  paste into the Project's instructions

The skill knows only the layout every pack shares, so it does not change when the
letters do. Rebuild the pack after build_index.py, then sync or re-upload the pack.
Standard library only.
"""

from __future__ import annotations

import json
import shutil
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # python3 -I leaves the script's own folder off the path
import build_views  # noqa: E402

REPO = HERE.parent.parent
INDEX = REPO / "data" / "index"
DIST = REPO / "dist"
SKILL_SRC = REPO / "src" / "dgml-retrieval"
SKILL_NAME = "dgml-retrieval"
PACK = DIST / "corpus" / build_views.CORPUS["id"]
PROJECT = DIST / "letters-project"

PROJECT_INSTRUCTIONS = f"""\
This Project's knowledge is a DGML corpus pack: {build_views.CORPUS['title']}.

Before answering a question about it, read "00 DGML corpus guide.md". If the dgml-retrieval
skill is available, follow it. Otherwise work this way:
1. Map the question to tags with the guide's "From question to tags" table.
2. Search the project knowledge for the tag name together with the value, such as
   "MagisterialQuotation Pope Paul VI" or "Anecdote itinerant preaching". Read the passage
   for exact words and context.
3. For "every" or "which" questions, also search for the person's name, because words
   reported without quotation marks carry no quotation tag.

Cite every claim with the document, its author, its date, the page, and the passage id.
Quote exactly. Say whose words they are. Follow the guide's notes for answering. Answer only
from the pack, and say plainly when it does not address the question.
"""


def zip_skill() -> Path:
    archive = DIST / f"{SKILL_NAME}.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        for path in sorted(SKILL_SRC.rglob("*")):
            if path.is_file():
                z.write(path, Path(SKILL_NAME) / path.relative_to(SKILL_SRC))
    shutil.copy(archive, DIST / f"{SKILL_NAME}.skill")
    return archive


def build() -> None:
    if not (INDEX / "passages.jsonl").is_file():
        sys.exit("No index. Run: python3 -I src/letters/build_index.py")
    DIST.mkdir(exist_ok=True)
    for path in (PACK, PROJECT):
        if path.exists():
            shutil.rmtree(path)
    archive = zip_skill()
    pack = build_views.write(PACK)
    project = build_views.write(PROJECT, "flat")
    (DIST / "letters-project-instructions.md").write_text(PROJECT_INSTRUCTIONS, encoding="utf-8")
    print(json.dumps({"skill": str(archive), "skill_kb": round(archive.stat().st_size / 1e3, 1),
                      "pack": pack, "project": project}, indent=1))


if __name__ == "__main__":
    build()
