"""Stage 3 in the real application: the real window, bridge, engine and built-in model, on a
temporary data folder. It works the Brief the way the page is worked (its own buttons, its
own boxes), starts and saves tasks with it, then checks stages 1 and 2 on what it made, and
(run again with the folder) that everything is still there. Kept out of the repository.

    python real_giving.py            the runs
    python real_giving.py <folder>   the same data folder opened again
"""
import ctypes
import json
import os
import sys
import tempfile
import time
import webbrowser
from ctypes import wintypes
from pathlib import Path

AGAIN = len(sys.argv) > 1
HOME = Path(sys.argv[1]) if AGAIN else Path(tempfile.mkdtemp(prefix="noir-giving-run-"))
os.environ["LOCALAPPDATA"] = str(HOME)
sys.path.insert(0, "C:/Users/pados/localProj/Local-AI-Concierge")
sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).parent

import webview  # noqa: E402
from PIL import Image, ImageGrab  # noqa: E402

from concierge.execution import Runtime  # noqa: E402
from concierge.ui import workspace  # noqa: E402
from concierge.ui.workspace.saved import SavedWorkspace, saved_path  # noqa: E402

opened = []
webbrowser.open = lambda address: opened.append(["browser", address]) or True
os.startfile = lambda place: opened.append(["document", str(place)[-40:]])
report = {"home": str(HOME)}

# Made-up things on this computer to give an agent: a notes file, a folder with a study, a picture.
STUFF = HOME / "made-up"
if not AGAIN:
    (STUFF / "Older studies").mkdir(parents=True)
    (STUFF / "interview-notes.txt").write_text(
        "Interview notes (made up).\nNine of the twelve people interviewed mentioned an afternoon slump.\nFour said they had stopped raising their desks by the second month.\n"
        "Two said the study figure of 32 minutes less sitting felt too high for them.\n", encoding="utf-8")
    (STUFF / "Older studies" / "study-2019.txt").write_text(
        "An older made-up study (2019). 25 office workers used standing desks for four weeks.\nSitting time fell by 18 minutes a day. No change in back discomfort was found.\n", encoding="utf-8")
    Image.new("RGB", (40, 30), "white").save(STUFF / "photo.png")

SHORT = "Rewrite this so it sounds friendlier, and keep it under 40 words."
PASTED = "Your order is delayed. We do not know when it will ship. We will tell you when it ships. Do not contact support about this."
LONG = ("Pull out the key numbers from these studies and tell me where they disagree.\n\nKeep it to five points. Say which file each number comes from, and flag anything my interview notes contradict.\n\n"
        "If a number appears in only one study, say so rather than guessing. Use plain words: this is for people who have not read either paper.")
WEB = "Search the web for what people say about the Uplift V3 standing desk, and sum up the three most common complaints."
TODAY = "Rewrite this email about today's meeting so it is shorter."
EMAIL = "Hi all, just a quick note to say that today's meeting has been moved from 2 pm to 3 pm because the room is being used, so please come at 3 pm instead of 2 pm. Thanks."

PRESS = """(() => {{ const root = document.querySelector({root}); if (!root) return 'no place: ' + {root};
  const all = [...root.querySelectorAll('button')]; const one = all.find((b) => b.innerText.trim() === {label}) || all.find((b) => b.innerText.trim().startsWith({label}));
  if (!one || one.disabled) return 'no: ' + all.map((b) => b.innerText.trim() + (b.disabled ? ' (off)' : '')).filter(Boolean).join(' | '); one.click(); return 'pressed'; }})()"""
TYPE = """(() => {{ const n = document.querySelector({sel}); if (!n) return 'no box'; n.focus(); n.value = {text}; n.dispatchEvent(new Event('input', {{ bubbles: true }})); return 'typed'; }})()"""
# The Brief as it stands on the screen.
BRIEF = """(() => { const b = document.querySelector('.dialog.brief'); if (!b) return JSON.stringify({ open: false });
  const t = (n) => (n ? n.innerText.replace(/\\n+/g, ' ').trim() : '');
  return JSON.stringify({ open: true, space: b.querySelector('select.where').selectedOptions[0].innerText, words: b.querySelector('.brief-box').value.length, focus: document.activeElement === b.querySelector('.brief-box'),
    label: t(b.querySelector('.brief-mats .label')), materials: [...b.querySelectorAll('.mrow')].map((r) => t(r.querySelector('.mrow-words b')) + ' :: ' + t(r.querySelector('.mrow-words > span'))),
    agents: [...b.querySelectorAll('.fit-card')].map((c) => ({ name: t(c.querySelector('.fit-name')), chosen: c.classList.contains('on'), cant: c.classList.contains('off'), line: t(c.querySelector('.fit-words > p')), caution: Boolean(c.querySelector('.fit-words > p.caution')), gets: t(c.querySelector('.fit-gets')) })),
    next: t(b.querySelector('.brief-foot .next')), tone: (b.querySelector('.brief-foot .next') || { className: '' }).className.replace('next', '').trim(),
    buttons: [...b.querySelectorAll('.brief-foot button')].map((x) => t(x) + (x.disabled ? ' (off)' : '')), fits: innerHeight >= b.getBoundingClientRect().bottom && b.querySelector('.brief-foot').getBoundingClientRect().bottom <= innerHeight }); })()"""
# What a task's block and its agent's block show right now, and what the record holds.
LOOK = """(() => {{ const S = window.noir.store, task = S.task('{id}'), agent = S.assignee(task.id);
  const block = document.querySelector('#content [data-type="task"][data-id="' + task.id + '"]'); const face = agent && document.querySelector('#content [data-type="agent"][data-id="' + agent.id + '"]');
  const run = S.runOf(task.id) || S.runsOf(task.id)[0];
  const rows = (root) => root ? [...root.querySelectorAll('.trail-row')].map((r) => [r.className.replace('trail-row ', ''), r.querySelector('.trail-label').innerText, (r.querySelector('.trail-doing') || {{ innerText: '' }}).innerText, r.querySelector('.trail-time').innerText]) : [];
  return JSON.stringify({{ status: task.status, said: S.taskState(task), pill: block ? block.querySelector('.status').innerText : '', trail: rows(block), draft: block && block.querySelector('.live-draft') ? block.querySelector('.live-draft').innerText.length : 0,
    since: block && block.querySelector('.since') ? block.querySelector('.since').innerText : '', agent: face ? face.querySelector('.status').innerText : '',
    question: block && block.querySelector('.approval') ? block.querySelector('.approval b').innerText : '', told: run ? run.steps.length : 0 }}); }})()"""
TASK = """(() => {{ const S = window.noir.store, t = S.all('tasks').find((one) => one.brief === {text}); if (!t) return '';
  const who = S.assignee(t.id); return JSON.stringify({{ id: t.id, title: t.title, status: t.status, who: who ? who.name : '', whole: t.brief === {text},
    goesWith: S.attached(t.id).map((r) => r.name + ' (' + r.kind + '): ' + S.allowed(r.id).map((a) => a.name).join(', ')) }}); }})()"""
ACCESS = """JSON.stringify(Object.fromEntries(window.noir.store.members(window.noir.starter.home().id).map((a) => [a.name, window.noir.store.access(window.noir.starter.home().id, a.id).map((r) => r.name).sort()])))"""
COUNTS = "JSON.stringify({ tasks: window.noir.store.all('tasks').length, resources: window.noir.store.all('resources').length, runs: window.noir.store.all('executions').length })"
TOAST = "(() => { const t = document.getElementById('toast'); return t.hidden ? '' : t.textContent; })()"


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
        time.sleep(0.2)
    return None


def press(window, label, root="#content"):
    return js(window, PRESS.format(root=json.dumps(root), label=json.dumps(label)))


def typed(window, selector, text):
    return js(window, TYPE.format(sel=json.dumps(selector), text=json.dumps(text)))


def brief(window, settle=0.9):
    time.sleep(settle)  # the engine is asked a moment after the last change
    return got(window, BRIEF)


def task(window, text):
    return got(window, TASK.format(text=json.dumps(text)))


def picture(window, name):
    try:
        rect = wintypes.RECT()
        ctypes.windll.dwmapi.DwmGetWindowAttribute(window.native.Handle.ToInt32(), 9, ctypes.byref(rect), ctypes.sizeof(rect))
        ImageGrab.grab(bbox=(rect.left, rect.top, rect.right, rect.bottom), all_screens=True).save(HERE / f"real3_{name}.png")
    except Exception as error:
        report.setdefault("pictures", []).append(repr(error))


def watch(window, task_id, seconds, shot=""):
    """Sample the page while a task runs: every different thing it showed, in order."""
    seen, last, end, shot_taken, ticks = [], None, time.time() + seconds, False, []
    while time.time() < end:
        now = got(window, LOOK.format(id=task_id))
        mark = json.dumps([now["pill"], [row[:3] for row in now["trail"]], now["agent"], now["question"]])
        if now["since"] and (not ticks or ticks[-1] != now["since"]):
            ticks.append(now["since"])
        if mark != last:
            seen.append({"t": round(seconds - (end - time.time()), 1), **now})
            last = mark
        if shot and not shot_taken and any(row[0] == "now" for row in now["trail"]) and now["told"] >= 1:
            picture(window, shot)
            shot_taken = True
        if now["status"] != "running":
            break
        time.sleep(0.12)
    return {"seen": seen, "elapsed shown": ticks}


def result(window, task_id):
    return got(window, f"(() => {{ const S = window.noir.store, a = S.artifactsOf('{task_id}')[0], r = S.runsOf('{task_id}')[0]; return JSON.stringify({{ text: a ? a.text : '', sources: a ? a.sources.length : 0, material: a ? a.material.map((m) => m.name) : [], seconds: r ? r.seconds : 0, way: r ? r.way : '', steps: r ? r.steps.map((s) => (s.stage || '-') + ': ' + s.text) : [], error: r ? r.error || '' : '' }}); }})()")


def history(window):
    js(window, "window.noir.app.select(null, null, true); window.noir.app.go('activity')")
    time.sleep(0.3)
    press(window, "Runs", ".page-actions")
    time.sleep(0.3)
    out = {"runs listed": js(window, "[...document.querySelectorAll('.run-entry')].map((e) => e.querySelector('.run-entry-head').innerText.replace(/\\n/g, ' \u00b7 ') + ' | ' + e.querySelector('summary').innerText.replace(/\\n/g, ' '))")}
    js(window, "document.querySelector('.run-entry summary').click()")
    time.sleep(0.3)
    out["newest unfolded"] = js(window, "document.querySelector('.run-entry .trail').innerText.split('\\n').filter(Boolean)")
    return out


def on_disk():
    kept = json.loads(saved_path().read_text(encoding="utf-8"))
    return {"tasks": [[one["title"], one["status"], len(one.get("brief", ""))] for one in kept["tasks"] if one.get("brief")], "resources": [[one["name"], one["kind"]] for one in kept["resources"]],
            "runs": len(kept["executions"]), "results": len(kept["artifacts"])}


def drive(window):
    try:
        report["ready"] = bool(wait_for(window, "window.noir && window.noir.store.isReady() && document.querySelector('#content .page') ? 'yes' : ''", 20))
        report["engine"] = got(window, "JSON.stringify(window.noir.store.runtime())")
        if AGAIN and len(sys.argv) > 2:
            # After the engine's rule about cautions changed: a pasted email about today is plain work for
            # the agent that rewrites; a question about the latest news with nothing attached is a caution for it.
            js(window, "window.noir.app.go('space/' + window.noir.starter.home().id)")
            time.sleep(0.4)
            more = {}
            js(window, f"window.noir.brief.open({{ space: window.noir.starter.home().id }})")
            time.sleep(0.3)
            typed(window, ".brief-box", TODAY)
            press(window, "Paste text", ".brief")
            js(window, f"document.querySelector('.paste-box').value = {json.dumps(EMAIL)}; 'ok'")
            press(window, "Add this text", ".brief")
            more["email about today"] = brief(window)
            picture(window, "23_brief_email_about_today")
            press(window, "Cancel", ".brief")
            time.sleep(0.3)
            js(window, "(() => { const d = [...document.querySelectorAll('#layer .dialog')].pop(); const b = d && [...d.querySelectorAll('button')].find((x) => x.innerText.trim() === 'Discard'); if (b) b.click(); })()")
            time.sleep(0.3)
            news = "Sum up the latest news about standing desks."
            js(window, f"window.noir.brief.open({{ space: window.noir.starter.home().id, text: {json.dumps(news)} }})")
            more["latest news"] = brief(window)
            js(window, "(() => { const c = [...document.querySelectorAll('.fit-card')].find((x) => x.querySelector('.fit-name').innerText.startsWith('Writer')); c.click(); })()")
            more["with Writer"] = brief(window, 0.3)
            picture(window, "24_brief_caution")
            more["start"] = press(window, "Start now", ".brief")
            made = wait_for(window, TASK.format(text=json.dumps(news)), 10)
            more["run"] = watch(window, made["id"], 150)
            more["result"] = result(window, made["id"])
            report["cautions"] = more
            return
        if AGAIN:
            js(window, "window.noir.app.go('space/' + window.noir.starter.home().id)")
            time.sleep(0.4)
            report["tasks kept"] = {name: task(window, text) for name, text in (("short", SHORT), ("long", LONG), ("web", WEB), ("today", TODAY))}
            report["access kept"] = got(window, ACCESS)
            report["runs kept"] = got(window, "JSON.stringify(window.noir.store.all('executions').map((r) => [r.state, r.way, r.steps.length, r.seconds, (r.stages || []).length]))")
            report["results kept"] = got(window, "JSON.stringify(window.noir.store.all('artifacts').map((a) => [a.name.slice(0, 40), a.state]))")
            report["history"] = history(window)
            picture(window, "9_history_after_reopening")
            js(window, f"window.noir.app.go('space/' + window.noir.starter.home().id); window.noir.app.select('task', '{report['tasks kept']['long']['id']}')")
            time.sleep(0.4)
            report["task panel"] = js(window, "[...document.querySelectorAll('#inspector .part')].map((p) => p.querySelector('.part-title').innerText + ': ' + p.innerText.split('\\n').filter(Boolean).slice(1, 9).join(' / ').slice(0, 300))")
            picture(window, "10_saved_task_after_reopening")
            # The web task failed the first time (the search came back empty): tried again from its block, as the page offers.
            web_id = report["tasks kept"]["web"]["id"]
            js(window, "window.noir.app.select(null, null, true)")
            time.sleep(0.2)
            again = {"shown before": got(window, LOOK.format(id=web_id)), "try again": press(window, "Try again", f'[data-type="task"][data-id="{web_id}"]')}
            again["asking"] = wait_for(window, LOOK.format(id=web_id).replace("return JSON.stringify", "if (!(S.runOf(task.id) && S.runOf(task.id).approval)) return ''; return JSON.stringify"), 20)
            js(window, f"window.noir.brief.open({{ space: window.noir.starter.home().id, text: {json.dumps('Search the web for standing desk prices.')} }})")
            again["while it waits"] = brief(window)
            picture(window, "20_brief_while_agent_waits_for_a_yes")
            again["cancel"] = press(window, "Cancel", ".brief")
            time.sleep(0.3)
            again["answer"] = press(window, "Search", f'[data-type="task"][data-id="{web_id}"]')
            again["run"] = watch(window, web_id, 180, "21_web_running")
            again["result"] = result(window, web_id)
            again["review"] = press(window, "Review", f'[data-type="task"][data-id="{web_id}"]')
            time.sleep(0.5)
            again["sources"] = js(window, "[...document.querySelectorAll('.source-row')].map((r) => r.innerText.replace(/\\n/g, ' ').slice(0, 80))")
            again["open source"] = press(window, "Open", ".source-row")
            time.sleep(0.5)
            picture(window, "22_web_review")
            report["web, tried again"] = again
            report["opened"] = [[kind, place[:60]] for kind, place in opened]
            return
        js(window, "window.noir.starter.skipAll(); window.noir.app.go('space/' + window.noir.starter.home().id);")
        time.sleep(0.5)
        report["access at first"] = got(window, ACCESS)

        # 1. The ask bar: the first letter typed opens the Brief with it; then a short request with pasted text, started.
        one = {"ask bar": js(window, "(() => { const b = document.querySelector('.askbar'); return b ? b.querySelector('input').placeholder + ' | ' + b.querySelector('kbd').innerText : 'none'; })()")}
        picture(window, "1_space_with_ask_bar")
        one["first letter"] = typed(window, ".askbar input", "R")
        one["opened with it"] = brief(window, 0.4)
        one["box holds"] = js(window, "document.querySelector('.brief-box').value")
        typed(window, ".brief-box", SHORT)
        one["paste"] = [press(window, "Paste text", ".brief"), js(window, f"(() => {{ const p = document.querySelector('.paste-box'); if (!p) return 'no box'; p.value = {json.dumps(PASTED)}; return 'pasted'; }})()"), press(window, "Add this text", ".brief")]
        one["brief"] = brief(window)
        picture(window, "2_brief_short")
        before = got(window, COUNTS)
        one["start"] = press(window, "Start now", ".brief")
        made = wait_for(window, TASK.format(text=json.dumps(SHORT)), 10)
        one["made"] = made
        one["toast"] = js(window, TOAST)
        one["brief closed"] = not got(window, BRIEF)["open"]
        one["run"] = watch(window, made["id"], 150, "3_short_running")
        one["counts"] = [before, got(window, COUNTS)]
        one["result"] = result(window, made["id"])
        one["access"] = got(window, ACCESS)
        picture(window, "4_short_done")
        report["1 short, started"] = one
        short_id = made["id"]

        # 2. A long request with several things to work from: Ctrl J, something from the Space, files and a folder
        #    handed over by the same call a drop on the window makes, a picture refused; the wrong agent, then the right one; saved for later.
        two = {"ctrl j": js(window, "document.dispatchEvent(new KeyboardEvent('keydown', { key: 'j', ctrlKey: true, bubbles: true })); 'sent'")}
        two["opened"] = brief(window, 0.4)
        typed(window, ".brief-box", LONG)
        two["from this space"] = [press(window, "From this Space", ".brief"), js(window, "(() => { const m = [...document.querySelectorAll('.menu .menu-item')]; const one = m.find((b) => b.innerText.trim() === 'Sample studies'); if (!one) return 'no: ' + m.map((b) => b.innerText.trim()).join(' | '); one.click(); return 'picked'; })()")]
        bridge._dropped({"dataTransfer": {"files": [{"pywebviewFullPath": str(STUFF / name)} for name in ("interview-notes.txt", "Older studies", "photo.png")]}})
        time.sleep(0.3)
        two["left out"] = js(window, TOAST)
        two["brief"] = brief(window)
        picture(window, "5_brief_long_with_materials")
        two["choose Writer"] = js(window, "(() => { const c = [...document.querySelectorAll('.fit-card')].find((x) => x.querySelector('.fit-name').innerText.startsWith('Writer')); c.click(); return 'chosen'; })()")
        two["with Writer"] = brief(window, 0.3)
        picture(window, "6_brief_wrong_agent")
        two["start anyway"] = press(window, "Start now", ".brief")
        two["give it to the other"] = press(window, "Give it to Research Analyst", ".brief")
        two["with Research Analyst"] = brief(window, 0.3)
        before = got(window, COUNTS)
        two["save"] = press(window, "Save for later", ".brief")
        made = wait_for(window, TASK.format(text=json.dumps(LONG)), 10)
        two["made"] = made
        two["toast"] = js(window, TOAST)
        time.sleep(0.5)
        two["counts"] = [before, got(window, COUNTS)]
        two["shown"] = got(window, LOOK.format(id=made["id"]))
        two["selected"] = js(window, "(() => { const p = document.querySelector('#inspector'); return p ? p.innerText.split('\\n').filter(Boolean).slice(0, 14).join(' / ').slice(0, 500) : ''; })()")
        two["access"] = got(window, ACCESS)
        picture(window, "7_saved_for_later")
        time.sleep(0.6)
        two["on disk"] = on_disk()
        long_id = made["id"]
        js(window, "window.noir.app.select(null, null, true)")
        time.sleep(0.2)
        two["start later"] = press(window, "Start", f'[data-type="task"][data-id="{long_id}"]')
        two["run"] = watch(window, long_id, 180, "8_long_running")
        two["result"] = result(window, long_id)
        report["2 long, saved, started later"] = two

        # 3. The web: the agent that searches is suggested, asks first; while it waits it is busy for anything else.
        three = {"click the bar": js(window, "document.querySelector('.askbar').click(); 'clicked'")}
        three["opened empty"] = brief(window, 0.4)
        typed(window, ".brief-box", WEB)
        three["brief"] = brief(window)
        picture(window, "11_brief_web")
        three["start"] = press(window, "Start now", ".brief")
        made = wait_for(window, TASK.format(text=json.dumps(WEB)), 10)
        web_id = made["id"]
        three["asking"] = wait_for(window, LOOK.format(id=web_id).replace("return JSON.stringify", "if (!(S.runOf(task.id) && S.runOf(task.id).approval)) return ''; return JSON.stringify"), 20)
        picture(window, "12_web_needs_your_yes")
        js(window, f"window.noir.brief.open({{ space: window.noir.starter.home().id, text: {json.dumps('Search the web for standing desk prices.')} }})")
        three["while it waits"] = brief(window)
        three["cancel"] = press(window, "Cancel", ".brief")
        time.sleep(0.3)
        three["cancel made nothing"] = [not got(window, BRIEF)["open"], got(window, COUNTS)]
        three["answer"] = press(window, "Search", f'[data-type="task"][data-id="{web_id}"]')
        three["run"] = watch(window, web_id, 180)
        three["result"] = result(window, web_id)
        report["3 web"] = three

        # 4. A caution: it starts, and what it will not do is in its record.
        four = {}
        js(window, f"window.noir.brief.open({{ space: window.noir.starter.home().id }})")
        time.sleep(0.3)
        typed(window, ".brief-box", TODAY)
        press(window, "Paste text", ".brief")
        js(window, f"document.querySelector('.paste-box').value = {json.dumps(EMAIL)}; 'ok'")
        press(window, "Add this text", ".brief")
        four["brief"] = brief(window)
        picture(window, "13_brief_caution")
        four["start"] = press(window, "Start now", ".brief")
        made = wait_for(window, TASK.format(text=json.dumps(TODAY)), 10)
        four["run"] = watch(window, made["id"], 150)
        four["result"] = result(window, made["id"])
        report["4 caution"] = four

        # 5. Cancel makes nothing, a long one asks first; nobody chosen saves it unassigned; another Space leaves this Space's things behind.
        five = {"before": got(window, COUNTS)}
        js(window, f"window.noir.brief.open({{ space: window.noir.starter.home().id, text: {json.dumps(LONG)} }})")
        time.sleep(0.4)
        five["cancel long"] = [press(window, "Cancel", ".brief"), wait_for(window, "(() => { const d = [...document.querySelectorAll('#layer .dialog')].pop(); return d && !d.classList.contains('brief') ? d.querySelector('h2').innerText : ''; })()", 3)]
        five["discard"] = js(window, "(() => { const d = [...document.querySelectorAll('#layer .dialog')].pop(); const b = [...d.querySelectorAll('button')].find((x) => x.innerText.trim() === 'Discard'); if (!b) return 'no'; b.click(); return 'pressed'; })()")
        time.sleep(0.4)
        five["after cancel"] = [got(window, BRIEF)["open"], got(window, COUNTS)]
        js(window, f"window.noir.brief.open({{ space: window.noir.starter.home().id, text: 'Draft a thank-you note for the team.' }})")
        five["nobody"] = [brief(window)["agents"][0]["name"], press(window, "Or save it without an agent", ".brief")]
        five["nobody brief"] = brief(window, 0.3)
        five["save"] = press(window, "Save for later", ".brief")
        five["made"] = wait_for(window, TASK.format(text=json.dumps("Draft a thank-you note for the team.")), 10)
        five["toast"] = js(window, TOAST)
        js(window, "window.noir.store.createSpace({ name: 'Second Space' }); 'made'")
        js(window, "(() => { const S = window.noir.store, G = window.noir.giving, H = window.noir.starter.home().id; window.noir.brief.open({ space: H, text: 'Sum this up.', materials: [G.fromSpace(S.resourcesIn(H).find((r) => r.kind === 'note'))] }); })()")
        five["with a note of this Space"] = brief(window)["materials"]
        js(window, "(() => { const w = document.querySelector('select.where'); w.value = [...w.options].find((o) => o.innerText === 'Second Space').value; w.dispatchEvent(new Event('change', { bubbles: true })); })()")
        five["in the other Space"] = brief(window)
        five["said"] = js(window, TOAST)
        press(window, "Cancel", ".brief")
        time.sleep(0.3)
        report["5 cancel, nobody, another Space"] = five

        # 6. Stage 1 on what the Brief made: review, compare, send back, versions, approve, open a source.
        s1 = {"open": press(window, "Review", f'[data-type="task"][data-id="{short_id}"]')}
        time.sleep(0.5)
        bar = "(() => { const bar = document.querySelector('.review-bar'); const at = (l) => { const b = [...bar.querySelectorAll('button')].find((x) => x.innerText.trim() === l); if (!b) return null; const r = b.getBoundingClientRect(); return r.top >= 0 && r.bottom <= innerHeight; }; return JSON.stringify({ approve: at('Approve'), sendBack: at('Send back'), status: bar.querySelector('.status').innerText, by: bar.querySelector('.review-by').innerText.replace(/\\n/g, ' ') }); })()"
        s1["bar"] = got(window, bar)
        s1["what was asked"] = js(window, "[...document.querySelectorAll('.review-side .part')].map((p) => p.innerText.split('\\n').filter(Boolean).slice(0, 4).join(' / ').slice(0, 220))")
        s1["how it went"] = js(window, "document.querySelector('.review-side .trail').innerText.split('\\n').filter(Boolean)")
        picture(window, "14_review_of_a_brief_task")
        s1["compare open"] = press(window, "Before and after", ".review-tools")
        time.sleep(0.3)
        s1["compare"] = js(window, "(document.querySelector('.compare-top .part-quiet') || { innerText: 'none' }).innerText")
        picture(window, "15_before_and_after")
        press(window, "Send back", ".review-bar")
        time.sleep(0.3)
        typed(window, ".review-note input", "Make it one sentence.")
        s1["send"] = press(window, "Send back", ".review-note")
        s1["rewriting"] = wait_for(window, "(() => { const live = document.querySelector('.review-live .trail'); return live ? JSON.stringify(live.innerText.split('\\n').filter(Boolean)) : ''; })()", 20)
        s1["second"] = wait_for(window, f"(() => {{ const T = window.noir.store.task('{short_id}'); return T.status === 'review' && window.noir.store.artifactsOf(T.id).length === 2 ? 'yes' : ''; }})()", 150)
        time.sleep(0.4)
        s1["versions"] = js(window, "[...document.querySelectorAll('.review-tools .segment')].map((b) => b.innerText.trim())")
        s1["version 2"] = got(window, f"JSON.stringify(window.noir.store.artifactsOf('{short_id}').map((a) => [a.state, a.note, a.text.slice(0, 160)]))")
        s1["approve"] = press(window, "Approve", ".review-bar")
        time.sleep(0.3)
        s1["after"] = [got(window, bar)["status"], js(window, f"window.noir.store.task('{short_id}').status")]
        js(window, f"window.noir.app.review('{long_id}')")
        time.sleep(0.5)
        s1["documents review"] = js(window, "document.querySelector('.review-side .trail').innerText.split('\\n').filter(Boolean)")
        s1["sources"] = js(window, "[...document.querySelectorAll('.source-row')].map((r) => r.innerText.replace(/\\n/g, ' ').slice(0, 90))")
        s1["open source"] = press(window, "Open", ".source-row")
        time.sleep(0.6)
        picture(window, "16_documents_review")
        report["6 stage 1"] = s1
        report["opened"] = opened

        # 7. Stage 2: the record of every run, and Home.
        js(window, f"window.noir.app.go('space/' + window.noir.starter.home().id); window.noir.app.select('task', '{short_id}')")
        time.sleep(0.4)
        js(window, "(() => { const r = document.querySelector('#inspector .run-record summary'); if (r) r.click(); })()")
        time.sleep(0.3)
        s2 = {"task panel": js(window, "[...document.querySelectorAll('#inspector .part')].map((p) => p.querySelector('.part-title').innerText + ': ' + p.innerText.split('\\n').filter(Boolean).slice(1, 9).join(' / ').slice(0, 300))")}
        picture(window, "17_task_run_history")
        s2["history"] = history(window)
        picture(window, "18_activity_runs")
        js(window, "window.noir.app.go('home')")
        time.sleep(0.4)
        s2["home"] = js(window, "[...document.querySelectorAll('.panel')].map((p) => p.querySelector('h2').innerText + ': ' + p.innerText.replace(/\\n/g, ' | ').slice(0, 160))")
        picture(window, "19_home")
        report["7 stage 2"] = s2
        time.sleep(1.0)
        report["on disk at the end"] = on_disk()
    except Exception as error:
        import traceback

        report["error"] = repr(error)
        report["trace"] = traceback.format_exc()
    finally:
        window.destroy()


bridge = workspace.Bridge(SavedWorkspace(saved_path()))
bridge._runtime = Runtime(bridge._tell)
x, y, width, height = workspace.open_size(workspace._work_area())
window = webview.create_window(workspace.WORKSPACE_TITLE, str(workspace.PAGES / workspace.PAGE), js_api=bridge, width=width, height=height, x=x, y=y,
                               min_size=workspace.SMALLEST, background_color=workspace.PAGE_COLOUR, text_select=True)
bridge._window = window
window.events.before_show += workspace._dress(window, workspace.PAGE_COLOUR)
window.events.loaded += lambda: workspace._take_drops(window, bridge)
webview.start(drive, window)
name = "real_giving_cautions.json" if len(sys.argv) > 2 else "real_giving_again.json" if AGAIN else "real_giving.json"
(HERE / name).write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
print("written", name)
