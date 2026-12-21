"""The school pilot, step 2, in the real window (19 December 2026): a model for each agent.

The real window, the real bridge, the real engine and built-in model, and the real ChatGPT plan
through OpenAI's own app (Codex), on a temporary data folder. What is sent to the plan is made up
and comes with the app: the starters' own sample note and the two sample studies, and one sentence
written here. Nothing of anyone's own is read or sent. No sign-in is opened, typed or seen: the
play only reads whether each company's app says it is signed in, and presses no Sign in.

One thing is brought about by hand and said so in the record: to see what a plan that can't answer
looks like, the play makes the company's app impossible to start for one run ("the app could not be
started"), and puts that right afterwards.

    python real_window.py            # plays both windows, one after the other, and writes real_window.json

The page's own buttons are pressed and its own boxes filled by script; no real mouse or keys. The
pictures are the window's own (PrintWindow), never a piece of the screen. The record and pictures
are put here only when both windows played to the end with every check holding.
"""
import ctypes
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from ctypes import wintypes
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]

if len(sys.argv) < 4:
    home = tempfile.mkdtemp(prefix="noir-school-step-2-")
    made = Path(tempfile.mkdtemp(prefix="noir-school-step-2-made-"))
    report = {"home": home}
    for part in ("first", "again"):
        done = subprocess.run([sys.executable, __file__, part, home, str(made)], capture_output=True, text=True, encoding="utf-8", timeout=900)
        found = made / f"real_window_{part}.json"
        report[part] = json.loads(found.read_text(encoding="utf-8")) if found.exists() else {"error": done.stderr[-3000:]}
        if found.exists():
            found.unlink()
        if done.returncode or report[part].get("error") or not report[part].get("every check holds"):
            report[part]["stderr"] = done.stderr[-3000:]
            break
    whole = all(report.get(part, {}).get("every check holds") for part in ("first", "again"))
    if whole:  # only a play that went to its end takes the place of what is here
        for file in sorted(made.glob("*.png")):
            shutil.copyfile(file, HERE / file.name)
        (HERE / "real_window.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    else:
        (made / "real_window.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    brief = {part: {key: value for key, value in report.get(part, {}).items() if key not in ("steps", "trace")} for part in ("first", "again")}
    print(json.dumps(brief, indent=1, ensure_ascii=False))
    print("written real_window.json and its pictures" if whole else f"NOT whole: nothing here was changed; what this play made is in {made}")
    sys.exit(0 if whole else 1)

PART, HOME, MADE = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
os.environ["LOCALAPPDATA"] = str(HOME)
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8")

import webview  # noqa: E402
from PIL import Image  # noqa: E402

from concierge import plans, usage  # noqa: E402
from concierge.accounts import CODEX  # noqa: E402
from concierge.connections import Connections, MemoryKeys  # noqa: E402
from concierge.execution import Runtime  # noqa: E402
from concierge.ui import workspace  # noqa: E402
from concierge.ui.workspace.saved import SavedWorkspace, saved_path  # noqa: E402

OWN = {(17, 19, 21), (25, 28, 32), (36, 40, 45)}  # the page's own background colours (noir.css)
report = {"part": PART, "steps": [], "pictures": {}, "checks": {}}
q = json.dumps
SENTENCE = 'Rewrite this sentence to be shorter: "The meeting that was planned for Thursday afternoon has now been moved to Friday morning at ten, because the room we wanted is taken."'

# ------------------------------------------------------------ reading and pressing the page

T = "(n) => (n ? n.innerText.replace(/\\n+/g, ' | ').trim() : '')"
CATCH = "window.__errors = []; window.addEventListener('error', (e) => window.__errors.push(String(e.message))); window.addEventListener('unhandledrejection', (e) => window.__errors.push('rejected: ' + String(e.reason)));"
CARDS = """(() => { const t = %s; return JSON.stringify([...document.querySelectorAll('.conn')].map((card) => ({ name: t(card.querySelector('h2')), status: t(card.querySelector('.status')),
  facts: Object.fromEntries([...card.querySelectorAll('.fact')].map((f) => [t(f.querySelector('.fact-label')), t(f.querySelector('.fact-value'))])),
  said: [...card.querySelectorAll('.part-quiet')].map((p) => t(p)), buttons: [...card.querySelectorAll('button')].map((b) => t(b) + (b.disabled ? ' (off)' : '')) }))); })()""" % T
GROUPS = "(() => JSON.stringify([...document.querySelectorAll('.conn-group h2')].map((h) => h.innerText.trim())))()"
IN_CARD = """(() => { const card = [...document.querySelectorAll('.conn')].find((c) => c.querySelector('h2').innerText.trim() === %s); if (!card) return 'no such card';
  const one = [...card.querySelectorAll('button')].find((x) => x.innerText.trim() === %s); if (!one) return 'no such button'; one.click(); return 'pressed'; })()"""
PRESS = """(() => { const one = [...document.querySelectorAll(%s)].find((x) => x.innerText.trim() === %s); if (!one) return 'no such button'; if (one.disabled) return 'off'; one.click(); return 'pressed'; })()"""
DIALOG = """(() => { const t = %s, pane = document.querySelector('#layer .dialog'); if (!pane) return JSON.stringify(null);
  return JSON.stringify({ title: t(pane.querySelector('h2')), text: t(pane.querySelector('.dialog-text')), buttons: [...pane.querySelectorAll('.dialog-foot button')].map((b) => t(b)) }); })()""" % T
RUNS_ON = """(() => { const t = %s, pane = document.querySelector('#layer .dialog'); if (!pane) return JSON.stringify(null);
  const field = [...pane.querySelectorAll('.field')].find((f) => f.querySelector('.field-label') && f.querySelector('.field-label').innerText.trim() === 'Runs on');
  if (!field) return JSON.stringify({ title: t(pane.querySelector('h2')), field: false });
  const fields = [...pane.querySelectorAll('.field')].map((f) => t(f.querySelector('.field-label')));
  return JSON.stringify({ title: t(pane.querySelector('h2')), fields, options: [...field.querySelectorAll('.choice')].map((c) => ({ label: t(c.querySelector('b')), about: t(c.querySelector('span')),
    chosen: c.getAttribute('aria-pressed') === 'true' })), says: t(field.querySelector('.runs-on .field-hint')) }); })()""" % T
CHOOSE = """(() => { const pane = document.querySelector('#layer .dialog'); const field = [...pane.querySelectorAll('.field')].find((f) => f.querySelector('.field-label') && f.querySelector('.field-label').innerText.trim() === 'Runs on');
  const one = [...field.querySelectorAll('.choice')].find((c) => c.querySelector('b').innerText.trim() === %s); if (!one) return 'no such choice'; one.click(); return 'chosen'; })()"""
READY_ROW = """(() => { const t = %s; const row = [...document.querySelectorAll('.row.ready')].find((r) => r.querySelector('.row-words') && r.querySelector('.row-words').innerText.trim() === %s);
  if (!row) return JSON.stringify(null); return JSON.stringify({ who: t(row.querySelector('.row-why')), buttons: [...row.querySelectorAll('button')].map((b) => t(b) + (b.disabled ? ' (off)' : '')), says: t(row.querySelector('.block-meta')) }); })()"""
START_ROW = """(() => { const row = [...document.querySelectorAll('.row.ready')].find((r) => r.querySelector('.row-words') && r.querySelector('.row-words').innerText.trim() === %s);
  if (!row) return 'no such row'; const one = [...row.querySelectorAll('button')].find((b) => b.innerText.trim() === 'Start'); if (!one || one.disabled) return 'no Start to press'; one.click(); return 'pressed'; })()"""
CARD_OF = """(() => { const t = %s; const card = [...document.querySelectorAll('.outc')].find((c) => c.querySelector('.outc-title') && c.querySelector('.outc-title').innerText.trim() === %s);
  if (!card) return JSON.stringify(null); return JSON.stringify({ top: t(card.querySelector('.outc-top')), text: t(card.querySelector('.outc-text')), foot: t(card.querySelector('.outc-foot > span')),
    buttons: [...card.querySelectorAll('button')].map((b) => t(b)) }); })()"""
PRESS_CARD = """(() => { const card = [...document.querySelectorAll('.outc')].find((c) => c.querySelector('.outc-title') && c.querySelector('.outc-title').innerText.trim() === %s);
  if (!card) return 'no such card'; const one = [...card.querySelectorAll('button')].find((b) => b.innerText.trim() === %s); if (!one) return 'no such button'; one.click(); return 'pressed'; })()"""
REVIEW = """(() => { const t = %s; const side = document.querySelector('.review-side'); if (!side) return JSON.stringify(null);
  return JSON.stringify({ title: t(document.querySelector('.review-title h1')), by: t(document.querySelector('.review-by')), bar: [...document.querySelectorAll('.review-bar button')].map((b) => t(b)),
    result: t(document.querySelector('.review-main .prose') || document.querySelector('.review-main')), side: t(side), sent: [...side.querySelectorAll('.sent-list li')].map((li) => t(li)) }); })()""" % T
RUN = """(() => { const s = window.noir.store, run = s.runsOf(%s)[0]; if (!run) return JSON.stringify(null);
  return JSON.stringify({ state: run.state, way: run.way || '', model: run.model || '', plan: run.plan || null, seconds: run.seconds || 0, cause: run.cause || '', error: run.error || '', said: run.said || '',
    steps: (run.steps || []).map((step) => step.text), sources: (run.sources || []).map((one) => one.name || one.title || one.path || ''), words: (run.text || '').split(/\\s+/).filter(Boolean).length,
    text: run.text || '' }); })()"""
AGENT = "(() => { const one = window.noir.starter.agentOf(%s); return JSON.stringify({ id: one.id, name: one.name, model: one.model, on: one.on || null, label: window.noir.store.runsOn(one).label }); })()"
TASK = "(() => { const one = window.noir.starter.taskOf(%s); return JSON.stringify({ id: one.id, title: one.title, status: one.status }); })()"
BRIEF = """(() => { const t = %s, foot = document.querySelector('.brief-foot'); if (!foot) return JSON.stringify(null);
  return JSON.stringify({ says: t(foot.querySelector('.next')), buttons: [...foot.querySelectorAll('button')].map((b) => t(b) + (b.disabled ? ' (off)' : '')) }); })()""" % T
TOAST = "(() => { const box = document.getElementById('toast'); return box && !box.hidden ? box.innerText.trim() : ''; })()"

closed = threading.Event()  # set when the window goes, by the play's own end or by a hand


def js(window, code):
    if closed.is_set():
        raise RuntimeError("the window was closed before the play ended")
    return window.evaluate_js(code)


def got(window, code):
    value = js(window, code)
    try:
        return json.loads(value) if isinstance(value, str) else value
    except ValueError:
        return value


def wait_for(window, code, seconds=15):
    end = time.time() + seconds
    while time.time() < end:
        if js(window, code):
            return True
        time.sleep(0.25)
    return False


class BitmapHeader(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("width", wintypes.LONG), ("height", wintypes.LONG), ("planes", wintypes.WORD), ("bits", wintypes.WORD),
                ("compression", wintypes.DWORD), ("image", wintypes.DWORD), ("x", wintypes.LONG), ("y", wintypes.LONG), ("used", wintypes.DWORD), ("important", wintypes.DWORD)]


def picture(window, name, dimmed=False):
    """The window's own picture, asked of the window itself (PrintWindow), never a piece of the screen. Kept only when
    it is in the page's own colours; with a dialog open the page behind is dimmed, so there it must be dark all over."""
    user, gdi = ctypes.windll.user32, ctypes.windll.gdi32
    for call, takes, gives in ((user.GetWindowDC, [wintypes.HWND], wintypes.HDC), (gdi.CreateCompatibleDC, [wintypes.HDC], wintypes.HDC),
                               (gdi.CreateCompatibleBitmap, [wintypes.HDC, ctypes.c_int, ctypes.c_int], wintypes.HBITMAP),
                               (gdi.SelectObject, [wintypes.HDC, wintypes.HGDIOBJ], wintypes.HGDIOBJ), (user.PrintWindow, [wintypes.HWND, wintypes.HDC, wintypes.UINT], wintypes.BOOL),
                               (gdi.GetDIBits, [wintypes.HDC, wintypes.HBITMAP, wintypes.UINT, wintypes.UINT, ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT], ctypes.c_int),
                               (gdi.DeleteObject, [wintypes.HGDIOBJ], wintypes.BOOL), (gdi.DeleteDC, [wintypes.HDC], wintypes.BOOL),
                               (user.ReleaseDC, [wintypes.HWND, wintypes.HDC], ctypes.c_int)):
        call.argtypes, call.restype = takes, gives
    handle = window.native.Handle.ToInt64()
    rect = wintypes.RECT()
    user.GetWindowRect(handle, ctypes.byref(rect))
    width, height = rect.right - rect.left, rect.bottom - rect.top
    screen = user.GetWindowDC(handle)
    memory = gdi.CreateCompatibleDC(screen)
    bitmap = gdi.CreateCompatibleBitmap(screen, width, height)
    gdi.SelectObject(memory, bitmap)
    drawn = user.PrintWindow(handle, memory, 2)  # 2: the whole window as it draws itself, whatever is in front of it
    header = BitmapHeader(ctypes.sizeof(BitmapHeader), width, -height, 1, 32, 0, 0, 0, 0, 0, 0)
    pixels = ctypes.create_string_buffer(width * height * 4)
    gdi.GetDIBits(memory, bitmap, 0, height, pixels, ctypes.byref(header), 0)
    gdi.DeleteObject(bitmap), gdi.DeleteDC(memory), user.ReleaseDC(handle, screen)
    image = Image.frombuffer("RGB", (width, height), pixels, "raw", "BGRX", 0, 1)
    dots = list(image.resize((160, 100), Image.NEAREST).get_flattened_data())
    own = sum(1 for dot in dots if dot in OWN) / len(dots)
    dark = sum(1 for dot in dots if max(dot) < 70) / len(dots)
    keep = bool(drawn) and (own > 0.5 or (dimmed and dark > 0.85))
    report["pictures"][f"{name}.png"] = {"drawn by the window": bool(drawn), "share in the page's own colours": round(own, 2), "share that is dark": round(dark, 2), "kept": keep}
    if keep:
        image.save(MADE / f"{name}.png")


def note(what, seen):
    report["steps"].append({"what": what, "seen": seen})
    return seen


def go(window, where):
    js(window, f"window.noir.app.go({q(where)})")
    time.sleep(0.7)


def card(window, name):
    return next((one for one in got(window, CARDS) if one["name"] == name), None)


def used():
    path = plans.plans_path()
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def kept_agents():
    time.sleep(1.0)  # the page saves a moment after a change
    saved = json.loads(saved_path().read_text(encoding="utf-8"))
    return {one["name"]: {"model": one.get("model"), "on": one.get("on")} for one in saved["agents"]}


def form_of(window, key):
    """An agent's own form, opened as a person would: the agent selected, then Edit in its panel."""
    who = got(window, AGENT % q(key))
    js(window, f"window.noir.app.select('agent', {q(who['id'])})")
    time.sleep(0.5)
    pressed = js(window, PRESS % (q("#inspector button"), q("Edit")))
    time.sleep(0.6)
    return pressed, got(window, RUNS_ON)


def close_form(window, label):
    pressed = js(window, PRESS % (q("#layer .dialog-foot button"), q(label)))
    wait_for(window, "document.querySelector('#layer .dialog') ? '' : 'yes'", 5)
    js(window, "window.noir.app.select(null, null, true)")
    time.sleep(0.4)
    return pressed


def runs_of(window, task):
    return int(js(window, "window.noir.store.runsOf(%s).length" % q(task)) or 0)


def run_to_its_end(window, task, before=0, seconds=240):
    """Wait for a run of the task that was not there `before` to end, by the page's own record of it."""
    wait_for(window, "(() => { const runs = window.noir.store.runsOf(%s); return runs.length > %d && runs[0].ended ? 'yes' : ''; })()" % (q(task), before), seconds)
    time.sleep(0.8)
    return got(window, RUN % q(task))


# ------------------------------------------------------------ the first window


def first(window, there, breaks):
    check = report["checks"]
    wait_for(window, "window.noir && window.noir.store && window.noir.store.isReady() ? 'yes' : ''", 30)
    js(window, CATCH)
    time.sleep(1.2)
    report["opened on"] = js(window, "window.noir.app.route()")
    writer, analyst = got(window, AGENT % q("writer")), got(window, AGENT % q("analyst"))
    writes, studies = got(window, TASK % q("writer")), got(window, TASK % q("analyst"))

    # 1. the Connections page: this computer, then each plan as its own app says it stands. A plan is off until switched on here.
    go(window, "connections")
    wait_for(window, "document.querySelectorAll('.conn').length >= 4 ? 'yes' : ''", 40)
    time.sleep(0.5)
    cards = note("the cards", got(window, CARDS))
    picture(window, "1_connections_plans")
    chatgpt, here = card(window, "Your ChatGPT plan"), card(window, "This computer")
    claude = card(window, "Your Claude plan")
    check["1. the page"] = {"groups": got(window, GROUPS), "names": [one["name"] for one in cards], "this computer": here, "ChatGPT plan": chatgpt, "Claude plan": {"status": claude["status"], "buttons": claude["buttons"]},
                            "plans.json": used(),
                            "holds": got(window, GROUPS) == ["Where your work lives", "What your agents run on"] and [one["name"] for one in cards] == ["Canvas", "This computer", "Your ChatGPT plan", "Your Claude plan"]
                            and here["status"] == "Ready" and here["facts"] == {"Leaves this computer": "Nothing", "Used by": "Writer, Research Analyst, Web Scout"}
                            and chatgpt["status"] == "Signed in · off" and chatgpt["buttons"] == ["Use it for agents", "Look again"] and used() is None
                            and chatgpt["facts"]["Leaves this computer"] == plans.LEAVES.format(company="OpenAI", app="Codex")
                            and claude["status"] in ("Not signed in", "Signed in · off", "Claude Code isn't installed")}
    model = chatgpt["facts"].get("Offers", "")
    report["the plan's model"] = model

    # 2. with the plan off, an agent's form offers only this computer, and says where a plan is switched on
    pressed, form = form_of(window, "writer")
    note("Writer's form, the plan off", form)
    check["2. the form, plan off"] = {"edit": pressed, "form": form, "holds": pressed == "pressed" and [one["label"] for one in form["options"]] == ["This computer"] and form["options"][0]["chosen"]
                                      and form["says"].endswith("switch the plan on under Connections.") and "Runs on" in form["fields"] and "Model" not in form["fields"]}
    close_form(window, "Cancel")

    # 3. switching the plan on: asked about first, with what would leave; no agent is changed by it
    go(window, "connections")
    note("Use it for agents", js(window, IN_CARD % (q("Your ChatGPT plan"), q("Use it for agents"))))
    time.sleep(0.5)
    asked = note("asked first", got(window, DIALOG))
    picture(window, "2_use_it_asked", dimmed=True)
    js(window, PRESS % (q("#layer .dialog-foot button"), q("Use it")))
    wait_for(window, "(() => { const c = [...document.querySelectorAll('.conn')].find((x) => x.querySelector('h2').innerText.trim() === 'Your ChatGPT plan'); return c && c.querySelector('.status').innerText.trim() === 'On' ? 'yes' : ''; })()", 20)
    on = card(window, "Your ChatGPT plan")
    check["3. switched on"] = {"asked": asked, "card": on, "plans.json": used(), "agents": kept_agents(),
                               "holds": asked["title"] == "Use Your ChatGPT plan for agents?" and asked["text"].startswith("Nothing changes for any agent yet.") and "sent to OpenAI, through Codex" in asked["text"]
                               and asked["buttons"] == ["Cancel", "Use it"] and on["status"] == "On" and on["buttons"] == ["Look again", "Stop using it"] and used() == {"used": [CODEX]}
                               and all(one["model"] == "local" and one["on"] is None for one in kept_agents().values())}

    # 4. Writer set to the plan's model on its own form: what that means is said before it is saved
    pressed, form = form_of(window, "writer")
    chosen = js(window, CHOOSE % q(model))
    time.sleep(0.3)
    after = note("Writer's form, the plan's model chosen", got(window, RUNS_ON))
    picture(window, "3_runs_on_chosen", dimmed=True)
    saved = close_form(window, "Save")
    time.sleep(0.6)
    now = got(window, AGENT % q("writer"))
    check["4. runs on"] = {"offered": [one["label"] for one in form["options"]], "chosen": chosen, "says": after["says"], "saved": saved, "agent": now, "on disk": kept_agents()["Writer"],
                           "holds": [one["label"] for one in form["options"]] == ["This computer", model] and chosen == "chosen" and after["options"][1]["chosen"]
                           and after["says"].startswith("Choosing this is your yes for every task of this agent: the task and what goes with it are sent to OpenAI through your ChatGPT plan")
                           and now["model"].startswith(f"{CODEX}:") and now["on"] == {"name": model, "plan": "your ChatGPT plan", "company": "OpenAI"} and kept_agents()["Writer"] == {"model": now["model"], "on": now["on"]}
                           and kept_agents()["Research Analyst"] == {"model": "local", "on": None}}

    # 5. beside Start: where the answer will be written
    go(window, "operations")
    row = note("Writer's task, not started", got(window, READY_ROW % (T, q(writes["title"]))))
    other = got(window, READY_ROW % (T, q(studies["title"])))
    picture(window, "4_operations_beside_start")
    check["5. beside Start"] = {"Writer's": row, "Research Analyst's": other,
                                "holds": row["says"] == "Its answer is written at OpenAI, through your ChatGPT plan" and row["buttons"] == ["Start"] and other["says"] == "" and other["buttons"] == ["Start"]}

    # 6. the task run: the answer written by the plan's model, and nothing by the built-in one
    asked_before = dict(usage.summary().get(CODEX, {}).get("today", {}))
    note("Start", js(window, START_ROW % q(writes["title"])))
    time.sleep(1.5)
    picture(window, "5_operations_writing")
    run = note("Writer's run", run_to_its_end(window, writes["id"]))
    plan = run["plan"] or {}
    check["6. written through the plan"] = {"run": {key: value for key, value in run.items() if key != "text"}, "the answer": run["text"], "counted before": asked_before,
                                            "holds": run["state"] == "review" and run["model"] == model and plan.get("company") == "OpenAI" and plan.get("app") == "Codex" and plan.get("calls") == 1
                                            and plan.get("read", 0) > 0 and plan.get("written", 0) > 0 and plan.get("sent", [None])[0] == "the task, and who the agent is" and len(plan.get("sent", [])) == 2
                                            and any(step.startswith("Writing the answer at OpenAI: ") for step in run["steps"]) and 0 < run["words"] < 200}

    # 7. the review says who wrote it and what was sent
    js(window, f"window.noir.app.review({q(writes['id'])})")
    time.sleep(1.0)
    review = note("the review", got(window, REVIEW))
    picture(window, "6_review_sent_to")
    check["7. the review"] = {"review": {key: value for key, value in review.items() if key != "result"},
                              "holds": review["sent"] == plan.get("sent") and "sent to openai" in review["side"].lower() and f"{model} · " in review["side"] and "wrote through your ChatGPT plan" in review["side"]
                              and "on this computer" not in review["side"] and "Approve" in " ".join(review["bar"])}

    # 8. Research Analyst on the plan too: the two sample studies, read on this computer, the answer written there
    pressed, form = form_of(window, "analyst")
    js(window, CHOOSE % q(model))
    close_form(window, "Save")
    time.sleep(0.5)
    go(window, "operations")
    note("Start the studies", js(window, START_ROW % q(studies["title"])))
    docs = note("Research Analyst's run", run_to_its_end(window, studies["id"]))
    sent = (docs["plan"] or {}).get("sent", [])
    js(window, f"window.noir.app.review({q(studies['id'])})")
    time.sleep(1.0)
    seen = got(window, REVIEW)
    picture(window, "7_review_documents")
    check["8. documents through the plan"] = {"run": {key: value for key, value in docs.items() if key != "text"}, "the answer": docs["text"], "sent, on the review": seen["sent"],
                                              "holds": docs["state"] == "review" and docs["model"] == model and (docs["plan"] or {}).get("calls") == 1 and len(sent) == 2
                                              and sent[1].startswith("the passages it answers from, of ") and seen["sent"] == sent
                                              and any(step.startswith("Writing the answer from them at OpenAI: ") for step in docs["steps"])}

    # 9. the Brief says where the answer would be written, before Start
    js(window, f"window.noir.brief.open({{ text: {q(SENTENCE)} }})")
    wait_for(window, "(() => { const next = document.querySelector('.brief-foot .next'); return next && next.innerText.includes('written by') ? 'yes' : ''; })()", 20)
    brief = note("the Brief", got(window, BRIEF))
    picture(window, "8_brief_says_where")
    check["9. the Brief"] = {"brief": brief, "holds": brief["says"].startswith("Writer starts at once.")
                             and brief["says"].endswith(f"Its answer is written by {model} through your ChatGPT plan: the task and what goes with it are sent to OpenAI.") and "Start now" in " ".join(brief["buttons"])}

    # 10. a plan that can't answer (brought about here: its app made impossible to start, for this one run): the task
    #     fails with the reason, nothing else writes it, and this computer is offered, never taken
    breaks["on"] = True
    note("Start now", js(window, PRESS % (q(".brief-foot button"), q("Start now"))))
    wait_for(window, "document.querySelector('.brief-foot') ? '' : 'yes'", 10)
    wait_for(window, "(() => { const s = window.noir.store, task = s.all('tasks').find((one) => one.status === 'failed'); return task ? 'yes' : ''; })()", 120)
    time.sleep(0.8)
    task = got(window, "(() => { const one = window.noir.store.all('tasks').find((t) => t.status === 'failed'); return JSON.stringify(one ? { id: one.id, title: one.title } : null); })()")
    failed = note("the failed run", got(window, RUN % q(task["id"])))
    go(window, "operations")
    out = note("its card", got(window, CARD_OF % (T, q(task["title"]))))
    picture(window, "9_plan_failed")
    check["10. the plan could not answer"] = {"brought about by": "the play: Codex made impossible to start for this run", "run": {key: value for key, value in failed.items() if key != "text"}, "card": out,
                                              "agent": got(window, AGENT % q("writer")),
                                              "holds": failed["state"] == "failed" and failed["cause"] == "plan" and failed["error"].startswith("Codex couldn't be started, so ") and "set the agent to run on this computer" in failed["error"]
                                              and failed["plan"] is not None and out["buttons"] == ["Try again", "Run it on this computer"] and got(window, AGENT % q("writer"))["model"].startswith(f"{CODEX}:")}

    # 11. "Run it on this computer": asked about first; a yes sets the agent to this computer and the task runs there
    had = runs_of(window, task["id"])
    note("Run it on this computer", js(window, PRESS_CARD % (q(task["title"]), q("Run it on this computer"))))
    time.sleep(0.5)
    asked = note("asked first", got(window, DIALOG))
    picture(window, "10_this_computer_asked", dimmed=True)
    js(window, PRESS % (q("#layer .dialog-foot button"), q("Set it and start")))
    time.sleep(1.0)
    local = note("the run on this computer", run_to_its_end(window, task["id"], before=had))
    breaks["on"] = False
    now = got(window, AGENT % q("writer"))
    check["11. on this computer, by a yes"] = {"asked": asked, "run": {key: value for key, value in local.items() if key != "text"}, "the answer": local["text"], "agent": now, "on disk": kept_agents()["Writer"],
                                               "holds": asked["title"] == "Set Writer to this computer?" and "for every task, until you choose otherwise on its form" in asked["text"]
                                               and local["state"] == "review" and local["plan"] is None and now["model"] == "local" and now["on"] is None and now["label"] == "On this computer"
                                               and kept_agents()["Writer"] == {"model": "local", "on": None} and not any(" at OpenAI" in step for step in local["steps"])}

    # 12. Connections again: who runs on the plan, and what it used today by its own count
    go(window, "connections")
    wait_for(window, "(() => { const c = [...document.querySelectorAll('.conn')].find((x) => x.querySelector('h2').innerText.trim() === 'Your ChatGPT plan'); return c && c.innerText.includes('own count') ? 'yes' : ''; })()", 20)
    time.sleep(0.5)
    busy = note("the plan's card", card(window, "Your ChatGPT plan"))
    picture(window, "11_connections_used")
    today = usage.summary().get(CODEX, {}).get("today", {})
    check["12. used by, used today"] = {"card": busy, "counted by the engine": today, "this computer": card(window, "This computer")["facts"],
                                        "holds": busy["facts"]["Used by"] == "Research Analyst" and busy["facts"]["Used today"].endswith("tokens, by Codex's own count") and today.get("answers") == 2
                                        and card(window, "This computer")["facts"]["Used by"] == "Writer, Web Scout"}

    # 13. "Stop using it": asked first, naming who runs on it; nobody is switched to another model
    note("Stop using it", js(window, IN_CARD % (q("Your ChatGPT plan"), q("Stop using it"))))
    time.sleep(0.5)
    asked = note("asked first", got(window, DIALOG))
    js(window, PRESS % (q("#layer .dialog-foot button"), q("Stop using it")))
    wait_for(window, "(() => { const c = [...document.querySelectorAll('.conn')].find((x) => x.querySelector('h2').innerText.trim() === 'Your ChatGPT plan'); return c && c.querySelector('.status').innerText.trim() !== 'On' ? 'yes' : ''; })()", 20)
    off = card(window, "Your ChatGPT plan")
    pressed, form = form_of(window, "analyst")
    note("Research Analyst's form, the plan off", form)
    picture(window, "12_runs_on_cant_be_used", dimmed=True)
    close_form(window, "Cancel")
    check["13. stopped"] = {"asked": asked, "card": off["status"], "plans.json": used(), "Research Analyst": got(window, AGENT % q("analyst")), "its form": form,
                            "holds": asked["text"].startswith("Research Analyst is set to run on it. Its tasks won't start until you set it to something else: nothing is run on another model instead.")
                            and off["status"] == "Signed in · off" and used() == {"used": []} and got(window, AGENT % q("analyst"))["model"].startswith(f"{CODEX}:")
                            and form["options"][1]["chosen"] and form["options"][1]["about"] == "Can't be used now. Your ChatGPT plan is switched off under Connections."
                            and form["says"].endswith("Nothing is run on another model instead.")}
    report["the plan's tokens, this play"] = usage.summary().get(CODEX, {}).get("today", {})
    report["errors on the page"] = got(window, "JSON.stringify(window.__errors || [])")
    check["14. no error on the page"] = {"errors": report["errors on the page"], "holds": report["errors on the page"] == []}


# ------------------------------------------------------------ the same folder, opened again


def again(window, there, breaks):
    check = report["checks"]
    wait_for(window, "window.noir && window.noir.store && window.noir.store.isReady() ? 'yes' : ''", 30)
    js(window, CATCH)
    time.sleep(1.5)
    report["opened on"] = js(window, "window.noir.app.route()")
    writer, analyst = got(window, AGENT % q("writer")), got(window, AGENT % q("analyst"))
    writes, studies = got(window, TASK % q("writer")), got(window, TASK % q("analyst"))
    first_run = got(window, RUN % q(writes["id"]))
    docs = got(window, RUN % q(studies["id"]))
    js(window, f"window.noir.app.review({q(writes['id'])})")
    time.sleep(1.0)
    review = note("the review, opened again", got(window, REVIEW))
    picture(window, "13_opened_again_review")
    go(window, "connections")
    wait_for(window, "document.querySelectorAll('.conn').length >= 4 ? 'yes' : ''", 40)
    time.sleep(0.5)
    chatgpt = card(window, "Your ChatGPT plan")
    go(window, "operations")
    time.sleep(0.6)
    picture(window, "14_opened_again_operations")
    check["1. opened again"] = {"Writer": writer, "Research Analyst": analyst, "Writer's first run": {key: value for key, value in first_run.items() if key != "text"}, "the studies' run": docs["plan"],
                                "review": review["sent"], "the plan's card": chatgpt["status"], "plans.json": used(),
                                "holds": writer["model"] == "local" and writer["on"] is None and analyst["model"].startswith(f"{CODEX}:") and analyst["on"]["company"] == "OpenAI"
                                and first_run["state"] == "review" and first_run["plan"]["sent"] == review["sent"] and len(review["sent"]) == 2 and "sent to openai" in review["side"].lower()
                                and docs["plan"]["calls"] == 1 and chatgpt["status"] == "Signed in · off" and used() == {"used": []}}
    report["errors on the page"] = got(window, "JSON.stringify(window.__errors || [])")
    check["2. no error on the page, and nothing was asked of the plan"] = {"errors": report["errors on the page"], "started": breaks["started"],
                                                                         "holds": report["errors on the page"] == [] and breaks["started"] == 0}


# ------------------------------------------------------------ the window

breaks = {"on": False, "started": 0}


def app_started(command, **more):
    """How the plan's app is started for an answer: as Noir starts it, unless the play has made it impossible to."""
    if breaks["on"]:
        raise OSError("the play made the app impossible to start for this run")
    breaks["started"] += 1
    return plans._openly(command, **more)


there = plans.Plans(popen=app_started)
bridge = workspace.Bridge(SavedWorkspace(saved_path()), connections=Connections(keys=MemoryKeys()), plans=there)  # no password store is touched: nothing is connected in this play
bridge._runtime = Runtime(bridge._tell, plans=there)


def play(window):
    try:
        (first if PART == "first" else again)(window, there, breaks)
        report["every check holds"] = all(one.get("holds") for one in report["checks"].values())
        report["answers asked of the plan's app"] = breaks["started"]
    except Exception as error:
        import traceback

        report["error"] = repr(error)
        report["trace"] = traceback.format_exc()
    finally:
        window.destroy()


x, y, width, height = workspace.open_size(workspace._work_area())
window = webview.create_window(workspace.WORKSPACE_TITLE, str(workspace.PAGES / workspace.PAGE), js_api=bridge, width=width, height=height, x=x, y=y,
                               min_size=workspace.SMALLEST, background_color=workspace.PAGE_COLOUR, text_select=True)
bridge._window = window
window.events.before_show += workspace._dress(window, workspace.PAGE_COLOUR)
window.events.closed += closed.set
webview.start(play, window)
if not report.get("every check holds") and not report.get("error"):
    report["error"] = "the window was closed before the play ended"
(MADE / f"real_window_{PART}.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
