"""Stage 4 in the real application: the real window, bridge, engine, built-in model and web,
on a temporary data folder. The operations screen's own buttons are pressed, and what it
shows is read from the page while the runs go. Kept out of the repository.

    python real_ops.py            the runs
    python real_ops.py <folder>   the same data folder opened again
"""
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
ARGS = sys.argv[1:]
head = (HERE / "real_giving.py").read_text(encoding="utf-8").split("\ndef drive(window):")[0]
exec(compile(head, "real_giving_head", "exec"), globals())  # the helpers, a data folder, the imports

T = "(n) => (n ? n.innerText.replace(/\\n+/g, ' ').trim() : '')"
COL = """(() => {{ const t = %s; const col = [...document.querySelectorAll('.col')].find((c) => t(c.querySelector('.col-task')) === {title}); if (!col) return '';
  const nodes = [...col.querySelectorAll('.node')].map((n) => [n.className.replace('node ', ''), t(n.querySelector('.node-label')), t(n.querySelector('.node-time')), t(n.querySelector('.node-line')), [...n.querySelectorAll('button')].map((b) => t(b))]);
  const kids = [...col.querySelectorAll('.kid')].map((k) => [k.className.replace('kid ', ''), t(k.querySelector('.kid-words')) || t(k), t(k.querySelector('i'))]);
  return JSON.stringify({{ who: t(col.querySelector('.col-name')), state: t(col.querySelector('.col-state')), top: col.className, clock: t(col.querySelector('.col-clock')), nodes, kids,
    draft: col.querySelector('.live-draft') ? col.querySelector('.live-draft').innerText.length : 0, lines: col.querySelectorAll('.down').length, dashed: col.querySelectorAll('.down.ahead').length }}); }})()""" % T
SCREEN = """(() => { const t = %s; return JSON.stringify({ route: window.noir.app.route(), nav: [...document.querySelectorAll('#sidebar .nav-item')].map((b) => t(b) + (b.classList.contains('on') ? ' *' : '')).slice(0, 7),
  side: [...document.querySelectorAll('.side-agent')].map((b) => [...b.querySelectorAll('.side-agent-words > span')].map(t).join(' | ')), tiles: [...document.querySelectorAll('.side-agent .avatar')].map(t),
  counts: [...document.querySelectorAll('.count')].map((c) => t(c) + (c.className.replace('count', '').trim() ? ' (' + c.className.replace('count', '').trim() + ')' : '')),
  head: [...document.querySelectorAll('.ops-head .eyebrow')].map(t), legend: [...document.querySelectorAll('.legend span')].map(t),
  cols: [...document.querySelectorAll('.col')].map((c) => [t(c.querySelector('.col-name')), t(c.querySelector('.col-state')), t(c.querySelector('.col-task')).slice(0, 60), [...c.querySelectorAll('.node')].map((n) => n.className.replace('node ', '').replace(' selected', '')).join(' > ')]),
  empty: t(document.querySelector('.page.operations .empty')), ready: [...document.querySelectorAll('.row.ready')].map((r) => t(r).slice(0, 120)),
  finished: [...document.querySelectorAll('.outc')].map((c) => [c.className.replace('outc ', ''), t(c.querySelector('.outc-top')), t(c.querySelector('.outc-title')).slice(0, 50), t(c.querySelector('.outc-text')).slice(0, 110), [...c.querySelectorAll('.pips .glyph')].map((g) => g.getAttribute('class').replace('glyph ', '')).join(' '), t(c.querySelector('.outc-foot'))]),
  faces: document.querySelectorAll('.face').length, wide: document.documentElement.scrollWidth > innerWidth }); })()""" % T
READY = """(() => {{ const row = [...document.querySelectorAll('.row.ready')].find((r) => r.querySelector('.row-words').innerText.trim() === {title}); if (!row) return 'no row';
  const b = row.querySelector('button'); if (!b || b.disabled) return 'off: ' + row.innerText.replace(/\\n+/g, ' | '); b.click(); return 'pressed'; }})()"""
NODE = """(() => {{ const col = [...document.querySelectorAll('.col')].find((c) => c.querySelector('.col-task').innerText.trim() === {title}); if (!col) return 'no column';
  const all = [...col.querySelectorAll({what})]; const w = (n) => (n.querySelector('.node-label, .kid-words') || n).innerText.trim(); const one = all.find((n) => w(n) === {label}) || all.find((n) => w(n).startsWith({label}));
  if (!one) return 'no: ' + all.map(w).join(' | '); one.click(); return 'pressed'; }})()"""
PANEL = "(() => { const p = document.getElementById('inspector'); return p.hidden ? '' : JSON.stringify(p.innerText.split('\\n').map((s) => s.trim()).filter(Boolean)); })()"


def col(window, title):
    return got(window, COL.format(title=json.dumps(title)))


def screen(window):
    return got(window, SCREEN)


def start_row(window, title):
    return js(window, READY.format(title=json.dumps(title)))


def node(window, title, label, what=".node"):
    return js(window, NODE.format(title=json.dumps(title), label=json.dumps(label), what=json.dumps(what)))


def button(window, title, label):
    return js(window, NODE.format(title=json.dumps(title), label=json.dumps(label), what=json.dumps(".node button")))


KID = """(() => {{ const col = [...document.querySelectorAll('.col')].find((c) => c.querySelector('.col-task').innerText.trim() === {title}); if (!col) return 'no column';
  const k = [...col.querySelectorAll({what})].find((x) => x.querySelector('i')) || col.querySelector({what}); if (!k) return 'no page'; k.click();
  return k.innerText.split(String.fromCharCode(10)).filter(Boolean).join(' | '); }})()"""


def page_kid(window, title, what=".kid.done, .kid.skipped"):
    return js(window, KID.format(title=json.dumps(title), what=json.dumps(what)))


def panel(window):
    time.sleep(0.25)
    return got(window, PANEL)


def follow(window, titles, seconds, shots=None, press_kid=None):
    """Sample the columns while their runs go: every different thing each showed, in order."""
    shots = dict(shots or {})
    seen = {title: [] for title in titles}
    last = {title: None for title in titles}
    together, clocks, start, pressed = [], {title: [] for title in titles}, time.time(), None
    while time.time() - start < seconds:
        now = {title: col(window, title) for title in titles}
        states = tuple((now[title] or {}).get("state", "gone") for title in titles)
        if not together or together[-1][1] != list(states):
            together.append([round(time.time() - start, 1), list(states)])
        for title in titles:
            one = now[title]
            if not one:
                continue
            mark = json.dumps([one["state"], [n[0] for n in one["nodes"]], [[k[0], k[1], k[2]] for k in one["kids"]]])
            if one["clock"] and (not clocks[title] or clocks[title][-1] != one["clock"]):
                clocks[title].append(one["clock"])
            if mark != last[title]:
                seen[title].append({"t": round(time.time() - start, 1), "state": one["state"], "nodes": [n[0].split(" ")[0] + ":" + n[1][:22] for n in one["nodes"]], "kids": [k[0] + ":" + k[1][:28] + ("=" + k[2] if k[2] else "") for k in one["kids"]], "draft": one["draft"]})
                last[title] = mark
            for name, test in list(shots.items()):
                if test(title, one):
                    picture(window, name)
                    shots.pop(name)
                    if press_kid and name == press_kid[0] and not pressed:
                        pressed = js(window, "(() => { const k = document.querySelector('.col .kid.running'); if (!k) return 'no page being read'; k.click(); return k.innerText.replace(/\\n+/g, ' | '); })()")
                        time.sleep(0.3)
                        report[press_kid[1]] = {"pressed": pressed, "panel": panel(window)}
                        picture(window, press_kid[1])
                        js(window, "window.noir.app.select(null, null, true)")
        if all(now[title] and now[title]["state"] in ("Result to review", "Needs your yes") for title in titles) or not any(now.values()):
            break
        time.sleep(0.1)
    return {"seen": seen, "together": together, "clocks": {title: ticks[:8] for title, ticks in clocks.items()}}


def drive(window):
    try:
        report["ready"] = bool(wait_for(window, "window.noir && window.noir.store.isReady() && document.querySelector('#content .page') ? 'yes' : ''", 20))
        js(window, "window.__errors = []; window.addEventListener('error', (e) => window.__errors.push(e.message + ' @ ' + (e.filename || '').split('/').pop() + ':' + e.lineno)); 'ok'")
        report["engine"] = got(window, "JSON.stringify(window.noir.store.runtime())")
        report["opens on"] = js(window, "window.noir.app.route()")
        if AGAIN:
            time.sleep(0.6)
            report["again"] = screen(window)
            picture(window, "ops_again")
            report["again on disk"] = on_disk()
            report["console"] = js(window, "window.__errors || []")
            return
        titles = got(window, "JSON.stringify(Object.fromEntries(window.noir.starter.ORDER.map((k) => [k, window.noir.starter.taskOf(k).title])))")
        report["titles"] = titles
        time.sleep(1.0)
        picture(window, "ops_0_opens_on_home")
        js(window, "window.noir.starter.skipAll(); window.noir.app.go('operations');")
        time.sleep(0.5)

        # 1. Nothing in hand: every agent is listed with what it is doing, and the tasks that could be started.
        report["1 nothing in hand"] = screen(window)
        picture(window, "ops_1_nothing_in_hand")

        # 2. One agent works: its run is drawn as the engine tells it, and its result waits at the user's review.
        two = {"start": start_row(window, titles["writer"])}
        two["shown"] = follow(window, [titles["writer"]], 60, {"ops_2_writer_working": lambda t, one: any(n[0].startswith("running") for n in one["nodes"])})
        two["column"] = col(window, titles["writer"])
        two["screen"] = screen(window)
        report["2 one agent"] = two
        picture(window, "ops_2b_writer_review")

        # 3. A question: the user's node, with the plan a yes would set going. Nothing is searched while it waits.
        three = {"start": start_row(window, titles["scout"])}
        wait_for(window, COL.format(title=json.dumps(titles["scout"])).replace("return JSON.stringify", "if (!col.querySelector('.node.asking')) return ''; return JSON.stringify"), 25)
        three["column"] = col(window, titles["scout"])
        three["steps told so far"] = got(window, "JSON.stringify(window.noir.store.runsOf(window.noir.starter.taskOf('scout').id)[0].steps.map((s) => (s.stage || '-') + ': ' + s.text))")
        three["select the question"] = node(window, titles["scout"], "Search the web for this?")
        three["panel"] = panel(window)
        picture(window, "ops_3_question")
        three["select a step to come"] = node(window, titles["scout"], "Open the pages")
        three["panel to come"] = panel(window)
        js(window, "window.noir.app.select(null, null, true)")
        report["3 a question"] = three

        # 4. A fourth agent that asks before anything: its question carries its plan too.
        made = got(window, """(() => { const S = window.noir.store, home = window.noir.starter.home(), like = window.noir.starter.agentOf('writer');
          const who = S.createAgent({ name: 'Proofreader', role: 'Checks a text for mistakes', capabilities: like.capabilities, execution: 'ask' }); S.addToSpace(who.id, home.id);
          const ask = 'Fix the typos in this note and list what you changed: teh meeting is on wendsday at 3 pm, plese bring you\\'re laptop.';
          const task = S.createTask({ space: home.id, title: 'Fix the typos in this note and list what you changed', brief: ask }); const given = S.assign(task.id, who.id);
          return JSON.stringify({ title: task.title, given, can: S.canStart(task.id) }); })()""")
        proof = made["title"]
        time.sleep(0.3)
        four = {"made": made, "start": start_row(window, proof)}
        wait_for(window, COL.format(title=json.dumps(proof)).replace("return JSON.stringify", "if (!col.querySelector('.node.asking')) return ''; return JSON.stringify"), 25)
        four["column"] = col(window, proof)
        report["4 asks first"] = four

        # 5. Several at once: the yes sets the web run going, a documents task is started beside it and waits its turn.
        five = {"answer": button(window, titles["scout"], "Search"), "start the analyst": start_row(window, titles["analyst"])}
        shots = {
            "ops_4_many_at_once": lambda t, one: t == titles["scout"] and any(k[0].startswith("running") for k in one["kids"]),
            "ops_4b_writing": lambda t, one: t == titles["scout"] and any(n[0].startswith("running") and n[1].startswith("Write") for n in one["nodes"]) and one["draft"] > 40,
        }
        five["shown"] = follow(window, [titles["scout"], titles["analyst"]], 240, shots, press_kid=("ops_4_many_at_once", "ops_5_page_being_read"))
        five["scout"] = col(window, titles["scout"])
        five["analyst"] = col(window, titles["analyst"])
        five["screen"] = screen(window)
        five["runs"] = got(window, "JSON.stringify(window.noir.store.all('executions').map((r) => [window.noir.store.agent(r.agent).name, r.state, r.way, r.seconds, r.error || '', r.steps.length]))")
        report["5 several at once"] = five
        picture(window, "ops_6_all_columns")

        # 6. The panel for a step, and for one page under it.
        six = {}
        six["select search"] = node(window, titles["scout"], "Search the web")
        six["search"] = panel(window)
        six["select pages"] = node(window, titles["scout"], "Open the pages")
        six["pages"] = panel(window)
        picture(window, "ops_7_step_panel")
        six["select a page"] = page_kid(window, titles["scout"])
        six["page"] = panel(window)
        picture(window, "ops_8_page_panel")
        before = len(opened)
        six["open in the browser"] = press(window, "Open in your browser", "#inspector")
        time.sleep(0.5)
        six["opened"] = opened[before:]
        six["select the analyst's passages"] = node(window, titles["analyst"], "Find the passages")
        six["passages"] = panel(window)
        six["open the task from the panel"] = press(window, "Open the task", "#inspector")
        six["task panel"] = (panel(window) or [])[:6]
        js(window, "window.noir.app.select(null, null, true)")
        report["6 the panel"] = six

        # 7. Stage 1 from here: Review on the node opens the review; approving moves the run down to Finished.
        seven = {"review": button(window, titles["scout"], "Review")}
        time.sleep(0.7)
        seven["route"] = js(window, "window.noir.app.route()")
        seven["review page"] = got(window, "(() => { const p = document.querySelector('.review-main .prose'); return JSON.stringify({ prose: Boolean(p), words: p ? p.innerText.split(/\\s+/).length : 0, addresses: p ? p.querySelectorAll('button.address').length : 0, trail: [...document.querySelectorAll('.review-side .trail-row')].map((r) => r.innerText.replace(/\\n+/g, ' | ').slice(0, 90)) }); })()")
        picture(window, "ops_9_review_page")
        seven["approve"] = press(window, "Approve", ".review-bar")
        time.sleep(0.4)
        js(window, "window.noir.app.go('operations')")
        time.sleep(0.4)
        seven["after"] = screen(window)
        report["7 review and approve"] = seven

        # 8. A no on the node stops that run; a version sent back is kept and written again.
        eight = {"cancel": button(window, proof, "Cancel")}
        time.sleep(1.2)
        eight["sent back"] = js(window, "(async () => { const S = window.noir.store; const r = await S.sendBack(window.noir.starter.taskOf('writer').id, 'Shorter still, two sentences at most.'); return JSON.stringify(r || 'sent'); })()")
        time.sleep(0.4)
        eight["rewrite"] = follow(window, [titles["writer"]], 60)["seen"][titles["writer"]][-3:]
        eight["screen"] = screen(window)
        picture(window, "ops_10_finished")
        eight["select a finished run"] = js(window, "(() => { const c = [...document.querySelectorAll('.outc')].find((x) => x.classList.contains('stopped')); if (!c) return 'none stopped'; c.click(); return c.innerText.replace(/\\n+/g, ' | ').slice(0, 160); })()")
        eight["panel"] = panel(window)
        eight["try again"] = js(window, "(() => { const c = [...document.querySelectorAll('.outc')].find((x) => x.classList.contains('stopped')); const b = c && c.querySelector('button'); return b ? b.innerText : 'no button'; })()")
        js(window, "window.noir.app.select(null, null, true)")
        report["8 stopped and sent back"] = eight

        # 8b. A second search, for the news: pages that open are read one at a time, and each says how it went as it goes.
        news = got(window, """(() => { const S = window.noir.store, home = window.noir.starter.home(), who = window.noir.starter.agentOf('scout');
          const task = S.createTask({ space: home.id, title: 'Find the most recent news about AI.', brief: 'Find the most recent news about AI.' }); const given = S.assign(task.id, who.id);
          return JSON.stringify({ title: task.title, given, can: S.canStart(task.id) }); })()""")
        time.sleep(0.3)
        again = {"made": news, "start": start_row(window, news["title"])}
        wait_for(window, COL.format(title=json.dumps(news["title"])).replace("return JSON.stringify", "if (!col.querySelector('.node.asking')) return ''; return JSON.stringify"), 25)
        again["asking"] = col(window, news["title"])
        again["answer"] = button(window, news["title"], "Search")
        shots = {
            "ops_4_many_at_once": lambda t, one: any(k[0].startswith("running") for k in one["kids"]),
            "ops_4b_writing": lambda t, one: any(n[0].startswith("running") and n[1].startswith("Write") for n in one["nodes"]) and one["draft"] > 40,
        }
        again["shown"] = follow(window, [news["title"]], 240, shots, press_kid=("ops_4_many_at_once", "ops_5_page_being_read"))
        again["column"] = col(window, news["title"])
        again["run"] = got(window, "JSON.stringify(window.noir.store.all('executions').filter((r) => (window.noir.store.task(r.task) || { title: '' }).title.startsWith('Find the most recent')).map((r) => [r.state, r.seconds, r.error || '', r.steps.map((s) => (typeof s.at === 'number' ? s.at.toFixed(2) : '-') + ' ' + (s.stage || '-') + ': ' + s.text.slice(0, 90))]))")
        again["select pages"] = node(window, news["title"], "Open the pages and note what each says")
        again["pages panel"] = panel(window)
        picture(window, "ops_7b_pages_read")
        again["select a page"] = page_kid(window, news["title"], ".kid.done")
        again["page panel"] = panel(window)
        picture(window, "ops_8b_page_read_panel")
        before = len(opened)
        again["open in the browser"] = press(window, "Open in your browser", "#inspector")
        time.sleep(0.5)
        again["opened"] = opened[before:]
        again["select write"] = node(window, news["title"], "Write the answer")
        again["write panel"] = panel(window)
        js(window, "window.noir.app.select(null, null, true)")
        report["8b pages read"] = again

        # 9. The rest of the app, as before: all runs, the Space, Home, and giving work from the line on Operations.
        nine = {"all runs": press(window, "All runs", ".page.operations")}
        time.sleep(0.4)
        nine["activity"] = got(window, "JSON.stringify({ route: window.noir.app.route(), runs: document.querySelectorAll('.run-entry').length, pressed: (document.querySelector('.segment[aria-pressed=\"true\"]') || { innerText: '' }).innerText })")
        js(window, "document.querySelector('.run-entry summary').click()")
        time.sleep(0.3)
        nine["newest run's trail"] = js(window, "document.querySelector('.run-entry .trail').innerText.split('\\n').filter(Boolean).slice(0, 14)")
        picture(window, "ops_11_activity_runs")
        js(window, "window.noir.app.go('space/' + window.noir.starter.home().id)")
        time.sleep(0.5)
        nine["space"] = got(window, "JSON.stringify({ agents: [...document.querySelectorAll('.block.agent')].map((b) => b.innerText.replace(/\\n+/g, ' | ').slice(0, 90)), tasks: [...document.querySelectorAll('.block.task')].map((b) => b.querySelector('.block-name').innerText.slice(0, 40) + ' : ' + b.querySelector('.status').innerText), askbar: Boolean(document.querySelector('.askbar')), faces: document.querySelectorAll('.face').length, tiles: document.querySelectorAll('.avatar.tile').length })")
        picture(window, "ops_12_space")
        js(window, "window.noir.app.go('home')")
        time.sleep(0.4)
        nine["home"] = js(window, "[...document.querySelectorAll('.panel')].map((p) => p.querySelector('h2').innerText + ': ' + p.innerText.replace(/\\n/g, ' | ').slice(0, 160))")
        picture(window, "ops_13_home")
        js(window, "window.noir.app.go('operations')")
        time.sleep(0.4)
        nine["type in the line"] = typed(window, ".page.operations .askbar input", "W")
        time.sleep(0.5)
        nine["brief"] = {key: value for key, value in brief(window).items() if key in ("open", "space", "words", "focus", "buttons")}
        picture(window, "ops_14_brief_from_operations")
        nine["cancel"] = press(window, "Cancel", ".brief")
        time.sleep(0.3)
        nine["at the end"] = screen(window)
        picture(window, "ops_15_end")
        time.sleep(1.0)
        nine["on disk"] = on_disk()
        report["9 the rest"] = nine
        report["opened in all"] = [[kind, place[:90]] for kind, place in opened]
        report["console"] = js(window, "window.__errors || []")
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
name = "real_ops_again.json" if AGAIN else "real_ops.json"
(HERE / name).write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
print("written", name)
