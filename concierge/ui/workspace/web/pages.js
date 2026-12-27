"use strict";

// The screens. Home answers "what needs me, what is due, and where do I stand"; Settings says
// where Noir reads and what does the work (its own pages, Agents, Skills, History and
// Connections, are the words across its top, drawn by the shell); Workspace lists the Spaces,
// and a Space is where agents, tasks, resources and outputs are laid out side by side. Each is
// drawn from the store and holds nothing of its own.
window.noir = window.noir || {};
window.noir.pages = (() => {
  const store = window.noir.store;
  const { el, button, icon, status, avatar, input, time, day, ago, count, menu, droppable, draggable, confirm, toast } = window.noir.kit;
  const blocks = window.noir.blocks;
  const forms = window.noir.forms;
  const inspector = window.noir.inspector;
  const guide = window.noir.guide;
  const starter = window.noir.starter;
  const connections = () => window.noir.connections;
  const models = () => window.noir.models;
  const app = () => window.noir.app;

  function head(title, sub, ...actions) {
    return el("header", "page-head", el("div", "page-title", el("h1", "", title), sub ? el("p", "", sub) : null), el("div", "page-actions", ...actions.filter(Boolean)));
  }

  const empty = (text, action) => el("div", "empty", el("p", "", text), action || null);
  const primary = (label, run) => button("btn primary", [icon("plus", 14), label], run);

  function newCard(label, run) {
    return button("new-card", [icon("plus"), label], run);
  }

  function open(item) {
    // Go to where a thing lives, and select it there.
    if (item.space && store.space(item.space)) app().go(`space/${item.space}`);
    app().select(item.type, item.id);
  }

  function eventRow(event) {
    const node = el("div", "event", el("span", `event-mark ${event.kind}`), el("span", "event-text", event.text), el("time", "", ago(event.when)));
    const there = event.ref && store.find(event.ref.type, event.ref.id);
    if (there) {
      node.classList.add("link");
      node.tabIndex = 0;
      node.addEventListener("click", () => open({ ...event.ref, space: event.space }));
    }
    return node;
  }

  // ------------------------------------------------------------ home

  function needRow(item) {
    // What is waiting on the user, with the way to deal with it right there: a question
    // has its two answers, a finished result its Review.
    const who = item.agent && store.agent(item.agent);
    // An answer that ran out of room is tried again from here, as it was; with a note it is asked on its task.
    const again = async () => { const answer = await store.startTask(item.id); if (!answer.ok && answer.why) toast(answer.why); };
    const acts = item.kind === "asking" ? [button("btn small", item.approval.no, () => store.answerRun(item.run, false)), button("btn small primary", item.approval.yes, () => store.answerRun(item.run, true))]
      : item.kind === "review" ? [button("btn small primary", "Review", () => app().review(item.id))]
      : item.kind === "incomplete" ? [button("btn small", "Try again", again, store.canStart(item.id).ok ? "Start it again, as it was" : store.canStart(item.id).why)] : [];
    if (item.kind === "incomplete" && !store.canStart(item.id).ok) acts[0].disabled = true;
    const node = el("div", `row link attention need ${item.kind}`, el("span", "need-dot"), el("div", "row-two", el("span", "row-words", item.title),
      el("span", "row-why", item.kind === "asking" ? `${who ? who.name : "It"} asks: ${item.why}` : who ? `${who.name} \u00b7 ${item.why}` : item.why)), ...acts);
    node.tabIndex = 0;
    // Anything but a result to review is looked at on Workflow, with the task's own panel open beside it.
    node.addEventListener("click", (event) => { if (!event.target.closest("button")) (item.kind === "review" ? app().review(item.id) : (app().go("operations"), app().select(item.type, item.id))); });
    return node;
  }

  function home() {
    // Not what is about an assignment the user put away, or one of a term that is over: that is on Workflow still. A question is asked all the same: work waits on it.
    const waiting = store.attention().filter((item) => item.kind === "asking" || !connections().letGo((store.task(item.id) || {}).about));
    const told = connections().told();
    // A place that wants the user's sign-in again, or stopped being checked, needs them too: its line, with its one button, is in the Due panel.
    const rules = window.noir.rules.needs();  // a course's rule on AI only they can say the meaning of
    const opened = window.noir.handing.needs();  // a hand-in page that was opened, and whose place still has nothing
    const dated = window.noir.sites.needs();  // dates read off a course's own website, to be looked at once
    const needs = waiting.length + rules.length + opened.length + dated.length + connections().wants();
    const week = connections().week();
    const panel = connections().duePanel();  // what the connected places say is due
    const side = connections().homeSide();   // what is new since yesterday, and where the user stands
    const running = store.all("executions").filter((run) => !run.ended && !run.approval && !run.question);
    // The sample workspace of an earlier version, where there still is one.
    const sample = store.hasSample() ? el("div", "banner", el("span", "", "This is sample data, so there is something to look at. Nothing in it has run."), button("btn small", "Clear sample data", async () => {
      if (await confirm({ title: "Clear the sample data?", text: "The sample Spaces, agents, tasks and resources go. Anything you made yourself stays.", yes: "Clear" })) store.clearSample();
    })) : null;
    // Nothing is known of the user's courses until a place that lists them is connected: the one thing to do first.
    const first = (told ? !told.due.sources.length : !store.inApp()) ? el("div", "panel first", el("h2", "", "Start with your school"),
      el("p", "", "Connect the place your school lists its work, and what is due shows here: what to hand in, exams, and grades as they are posted."),
      el("div", "settings-actions", button("btn primary", "Connect your school", () => app().go("connections")))) : null;
    const main = [
      el("header", "h-day", el("b", "", new Date().toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long" }))),
      store.keptWhy() ? el("p", "notice", icon("warn", 14), store.keptWhy()) : store.isKept() && store.unsaved() ? el("p", "notice", icon("warn", 14), "Your last changes couldn't be saved on this computer. Noir tries again at your next one.") : null,
      // What is overdue is in the list below and counted in no "Needs you": over it, "Nothing needs you" was untrue.
      el("h1", "h-say", needs ? `${count(needs, "thing needs", "things need")} you.` : connections().unread() ? "Reading what is due\u2026" : week && week.late ? `${count(week.late, "thing is", "things are")} overdue.` : "Nothing needs you.", week ? el("span", "", `${week.head}.`) : null),
      // The week in a sentence of code's own: what is to hand in and when, the exams, what is overdue, and what a place can't tell.
      week ? el("p", "h-week", week.text) : null,
      sample,
      waiting.length + rules.length + opened.length + dated.length ? el("section", "needs", el("p", "needs-head", el("span", "", "Needs you"), el("span", "", String(waiting.length + rules.length + opened.length + dated.length))), ...opened, ...waiting.map(needRow), ...dated, ...rules) : null,
      // What is being worked on is Workflow's to show: here, only that there is some, and the way there.
      running.length ? el("p", "h-working", el("span", "live-dot"), `Noir is working on ${count(running.length, "job", "jobs")}.`, button("btn-link", "See it in Workflow", () => app().go("operations"))) : null,
      panel || first,
    ];
    // Two columns where there is something for the side: the list at the left, what is new and the grades at the right.
    return [el("div", `home-cols${side ? "" : " alone"}`, el("div", "home-main", ...main.filter(Boolean)), side)];
  }

  // ------------------------------------------------------------ agents

  let search = "";

  function modeSwitch(value, set) {
    return el("div", "segments", ...["compact", "standard", "expanded"].map((mode) => {
      const node = button("segment", icon(mode, 14), () => set(mode), `${mode[0].toUpperCase()}${mode.slice(1)} blocks`);
      node.setAttribute("aria-pressed", String(mode === value));
      return node;
    }));
  }

  function agents() {
    const all = store.all("agents");
    const mode = store.prefs().agentsMode || "standard";
    const find = input(search, "Search agents");
    find.classList.add("search");
    const grid = el("div", `blocks ${mode}`);
    const draw = () => {
      const wanted = search.trim().toLowerCase();
      const shown = all.filter((one) => !wanted || `${one.name} ${one.role}`.toLowerCase().includes(wanted));
      grid.replaceChildren(...(shown.length ? shown.map((one) => blocks.agent(one, { mode })) : [empty(all.length ? "No agent matches that." : "You have no agents yet. An agent is a helper with a name, a job and a few things it can do.", all.length ? null : primary("New agent", () => forms.agent()))]));
    };
    find.addEventListener("input", () => { search = find.value; draw(); });
    draw();
    return [
      head("Agents", "The helpers that do the work. Each has a name, a job and a few things it can do.", modeSwitch(mode, (next) => store.setPref("agentsMode", next)), primary("New agent", () => forms.agent())),
      all.length > 4 ? find : null, grid,
    ];
  }

  // ------------------------------------------------------------ spaces

  function spaces() {
    const all = store.all("spaces");
    return [
      head("Workspace", "Where your agents are given work. A Space is one course or project: its agents, its tasks, what they work from and what they produce.", primary("New Space", () => forms.space())),
      el("div", "cards", ...all.map(blocks.spaceCard), newCard("New Space", () => forms.space())),
    ];
  }

  function section(one, conf) {
    const key = conf.key;
    const title = store.SECTIONS[key];
    const items = { agents: store.members(one.id), tasks: store.tasksIn(one.id), resources: store.resourcesIn(one.id), outputs: store.artifactsIn(one.id) }[key];
    const add = { agents: () => forms.addAgents(one.id), tasks: () => window.noir.brief.open({ space: one.id }), resources: () => forms.resource({ space: one.id }) }[key];
    const mode = conf.mode || "standard";
    const sized = button("icon-btn", icon("more"), () => menu(sized, [
      ...Object.entries(store.SPANS).map(([span, label]) => ({ label: `${label} width`, on: conf.span === Number(span), run: () => store.setSection(one.id, key, { span: Number(span) }) })),
      { label: "-" },
      ...(key === "outputs" ? [] : ["compact", "standard", "expanded"].map((value) => ({ label: `${value[0].toUpperCase()}${value.slice(1)} blocks`, icon: value, on: mode === value, run: () => store.setSection(one.id, key, { mode: value }) }))),
    ]), "Size and blocks");
    const fold = button("icon-btn", icon(conf.collapsed ? "down" : "collapse"), () => store.setSection(one.id, key, { collapsed: !conf.collapsed }), conf.collapsed ? "Unfold" : "Fold");
    const top = el("div", "section-head", el("span", "grip", icon("grip", 14)), el("h2", "", title), el("span", "badge", String(items.length)), el("span", "spring"),
      add ? button("icon-btn", icon("plus"), add, { agents: "Add agents", tasks: "New task", resources: "Add a resource" }[key]) : null, sized, fold);
    draggable(top, () => ({ type: "section", key, space: one.id, label: title }));
    const body = el("div", `section-body blocks ${mode}`);
    const nothing = {
      agents: empty("No agents in this Space yet.", button("btn small", "Add agents", add)),
      tasks: empty("No tasks yet. A task is one piece of work; an agent is given it, then it is started.", button("btn small", "New task", add)),
      resources: empty("Nothing to work from yet. A resource is a folder, a file, a link or a note that agents here can be given.", button("btn small", "Add a resource", add)),
      outputs: empty("Nothing yet. What agents produce in this Space collects here."),
    }[key];
    body.append(...(items.length ? items.map((item) => ({ agents: (it) => blocks.agent(it, { mode, space: one.id }), tasks: (it) => blocks.task(it, { mode }), resources: (it) => blocks.resource(it, { mode }), outputs: blocks.output }[key])(item)) : [nothing]));
    if (key === "agents") {
      const linked = store.workflowsIn(one.id);
      if (linked.length) body.append(el("div", "linked", el("span", "block-meta", "Workflows"), ...linked.map((flow) => button("tag link", [icon("workflows", 14), flow.name], () => app().select("workflow", flow.id)))));
    }
    const node = el("section", `space-section span-${conf.span}${conf.collapsed ? " folded" : ""}`, top, conf.collapsed ? null : body);
    droppable(node, {
      offer: (what) => (what.type === "section" && what.key !== key ? { says: `Swap ${what.label} with ${title}` } : null),
      take: (what) => store.swapSections(one.id, what.key, key),
    });
    return node;
  }

  function space(id) {
    const one = store.space(id);
    if (!one) return [head("Workspace"), empty("That Space is gone.", button("btn small", "All Spaces", () => app().go("spaces")))];
    const dot = el("span", "space-dot big");
    dot.style.background = one.colour;
    const title = el("div", "page-title", el("h1", "", dot, one.name, one.sample ? el("span", "tag", "Sample") : null), el("p", "", one.description || "No description yet"));
    const more = blocks.more(() => [
      { label: "Space details", icon: "spaces", run: () => app().select("space", one.id) },
      { label: "Edit Space", icon: "edit", run: () => forms.space(one) },
      { label: "Put the layout back", icon: "standard", run: () => store.resetLayout(one.id) },
    ]);
    // Only while an agent of this Space is in the hand: the one place that takes it out again.
    const out = el("div", "remove-bar", icon("close", 14), `Drop here to remove from ${one.name}`);
    droppable(out, {
      offer: (what) => (what.type === "agent" && what.from === one.id ? { says: `Remove ${what.label} from ${one.name}` } : null),
      take: (what) => inspector.leave(store.agent(what.id), one),
    });
    return [
      el("header", "page-head", title, el("div", "page-actions", button("btn", [icon("plus", 14), "Add agents"], () => forms.addAgents(one.id)), button("btn", [icon("plus", 14), "Add resource"], () => forms.resource({ space: one.id })), primary("New task", () => window.noir.brief.open({ space: one.id })), more)),
      blocks.askBar(one),  // one line in the Space to give work from
      one.home && store.intro() ? guide.card() : null,  // the introduction follows the user into the Space it is about
      one.course ? window.noir.connections.duePanel(one.course) : null,  // what is due in the course this Space is for
      window.noir.asking.panel(one),  // questions answered from this Space's documents, where an agent may read them
      el("div", "space-grid", ...store.layout(one.id).sections.map((conf) => section(one, conf))),
      out,
    ];
  }

  // ------------------------------------------------------------ workflows, activity, settings

  function workflows() {
    const all = store.all("workflows");
    const rows = all.map((flow) => {
      const where = store.space(flow.space);
      const steps = flow.steps.map((step) => store.agent(step.agent)).filter(Boolean);
      const node = el("div", "row link wide", el("div", "faces", ...steps.map((member) => avatar(member, "sm"))), el("span", "row-words", flow.name),
        el("span", "row-why", `${flow.mode === "review" ? "Review" : "Hand-off"} · ${where ? where.name : ""}`));
      node.tabIndex = 0;
      node.dataset.type = "workflow";
      node.dataset.id = flow.id;
      node.addEventListener("click", () => app().select("workflow", flow.id));
      return node;
    });
    return [
      head("Workflows", "A workflow links agents so one hands its work to the next."),
      el("div", "panel", ...(rows.length ? rows : [empty("No workflows yet. In a Space, drop one agent onto another to set one up.")])),
      el("p", "notice", icon("warn", 14), "A workflow is saved as who hands to whom. It can't run until tasks can; longer, branching workflows come after that."),
    ];
  }

  let shown = "all";

  function activityFilter() {
    const kinds = [["all", "All"], ["run", "Runs"], ["agent", "Agents"], ["task", "Tasks"], ["space", "Spaces"], ["resource", "Resources"], ["workflow", "Workflows"]];
    return el("div", "segments words", ...kinds.map(([key, label]) => {
      const node = button("segment", label, () => { shown = key; app().render(); });
      node.setAttribute("aria-pressed", String(shown === key));
      return node;
    }));
  }

  function activity() {
    // Runs are shown as their records: each can be unfolded to the stages it went through and what it read and found.
    if (shown === "run") {
      const runs = store.all("executions").slice().reverse();
      const rows = runs.map((run) => {
        const who = store.agent(run.agent);
        const what = store.task(run.task);
        return el("div", "run-entry", el("div", "run-entry-head", who ? avatar(who, "sm") : icon("task"), el("span", "row-words", what ? what.title : "A task that was deleted"), el("span", "row-why", who ? who.name : "")), inspector.record(run));
      });
      return [head("History", "Every run, newest first. Unfold one to see what it did.", activityFilter()),
        el("div", "panel", el("div", "panel-head", el("h2", "", "Runs"), el("span", "badge", String(runs.length))), ...(rows.length ? rows : [empty("No task has been run yet.")]))];
    }
    const events = store.events().filter((event) => shown === "all" || event.kind === shown);
    const days = new Map();
    for (const event of events) {
      const key = new Date(event.when).toDateString() === new Date().toDateString() ? "Today" : day(event.when);
      if (!days.has(key)) days.set(key, []);
      days.get(key).push(event);
    }
    return [
      head("History", "What agents did and what was set up, newest first.", activityFilter()),
      ...(events.length ? [...days].map(([key, list]) => el("div", "panel", el("div", "panel-head", el("h2", "", key), el("span", "badge", String(list.length))), ...list.map(eventRow))) : [el("div", "panel", empty("Nothing here yet."))]),
    ];
  }

  // Whether closing the window leaves Noir by the clock, as the app's side has it: asked once, and again after each change.
  let clock = null;

  function byTheClock(set) {
    const api = store.api();
    if (!store.inApp() || !api.background) return null;
    if (!clock) { clock = {}; Promise.resolve(api.background()).then((told) => { clock = told || {}; app().render(); }).catch(() => {}); }
    if (!clock.here) return null;
    const change = async (keep, starts) => {
      const told = await api.set_background(keep, starts);
      if (told && !told.ok && told.why) toast(told.why);
      clock = told || {};
      app().render();
    };
    const line = (words, on, more, run, off = false) => {
      const box = el("input", "");
      Object.assign(box, { type: "checkbox", checked: Boolean(on), disabled: off });
      box.addEventListener("change", () => run(box.checked));
      return el("label", `set-line${off ? " off" : ""}`, el("span", "", words), box, more ? el("small", "", more) : null);
    };
    return set("When you close the window", el("div", "set-lines",
      line("Keep Noir running by the clock", clock.keep, "It goes on reading your school, and Windows tells you when work or a grade is posted. Right-click its icon to quit. Nothing is drafted unless you press.", (on) => change(on, null)),
      line("Start with Windows", clock.starts, clock.keep ? "It starts by the clock, with no window." : "Turn on the line above first.", (on) => change(null, on), !clock.keep)));
  }

  function settings() {
    // Where Noir reads, what does the work and what is kept. Its other pages are the words across the top (app.js).
    models().ensure();
    const told = connections().told();
    const plans = models().told();
    const runtime = store.runtime();
    const kept = store.isKept();
    const set = (title, ...body) => el("section", "set", el("h2", "", title), el("div", "set-body", ...body.filter(Boolean)));
    const pair = (label, value) => el("div", "set-pair", el("dt", "", label), el("dd", "", value));
    const places = told ? told.connections.filter((one) => one.state && one.state.connected) : [];
    const school = set("Your school",
      el("div", "set-row", el("p", "", !told ? (store.inApp() ? "Asking what is connected\u2026" : "Nothing is connected in a preview.")
        : places.length ? `Noir reads ${count(places.length, "place", "places")} for you.` : "Nothing is connected yet, so Noir doesn't know your courses."),
        button(places.length ? "btn" : "btn primary", places.length ? "Connections" : "Connect your school", () => app().go("connections"))),
      places.length ? el("ul", "set-sites", ...places.map((one) => (one.state.out || one.state.stopped
        ? el("li", "you", `${one.name}: ${one.state.out ? "needs your sign-in" : "stopped being checked"}`)
        : el("li", "", icon("check", 12), one.state.label ? `${one.name} \u00b7 ${one.state.label}` : one.name)))) : null,
      el("p", "set-fine", `${window.noir.handing.fills() ? "Noir reads there, and puts an answer in the hand-in page's box when you open it from here." : "Noir only reads there."} It never hands anything in: you press Submit yourself.`));
    const used = plans ? plans.plans.filter((plan) => plan.installed && plan.signed_in && plan.used) : [];
    const work = set("The AI that does the work",
      el("dl", "set-pairs",
        pair("On this computer", runtime.connected ? runtime.model : `Not connected. ${runtime.why}`),
        pair("Your plans", !plans ? (store.inApp() ? "Asking\u2026" : "None in a preview") : used.length ? used.map((plan) => plan.plan || plan.name).map((name) => name[0].toUpperCase() + name.slice(1)).join(", ") : "None in use"),
        ...store.all("agents").map((one) => pair(one.name, store.runsOn(one).label))),
      el("p", "set-fine", "Each agent writes on this computer unless you set it to one of your plans. Small jobs (search words, a page's notes) are always done here; for a web search written on a plan, those notes go with the task."),
      el("div", "settings-actions", button("btn", "Check again", async () => { const now = await store.checkRuntime(); toast(now.connected ? "Connected." : now.why); }),
        button("btn", "Plans", () => app().go("connections")), button("btn", "Agents", () => app().go("agents"))));
    const stay = byTheClock(set);
    const gone = starter.missing();
    const workspace = set("Kept on this computer",
      el("p", "", kept ? "Kept on this computer, in Noir's own folder. A task leaves it only for a plan you set its agent to, and a web search sends its search words." : store.inApp() ? "This is a practice run: nothing is kept when the window closes." : "Not running inside the app, so nothing is kept."),
      el("p", "set-fine", `In it: ${count(store.all("spaces").length, "Space", "Spaces")}, ${count(store.all("agents").length, "agent", "agents")}, ${count(store.all("tasks").length, "task", "tasks")}, ${count(store.all("resources").length, "resource", "resources")}.`),
      el("div", "settings-actions",
        store.hasSample() ? button("btn", "Clear sample data", () => store.clearSample()) : null,
        // An agent the workspace came with can be brought back; one that was changed is never touched.
        gone.length ? button("btn", gone.length === 1 ? `Add ${starter.TEMPLATES[gone[0]].name} back` : "Add the starter agents that are missing", () => { const added = starter.addMissing(); toast(added === 1 ? "Added 1 starter agent." : `Added ${added} starter agents.`); }) : null,
        button("btn danger-quiet", "Delete everything", async () => {
          if (await confirm({ title: "Delete the whole workspace?", text: "Every Space, agent, task and resource here is deleted. This can't be undone.", yes: "Delete everything", danger: true })) { app().select(null); store.reset(); app().go("home"); }
        })));
    return [window.noir.writing.section(set), window.noir.handing.section(set), school, work, stay, workspace].filter(Boolean);
  }

  function render(route) {
    const [name, id] = route.split("/");
    // A review may name the version to open on: review/<task>/<version>.
    const version = route.split("/")[2] || "";
    return ({ operations: () => window.noir.ops.page(), home, agents, spaces, space: () => space(id), review: () => window.noir.review.page(id, version), workflows, activity, connections: () => window.noir.connections.page(), skills: () => window.noir.skills.page(), writing: () => window.noir.writing.page(), coursework: () => window.noir.coursework.page(), settings }[name] || home)().filter(Boolean);
  }

  // Every run there has been, from wherever a few of them are shown.
  const runs = () => { shown = "run"; app().go("activity"); };

  return { render, runs };
})();
