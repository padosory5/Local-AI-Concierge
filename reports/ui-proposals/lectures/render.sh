#!/usr/bin/env bash
# Draws the two stills with the installed Edge: a throwaway profile, no window.
here="$(cd "$(dirname "$0")" && pwd)"; edge="/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"
draw() { "$edge" --headless=new --disable-gpu --hide-scrollbars --allow-file-access-from-files --force-device-scale-factor=1.5 --user-data-dir="$(cygpath -w "$(mktemp -d)")" --window-size="$2" --screenshot="$(cygpath -w "$here/$1.png")" "file:///$(cygpath -m "$here/$1.html")" >/dev/null 2>&1; }
draw two-ways 1280,760 & draw course 1440,900 & wait
