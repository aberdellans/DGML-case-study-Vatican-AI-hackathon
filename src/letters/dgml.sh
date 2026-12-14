#!/bin/bash
# Run the DGML reference CLI (github.com/dgml-io/dgml) against this repo's workspace.
#
#   src/letters/dgml.sh status
#   src/letters/dgml.sh docset list
#
# By default it looks for a checkout named "dgml" beside this repository.
# Set DGML_REPO to point somewhere else. The checkout must sit on a path with
# no colon, because uv rejects one.
set -euo pipefail
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
DGML_REPO="${DGML_REPO:-$REPO/../dgml}"
exec uv run --quiet --project "$DGML_REPO" --python 3.13 dgml --workspace "$REPO/data/dgml-workspace" "$@"
