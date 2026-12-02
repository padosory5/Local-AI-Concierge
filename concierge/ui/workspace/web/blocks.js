"use strict";

// Blocks: the one way an agent, a task, a resource or an output is drawn, wherever it
// appears. A block can be selected (which opens it in the panel at the right), picked up,
// and, inside a Space, dropped onto. What a drop would do is decided here, in one place,
// and it only ever ties things together: assigning is not starting.
window.noir = window.noir || {};
window.noir.blocks = (() => {
  const store = window.noir.store;
  const { el, button, icon, status, avatar, resourceIcon, count, draggable, droppable, confirm, menu, toast } = window.noir.kit;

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

  const told = (agent) => `${store.MODELS[agent.model].label} · ${store.EXECUTION[agent.execution].label}`;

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
    const node = button("block-line try", [icon("plus", 14), el("span", "", `Try: ${idea.title}`)], () => window.noir.forms.task(null, { space: where, title: idea.title, agent: agent.id, bring: idea.bring }), "Make this a task for it");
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
          task, tags, el("div", "block-meta", told(one)), controls);
      } else {
        node.append(el("div", "block-top", avatar(one, "md"), words, status("agent", state)), task, tags);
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
      node.append(el("span", "block-name", one.title), owner, status("task", one.status));
    } else {
      node.append(el("div", "block-top", el("div", "block-words", el("div", "block-name", one.title), one.description ? el("div", "block-sub", one.description) : null), status("task", one.status)));
      const files = store.attached(one.id);
      if (mode === "expanded" && files.length) node.append(el("div", "tags", ...files.map((file) => el("span", "tag", resourceIcon(file.kind), file.name))));
      node.append(el("div", "block-foot", owner, el("span", "spring"), priority, mode === "standard" && files.length ? el("span", "block-meta", count(files.length, "resource", "resources")) : null));
      // A task that can be started, is running, or is waiting on the user shows that on its face.
      const row = (mode === "expanded" || one.status !== "created") && startRow(one);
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

  function startRow(one, inside = false) {
    // Starting is its own step. While a task runs this says what it is doing right now,
    // in the engine's own words; otherwise it says what can be done next, or why not.
    const run = store.runOf(one.id);
    if (run) {
      const last = run.steps[run.steps.length - 1];
      const words = run.state === "asking" ? "Needs your yes" : last ? last.text : "Starting";
      return el("div", "block-actions", el("span", `live ${run.state}`, words), el("span", "spring"), button("btn small", "Stop", () => store.stopRun(run.id)));
    }
    if (one.status === "completed" || one.status === "cancelled") return null;
    if (one.status === "review") return inside ? null : el("div", "block-actions", button("btn small primary", "Review", () => window.noir.app.select("task", one.id)), el("span", "block-meta", "Ready for your review"));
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
    const node = el("div", "block output", el("div", "block-top", el("span", "block-icon", icon("output")), el("div", "block-words", el("div", "block-name", one.name), el("div", "block-sub", one.text))),
      el("div", "block-foot", who ? el("span", "owner", avatar(who, "sm"), who.name) : el("span", "owner", one.by), el("span", "spring"), el("span", `status ${tone}`, words)));
    selectable(node, "artifact", one.id);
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

  return { agent, task, resource, output, spaceCard, spacePlace, more, give, startRow, told, can };
})();
