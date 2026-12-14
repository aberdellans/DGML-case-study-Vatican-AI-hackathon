#!/bin/bash
# Generate DGML for every letters docset at once, then rebuild the index.
#
#   src/letters/run_all.sh
#
# Split the corpus first with: python3 -I src/letters/add_to_docset.py --shards 6
# Each docset runs as its own process. Within a process DGML transcribes
# PARALLEL documents at a time and labels them one by one.
set -uo pipefail
cd "$(dirname "$0")/../.."
export PARALLEL="${PARALLEL:-4}"

pids=()
for ds in data/dgml-workspace/docsets/letters-masters-op*; do
  id="$(basename "$ds")"
  # The pilot was transcribed by Haiku 4.5. Keep that so its transcription stays
  # cached. All use text mode: lines mode was faster but dropped whole passages
  # in 27 of 93 letters.
  if [ "$id" = "letters-masters-op" ]; then
    DGML_MODEL=anthropic/claude-haiku-4-5 src/letters/generate.sh "$id" &
  else
    src/letters/generate.sh "$id" --transcription text &
  fi
  pids+=($!)
done

failed=0
for pid in "${pids[@]}"; do wait "$pid" || failed=$((failed + 1)); done
echo "All docsets finished. $failed run(s) exited with an error."
uv run --quiet src/letters/review_quotes.py
uv run --quiet src/letters/review_quotes.py --untagged
python3 -I src/letters/build_index.py
python3 -I src/letters/build_skill.py   # rebuilds the corpus pack; the skill itself does not change
python3 -I src/letters/build_package.py # the package to send: DGML folder, skill, upload files, documents
