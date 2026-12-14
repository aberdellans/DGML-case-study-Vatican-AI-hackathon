#!/bin/bash
# Save an Anthropic API key into this repo's .env without showing it on screen.
#
#   bash src/letters/set_key.sh
#
# The key is typed into a hidden prompt, checked for the sk-ant- prefix,
# and written to .env (git-ignored, readable only by you). Nothing is printed.
set -euo pipefail
cd "$(dirname "$0")/../.."
[ -f .env ] || cp .env.example .env
chmod 600 .env

read -rsp "Paste your Anthropic API key (input hidden), then press Enter: " key
echo
key="$(printf '%s' "$key" | tr -d '[:space:]')"
case "$key" in
  sk-ant-*) ;;
  *) echo "That does not look like an Anthropic key. It should start with sk-ant-. Nothing saved."; exit 1 ;;
esac

tmp="$(mktemp)"
awk -v k="$key" '
  /^ANTHROPIC_API_KEY=/ { print "ANTHROPIC_API_KEY=" k; done = 1; next }
  { print }
  END { if (!done) print "ANTHROPIC_API_KEY=" k }
' .env > "$tmp"
cat "$tmp" > .env
rm -f "$tmp"
unset key
echo "Saved to .env. You can close this tab."
