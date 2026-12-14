"""Extract a zip whose entry names lack the UTF-8 flag, repairing the names.

Google Drive zips store names like "Cadoré" as UTF-8 bytes without the flag,
so `unzip` on macOS fails with "Illegal byte sequence".

    python3 src/letters/extract_zip.py letters.zip data/source
"""

import sys
import unicodedata
import zipfile
from pathlib import Path


def main() -> int:
    src, dest = Path(sys.argv[1]), Path(sys.argv[2])
    dest.mkdir(parents=True, exist_ok=True)
    count = 0
    with zipfile.ZipFile(src) as z:
        for info in z.infolist():
            name = info.filename
            if not info.flag_bits & 0x800:
                raw = name.encode("cp437")
                try:
                    name = raw.decode("utf-8")
                except UnicodeDecodeError:
                    name = raw.decode("cp1252", errors="replace")
            name = unicodedata.normalize("NFC", name)
            parts = [p for p in name.split("/") if p not in ("", ".", "..")]
            target = dest.joinpath(*parts)
            if info.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with z.open(info) as fin, open(target, "wb") as fout:
                fout.write(fin.read())
            count += 1
    print(f"extracted {count} files to {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
