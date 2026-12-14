#!/bin/bash
# Unpack the letters zip and ingest every file into the DGML workspace. No API calls.
#
#   src/letters/ingest.sh "5_Letters of Masters of the Order-....zip"
#
# Pages are rendered and word boxes extracted locally. Scanned pages fall back
# to on-device OCR (Apple Vision on macOS).
set -euo pipefail
cd "$(dirname "$0")/../.."
zip="${1:?Pass the path to the letters zip.}"

python3 -I src/letters/extract_zip.py "$zip" data/source

# DGML ingests PDFs, so turn any images into one-page PDFs.
find data/source -iname "*.jpg" -o -iname "*.jpeg" -o -iname "*.png" | while IFS= read -r img; do
  pdf="${img%.*}.pdf"
  [ -f "$pdf" ] || sips -s format pdf "$img" --out "$pdf" > /dev/null
done

[ -f data/dgml-workspace/config.toml ] || src/letters/dgml.sh workspace create "$PWD/data/dgml-workspace" \
  --organization catholic-digital-commons --name "Letters of the Masters of the Order" --id letters-masters-op

src/letters/dgml.sh file add data/source --recursive --on-conflict skip > data/ingest.json
python3 -I -c "import json; print(json.load(open('data/ingest.json'))['summary'])"
echo "Files with no digital text need: src/letters/dgml.sh file add <pdf> --text-mode ocr"
