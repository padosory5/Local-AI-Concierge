"""Does Noir's page go on working while its window is hidden? Asked before anything was built on it (24 December 2026).

The workspace's page is what keeps the workspace: a draft's events are handed to it and it writes what they come to. So a
window that is only hidden must go on hearing, drawing and saving. This opens the practice window on a temporary folder, hides
it, and looks for half a minute; then shows it again. It also asks what a close is told as, since a window that keeps itself
open must never hold up Windows shutting down.

    python evals/school/ask-first/hidden_probe.py     # writes hidden_probe.json here
"""
import json
import os
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
os.environ["LOCALAPPDATA"] = tempfile.mkdtemp(prefix="noir-hidden-")
import webview  # noqa: E402

from concierge.ui import workspace  # noqa: E402
from concierge.ui.workspace.saved import SavedWorkspace  # noqa: E402

DATA = Path(os.environ["LOCALAPPDATA"]) / "NoirAgents"
DATA.mkdir(parents=True)
told = {"reasons": []}
bridge = workspace.Bridge(SavedWorkspace(DATA / "workspace.json"))


def look(window):
    js = window.evaluate_js
    end = time.time() + 15
    while time.time() < end and not js("Boolean(window.noir && window.noir.store && window.noir.store.isReady())"):
        time.sleep(0.2)
    js("window.__ticks = 0; setInterval(() => { window.__ticks += 1; }, 1000); true")
    time.sleep(3)
    told["ticks in 3 s, shown"] = js("window.__ticks")
    window.hide()
    time.sleep(1)
    told["the page says it is"] = js("document.visibilityState")
    before = js("window.__ticks")
    took, saved = [], []
    for at in range(10):
        began = time.time()
        js(f"window.noir.store.createSpace({{ name: 'Hidden {at}', description: '' }}).id")
        took.append(round((time.time() - began) * 1000))
        time.sleep(3)
        saved.append(f"Hidden {at}" in (DATA / "workspace.json").read_text(encoding="utf-8"))
    told["ticks in 30 s, hidden"] = js("window.__ticks") - before
    told["each call while hidden took, ms"], told["each was on disk within 3 s"] = took, saved
    window.show()
    time.sleep(1)
    told["shown again it says"] = js("document.visibilityState")
    told["its page still draws"] = js("document.querySelector('#content').innerText.length > 20")
    threading.Thread(target=window.destroy, daemon=True).start()


def closing(sender, args):
    told["reasons"].append(str(args.CloseReason))


window = webview.create_window("Noir probe", str(workspace.PAGES / workspace.PAGE), js_api=bridge, width=900, height=640, background_color=workspace.PAGE_COLOUR)
bridge._window = window


def ready():
    window.native.FormClosing += closing


window.events.before_show += ready
webview.start(look, window)
(HERE / "hidden_probe.json").write_text(json.dumps(told, indent=1), encoding="utf-8")
print(json.dumps(told, indent=1))
