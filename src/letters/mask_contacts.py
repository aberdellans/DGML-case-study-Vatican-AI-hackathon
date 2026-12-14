"""Mask email addresses in the files this repository publishes.

    python3 -I src/letters/mask_contacts.py           # mask in place
    python3 -I src/letters/mask_contacts.py --check   # exit 1 if an address remains

The letters print contact addresses in their letterheads and in a few lists. The
copy in git replaces each one with "[email removed]". The working data in
data/dgml-workspace and data/source is not touched, so a rebuild brings the
addresses back. Run this again after a rebuild, before you commit.

Some addresses are split by OCR, such as "name@ example.org". The patterns below
allow for a space beside the @ and inside the domain. Standard library only.
"""

from __future__ import annotations

import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
MASK = "[email removed]"

# Folders and files that hold the letters' text and go into git.
TARGETS = [
    "letters/DGML",
    "try-it/For upload",
    "evaluation",
    "data/index/letters.json",
    "data/index/passages.jsonl",
    "data/index/concepts.json",
    "data/index/llms.txt",
]
TEXT_SUFFIXES = {".md", ".txt", ".json", ".jsonl", ".xml", ".rnc", ".csv"}

LOCAL = r"[A-Za-z0-9._%+-]+"
TLD = r"(?:or'1|o ?rg|[A-Za-z]{2,})"
PATTERNS = [
    # an ordinary address. It runs first, so the looser patterns below see only
    # what OCR has split
    re.compile(rf"{LOCAL}@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{{2,}}(?![A-Za-z0-9])"),
    # name@domain.tld, with an optional space on either side of the @ and an
    # optional piece of the name split off in front, as in "first.la st@ example.org"
    re.compile(rf"(?:[a-z0-9]+\.[a-z0-9]+ )?{LOCAL} ?@ ?[A-Za-z0-9-]+(?:[ .][A-Za-z0-9-]+){{0,3}}\.{TLD}(?![A-Za-z0-9])"),
    # name@domain with the dot lost before the last part, as in "name@example org"
    re.compile(rf"{LOCAL}@[A-Za-z0-9-]+ [A-Za-z0-9-]+\.{TLD}(?![A-Za-z0-9])"),
    # a name left with its @ and no domain
    re.compile(rf"{LOCAL}@(?![A-Za-z0-9:{{$])"),
]
# What still counts as an address when checking.
REMAINS = re.compile(rf"{LOCAL} ?@ ?[A-Za-z0-9-]+\.[A-Za-z0-9.-]*[A-Za-z]{{2,}}|{LOCAL}@(?= |$|[\"<])")


def files() -> list[Path]:
    out: list[Path] = []
    for t in TARGETS:
        p = REPO / t
        if p.is_file():
            out.append(p)
        elif p.is_dir():
            out += [f for f in sorted(p.rglob("*")) if f.is_file() and f.suffix in TEXT_SUFFIXES]
    return out


def mask(text: str) -> tuple[str, int]:
    n = 0
    for pat in PATTERNS:
        text, k = pat.subn(MASK, text)
        n += k
    return text, n


def no_duplicate_keys(pairs):
    keys = [k for k, _ in pairs]
    if len(keys) != len(set(keys)):
        raise ValueError("masking made two keys the same")
    return dict(pairs)


def merge(a, b):
    """Join two values whose keys became the same once masked."""
    if isinstance(a, list) and isinstance(b, list):
        return a + [x for x in b if x not in a]
    if isinstance(a, dict) and isinstance(b, dict):
        out = dict(a)
        for k, v in b.items():
            out[k] = merge(out[k], v) if k in out else v
        return out
    if isinstance(a, (int, float)) and not isinstance(a, bool) and isinstance(b, (int, float)):
        return a + b
    return a


def mask_json(obj):
    """Mask every string in parsed JSON, keys included, merging keys that collide."""
    if isinstance(obj, str):
        return mask(obj)[0]
    if isinstance(obj, list):
        return [mask_json(x) for x in obj]
    if isinstance(obj, dict):
        out: dict = {}
        for k, v in obj.items():
            k2, v2 = mask(k)[0], mask_json(v)
            out[k2] = merge(out[k2], v2) if k2 in out else v2
        return out
    return obj


def validate(path: Path, text: str) -> None:
    """A masked file must still parse."""
    if path.suffix == ".json":
        json.loads(text, object_pairs_hook=no_duplicate_keys)
    elif path.suffix == ".jsonl":
        for line in text.splitlines():
            if line.strip():
                json.loads(line)
    elif path.suffix == ".xml":
        ET.fromstring(text)


def main() -> int:
    check = "--check" in sys.argv
    changed = total = 0
    left: list[str] = []
    for f in files():
        text = f.read_text(encoding="utf-8")
        if check:
            for m in REMAINS.finditer(text):
                left.append(f"{f.relative_to(REPO)}: {m.group(0)[:3]}...")
            continue
        new, n = mask(text)
        if n:
            try:
                validate(f, new)
            except ValueError:
                # Two keys became the same. Mask the parsed data instead and merge them.
                # The index files are written with indent=1, so keep that.
                if f.suffix != ".json":
                    raise
                new = json.dumps(mask_json(json.loads(text)), ensure_ascii=False, indent=1)
                validate(f, new)
            f.write_text(new, encoding="utf-8")
            changed += 1
            total += n
    if check:
        for line in left[:20]:
            print(line)
        print(f"{len(left)} address(es) remain." if left else "No address remains.")
        return 1 if left else 0
    print(f"Masked {total} address(es) in {changed} file(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
