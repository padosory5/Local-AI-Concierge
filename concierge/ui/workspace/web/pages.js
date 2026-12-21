"use strict";

// The screens. Home answers "what is happening with my agents right now"; a Space is
// where agents, tasks, resources and outputs are laid out side by side; the rest are
// lists. Each is drawn from the store and holds nothing of its own.
window.noir = window.noir || {};
window.noir.pages = (() => {
  const store = window.noir.store;
  const { el, button, icon, status, avatar, input, time, day, ago, count, menu, droppable, draggable, confirm, toast } = window.noir.kit;
  const blocks = window.noir.blocks;
  const forms = window.noir.forms;
  const inspector = window.noir.inspector;
  const guide = window.noir.guide;
  const starter = window.noir.starter;
  const app = () => window.noir.app;

  // Said on Home whenever a task can't be started, with the engine's own reason.
  function notRunning() {
    const runtime = store.runtime();
    return runtime.connected ? null : el("p", "notice", icon("warn", 14), `Tasks can't be started right now. ${runtime.why}`);
  }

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

  function workingNow() {
    // What agents are doing this minute, on Home: there only while something is really running.
    const runs = store.all("executions").filter((run) => !run.ended && !run.approval);
    if (!runs.length) return null;
    return el("div", "panel", el("div", "panel-head", el("h2", "", "Working now"), el("span", "badge", String(runs.length))), ...runs.map((run) => {
      const who = store.agent(run.agent);
      const what = store.task(run.task);
      const view = window.noir.reading.trail(run);
      const node = el("div", "row link attention", who ? avatar(who, "sm") : icon("task"), el("div", "row-two", el("span", "row-words", what ? what.title : "A task"),
        el("span", "row-why", `${who ? who.name : "An agent"}${view.step ? ` \u00b7 stage ${view.step.at} of ${view.step.of}` : ""}`)), blocks.trail(run, "line"),
        view.since ? window.noir.kit.since(view.since) : null, button("btn small", "Stop", () => store.stopRun(run.id)));
      node.tabIndex = 0;
      node.addEventListener("click", (event) => { if (!event.target.closest("button") && what) open({ type: "task", id: what.id, space: what.space }); });
      return node;
    }));
  }

  function attentionRow(item) {
    // What is waiting on the user, with the way to deal with it right there: a question
    // has its two answers, a finished result its Review.
    const who = item.agent && store.agent(item.agent);
    const lead = who ? avatar(who, "sm") : icon(item.kind === "failed" ? "warn" : "task");
    // An answer that ran out of room is tried again from here, as it was; with a note it is asked on its task.
    const again = async () => { const answer = await store.startTask(item.id); if (!answer.ok && answer.why) toast(answer.why); };
    const acts = item.kind === "asking" ? [button("btn small", item.approval.no, () => store.answerRun(item.run, false)), button("btn small primary", item.approval.yes, () => store.answerRun(item.run, true))]
      : item.kind === "review" ? [button("btn small primary", "Review", () => app().review(item.id))]
      : item.kind === "incomplete" ? [button("btn small", "Try again", again, store.canStart(item.id).ok ? "Start it again, as it was" : store.canStart(item.id).why)] : [];
    if (item.kind === "incomplete" && !store.canStart(item.id).ok) acts[0].disabled = true;
    const node = el("div", `row link attention ${item.kind}`, lead, el("div", "row-two", el("span", "row-words", item.title),
      el("span", "row-why", item.kind === "asking" ? `${who ? who.name : "It"} asks: ${item.why}` : who ? `${who.name} \u00b7 ${item.why}` : item.why)), ...acts);
    node.tabIndex = 0;
    node.addEventListener("click", (event) => { if (!event.target.closest("button")) (item.kind === "review" ? app().review(item.id) : open(item)); });
    return node;
  }

  function home() {
    const s = store.stats();
    const spaces = store.all("spaces");
    const waiting = store.attention();
    const recent = store.events().slice(0, 7);
    const stat = (label, value, under) => el("div", "stat", el("div", "stat-label", label), el("div", "stat-value", String(value)), el("div", "stat-under", under));
    // The sample workspace of an earlier version, where there still is one.
    const sample = store.hasSample() ? el("div", "banner", el("span", "", "This is sample data, so there is something to look at. Nothing in it has run."), button("btn small", "Clear sample data", async () => {
      if (await confirm({ title: "Clear the sample data?", text: "The sample Spaces, agents, tasks and resources go. Anything you made yourself stays.", yes: "Clear" })) store.clearSample();
    })) : null;
    return [
      head("Home", day(Date.now()), primary("New Space", () => forms.space())),
      guide.card(),
      sample,
      el("div", "stats", stat("Agents", s.agents, "in your workspace"), stat("Working now", s.working, "running a task"), stat("Pending tasks", s.pending, "not started"),
        stat("Completed", s.completed, s.review ? `approved \u00b7 ${count(s.review, "result waits", "results wait")} for your review` : "approved by you")),
      notRunning(),
      window.noir.connections.duePanel(),  // what the connected places say is due
      workingNow(),
      el("h2", "section-title", "My Spaces"),
      el("div", "cards", ...spaces.map(blocks.spaceCard), newCard("New Space", () => forms.space())),
      el("div", "two",
        el("div", "panel", el("div", "panel-head", el("h2", "", "Needs attention"), waiting.length ? el("span", "badge wait", String(waiting.length)) : null),
          ...(waiting.length ? waiting.slice(0, 6).map(attentionRow) : [empty("Nothing needs you.")]),
          waiting.length > 6 ? el("p", "panel-more", `and ${waiting.length - 6} more`) : null),
        el("div", "panel", el("div", "panel-head", el("h2", "", "Recent activity"), recent.length ? button("btn-link", "See all", () => app().go("activity")) : null),
          ...(recent.length ? recent.map(eventRow) : [empty("Nothing yet. What you set up, and what agents do, is listed here.")]))),
    ];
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
      head("Agents", "Drag an agent onto a Space in the sidebar to add it there.", modeSwitch(mode, (next) => store.setPref("agentsMode", next)), primary("New agent", () => forms.agent())),
      all.length > 4 ? find : null, grid,
    ];
  }

  // ------------------------------------------------------------ spaces

  function spaces() {
    const all = store.all("spaces");
    return [
      head("Spaces", "A Space is one project or goal: its agents, its tasks, what they work from and what they produce.", primary("New Space", () => forms.space())),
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
    if (!one) return [head("Spaces"), empty("That Space is gone.", button("btn small", "All Spaces", () => app().go("spaces")))];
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
      return [head("Activity", "Every run, newest first. Unfold one to see what it did.", activityFilter()),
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
      head("Activity", "What agents did and what was set up, newest first.", activityFilter()),
      ...(events.length ? [...days].map(([key, list]) => el("div", "panel", el("div", "panel-head", el("h2", "", key), el("span", "badge", String(list.length))), ...list.map(eventRow))) : [el("div", "panel", empty("Nothing here yet."))]),
    ];
  }

  function settings() {
    const fact = (label, value) => el("div", "fact", el("span", "fact-label", label), el("span", "fact-value", value));
    const kept = store.isKept();
    return [
      head("Settings"),
      el("div", "panel settings", el("div", "panel-head", el("h2", "", "Your workspace")),
        fact("Kept", kept ? "On this computer, in Noir's own folder. Nothing leaves it." : store.inApp() ? "This is a practice run: nothing is kept when the window closes." : "Not running inside the app, so nothing is kept."),
        fact("In it", `${count(store.all("spaces").length, "Space", "Spaces")}, ${count(store.all("agents").length, "agent", "agents")}, ${count(store.all("tasks").length, "task", "tasks")}, ${count(store.all("resources").length, "resource", "resources")}`),
        el("div", "settings-actions",
          store.hasSample() ? button("btn", "Clear sample data", () => store.clearSample()) : null,
          button("btn danger-quiet", "Delete everything", async () => {
            if (await confirm({ title: "Delete the whole workspace?", text: "Every Space, agent, task and resource here is deleted. This can't be undone.", yes: "Delete everything", danger: true })) { app().select(null); store.reset(); app().go("home"); }
          }))),
      startersPanel(fact),
      runtimePanel(fact),
      el("div", "panel settings", el("div", "panel-head", el("h2", "", "Keys")),
        fact("Ctrl K", "Search, or run a command"), fact("Esc", "Close what is open"), fact("Enter", "Open the selected block")),
    ];
  }

  function startersPanel(fact) {
    // The agents a new workspace is given. They are the user's once made: nothing here
    // brings one back or shows the introduction again unless it is asked for.
    const gone = starter.missing();
    const here = starter.ORDER.filter((key) => !gone.includes(key)).map((key) => starter.agentOf(key).name);
    return el("div", "panel settings", el("div", "panel-head", el("h2", "", "Starter agents")),
      fact("Here", here.length ? here.join(", ") : "None"),
      gone.length ? fact("Not here", gone.map((key) => starter.TEMPLATES[key].name).join(", ")) : null,
      el("p", "part-quiet", "Writer works on text, Research Analyst answers from a folder of documents, and Web Scout looks things up on the web after asking. They are ordinary agents: rename, change or delete them as you like."),
      el("div", "settings-actions",
        button("btn", "Show the introduction again", () => { starter.restart(); app().go("home"); }),
        gone.length ? button("btn", gone.length === 1 ? `Add ${starter.TEMPLATES[gone[0]].name} back` : "Add the starter agents that are missing", () => { const added = starter.addMissing(); toast(added === 1 ? "Added 1 starter agent." : `Added ${added} starter agents.`); }) : null));
  }

  function runtimePanel(fact) {
    const runtime = store.runtime();
    return el("div", "panel settings", el("div", "panel-head", el("h2", "", "Agent runtime"), el("span", `status ${runtime.connected ? "go" : "off"}`, runtime.connected ? "Connected" : "Not connected")),
      runtime.connected ? fact("Model", `${runtime.model}, on this computer`) : fact("Why", runtime.why),
      el("p", "part-quiet", "A started task is done by Noir's engine with the built-in model, unless its agent is set to run on a plan (Connections), which then writes the answer. Today it can work on text, answer from a folder's documents, and look something up on the web (after a yes). Sorting files and working on highlights can't be started from a task yet."),
      el("div", "settings-actions", button("btn", "Check again", async () => { const now = await store.checkRuntime(); toast(now.connected ? "Connected." : now.why); })));
  }

  function render(route) {
    const [name, id] = route.split("/");
    // A review may name the version to open on: review/<task>/<version>.
    const version = route.split("/")[2] || "";
    return ({ operations: () => window.noir.ops.page(), home, agents, spaces, space: () => space(id), review: () => window.noir.review.page(id, version), workflows, activity, connections: () => window.noir.connections.page(), skills: () => window.noir.skills.page(), settings }[name] || home)().filter(Boolean);
  }

  // Every run there has been, from wherever a few of them are shown.
  const runs = () => { shown = "run"; app().go("activity"); };

  return { render, runs };
})();
