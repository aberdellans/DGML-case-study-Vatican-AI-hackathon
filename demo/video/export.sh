#!/bin/bash
# Export a motion page as an MP4, frame by frame. No ffmpeg needed.
#   demo/video/export.sh schema-motion
#   demo/video/export.sh dgml-vs-chat
# Needs Google Chrome, Node 22 or later, and swiftc from the Xcode command line tools.
# Writes demo/<film>/<film>.mp4: 1920x1080, 30 frames a second, H.264, no sound.
set -e
here="$(cd "$(dirname "$0")" && pwd)"
film="${1:?usage: export.sh schema-motion|dgml-vs-chat}"
page="$here/../$film/index.html"
[ -f "$page" ] || { echo "No page at $page"; exit 1; }
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
swiftc -O -suppress-warnings "$here/encode.swift" -o "$work/encode"
node "$here/frames.mjs" "$page" "$work/frames" 30
"$work/encode" "$work/frames" "$here/../$film/$film.mp4" 30 8000000
