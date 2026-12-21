"""Step 3's real-window play (step3-plan.md 10.3, evals/reliability/apart/plan.md): the real window,
bridge, engine, built-in model and stand-in-free web, on a temporary data folder, with the Research
Analyst's documents switch set apart in this process only (the code's default stays inline).

The three starter tasks are started with the Operations screen's own Start buttons and Web Scout's
question answered with its own button; then a Writer task that applies a house style given as a note
is made in the store and started with its Start button; a result is reviewed and approved with the
review page's own button. Every call the engine makes is recorded (`reliability_eval.Kept`), so the
layout of each can be read: the Research Analyst's documents call apart, every other call inline.
Then the same folder is opened again in a new window.

    python real_step3.py            the runs
    python real_step3.py <folder>   the same data folder opened again
"""
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
EVIDENCE = Path(r"C:\Users\pados\localProj\Local-AI-Concierge\evals\reliability\apart\window")
EVIDENCE.mkdir(parents=True, exist_ok=True)
head = (HERE / "real_giving.py").read_text(encoding="utf-8").split("\nSHORT = ")[0]
exec(compile(head, "real_giving_head", "exec"), globals())  # a data folder (HOME), the imports, the stand-ins for opening things

ops_head = (HERE / "real_ops.py").read_text(encoding="utf-8")
T = "(n) => (n ? n.innerText.replace(/\\n+/g, ' ').trim() : '')"
for name in ("READY", "NODE"):
    start = ops_head.index(f"{name} = ")
    exec(compile(ops_head[start:ops_head.index('"""', ops_head.index('"""', start) + 3) + 3], name, "exec"), globals())

from concierge import execution  # noqa: E402
from concierge import layout_eval  # noqa: E402
from concierge import reliability_eval as rel  # noqa: E402


def picture(window, name):  # noqa: F811  (the head's, saving into the evidence folder)
    try:
        rect = wintypes.RECT()
        ctypes.windll.dwmapi.DwmGetWindowAttribute(window.native.Handle.ToInt32(), 9, ctypes.byref(rect), ctypes.sizeof(rect))
        ImageGrab.grab(bbox=(rect.left, rect.top, rect.right, rect.bottom), all_screens=True).save(EVIDENCE / f"{'again_' if AGAIN else ''}{name}.png")
    except Exception as error:
        report.setdefault("pictures", []).append(repr(error))


PRESS = """(() => {{ const root = document.querySelector({root}); if (!root) return 'no place: ' + {root};
  const all = [...root.querySelectorAll('button')]; const one = all.find((b) => b.innerText.trim() === {label}) || all.find((b) => b.innerText.trim().startsWith({label}));
  if (!one || one.disabled) return 'no: ' + all.map((b) => b.innerText.trim() + (b.disabled ? ' (off)' : '')).filter(Boolean).join(' | '); one.click(); return 'pressed'; }})()"""


def press(window, label, root="#content"):
    return js(window, PRESS.format(root=json.dumps(root), label=json.dumps(label)))


def js(window, code):
    return window.evaluate_js(code)


def got(window, code):
    value = js(window, code)
    return json.loads(value) if isinstance(value, str) and value[:1] in "{[" else value


def wait_for(window, code, seconds):
    end = time.time() + seconds
    while time.time() < end:
        value = js(window, code)
        if value:
            return json.loads(value) if isinstance(value, str) and value[:1] in "{[" else value
        time.sleep(0.25)
    return None


RECORD = HOME / "engine-events.json"
CALLS = HOME / "engine-calls.json"
told = []
STYLE_TASK = "Rewrite the draft notice in my note so it follows the house style in my other note. Change nothing else about what it says."
RUNS = """JSON.stringify(window.noir.store.all('executions').map((r) => ({ id: r.id, task: (window.noir.store.task(r.task) || {}).title, state: r.state, ended: Boolean(r.ended),
  coverage: r.coverage === undefined ? 'absent' : r.coverage, text: r.text })))"""
TASKS = "JSON.stringify(window.noir.store.all('tasks').map((t) => ({ title: t.title, status: t.status })))"
TITLES = "JSON.stringify(Object.fromEntries(window.noir.starter.ORDER.map((k) => [k, window.noir.starter.taskOf(k).title])))"
ERRORS = "JSON.stringify(window.__errors || [])"
CATCH = "window.__errors = []; window.addEventListener('error', (e) => window.__errors.push(String(e.message)));"
# The house-style task, made the way the Brief makes one: two notes of this Space given to the Writer and attached.
MAKE_STYLE = """(() => {{ const S = window.noir.store, home = window.noir.starter.home(), writer = window.noir.starter.agentOf('writer');
  const style = S.createResource({{ space: home.id, name: 'House style for notices', kind: 'note', where: {style} }});
  const draft = S.createResource({{ space: home.id, name: 'Draft notice', kind: 'note', where: {draft} }});
  const task = S.createTask({{ space: home.id, title: {title}, brief: {title} }});
  S.assign(task.id, writer.id); for (const r of [style, draft]) {{ S.grant(r.id, writer.id); S.attach(r.id, task.id); }}
  return JSON.stringify({{ task: task.id, writer: writer.name, attached: S.attached(task.id).map((r) => r.name) }}); }})()"""


def on_disk():
    return json.loads(saved_path().read_text(encoding="utf-8"))


def same(a, b):
    return json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


def first(window):
    try:
        wait_for(window, "window.noir && window.noir.store && window.noir.store.isReady() ? 'yes' : ''", 30)
        js(window, CATCH)
        titles = got(window, TITLES)
        report["titles"] = titles
        js(window, "window.noir.app.go('operations')")
        time.sleep(0.8)
        picture(window, "1_operations_before")
        report["start"] = {key: js(window, READY.format(title=json.dumps(titles[key]))) for key in ("writer", "analyst", "scout")}
        asked = wait_for(window, "window.noir.store.all('executions').some((r) => r.approval) ? 'yes' : ''", 120)
        time.sleep(0.5)
        picture(window, "2_scout_asks")
        report["answer"] = js(window, NODE.format(title=json.dumps(titles["scout"]), label=json.dumps("Search"), what=json.dumps(".node button"))) if asked else "no question came"
        report["style task"] = got(window, MAKE_STYLE.format(style=json.dumps(rel.STYLE.files["house-style.txt"]), draft=json.dumps(rel.STYLE.files["draft.txt"]), title=json.dumps(STYLE_TASK)))
        time.sleep(0.6)
        report["start style"] = js(window, READY.format(title=json.dumps(STYLE_TASK)))
        done = wait_for(window, "window.noir.store.all('executions').length === 4 && window.noir.store.all('executions').every((r) => r.ended) ? 'yes' : ''", 420)
        report["all ended"] = bool(done)
        time.sleep(1.0)
        picture(window, "3_operations_after")
        # The Research Analyst's result, reviewed and approved with the review page's own button.
        analyst_task = got(window, f"JSON.stringify(window.noir.store.all('tasks').find((t) => t.title === {json.dumps(titles['analyst'])}))")
        js(window, f"window.noir.app.review({json.dumps(analyst_task['id'])})")
        time.sleep(0.8)
        picture(window, "4_review_analyst")
        report["review page"] = (js(window, "document.getElementById('content').innerText") or "")[:600]
        report["approve"] = press(window, "Approve")
        time.sleep(0.8)
        report["tasks"] = got(window, TASKS)
        report["runs in the window"] = got(window, RUNS)
        report["errors on the page"] = got(window, ERRORS)
        time.sleep(1.0)  # the store writes a quarter of a second after the last change
    except Exception as error:
        import traceback

        report["error"] = repr(error)
        report["trace"] = traceback.format_exc()
    finally:
        window.destroy()


def again(window):
    try:
        wait_for(window, "window.noir && window.noir.store && window.noir.store.isReady() ? 'yes' : ''", 30)
        js(window, CATCH)
        time.sleep(1.0)
        report["opens on"] = js(window, "window.noir.app.route()")
        report["runs in the window"] = got(window, RUNS)
        report["tasks"] = got(window, TASKS)
        for route in ("operations", "activity"):
            js(window, f"window.noir.app.go('{route}')")
            time.sleep(0.6)
            report[f"{route} drawn"] = len(js(window, "document.getElementById('content').innerText") or "")
            picture(window, f"{route}")
        reviews = {}
        for run in report["runs in the window"]:
            task = got(window, f"JSON.stringify(window.noir.store.all('tasks').find((t) => t.title === {json.dumps(run['task'])}) || null)")
            if task:
                js(window, f"window.noir.app.review({json.dumps(task['id'])})")
                time.sleep(0.6)
                reviews[run["task"]] = (js(window, "document.getElementById('content').innerText") or "")[:200]
        report["review pages"] = reviews
        report["errors on the page"] = got(window, ERRORS)
        time.sleep(0.6)
    except Exception as error:
        import traceback

        report["error"] = repr(error)
        report["trace"] = traceback.format_exc()
    finally:
        window.destroy()


assert all(layout == execution.INLINE for layout in execution.LAYOUT.values()), "the code's defaults must be inline"
if not AGAIN:
    execution.LAYOUT["documents"] = execution.APART   # this process only, as the evaluation's new arm
report["switches in this process"] = dict(execution.LAYOUT)
recorder = rel.Kept()
bridge = workspace.Bridge(SavedWorkspace(saved_path()))
passing = bridge._tell


def tell(event):
    told.append(json.loads(json.dumps(event)))  # exactly what goes to the page, as the bridge sends it
    passing(event)


bridge._runtime = Runtime(tell, ollama=recorder)
x, y, width, height = workspace.open_size(workspace._work_area())
window = webview.create_window(workspace.WORKSPACE_TITLE, str(workspace.PAGES / workspace.PAGE), js_api=bridge, width=width, height=height, x=x, y=y,
                               min_size=workspace.SMALLEST, background_color=workspace.PAGE_COLOUR, text_select=True)
bridge._window = window
window.events.before_show += workspace._dress(window, workspace.PAGE_COLOUR)
try:
    webview.start(again if AGAIN else first, window)
finally:
    for way in execution.LAYOUT:
        execution.LAYOUT[way] = execution.INLINE

if not AGAIN:
    RECORD.write_text(json.dumps(told, ensure_ascii=False), encoding="utf-8")
    CALLS.write_text(json.dumps(recorder.calls, ensure_ascii=False, default=str), encoding="utf-8")
sent = json.loads(RECORD.read_text(encoding="utf-8"))
calls = json.loads(CALLS.read_text(encoding="utf-8"))
disk = on_disk()
check = []
for event in [event for event in sent if event["type"] == "Finished"]:
    in_window = next((run for run in report.get("runs in the window", []) if run["id"] == event["run"]), None)
    saved = next((run for run in disk["executions"] if run["id"] == event["run"]), None)
    check.append({"run": event["run"], "task": in_window and in_window["task"], "ledger sources": len(event["coverage"]["sources"]), "lines said": len(event["coverage"]["said"]),
                  "in the window, whole": bool(in_window) and same(in_window["coverage"], event["coverage"]),
                  "on disk, whole": bool(saved) and same(saved.get("coverage"), event["coverage"]),
                  "result starts": (event.get("text") or "")[:300]})
report["events the engine told"] = {kind: sum(1 for event in sent if event["type"] == kind) for kind in sorted({event["type"] for event in sent})}
report["check"] = check
# Each call's layout, by whose system message it carries.
layouts = []
for call in calls:
    system = next((one["content"] for one in call["messages"] if one["role"] == "system"), "")
    who = next((name for name in ("Writer", "Research Analyst", "Web Scout") if system.startswith(f"You are {name}")), system[:40])
    layouts.append({"who": who, "kind": call["kind"], "documents call": layout_eval.is_documents_call(call), "layout": layout_eval.layout_of(call), "turns": len(call["messages"])})
report["calls"] = layouts
report["layout check"] = {"documents calls apart": sum(1 for one in layouts if one["documents call"] and one["layout"] == execution.APART),
                          "documents calls": sum(1 for one in layouts if one["documents call"]),
                          "other calls inline": sum(1 for one in layouts if not one["documents call"] and one["layout"] == execution.INLINE),
                          "other calls": sum(1 for one in layouts if not one["documents call"])}
report["workspace.json bytes"] = saved_path().stat().st_size
name = "again.json" if AGAIN else "play.json"
(EVIDENCE / name).write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
print(json.dumps({key: report[key] for key in report if key not in ("runs in the window", "trace", "calls")}, indent=1, ensure_ascii=False))
print("written", EVIDENCE / name)
