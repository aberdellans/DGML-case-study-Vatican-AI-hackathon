"""Put workspace files into letters docsets.

    python3 src/letters/add_to_docset.py "Ministry of Preaching" "Wellspring of Hope"
    python3 src/letters/add_to_docset.py --shards 6

The first form adds files whose names contain the given text to the main docset.
The second splits every file not yet in a docset into N docsets of similar page
count, so N `generate` runs can work in parallel. DGML labels the documents of
one run one at a time, so this is how a large corpus goes faster.

All docsets share one name, so their DGML shares one namespace. Prints what it did.
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
DGML = [str(REPO / "src" / "letters" / "dgml.sh")]
WORKSPACE = REPO / "data" / "dgml-workspace"
DOCSET_ID = "letters-masters-op"
NAME = "Letters of the Masters of the Order"
DESCRIPTION = ("Letters of the Masters of the Order of Preachers to the Dominican Order and Family: "
               "circular letters, messages for feasts and jubilees, convocations of General Chapters, "
               "homilies and addresses.")
QUESTIONS = [
    "Which Master wrote the letter, and when?",
    "To whom is the letter addressed?",
    "What is the occasion and main theme of the letter?",
    "Which Scripture passages, Church documents, and Dominican sources does it cite?",
    "What does the Master ask the brothers and sisters to do?",
]


def dgml(*args: str) -> dict:
    result = subprocess.run(DGML + list(args), capture_output=True, text=True)
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError:
        return {"error": {"message": (result.stdout + result.stderr).strip()[-500:]}}


def ensure_docset(docset_id: str) -> bool:
    if "error" not in dgml("docset", "show", docset_id):
        return True
    args = ["docset", "create", "--id", docset_id, "--name", NAME, "--description", DESCRIPTION]
    for q in QUESTIONS:
        args += ["--key-question", q]
    created = dgml(*args)
    if "error" in created:
        print(json.dumps(created, indent=1), file=sys.stderr)
        return False
    return True


def add(records: list[dict], docset_id: str) -> None:
    for r in records:
        added = dgml("docset", "add-file", r["id"], "--docset", docset_id)
        status = "ok" if "error" not in added else added["error"].get("code") or added["error"].get("message")
        print(f"{status:10} {docset_id:22} {r['page_count']:3}p  {r.get('original_filename')}")


def assigned_ids() -> set[str]:
    """File ids that already sit in some docset."""
    return {p.parent.name for p in WORKSPACE.glob("docsets/*/files/*/assignment.json")}


def balance(records: list[dict], n: int) -> list[list[dict]]:
    """Largest files first, each to the group with the fewest pages so far.

    DGML keys a docset's documents by file name, and two Masters each wrote a
    "The Rosary.pdf". So a group never takes a second file of the same name.
    """
    groups: list[list[dict]] = [[] for _ in range(n)]
    pages = [0] * n
    for r in sorted(records, key=lambda r: -r["page_count"]):
        name = r.get("original_filename")
        open_groups = [i for i in range(n) if all(g.get("original_filename") != name for g in groups[i])]
        i = min(open_groups or range(n), key=lambda i: pages[i])
        groups[i].append(r)
        pages[i] += r["page_count"]
    return groups


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("names", nargs="*", help="Parts of file names to add to the main docset.")
    parser.add_argument("--shards", type=int, help="Split unassigned files into this many docsets.")
    args = parser.parse_args()

    files = dgml("file", "list")
    records = files.get("files", [])
    if args.shards:
        taken = assigned_ids()
        free = [r for r in records if r["id"] not in taken]
        for i, group in enumerate(balance(free, args.shards), start=1):
            docset_id = f"{DOCSET_ID}-{i}"
            if not ensure_docset(docset_id):
                return 1
            add(group, docset_id)
            print(f"docset {docset_id}: {len(group)} files, {sum(r['page_count'] for r in group)} pages")
        return 0

    if not ensure_docset(DOCSET_ID):
        return 1
    chosen = [r for r in records if any(n.lower() in r.get("original_filename", "").lower() for n in args.names)]
    add(chosen, DOCSET_ID)
    print(f"docset {DOCSET_ID}: {len(chosen)} files added")
    return 0


if __name__ == "__main__":
    sys.exit(main())
