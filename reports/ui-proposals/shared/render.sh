#!/usr/bin/env bash
# render.sh <key>: four stills of reports/ui-proposals/<key>.html, one for each screen, as
# reports/ui-proposals/stills/<key>-<screen>.png (2160 x 1350: a 1440 x 900 window at 1.5).
# The installed Edge draws them with a throwaway profile of its own. No window opens.
set -e
key="$1"
here="$(cd "$(dirname "$0")/.." && pwd)"
edge="/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"
profile="$(mktemp -d)/noir-ui-$key"
mkdir -p "$here/stills"
for screen in home assignments workflow settings; do
  "$edge" --headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=1.5 \
    --user-data-dir="$(cygpath -w "$profile")" --window-size=1440,900 \
    --screenshot="$(cygpath -w "$here/stills/$key-$screen.png")" \
    "file:///$(cygpath -m "$here/$key.html")#$screen" >/dev/null 2>&1
done
ls "$here/stills" | grep "^$key-"
