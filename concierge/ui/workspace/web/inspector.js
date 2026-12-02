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

  let noting = "";  // the task whose result is being sent back with a note

  function sources(list) {
    return list.map((source) => el("div", "source", el("b", "", source.quote || source.path), source.quote ? el("span", "", `  ${source.path}`) : null));
  }

  function runPart(run) {
    // One run, as the engine told it: each step with its time, a question if one is
    // waiting, and the answer's words as they are written.
    const going = !run.ended;
    const steps = run.steps.map((step) => el("div", "step-line", el("time", "", time(step.when)), el("span", "", step.text)));
    const ask = run.approval && el("div", "approval", el("b", "", run.approval.text), el("p", "", run.approval.detail),
      el("div", "row-actions", button("btn small", run.approval.no, () => store.answerRun(run.id, false)), button("btn small primary", run.approval.yes, () => store.answerRun(run.id, true))));
    const end = { failed: run.error, stopped: run.error || "Stopped before it finished." }[run.state];
    const how = run.seconds ? quiet(`${run.model || "The model"} \u00b7 ${run.seconds} s \u00b7 on this computer`) : null;
    return part(going ? "This run" : "Last run", ...steps, ask, going && run.text ? el("div", "draft", run.text) : null,
      end ? el("p", `part-quiet${run.state === "failed" ? " bad" : ""}`, end) : null, how, run.note ? quiet(`You had said: ${run.note}`) : null);
  }

  function outputPart(one, result) {
    const review = one.status === "review";
    const note = input("", "What should be different?");
    const send = async () => {
      const answer = await store.sendBack(one.id, note.value);
      if (answer.ok) noting = "";
      else if (answer.why) toast(answer.why);
    };
    note.addEventListener("keydown", (event) => { if (event.key === "Enter") send(); });
    const actions = !review ? null : noting === one.id
      ? el("div", "input-row", note, button("btn primary", "Send back", send))
      : el("div", "row-actions", button("btn small", "Send back", () => { noting = one.id; app().render(); }), button("btn small primary", "Approve", () => store.approve(one.id)));
    if (review && noting === one.id) requestAnimationFrame(() => note.focus());
    return part("Output", el("div", "draft", result.text), ...sources(result.sources || []), actions);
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
        part("Current task", ...(tasks.length ? tasks.map((task) => link("task", task.id, icon("task"), task.title, status("task", task.status))) : [quiet("No task.")]),
          idea && spaces.length ? button("btn small", [icon("plus", 14), `Try: ${idea.title}`], () => forms.task(null, { space: home, title: idea.title, agent: one.id, bring: idea.bring }), "Make this a task for it") : null),
        part("Capabilities", ...(one.capabilities.length ? [el("div", "tags", ...blocks.can(one))] : [quiet("None chosen yet.")]),
          later.length ? quiet(`${later.join(" and ")} can't be used for a task yet.`) : null),
        part("Spaces and what it may use", ...places, elsewhere.length ? add : null, spaces.length ? null : quiet("Not in any Space. An agent only works inside a Space.")),
        part("Configuration", fact("Runs", store.MODELS[one.model].label), fact("Checks with you", store.EXECUTION[one.execution].label), one.instructions ? fact("Instructions", one.instructions) : null,
          fact("Made from", template ? `The ${template.name} template${one.starter ? ", as a starter agent" : ""}` : "Scratch, by you"), fact("Created", day(one.created))),
        part("History", ...(store.runsBy(one.id).length ? store.runsBy(one.id).slice(0, 6).map((run) => {
          const what = store.task(run.task);
          const words = { review: "Finished", done: "Approved", failed: "Failed", stopped: "Stopped" }[run.state] || "Running";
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
    const steps = el("div", "lifecycle", ...store.LIFECYCLE.map((key) => {
      const at = store.LIFECYCLE.indexOf(one.status);
      const mine = store.LIFECYCLE.indexOf(key);
      return el("span", `step${at >= 0 && mine < at ? " past" : ""}${key === one.status ? " now" : ""}`, store.TASK_STATUS[key]);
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
    const off = store.LIFECYCLE.includes(one.status) ? null : status("task", one.status);
    const run = store.runOf(one.id) || store.runsOf(one.id)[0];
    const result = store.artifactsOf(one.id)[0];
    return {
      label: "Task", title: one.title,
      head: el("div", "who-words", el("div", "who-name", one.title), one.description ? el("div", "who-role", one.description) : null, off),
      body: [
        part("Status", steps, blocks.startRow(one, true)),
        run ? runPart(run) : null,
        result && (one.status === "review" || one.status === "completed") ? outputPart(one, result) : null,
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
        part("Attached to", ...(tasks.length ? tasks.map((task) => link("task", task.id, icon("task"), task.title, status("task", task.status))) : [quiet("No task.")])),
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
    return {
      label: "Output", title: one.name,
      head: el("div", "who", el("span", "block-icon big", icon("output")), el("div", "who-words", el("div", "who-name", one.name),
        el("div", "who-role", `${one.by} \u00b7 ${day(one.created)}, ${time(one.created)}`), el("span", `status ${one.state === "approved" ? "done" : one.state === "review" ? "wait" : "off"}`, { review: "To review", approved: "Approved" }[one.state] || "Earlier"))),
      body: [
        part("Result", el("div", "draft tall", one.text)),
        one.sources && one.sources.length ? part("Where it came from", ...sources(one.sources)) : null,
        part("From", what ? link("task", what.id, icon("task"), what.title, status("task", what.status)) : quiet("Its task has been deleted."), who ? link("agent", who.id, avatar(who, "md"), who.name) : quiet(one.by)),
      ],
      foot: [copy, what && what.status === "review" && one.state === "review" ? button("btn primary", "Approve", () => store.approve(what.id)) : null, el("span", "spring"),
        button("btn danger-quiet", "Delete", () => remove("this output", `\u201c${one.name}\u201d`, () => { app().select(null); store.deleteArtifact(one.id); }))],
    };
  }

  function render(box, chosen) {
    const one = chosen && store.find(chosen.type, chosen.id);
    box.hidden = !one;
    if (!one) return box.replaceChildren();
    const shown = { agent, task, resource, space, workflow, artifact }[chosen.type](one);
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

  return { render, leave };
})();
