"""Faults planted one at a time in the window's shell (the Ink look and the four tabs, 22 December 2026), each run
against tests/test_workspace_shell.py: a fault no test catches is a gap in the tests.

    python evals/ui/ink/planted_faults.py        # from the repository's top; prints what was caught

The first play caught 33 of 34. The one missed (Home's first-step card drawn whatever is connected) showed that no
test held Home while the app's side had not yet answered; that became a test, and the fault is caught.
The page's files are put back as they were whatever happens, and checked to be."""
import hashlib, io, os, subprocess, sys
sys.stdout.reconfigure(encoding="utf-8")
WEB = "concierge/ui/workspace/web/"
FAULTS = [
    ("a fifth tab", "app.js", '["settings", "Settings"]];', '["settings", "Settings"], ["agents", "Agents"]];'),
    ("opens on Workflow", "app.js", 'if (!route) { route = "home"; remember(); }', 'if (!route) { route = "operations"; remember(); }'),
    ("no way back", "app.js", "if (NAV.some(([key]) => key === name)) return null;", "return null;"),
    ("the wrong tab lit under a page", "app.js", 'activity: "operations", review: "operations"', 'activity: "settings", review: "settings"'),
    ("a Space goes back to Settings", "app.js", 'name === "space" && tabOf(route) === "settings" ? "spaces" : tabOf(route)', "tabOf(route)"),
    ("null drawn in the side list", "app.js", "foot.length ? el(\"div\", \"side-foot\", ...foot) : null].filter(Boolean));", "foot.length ? el(\"div\", \"side-foot\", ...foot) : null]);"),
    ("the foot always speaks", "app.js", "runtime.connected ? null : line(", "false ? null : line("),
    ("the foot never says nothing is kept", "app.js", "kept ? line(kept) : null", "null"),
    ("Ctrl K back", "app.js", '    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "j"', '    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") { event.preventDefault(); window.noir.command.open(); }\n    else if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "j"'),
    ("Ctrl J gone", "app.js", 'event.key.toLowerCase() === "j" && $("layer").hidden', 'event.key.toLowerCase() === "j" && false'),
    ("the Workflow icon is the old one", "app.js", 'const ICON = { operations: "workflows" };', "const ICON = {};"),
    ("a place that needs a sign-in is not counted", "pages.js", "const needs = waiting.length + places.length;", "const needs = waiting.length;"),
    ("the headline always says nothing needs you", "pages.js", 'needs ? `${count(needs, "thing needs", "things need")} you.` : "Nothing needs you."', '"Nothing needs you."'),
    ("the week is not said", "pages.js", "week ? el(\"span\", \"\", `${week.head}.`) : null),", "null),"),
    ("no needs box", "pages.js", 'waiting.length ? el("section", "needs",', 'false ? el("section", "needs",'),
    ("Review goes to Workflow", "pages.js", '[button("btn small primary", "Review", () => app().review(item.id))]', '[button("btn small primary", "Review", () => app().go("operations"))]'),
    ("the first step shows with a place connected", "pages.js", "(told ? !told.due.sources.length : !store.inApp())", "true"),
    ("the first step never shows", "pages.js", "(told ? !told.due.sources.length : !store.inApp())", "false"),
    ("no Due panel on Home", "pages.js", "      panel || first,", "      first,"),
    ("Connect your school leads nowhere", "pages.js", 'button("btn primary", "Connect your school", () => app().go("connections"))', 'button("btn primary", "Connect your school", () => {})'),
    ("the introduction is back on Home", "pages.js", "      sample,\n      waiting.length", "      guide.card(), sample,\n      waiting.length"),
    ("Settings offers the old empty page", "pages.js", '["connections", "Other ways to connect"]];', '["connections", "Other ways to connect"], ["workflows", "Workflows"]];'),
    ("Settings loses Skills", "pages.js", '["agents", "Agents"], ["skills", "Skills"], ["spaces", "Spaces"]', '["agents", "Agents"], ["spaces", "Spaces"]'),
    ("an Advanced link leads to the wrong page", "pages.js", '["activity", "Everything that happened"]', '["agents", "Everything that happened"]'),
    ("a place needing a sign-in reads as fine in Settings", "pages.js", "(one.state.out || one.state.stopped\n", "(false\n"),
    ("Settings no longer says Noir only reads", "pages.js", '      el("p", "set-fine", "Noir only reads there. It never hands anything in or changes anything."));', "      null);"),
    ("the agents' own settings are not said", "pages.js", "        ...store.all(\"agents\").map((one) => pair(one.name, store.runsOn(one).label))),", "        ),"),
    ("a plan that is off is said to be in use", "pages.js", "plans.plans.filter((plan) => plan.installed && plan.signed_in && plan.used)", "plans.plans"),
    ("the screen is still called Operations", "ops.js", 'el("h1", "", "Workflow")', 'el("h1", "", "Operations")'),
    ("the top bar is back", "index.html", '<main id="content"></main>', '<header id="top"></header>\n<main id="content"></main>'),
    ("the serif is not shipped", "noir.css", 'url("fonts/InstrumentSerif-Regular.woff2")', 'url("fonts/Missing.woff2")'),
    ("amber is back", "noir.css", "--attention: #cdb2de;", "--attention: #D5A75D;"),
    ("the week is said twice on Home", "noir.css", ".page.home .due-summary-head { display: none; }", ""),
    ("week() counts nothing", "connections.js", "    if (!sorted()) return null;\n    const cantTell = told.due.sources", "    return null;\n    const cantTell = told.due.sources"),
]
env = dict(os.environ, LOCALAPPDATA=os.environ.get("LOCALAPPDATA", ""), PYTHONIOENCODING="utf-8")
names = sorted({name for _, name, _, _ in FAULTS})
kept = {name: io.open(WEB + name, encoding="utf-8", newline="").read() for name in names}
caught, missed, bad = 0, [], []
try:
    for label, name, old, new in FAULTS:
        text = kept[name]
        unix = text.replace("\r\n", "\n")
        if unix.count(old) != 1:
            bad.append((label, unix.count(old)))
            continue
        planted = unix.replace(old, new)
        io.open(WEB + name, "w", encoding="utf-8", newline="").write(planted.replace("\n", "\r\n") if "\r\n" in text else planted)
        done = subprocess.run([sys.executable, "-m", "pytest", "tests/test_workspace_shell.py", "-p", "no:cacheprovider", "-q", "-x"], capture_output=True, text=True, encoding="utf-8", env=env)
        io.open(WEB + name, "w", encoding="utf-8", newline="").write(text)
        if done.returncode != 0:
            caught += 1
        else:
            missed.append(label)
finally:
    for name, text in kept.items():
        io.open(WEB + name, "w", encoding="utf-8", newline="").write(text)
same = all(hashlib.sha256(io.open(WEB + name, encoding="utf-8", newline="").read().encode()).hexdigest() == hashlib.sha256(text.encode()).hexdigest() for name, text in kept.items())
print(f"{caught} of {len(FAULTS) - len(bad)} caught; files as they were: {same}")
for label in missed:
    print("MISSED:", label)
for label, n in bad:
    print("NOT PLANTED:", label, n)
