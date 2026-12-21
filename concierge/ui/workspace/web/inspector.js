"use strict";

// The inspector: one panel at the right for whatever is selected, so looking closely at
// a thing never takes the user away from where they were. It draws an agent, a task, a
// resource, a Space or a workflow from the same few pieces. Pinned, it stays open and
// follows the selection; unpinned, it closes when nothing is selected.
window.noir = window.noir || {};
window.noir.inspector = (() => {
  const store = window.noir.store;
  const { el, button, icon, status, avatar, resourceIcon, select, input, time, day, ago, count, confirm, toast } = window.noir.kit;
  const blocks = window.noir.blocks;
  const forms = window.noir.forms;
  const app = () => window.noir.app;

  const part = (title, ...children) => el("section", "part", el("h3", "part-title", title), ...children);
  const quiet = (text) => el("p", "part-quiet", text);
  const fact = (label, value) => el("div", "fact", el("span", "fact-label", label), el("span", "fact-value", value));

  function row(lead, words, action) {
    return el("div", "row", lead, el("span", "row-words", words), action || null);
  }

  function link(type, id, lead, words, action) {
    const node = row(lead, words, action);
    node.classList.add("link");
    node.tabIndex = 0;
    node.addEventListener("click", (event) => { if (!event.target.closest("button")) app().select(type, id); });
    return node;
  }

  const x = (title, run) => button("icon-btn", icon("close", 14), (event) => { event.stopPropagation(); run(); }, title);

  function sources(list) {
    return list.map((source) => el("div", "source", el("b", "", source.quote || source.path), source.quote ? el("span", "", `  ${source.path}`) : null));
  }

  function runPart(run) {
    // One run, as the engine told it: each step with its time, a question if one is
    // waiting, and the answer's words as they are written.
    const going = !run.ended;
    const ask = run.approval && el("div", "approval", el("b", "", run.approval.text), el("p", "", run.approval.detail),
      el("div", "row-actions", button("btn small", run.approval.no, () => store.answerRun(run.id, false)), button("btn small primary", run.approval.yes, () => store.answerRun(run.id, true))));
    // How it ended, in the engine's words: an answer that ran out of room says why, with its counts.
    const end = { failed: run.error, stopped: run.error || "Stopped before it finished.", incomplete: run.why || "It ran out of room before it was done." }[run.state];
    // Where it was written: on this computer, or at a company through a plan, as the engine said with the run.
    const how = run.seconds ? quiet(`${run.model || "The model"} \u00b7 ${run.seconds} s \u00b7 ${run.plan ? `through ${run.plan.plan}` : "on this computer"}`) : null;
    return part(going ? "This run" : "Last run", blocks.trail(run, "full"), ask, going && run.text ? el("div", "draft", run.text) : null,
      end ? el("p", `part-quiet${run.state === "failed" ? " bad" : ""}`, end) : null, how, run.note ? quiet(`You had said: ${run.note}`) : null);
  }

  function record(run) {
    // One run from before, folded: when it was, how it ended and how long it took; opened, its whole trail.
    const word = RECORD[run.state] || "Running";
    const node = el("details", "run-record", el("summary", "", el("span", `status ${TONE[run.state] || "done"}`, word),
      el("span", "block-meta", `${day(run.started)}, ${time(run.started)}${run.seconds ? ` \u00b7 ${run.seconds} s` : ""}`)),
      blocks.trail(run, "full"), run.note ? quiet(`You had said: ${run.note}`) : null, run.error ? quiet(run.error) : null);
    node.addEventListener("toggle", () => { if (node.open) opened.add(run.id); else opened.delete(run.id); });
    node.open = opened.has(run.id);
    return node;
  }
  const opened = new Set();  // the records the user has unfolded, so drawing the panel again doesn't fold them
  // How a run ended, in a word and a colour. An incomplete one is neither done nor trouble: it has a tone of its own.
  const RECORD = { review: "Finished", done: "Approved", failed: "Failed", stopped: "Stopped", incomplete: "Incomplete" };
  const TONE = { failed: "bad", stopped: "off", incomplete: "wait" };

  function outputPart(one, result) {
    // The panel shows that there is a result and how it begins; reading it and deciding
    // about it is the review page's, where there is room. Its buttons come first, so they are never under the text.
    // The result is the version the task waits on, with Approve on it; else the approved one; else the newest, which
    // nothing decides on: an incomplete version is read, and tried again from the task, never approved.
    const review = result === store.inReview(one.id);
    const versions = store.artifactsOf(one.id).length;
    const cut = result.state === "incomplete";
    return part(review ? "Result to review" : cut ? "What it wrote before it ran out of room" : "Result",
      el("div", "row-actions start", button(`btn small${review ? " primary" : ""}`, review ? "Open the review" : cut ? "Read it" : "Read the result", () => app().review(one.id, result.id)),
        review ? button("btn small", "Approve", () => { const done = store.approve(one.id); if (done && !done.ok && done.why) toast(done.why); }) : null,
        versions > 1 ? el("span", "block-meta", `${versions} versions`) : null),
      el("div", "draft short", window.noir.reading.lead(result.text)));
  }

  async function remove(what, name, run, extra = "") {
    if (await confirm({ title: `Delete ${what}?`, text: `${name} will be deleted.${extra ? ` ${extra}` : ""} This can't be undone.`, yes: "Delete", danger: true })) run();
  }

  function agent(one) {
    const state = store.agentStatus(one);
    const spaces = store.spacesOf(one.id);
    const tasks = store.tasksOf(one.id).filter(store.active);
    const elsewhere = store.all("spaces").filter((space) => !store.membership(space.id, one.id));
    const add = select([["", "Add to a Space…"], ...elsewhere.map((space) => [space.id, space.name])], "");
    add.addEventListener("change", () => { if (add.value) store.addToSpace(one.id, add.value); });
    const places = spaces.map((space) => {
      const held = store.access(space.id, one.id);
      const dot = el("span", "space-dot");
      dot.style.background = space.colour;
      return el("div", "group",
        link("space", space.id, dot, space.name, x(`Remove from ${space.name}`, () => leave(one, space))),
        ...(held.length ? held.map((file) => link("resource", file.id, resourceIcon(file.kind), file.name, x("Take this away", () => store.revoke(file.id, one.id)))) : [quiet("Can use nothing here yet. Drop a resource on it in the Space.")]));
    });
    const starter = window.noir.starter;
    const template = starter.TEMPLATES[one.template];
    const idea = starter.suggestion(one);
    const later = one.capabilities.filter((key) => !store.CAPABILITIES[key].works).map((key) => store.CAPABILITIES[key].short);
    const home = spaces[0] ? spaces[0].id : "";
    return {
      label: "Agent", title: one.name,
      head: el("div", "who", avatar(one, "lg"), el("div", "who-words", el("div", "who-name", one.name), el("div", "who-role", one.role || "No description yet"), status("agent", state))),
      body: [
        part("Current task", ...(tasks.length ? tasks.map((task) => link("task", task.id, icon("task"), task.title, status("task", store.taskState(task)))) : [quiet("No task.")]),
          idea && spaces.length ? button("btn small", [icon("plus", 14), `Try: ${idea.title}`], () => window.noir.brief.open({ space: home, text: idea.title, agent: one.id }), "Give it this as a task") : null),
        part("Capabilities", ...(one.capabilities.length ? [el("div", "tags", ...blocks.can(one))] : [quiet("None chosen yet.")]),
          later.length ? quiet(`${later.join(" and ")} can't be used for a task yet.`) : null),
        part("Spaces and what it may use", ...places, elsewhere.length ? add : null, spaces.length ? null : quiet("Not in any Space. An agent only works inside a Space.")),
        part("Configuration", fact("Runs on", store.runsOn(one).label), store.runsOn(one).plan ? fact("Leaves this computer", window.noir.models.leaves(one)) : null, fact("Checks with you", store.EXECUTION[one.execution].label), one.instructions ? fact("Instructions", one.instructions) : null,
          fact("Made from", template ? `The ${template.name} template${one.starter ? ", as a starter agent" : ""}` : "Scratch, by you"), fact("Created", day(one.created))),
        part("History", ...(store.runsBy(one.id).length ? store.runsBy(one.id).slice(0, 6).map((run) => {
          const what = store.task(run.task);
          const words = RECORD[run.state] || "Running";
          return what ? link("task", what.id, icon("task"), what.title, el("span", "fact-label", `${words} \u00b7 ${ago(run.started)}`)) : null;
        }) : [quiet("No runs yet.")])),
      ],
      foot: [
        button("btn", [icon(one.paused ? "play" : "pause", 14), one.paused ? "Resume" : "Pause"], () => store.pause(one.id, !one.paused), one.paused ? "Let it be given work again" : "Stop it being given work"),
        button("btn", [icon("edit", 14), "Edit"], () => forms.agent(one)),
        el("span", "spring"),
        button("btn danger-quiet", "Delete", () => remove("this agent", one.name, () => { app().select(null); store.deleteAgent(one.id); }, tasks.length ? `Its ${count(tasks.length, "task goes", "tasks go")} back to unassigned.` : "")),
      ],
    };
  }

  async function leave(who, space) {
    // Taking an agent out of a Space takes its work there with it, so say so first.
    const tasks = store.tasksOf(who.id).filter((task) => task.space === space.id && store.active(task));
    if (tasks.length && !(await confirm({ title: `Remove ${who.name} from ${space.name}?`, text: `It is assigned to ${count(tasks.length, "task", "tasks")} here, which will go back to unassigned. What it may use in this Space is taken away. ${who.name} itself is kept.`, yes: "Remove" }))) return;
    store.removeFromSpace(who.id, space.id);
    toast(`${who.name} is no longer in ${space.name}.`);
  }

  function task(one) {
    const who = store.assignee(one.id);
    const space = store.space(one.space);
    const members = store.members(one.space);
    const files = store.attached(one.id);
    const free = store.resourcesIn(one.space).filter((file) => !files.includes(file));
    // A task whose run is waiting (for a yes, or its turn) has not got to Running yet, whatever was pressed.
    const state = store.taskState(one);
    const stage = state === one.status ? one.status : "assigned";
    const steps = el("div", "lifecycle", ...store.LIFECYCLE.map((key) => {
      const at = store.LIFECYCLE.indexOf(stage);
      const mine = store.LIFECYCLE.indexOf(key);
      return el("span", `step${at >= 0 && mine < at ? " past" : ""}${key === stage ? " now" : ""}`, store.TASK_STATUS[key]);
    }));
    const give = select([["", "Unassigned"], ...members.map((member) => [member.id, member.name])], who ? who.id : "");
    give.disabled = !store.open(one);
    give.addEventListener("change", () => {
      if (!give.value) return store.unassign(one.id);
      const result = store.assign(one.id, give.value);
      if (!result.ok && result.why) toast(result.why);
    });
    const add = select([["", "Attach a resource…"], ...free.map((file) => [file.id, file.name])], "");
    add.addEventListener("change", () => { if (add.value) store.attach(add.value, one.id); });
    const priority = select(Object.entries(store.PRIORITIES), one.priority);
    priority.addEventListener("change", () => store.updateTask(one.id, { priority: priority.value }));
    const off = store.LIFECYCLE.includes(state) ? null : status("task", state);
    const run = store.runOf(one.id) || store.runsOf(one.id)[0];
    const earlier = store.runsOf(one.id).filter((other) => other !== run);
    const all = store.artifactsOf(one.id);
    const result = store.inReview(one.id) || all.find((version) => version.state === "approved") || all[0];
    return {
      label: "Task", title: one.title,
      head: el("div", "who-words", el("div", "who-name", one.title), one.description ? el("div", "who-role", one.description) : null, off),
      body: [
        part("Status", steps, blocks.startRow(one, true)),
        run ? runPart(run) : null,
        earlier.length ? part("Earlier runs", ...earlier.map(record)) : null,
        result ? outputPart(one, result) : null,
        part("Assigned to", who ? link("agent", who.id, avatar(who, "md"), who.name, status("agent", store.agentStatus(who))) : null, give, members.length ? null : quiet("This Space has no agents yet.")),
        part("Resources", ...files.map((file) => link("resource", file.id, resourceIcon(file.kind), file.name, x("Detach", () => store.detach(file.id, one.id)))), free.length ? add : null, files.length || free.length ? null : quiet("This Space has no resources yet.")),
        part("Details", fact("Space", space ? space.name : ""), el("div", "fact", el("span", "fact-label", "Priority"), priority), fact("Created", `${day(one.created)}, ${time(one.created)}`)),
      ],
      foot: [
        button("btn", [icon("edit", 14), "Edit"], () => forms.task(one)),
        store.active(one) ? button("btn", "Cancel task", () => store.cancelTask(one.id)) : null,
        el("span", "spring"),
        button("btn danger-quiet", "Delete", () => remove("this task", `“${one.title}”`, () => { app().select(null); store.deleteTask(one.id); })),
      ],
    };
  }

  function resource(one) {
    const users = store.allowed(one.id);
    const tasks = store.tasksWith(one.id);
    const space = store.space(one.space);
    const others = store.members(one.space).filter((member) => !users.includes(member));
    const add = select([["", "Give an agent access…"], ...others.map((member) => [member.id, member.name])], "");
    add.addEventListener("change", () => { if (add.value) store.grant(one.id, add.value); });
    return {
      label: "Resource", title: one.name,
      head: el("div", "who", el("span", "block-icon big", resourceIcon(one.kind)), el("div", "who-words", el("div", "who-name", one.name), el("div", "who-role", store.RESOURCE_KINDS[one.kind]))),
      body: [
        part(one.kind === "note" ? "The note" : one.kind === "link" ? "Address" : "Where it is", store.placeOf(one) ? el("div", "where", store.placeOf(one)) : quiet(one.shipped ? "It is found when Noir runs as the app." : "Not set."),
          one.sample ? quiet(one.shipped ? "Made-up documents that come with Noir, for trying things out. Nothing in them is real." : "Sample text that comes with Noir, for trying things out. It is not yours.") : null,
          quiet("Noir keeps where it is. Nothing in it is opened until an agent with access works on a task.")),
        part("Who may use it", ...users.map((member) => link("agent", member.id, avatar(member, "md"), member.name, x("Take this away", () => store.revoke(one.id, member.id)))), others.length ? add : null, users.length ? null : quiet(`No agent yet. Access is given per Space: this one belongs to ${space ? space.name : "its Space"}.`)),
        part("Attached to", ...(tasks.length ? tasks.map((task) => link("task", task.id, icon("task"), task.title, status("task", store.taskState(task)))) : [quiet("No task.")])),
      ],
      foot: [el("span", "spring"), button("btn danger-quiet", "Remove", () => remove("this resource", one.name, () => { app().select(null); store.deleteResource(one.id); }, "The folder or file itself is not touched."))],
    };
  }

  function space(one) {
    const members = store.members(one.id);
    const tasks = store.tasksIn(one.id);
    const dot = el("span", "space-dot big");
    dot.style.background = one.colour;
    return {
      label: "Space", title: one.name,
      head: el("div", "who", dot, el("div", "who-words", el("div", "who-name", one.name), el("div", "who-role", one.description || "No description yet"))),
      body: [
        part("In this Space", fact("Agents", String(members.length)), fact("Tasks", `${tasks.filter(store.active).length} active of ${tasks.length}`), fact("Resources", String(store.resourcesIn(one.id).length)), fact("Outputs", String(store.artifactsIn(one.id).length)), fact("Created", day(one.created))),
        part("Agents", ...(members.length ? members.map((member) => link("agent", member.id, avatar(member, "md"), member.name, status("agent", store.agentStatus(member)))) : [quiet("No agents yet.")])),
        part("Layout", quiet("Sections can be dragged by their title, resized and folded. That is kept for this Space only."), button("btn small", "Put the layout back", () => store.resetLayout(one.id))),
      ],
      foot: [
        button("btn", [icon("edit", 14), "Edit"], () => forms.space(one)),
        el("span", "spring"),
        button("btn danger-quiet", "Delete", () => remove("this Space", one.name, () => { app().select(null); store.deleteSpace(one.id); app().go("spaces"); }, "Its tasks and resources go with it. Its agents are kept.")),
      ],
    };
  }

  function workflow(one) {
    const space = store.space(one.space);
    const steps = one.steps.map((step) => store.agent(step.agent)).filter(Boolean);
    return {
      label: "Workflow", title: one.name,
      head: el("div", "who-words", el("div", "who-name", one.name), el("div", "who-role", one.mode === "review" ? "One does the work, the other checks it." : "One finishes, then the other carries on.")),
      body: [
        part("Steps", ...steps.map((member, at) => link("agent", member.id, avatar(member, "md"), member.name, el("span", "fact-label", at === 0 ? "First" : one.mode === "review" ? "Checks" : "Then")))),
        part("Details", fact("Space", space ? space.name : ""), fact("Created", ago(one.created))),
        part("Runs", quiet("None. A workflow can't run until tasks can.")),
      ],
      foot: [el("span", "spring"), button("btn danger-quiet", "Delete", () => remove("this workflow", one.name, () => { app().select(null); store.deleteWorkflow(one.id); }))],
    };
  }

  function artifact(one) {
    const what = store.task(one.task);
    const who = store.agent(one.agent);
    const copy = button("btn", "Copy", async () => {
      try { await navigator.clipboard.writeText(one.text); toast("Copied."); } catch (error) { toast("It couldn't be copied. Select the text and copy it."); }
    });
    // Incomplete, Cancelled or Kept where a version would otherwise read as waiting for a decision nobody can make.
    const standing = window.noir.reading.word(one);
    return {
      label: "Output", title: one.name,
      head: el("div", "who", el("span", "block-icon big", icon("output")), el("div", "who-words", el("div", "who-name", one.name),
        el("div", "who-role", `${one.by} \u00b7 ${day(one.created)}, ${time(one.created)}`), el("span", `status ${standing.tone}`, standing.words))),
      body: [
        part("Result", el("div", "draft tall drawn", window.noir.review.prose(one.text))),
        one.sources && one.sources.length ? part("Where it came from", ...sources(one.sources)) : null,
        part("From", what ? link("task", what.id, icon("task"), what.title, status("task", store.taskState(what))) : quiet("Its task has been deleted."), who ? link("agent", who.id, avatar(who, "md"), who.name) : quiet(one.by)),
      ],
      foot: [copy, what ? button("btn primary", "Open the review", () => app().review(what.id, one.id)) : null, el("span", "spring"),
        button("btn danger-quiet", "Delete", () => remove("this output", `\u201c${one.name}\u201d`, () => { app().select(null); store.deleteArtifact(one.id); }))],
    };
  }

  function render(box, chosen) {
    const one = chosen && store.find(chosen.type, chosen.id);
    box.hidden = !one;
    if (!one) return box.replaceChildren();
    // A step of a run is drawn by the operations screen, which knows how a run is laid out as nodes.
    const shown = { agent, task, resource, space, workflow, artifact, step: (run) => window.noir.ops.inspect(run, chosen.id) }[chosen.type](one);
    const pinned = store.prefs().pinned;
    const pin = button(`icon-btn${pinned ? " on" : ""}`, icon("pin"), () => store.setPref("pinned", !pinned), pinned ? "Unpin: close when nothing is selected" : "Pin: keep this panel open");
    pin.setAttribute("aria-pressed", String(pinned));
    const scrolled = box.dataset.shown === `${chosen.type}:${chosen.id}` ? box.querySelector(".inspector-body")?.scrollTop || 0 : 0;
    box.dataset.shown = `${chosen.type}:${chosen.id}`;
    const body = el("div", "inspector-body", shown.head, ...shown.body.filter(Boolean));
    box.replaceChildren(
      el("div", "inspector-head", el("span", "eyebrow", shown.label), one.sample ? el("span", "tag", "Sample") : null, el("span", "spring"), pin, button("icon-btn", icon("close"), () => app().select(null, null, true), "Close")),
      body, el("div", "inspector-foot", ...shown.foot.filter(Boolean)));
    body.scrollTop = scrolled;
  }

  return { render, leave, record };
})();
