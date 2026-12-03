"use strict";

// Blocks: the one way an agent, a task, a resource or an output is drawn, wherever it
// appears. A block can be selected (which opens it in the panel at the right), picked up,
// and, inside a Space, dropped onto. What a drop would do is decided here, in one place,
// and it only ever ties things together: assigning is not starting.
window.noir = window.noir || {};
window.noir.blocks = (() => {
  const store = window.noir.store;
  const { el, button, icon, status, avatar, resourceIcon, count, seconds, since, draggable, droppable, confirm, menu, toast } = window.noir.kit;
  const reading = window.noir.reading;

  function selectable(node, type, id) {
    node.dataset.type = type;
    node.dataset.id = id;
    node.tabIndex = 0;
    node.setAttribute("role", "button");
    const pick = () => window.noir.app.select(type, id);
    node.addEventListener("click", (event) => { if (!event.target.closest("button, a, select, input, textarea")) pick(); });
    node.addEventListener("keydown", (event) => {
      if ((event.key === "Enter" || event.key === " ") && event.target === node) { event.preventDefault(); pick(); }
    });
    const chosen = window.noir.app.selected();
    if (chosen && chosen.type === type && chosen.id === id) node.classList.add("selected");
    return node;
  }

  const runsOn = (agent) => `${store.MODELS[agent.model].label} · ${store.EXECUTION[agent.execution].label}`;

  function can(agent) {
    // What it can do, in a word each. One that can't be used for a task yet says so and is shown faint.
    return agent.capabilities.map((key) => {
      const one = store.CAPABILITIES[key];
      const node = el("span", `tag${one.works ? "" : " off"}`, one.short);
      node.title = one.works ? one.label : `${one.label}: not available for tasks yet`;
      return node;
    });
  }

  function tryLine(agent, space) {
    // An agent with nothing to do offers one thing to try. Pressing it opens the task form filled in; nothing starts.
    const idea = window.noir.starter.suggestion(agent);
    if (!idea) return null;
    const where = space || (store.spacesOf(agent.id)[0] || {}).id || "";
    const node = button("block-line try", [icon("plus", 14), el("span", "", `Try: ${idea.title}`)], () => window.noir.brief.open({ space: where, text: idea.title, agent: agent.id }), "Give it this as a task");
    return node;
  }

  function agent(one, { mode = "standard", space = "" } = {}) {
    const state = store.agentStatus(one);
    const doing = store.currentTask(one.id, space);
    const node = el("div", `block agent ${mode}`);
    if (mode === "compact") {
      node.append(avatar(one, "sm"), el("span", "block-name", one.name), status("agent", state));
    } else {
      const words = el("div", "block-words", el("div", "block-name", one.name), el("div", "block-sub", one.role || "No description yet"));
      const task = doing ? el("div", "block-line", icon("task", 14), el("span", "", doing.title)) : tryLine(one, space) || el("div", "block-line quiet", icon("task", 14), el("span", "", "No task"));
      const tags = one.capabilities.length ? el("div", "tags", ...can(one)) : null;
      if (mode === "expanded") {
        const controls = el("div", "block-actions",
          button("btn small", [icon(one.paused ? "play" : "pause", 14), one.paused ? "Resume" : "Pause"], () => store.pause(one.id, !one.paused)),
          button("btn small", [icon("edit", 14), "Edit"], () => window.noir.forms.agent(one)));
        node.append(el("div", "block-top", avatar(one, "lg"), el("div", "block-words", el("div", "block-name", one.name), el("div", "block-sub", one.role || "No description yet"), status("agent", state))),
          ...[task, working(one, space), tags, el("div", "block-meta", runsOn(one)), controls].filter(Boolean));  // a part that isn't there is left out, not written as a word
      } else {
        node.append(el("div", "block-top", avatar(one, "md"), words, status("agent", state)), ...[task, working(one, space), tags].filter(Boolean));
      }
    }
    selectable(node, "agent", one.id);
    draggable(node, () => ({ type: "agent", id: one.id, from: space, label: one.name }));
    if (space) droppable(node, {
      edges: true,
      offer(what, zone) {
        if (what.type === "resource" && zone === "onto") {
          if (what.space !== space) return null;
          return store.access(space, one.id).some((held) => held.id === what.id) ? { blocked: true, says: `${one.name} can already use ${what.label}` } : { says: `Give ${one.name} access to ${what.label}` };
        }
        if (what.type === "agent" && what.id !== one.id && what.from === space) {
          return zone === "onto" ? { says: `Set up ${what.label} and ${one.name} to work together` } : { says: "Move here" };
        }
        return null;
      },
      take(what, zone) {
        if (what.type === "resource") store.grant(what.id, one.id);
        else if (zone === "onto") window.noir.forms.collaborate(space, store.agent(what.id), one);
        else store.moveBlock(space, "agents", what.id, zone === "before" ? one.id : after(store.members(space), one.id));
      },
    });
    return node;
  }

  function after(items, id) {
    // The thing that comes after this one, to put something in front of; nothing means "at the end".
    const next = items[items.findIndex((item) => item.id === id) + 1];
    return next ? next.id : "";
  }

  async function give(task, who) {
    // Onto a task: this assigns, and nothing more. A task someone else has is asked about first.
    const before = store.assignee(task.id);
    if (before && !(await confirm({ title: "Reassign this task?", text: `“${task.title}” is assigned to ${before.name}. Give it to ${who.name} instead?`, yes: "Reassign" }))) return;
    const result = store.assign(task.id, who.id);
    if (!result.ok && result.why) toast(result.why);
  }

  function task(one, { mode = "standard" } = {}) {
    const who = store.assignee(one.id);
    const node = el("div", `block task ${mode} ${one.status}`);
    const owner = who ? el("span", "owner", avatar(who, "sm"), who.name) : el("span", "owner none", "Unassigned");
    const priority = one.priority !== "normal" ? el("span", `tag ${one.priority}`, store.PRIORITIES[one.priority]) : null;
    if (mode === "compact") {
      node.append(el("span", "block-name", one.title), owner, status("task", store.taskState(one)));
    } else {
      node.append(el("div", "block-top", el("div", "block-words", el("div", "block-name", one.title), one.description ? el("div", "block-sub", one.description) : null), status("task", store.taskState(one))));
      const files = store.attached(one.id);
      if (mode === "expanded" && files.length) node.append(el("div", "tags", ...files.map((file) => el("span", "tag", resourceIcon(file.kind), file.name))));
      node.append(el("div", "block-foot", owner, el("span", "spring"), priority, mode === "standard" && files.length ? el("span", "block-meta", count(files.length, "resource", "resources")) : null));
      // A task that can be started, is running, or is waiting on the user shows that on its face.
      const row = (mode === "expanded" || one.status !== "created") && startRow(one);
      if (store.taskState(one) === "asking") node.classList.add("asking");
      if (row) node.append(row);
    }
    selectable(node, "task", one.id);
    draggable(node, () => ({ type: "task", id: one.id, space: one.space, label: one.title }));
    droppable(node, {
      edges: true,
      offer(what, zone) {
        if (what.type === "agent" && zone === "onto") {
          if (!store.open(one)) return { blocked: true, says: `This task is ${store.TASK_STATUS[one.status].toLowerCase()}` };
          if (!store.membership(one.space, what.id)) return { blocked: true, says: `${what.label} is not in this Space` };
          if (who && who.id === what.id) return { blocked: true, says: `Already assigned to ${what.label}` };
          return { says: who ? `Reassign from ${who.name} to ${what.label}` : `Assign ${what.label} to this task` };
        }
        if (what.type === "resource" && zone === "onto") {
          if (what.space !== one.space) return null;
          return store.attached(one.id).some((held) => held.id === what.id) ? { blocked: true, says: `${what.label} is already attached` } : { says: `Attach ${what.label} to this task` };
        }
        if (what.type === "task" && what.id !== one.id && what.space === one.space && zone !== "onto") return { says: "Move here" };
        return null;
      },
      take(what, zone) {
        if (what.type === "agent") give(one, store.agent(what.id));
        else if (what.type === "resource") store.attach(what.id, one.id);
        else store.moveBlock(one.space, "tasks", what.id, zone === "before" ? one.id : after(store.tasksIn(one.space), one.id));
      },
    });
    return node;
  }

  function told(detail) {
    // What a step read or found, as the engine listed it.
    if (!detail) return null;
    const more = detail.more ? el("span", "found-more", `and ${detail.more} more`) : null;
    if (detail.kind === "read") return el("div", "found", ...detail.items.map((one) => el("span", "", `${count(one.words, "word", "words")}`)));
    if (detail.kind === "files") return el("div", "found files", ...detail.items.map((name) => el("span", "tag", icon("file", 12), name)), more);
    if (detail.kind === "passages") return el("div", "found list", ...detail.items.map((one) => el("div", "found-row", el("b", "", one.file), el("span", "", one.text))));
    const site = (address) => { try { return new URL(address).hostname.replace(/^www\./, ""); } catch (error) { return address; } };
    if (detail.kind === "results") {
      return el("div", "found list", ...detail.items.map((one) => el("div", "found-row", el("b", "", one.title), el("span", "", site(one.address)))), more);
    }
    if (detail.kind === "pages") {
      // Each page as it went, in the engine's words: read, with its own date and how much was noted, or why it was not opened.
      return el("div", "found list", ...detail.items.map((one) => el("div", `found-row${one.read ? "" : " unread"}`, el("b", "", one.title), el("span", "", `${site(one.address)} · ${one.went}`))), more);
    }
    if (detail.kind === "sent") return el("div", "found", el("span", "", `Sent to the search engine: \u201c${detail.note}\u201d`));
    return null;  // which model wrote it is said once, under the trail
  }

  function trail(run, mode = "short") {
    // What a run has done, is doing and has still to do, drawn the same wherever a run is
    // shown. "line" is the one thing it is at; "short" is its stages; "full" adds what each
    // step read and found. Only what the engine told is marked as done or under way.
    const view = reading.trail(run);
    if (mode === "line") return el("span", `live ${run.approval ? "asking" : run.state}`, view.now);
    const rows = view.rows.map((row) => {
      const time = row.since ? since(row.since) : row.seconds !== null && row.seconds >= 0.1 ? el("span", "", seconds(row.seconds)) : null;  // a stage over in an instant has no time worth saying
      const lines = row.lines.filter((line) => mode === "full" ? line.text !== row.label || line.detail : false);
      // In the short trail a stage under way says the one thing it is doing now.
      const doing = mode === "short" && (row.state === "now" || row.state === "asking") && row.lines.length && row.lines[row.lines.length - 1].text !== row.label ? row.lines[row.lines.length - 1].text : "";
      return el("div", `trail-row ${row.state}`, el("span", "trail-mark"), el("div", "trail-words", el("span", "trail-label", row.label), doing ? el("span", "trail-doing", doing) : null,
        ...lines.map((line) => el("div", "trail-line", line.text !== row.label ? el("span", "", line.text) : null, told(line.detail)))), el("span", "trail-time", time));
    });
    return el("div", `trail ${mode}`, ...(rows.length ? rows : [el("div", "trail-row now", el("span", "trail-mark"), el("div", "trail-words", el("span", "trail-label", "Starting")), el("span", "trail-time"))]));
  }

  function working(agent, space) {
    // On an agent that is really at work: the one thing it is doing now, and for how long.
    const run = store.runsBy(agent.id).find((one) => !one.ended && (!space || one.space === space));
    if (!run) return null;
    const view = reading.trail(run);
    return el("div", "block-line doing", trail(run, "line"), el("span", "spring"), view.since && !run.approval ? since(view.since) : null);
  }

  function question(run) {
    // The engine's own question, with its own two answers, wherever the task is drawn.
    const ask = run.approval;
    return el("div", "approval", el("b", "", ask.text), el("p", "", ask.detail),
      el("div", "row-actions", button("btn small", ask.no, () => store.answerRun(run.id, false)), button("btn small primary", ask.yes, () => store.answerRun(run.id, true))));
  }

  function startRow(one, inside = false) {
    // Starting is its own step. While a task runs this says what it is doing right now,
    // in the engine's own words; a question is asked here, where the task is; otherwise
    // it says what can be done next, or why not.
    const run = store.runOf(one.id);
    if (run && run.approval) return inside ? el("div", "block-actions", el("span", "live asking", "Waiting for your answer, below")) : question(run);
    if (run) {
      const stop = run.state === "stopping" ? null : button("btn small", "Stop", () => store.stopRun(run.id));
      if (inside) return el("div", "block-actions", trail(run, "line"), el("span", "spring"), stop);
      // On the task itself: its stages as the engine reports them, the words as they are written, and how long it has been at it.
      const view = reading.trail(run);
      return el("div", "block-run", trail(run, "short"), run.text ? el("div", "draft live-draft", run.text) : null,
        el("div", "block-actions", view.since ? el("span", "block-meta", "Working for ", since(view.since)) : null, el("span", "spring"), stop));
    }
    if (one.status === "completed" || one.status === "cancelled") return store.artifactsOf(one.id).length && !inside ? el("div", "block-actions", button("btn small", "Read the result", () => window.noir.app.review(one.id))) : null;
    if (one.status === "review") return el("div", "block-actions", button("btn small primary", "Review", () => window.noir.app.review(one.id)), el("span", "block-meta", "Ready for your review"));
    const verdict = store.canStart(one.id);
    const start = button("btn small", [icon("play", 14), one.status === "failed" ? "Try again" : "Start"], async () => {
      const result = await store.startTask(one.id);
      if (!result.ok && result.why) toast(result.why);
    }, verdict.ok ? "Start this task" : verdict.why);
    start.disabled = !verdict.ok;
    return el("div", "block-actions", start, verdict.ok ? null : el("span", "block-meta", verdict.why));
  }

  function resource(one, { mode = "standard" } = {}) {
    const users = store.allowed(one.id);
    const node = el("div", `block resource ${mode}`);
    const where = one.shipped ? "Made-up documents that come with Noir" : one.where;
    const head = el("div", "block-top", el("span", "block-icon", resourceIcon(one.kind)), el("div", "block-words", el("div", "block-name", one.name), mode !== "compact" && where ? el("div", `block-sub${one.shipped ? "" : " mono"}`, where) : null));
    node.append(head);
    if (mode !== "compact") node.append(el("div", "block-foot", el("span", "tag", store.RESOURCE_KINDS[one.kind]), one.sample ? el("span", "tag", "Sample") : null, el("span", "spring"), el("span", "block-meta", users.length ? `${count(users.length, "agent", "agents")} can use it` : "No agent can use it yet")));
    selectable(node, "resource", one.id);
    draggable(node, () => ({ type: "resource", id: one.id, space: one.space, label: one.name }));
    droppable(node, {
      edges: true,
      offer: (what, zone) => (what.type === "resource" && what.id !== one.id && what.space === one.space && zone !== "onto" ? { says: "Move here" } : null),
      take: (what, zone) => store.moveBlock(one.space, "resources", what.id, zone === "before" ? one.id : after(store.resourcesIn(one.space), one.id)),
    });
    return node;
  }

  function output(one) {
    // What an agent produced: its first lines, who wrote it, and whether the user has approved it.
    const who = store.agent(one.agent);
    const [words, tone] = { review: ["To review", "wait"], approved: ["Approved", "done"] }[one.state] || ["Earlier", "off"];
    const node = el("div", "block output", el("div", "block-top", el("span", "block-icon", icon("output")), el("div", "block-words", el("div", "block-name", one.name), el("div", "block-sub", window.noir.reading.lead(one.text)))),
      el("div", "block-foot", who ? el("span", "owner", avatar(who, "sm"), who.name) : el("span", "owner", one.by), el("span", "spring"), el("span", `status ${tone}`, words)));
    // A result is read on the review page, with its task; one whose task is gone opens in the panel.
    if (!store.task(one.task)) return selectable(node, "artifact", one.id);
    node.tabIndex = 0;
    node.setAttribute("role", "button");
    node.addEventListener("click", () => window.noir.app.review(one.task));
    node.addEventListener("keydown", (event) => { if (event.key === "Enter" || event.key === " ") { event.preventDefault(); window.noir.app.review(one.task); } });
    return node;
  }

  function spaceCard(one) {
    const members = store.members(one.id);
    const tasks = store.tasksIn(one.id).filter(store.active);
    const dot = el("span", "space-dot");
    dot.style.background = one.colour;
    const faces = el("div", "faces", ...members.slice(0, 5).map((member) => avatar(member, "sm")), members.length > 5 ? el("span", "more-faces", `+${members.length - 5}`) : null);
    const node = button("space-card", [
      el("div", "space-card-top", dot, el("span", "block-name", one.name), one.sample ? el("span", "tag", "Sample") : null),
      el("div", "block-sub", one.description || "No description yet"),
      el("div", "space-card-foot", members.length ? faces : el("span", "block-meta", "No agents yet"), el("span", "spring"), el("span", "block-meta", `${count(members.length, "agent", "agents")} · ${count(tasks.length, "task", "tasks")}`)),
    ], () => window.noir.app.go(`space/${one.id}`));
    droppable(node, spacePlace(one));
    return node;
  }

  function spacePlace(one) {
    // A Space, wherever it is drawn, takes an agent: that adds it there, and nothing else.
    return {
      offer(what) {
        if (what.type !== "agent") return null;
        return store.membership(one.id, what.id) ? { blocked: true, says: `${what.label} is already in ${one.name}` } : { says: `Add ${what.label} to ${one.name}` };
      },
      take(what) {
        if (store.addToSpace(what.id, one.id)) toast(`${what.label} is now in ${one.name}. It starts with access to nothing there.`);
      },
    };
  }

  function more(items) {
    const node = button("icon-btn", icon("more"), (event) => { event.stopPropagation(); menu(node, items()); }, "More");
    return node;
  }

  return { agent, task, resource, output, spaceCard, spacePlace, more, give, startRow, question, trail, told: runsOn, can };
})();
