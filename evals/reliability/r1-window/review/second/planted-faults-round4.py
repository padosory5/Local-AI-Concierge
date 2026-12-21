"""Plant faults in a copy of the page scripts as they stand after the fourth reader's fixes."""
import os, shutil, subprocess, sys, tempfile
from pathlib import Path
REPO = Path.cwd()
WEB = REPO / "concierge" / "ui" / "workspace" / "web"
RESET = 'if ((view ? view.shown.artifact.id : "") !== mine.last) Object.assign(mine, { against: "", tab: "result", noting: false, retrying: false });'
FAULTS = {
    "F1 a hold is let go in ask only when another version is named": ("review.js", "if (mine.held && !store.runOf(taskId)) mine.held", "if (mine.held && version && !store.runOf(taskId)) mine.held"),
    "F2 the page does not note what it last showed": ("review.js", '    mine.last = view ? view.shown.artifact.id : "";', '    mine.last = "";'),
    "F3 compared with what the choice comes to now": ("review.js", "!== mine.last) Object.assign", '!== ((reading.of(taskId, mine.pick) || { shown: { artifact: { id: "" } } }).shown.artifact.id)) Object.assign'),
    "F4 the try-again box is not shut": ("review.js", RESET, RESET.replace(", retrying: false", "")),
    "F5 the send-back box is not shut": ("review.js", RESET, RESET.replace(" noting: false,", "")),
    "F6 the tab is not put back": ("review.js", RESET, RESET.replace(' tab: "result",', "")),
    "F7 always put back": ("review.js", 'if ((view ? view.shown.artifact.id : "") !== mine.last) Object.assign(mine, { against', "if (true) Object.assign(mine, { against"),
    "F8 never put back": ("review.js", 'if ((view ? view.shown.artifact.id : "") !== mine.last) Object.assign(mine, { against', "if (false) Object.assign(mine, { against"),
    "F9 the held version is forgotten with none named": ("review.js", "const next = version || mine.held;", "const next = version;"),
    "F10 the introduction offers a review of any version left": ("guide.js", 'at.result ? button("btn", "Open the review"', 'store.artifactsOf(at.task.id).length ? button("btn", "Open the review"'),
    "F11 the introduction always offers a review": ("guide.js", 'at.result ? button("btn", "Open the review"', 'true ? button("btn", "Open the review"'),
    "F12 what a comparison is set against is not put back": ("review.js", RESET, RESET.replace(' against: "",', "")),
    "F13 a hold whose rewrite is over is never let go in ask": ("review.js", "    if (mine.held && !store.runOf(taskId)) mine.held = \"\";\n", ""),
    "F14 the route's version is not noted": ("review.js", "Object.assign(mine, { pick: next, routed: version });", "Object.assign(mine, { pick: next });"),
    "F15 the hold is let go in ask while the rewrite still runs": ("review.js", "if (mine.held && !store.runOf(taskId)) mine.held", "if (mine.held) mine.held"),
    "F16 with no version named the tab picked earlier is kept (the third look's A1, as the line now reads)": ("review.js", "const next = version || mine.held;", "const next = version || mine.pick;"),
    "F17 with no version named and nothing held the tab picked earlier is kept": ("review.js", "const next = version || mine.held;", "const next = version || mine.held || mine.pick;"),
}
work = Path(tempfile.mkdtemp(prefix="noir-mut4-"))
copy = work / "web"
env = dict(os.environ, PYTHONIOENCODING="utf-8", NOIR_WEB=str(copy))
def tests():
    done = subprocess.run([sys.executable, "-m", "pytest", "tests/test_workspace_states.py", "tests/test_workspace.py", "tests/test_workspace_review.py", "-q", "-p", "no:cacheprovider"], cwd=REPO, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return done.returncode, (done.stdout.strip().splitlines() or ["?"])[-1]
shutil.copytree(WEB, copy)
print("clean:", tests())
missed = []
for name, (file, old, new) in FAULTS.items():
    shutil.rmtree(copy); shutil.copytree(WEB, copy)
    text = (copy / file).read_bytes().decode("utf-8")
    if text.count(old) != 1:
        print(f"NOT APPLIED ({text.count(old)}): {name}"); missed.append(name); continue
    (copy / file).write_bytes(text.replace(old, new).encode("utf-8"))
    code, last = tests()
    print(("caught " if code else "MISSED ") + name + " | " + last)
    if not code: missed.append(name)
shutil.rmtree(work, ignore_errors=True)
print(f"{len(FAULTS) - len(missed)} of {len(FAULTS)} caught; missed: {missed}")
