#!/bin/bash
# Generate DGML for one docset against our closed vocabulary. Calls the Anthropic API.
#
#   src/letters/generate.sh [docset-id] [extra flags for dgml docset generate]
#
# Files that already have DGML are skipped, so a rerun picks up only failures.
# Rebuild the index afterwards with: python3 -I src/letters/build_index.py
set -euo pipefail
cd "$(dirname "$0")/../.."
if [ -z "${ANTHROPIC_API_KEY:-}" ] && [ -f .env ]; then set -a; . ./.env; set +a; fi
: "${ANTHROPIC_API_KEY:?No Anthropic key found. Run src/letters/set_key.sh or export ANTHROPIC_API_KEY.}"
export ANTHROPIC_API_KEY

docset="${1:-letters-masters-op}"
[ $# -gt 0 ] && shift
log="data/generate-$docset-$(date +%Y%m%d-%H%M%S)"
echo "Generating DGML for $docset. Progress: $log.err  Result: $log.json"

# DGML sends one thinking setting to both passes. Sonnet 5.5 refuses "disabled"
# and Haiku 5.5 refuses "between_tools", so both passes use Sonnet 5.5 with
# between_tools, which means no thinking for these plain text replies.
src/letters/dgml.sh --debug --verbose docset generate "$docset" \
  --schema-path src/letters/letters-schema.json \
  --model "${DGML_MODEL:-anthropic/claude-sonnet-5-5}" \
  --label-model "${DGML_LABEL_MODEL:-anthropic/claude-sonnet-5-5}" \
  --thinking between_tools \
  --max-parallel-calls "${PARALLEL:-6}" "$@" > "$log.json" 2> "$log.err"
echo "Done: $docset"
