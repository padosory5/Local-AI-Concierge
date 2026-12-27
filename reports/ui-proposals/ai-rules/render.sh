#!/usr/bin/env bash
# Draws the five stills with the installed Edge, all at once: a throwaway profile each, no window.
here="$(cd "$(dirname "$0")" && pwd)"; edge="/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"
draw() { "$edge" --headless=new --disable-gpu --hide-scrollbars --allow-file-access-from-files --force-device-scale-factor=1.5 --user-data-dir="$(cygpath -w "$(mktemp -d)")" --window-size=1440,900 --screenshot="$(cygpath -w "$here/$1.png")" "file:///$(cygpath -m "$here/$1.html")" >/dev/null 2>&1; }
draw 1-home & draw 2-the-rule & draw 3-noir-isnt-sure & draw 4-not-allowed & draw 5-say-how-you-used-it & wait
