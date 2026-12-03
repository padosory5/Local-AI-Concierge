"use strict";

// The workspace's own state: what exists (Spaces, agents, tasks, resources, workflows),
// how those are tied together, and, kept apart from all of that, how each Space is laid
// out. Pages read it through the questions below and change it only through the changes
// below; every change is written down as an event, saved, and told to whoever listens.
//
// The ties are things of their own, because they are not facts about either end:
//   membership   an agent belongs to a Space, and what it may use there
//   assignment   an agent is given a task
//   attachment   a resource goes with a task
// So an agent in two Spaces is one agent, and what it may use in one says nothing about
// the other. Nothing here does a task's work: starting one hands a brief to the engine,
// and a run and its task move only in heard(), on what the engine says really happened.
window.noir = window.noir || {};
window.noir.store = (() => {
  const VERSION = 1;
  const RUNS_KEPT = 300;  // of the records of finished runs

  // What an agent can be made able to do. `works` says whether a task can really be
  // started with it today (it matches the engine's own list, and a test keeps the two
  // the same): only those are offered when an agent is made. The rest are things Noir's
  // engine does elsewhere and that are not connected to tasks yet; an agent that already
  // has one keeps it, marked as not available, and is told why when it is started.
  const CAPABILITIES = {
    text: { label: "Work on text you give it", short: "Text", about: "Rewrite, shorten, fix, sum up or answer, following its instructions.", at: "board", coat: "lilac", works: true },
    documents: { label: "Answer from a folder of documents", short: "Documents", about: "Reads the PDF, Word and text files in a folder and says which file an answer came from.", at: "books", coat: "sky", works: true },
    web: { label: "Look things up on the web", short: "Web search", about: "Searches and reads several pages, and names its sources. It asks before it searches.", at: "globe", coat: "mint", works: true },
    sort_files: { label: "Sort new files into folders", short: "Sorting files", about: "Watches a folder and moves each new file where its instructions say.", at: "box", coat: "sage", works: false },
    note_files: { label: "Write notes about new files", short: "Notes on files", about: "Watches a folder and adds a short note about each new file to one notes file.", at: "box", coat: "sage", works: false },
    highlight: { label: "Work on text you highlight", short: "Highlighted text", about: "Explains or translates what you highlight in any program, in a bubble above it.", at: "page", coat: "pink", works: false },
    research: { label: "Research a topic in several steps", short: "Multi-step research", about: "Runs several searches, reads the best pages and writes one brief.", at: "globe", coat: "noir", works: false },
  };
  // How much an agent may do before it checks with the user.
  const EXECUTION = {
    ask: { label: "Ask me first", about: "It shows what it is about to do and waits for a yes." },
    unsure: { label: "Ask when unsure", about: "It does what is clear and asks about the rest." },
    auto: { label: "Work on its own", about: "It finishes and then shows the result for review." },
  };
  const MODELS = {
    local: { label: "On this computer", about: "The built-in model. Nothing leaves this computer." },
    auto: { label: "Auto", about: "On this computer when that is enough, your plan when it is not." },
  };
  const PRIORITIES = { low: "Low", normal: "Normal", high: "High" };
  const RESOURCE_KINDS = { folder: "Folder", file: "File", link: "Link", note: "Note" };
  const SPACE_COLOURS = ["#7C8CA8", "#65B88B", "#D5A75D", "#B58BC2", "#C98A7A", "#6FAFB8"];
  // A task goes one way through these. "running" and beyond are set by a runtime, never by a page.
  const LIFECYCLE = ["created", "assigned", "running", "review", "completed"];
  // The last three are not stages of a task but what its run is waiting on, as the engine
  // or the user said: a task waiting for a yes is never shown as running.
  const TASK_STATUS = { created: "Created", assigned: "Assigned", running: "Running", review: "Review", completed: "Completed", failed: "Failed", cancelled: "Cancelled",
    asking: "Needs your yes", queued: "Waiting its turn", stopping: "Stopping" };
  // "review" on an agent is the specification's word for an agent that needs the user's approval: it is said as that.
  const AGENT_STATUS = { idle: "Idle", working: "Working", waiting: "Waiting", review: "Needs your yes", error: "Error", paused: "Paused" };
  const SECTIONS = { agents: "Agents", tasks: "Tasks", resources: "Resources", outputs: "Outputs" };
  const SPANS = { 4: "Narrow", 6: "Half", 8: "Wide", 12: "Full" };

  let state = blank();
  let api = null;      // the app's own side, when the page runs inside the app
  let kept = false;    // whether what is made here is still there next time
  let ready = false;
  let saveTimer = 0;
  let wordsTimer = 0;
  let hush = 0;        // while several changes are made as one, nothing is written down or drawn until the last
  let samples = "";    // where the sample documents that come with the app are, on this computer
  // Whether the engine can take a task right now, and why not, in its own words.
  let runtime = { connected: false, why: "This window isn't running inside the app, so tasks can't be started.", model: "" };
  const listeners = [];

  function blank() {
    return {
      version: VERSION, spaces: [], agents: [], memberships: [], tasks: [], assignments: [], resources: [], attachments: [],
      workflows: [], artifacts: [], executions: [], events: [], layouts: {}, prefs: { pinned: false },
      starter: null,  // set once, when a new workspace is given its starter agents: they are never made again unasked
      intro: null,    // where the user is in the introduction; nothing for a workspace that never had one
    };
  }

  function fresh() {
    const bytes = crypto.getRandomValues(new Uint8Array(5));
    return [...bytes].map((byte) => byte.toString(36).padStart(2, "0")).join("").slice(0, 8);
  }

  function changed(event) {
    if (hush) return;
    if (event) {
      state.events.unshift({ id: fresh(), when: Date.now(), ...event });
      if (state.events.length > 300) state.events.length = 300;
    }
    clearTimeout(saveTimer);
    saveTimer = setTimeout(save, 250);
    listeners.forEach((listener) => listener());
  }

  function save() {
    if (api) api.save(JSON.stringify(state));
  }

  function quietly(work, event) {
    // Several changes that are one thing to the user: one line in the activity, one save, one drawing.
    hush += 1;
    try { work(); } finally { hush -= 1; }
    changed(event);
  }

  async function start() {
    // Inside the app the saved workspace is asked for; in a plain browser there is nobody to ask.
    api = await new Promise((done) => {
      const there = () => (window.pywebview && window.pywebview.api && window.pywebview.api.load ? window.pywebview.api : null);
      if (there()) return done(there());
      window.addEventListener("pywebviewready", () => done(there()), { once: true });
      setTimeout(() => done(there()), window.pywebview ? 4000 : 350);
    });
    let text = "";
    if (api) {
      const loaded = await api.load();
      text = loaded.text;
      kept = loaded.kept;
    }
    try {
      const read = text ? JSON.parse(text) : null;
      if (read && read.version === VERSION) state = { ...blank(), ...read, prefs: { ...blank().prefs, ...read.prefs } };
    } catch (error) {
      state = blank();
    }
    // A workspace that has just been made is given its starter agents, once. One that was
    // saved before, whatever is or isn't in it, is the user's and is left as it is.
    if (!text && window.noir.starter) window.noir.starter.provision();
    if (api && api.samples) samples = await api.samples();
    // A run that was going when the window last closed did not finish: say so, and give
    // its task back, so nothing is shown as working that isn't.
    for (const run of state.executions) {
      if (run.ended) continue;
      Object.assign(run, { state: "stopped", ended: Date.now(), approval: null, error: "Noir was closed while this was running." });
      const what = task(run.task);
      if (what && what.status === "running") what.status = assignee(what.id) ? "assigned" : "created";
    }
    if (api && api.runtime) runtime = await api.runtime();
    ready = true;
    changed();
  }

  async function checkRuntime() {
    if (api && api.runtime) runtime = await api.runtime();
    changed();
    return runtime;
  }

  function insert(kind, item) {
    state[kind].push(item);
    return item;
  }

  // ------------------------------------------------------------ questions

  const by = (kind) => (id) => state[kind].find((item) => item.id === id) || null;
  const space = by("spaces");
  const agent = by("agents");
  const task = by("tasks");
  const resource = by("resources");
  const workflow = by("workflows");
  const artifact = by("artifacts");
  const find = (type, id) => ({ space, agent, task, resource, workflow, artifact }[type] || (() => null))(id);

  function ordered(spaceId, section, items) {
    // The order blocks were put in is part of the layout, not of the things themselves.
    const order = layout(spaceId).order[section] || [];
    const place = (item) => { const at = order.indexOf(item.id); return at < 0 ? order.length : at; };
    return items.slice().sort((a, b) => place(a) - place(b));
  }

  const membership = (spaceId, agentId) => state.memberships.find((one) => one.space === spaceId && one.agent === agentId) || null;
  const members = (spaceId) => ordered(spaceId, "agents", state.memberships.filter((one) => one.space === spaceId).map((one) => agent(one.agent)).filter(Boolean));
  const spacesOf = (agentId) => state.memberships.filter((one) => one.agent === agentId).map((one) => space(one.space)).filter(Boolean);
  const tasksIn = (spaceId) => ordered(spaceId, "tasks", state.tasks.filter((one) => one.space === spaceId));
  const resourcesIn = (spaceId) => ordered(spaceId, "resources", state.resources.filter((one) => one.space === spaceId));
  // Outputs, newest first. A result that was sent back and written again is kept with its task, not shown here.
  const artifactsIn = (spaceId) => state.artifacts.filter((one) => one.space === spaceId && one.state !== "earlier").reverse();
  // Newest first, by the order they were made in: two made in the same instant must not change places.
  const artifactsOf = (taskId) => state.artifacts.filter((one) => one.task === taskId).reverse();
  const runOf = (taskId) => state.executions.find((run) => run.task === taskId && !run.ended) || null;
  const runsOf = (taskId) => state.executions.filter((run) => run.task === taskId).reverse();
  const runsBy = (agentId) => state.executions.filter((run) => run.agent === agentId).reverse();
  const workflowsIn = (spaceId) => state.workflows.filter((one) => one.space === spaceId);
  const assignee = (taskId) => { const tie = state.assignments.find((one) => one.task === taskId); return tie ? agent(tie.agent) : null; };
  const tasksOf = (agentId) => state.assignments.filter((one) => one.agent === agentId).map((one) => task(one.task)).filter(Boolean);
  const attached = (taskId) => state.attachments.filter((one) => one.task === taskId).map((one) => resource(one.resource)).filter(Boolean);
  const tasksWith = (resourceId) => state.attachments.filter((one) => one.resource === resourceId).map((one) => task(one.task)).filter(Boolean);
  const access = (spaceId, agentId) => { const tie = membership(spaceId, agentId); return tie ? tie.resources.map(resource).filter(Boolean) : []; };
  const allowed = (resourceId) => state.memberships.filter((one) => one.resources.includes(resourceId)).map((one) => agent(one.agent)).filter(Boolean);
  const open = (one) => one.status === "created" || one.status === "assigned";
  const active = (one) => open(one) || one.status === "running" || one.status === "review";

  function taskState(one) {
    // What to say a task is. Its stage is kept as it is; while its run waits for the
    // user's yes, or its turn at the model, or to be told it has stopped, that is said
    // instead, because "Running" would not be true.
    const run = runOf(one.id);
    if (run && run.approval) return "asking";
    if (run && run.state === "stopping") return "stopping";
    if (run && run.state === "queued") return "queued";
    return one.status;
  }

  function agentStatus(one) {
    // Only what is so: read from its runs, which move on what the engine says.
    if (one.paused) return "paused";
    const runs = state.executions.filter((run) => run.agent === one.id && !run.ended && run.state !== "stopping");
    if (runs.some((run) => run.approval)) return "review";               // it needs a yes from the user
    if (runs.some((run) => run.state === "queued")) return "waiting";   // it is waiting its turn for the model
    if (runs.length) return "working";
    return tasksOf(one.id).some((item) => item.status === "failed") ? "error" : "idle";
  }

  function currentTask(agentId, spaceId) {
    return tasksOf(agentId).find((one) => active(one) && (!spaceId || one.space === spaceId)) || null;
  }

  function stats() {
    return {
      agents: state.agents.length,
      working: state.agents.filter((one) => agentStatus(one) === "working").length,
      pending: state.tasks.filter(open).length,
      completed: state.tasks.filter((one) => one.status === "completed").length,
      review: state.tasks.filter((one) => one.status === "review").length,  // finished, and waiting for the user to read them
    };
  }

  function attention() {
    // What is waiting on the user. Today that is tasks nobody has been given; approvals,
    // errors and questions join it when work can run.
    const items = [];
    // A question comes first: work is stopped on it. Each carries what is needed to answer it where it is listed.
    for (const run of state.executions) {
      const what = !run.ended && run.approval && task(run.task);
      if (what) items.push({ kind: "asking", type: "task", id: what.id, space: what.space, title: what.title, why: run.approval.text, run: run.id, approval: run.approval, agent: run.agent });
    }
    for (const one of state.tasks) {
      const who = assignee(one.id);
      const about = { type: "task", id: one.id, space: one.space, title: one.title, agent: who ? who.id : "" };
      if (one.status === "review") items.push({ kind: "review", ...about, why: "Ready for your review" });
      else if (one.status === "failed") items.push({ kind: "failed", ...about, why: "Failed" });
      else if (one.status === "created") items.push({ kind: "unassigned", ...about, why: "No agent assigned" });
    }
    return items;
  }

  function layout(spaceId) {
    if (!state.layouts[spaceId]) {
      state.layouts[spaceId] = {
        sections: [{ key: "agents", span: 4, collapsed: false, mode: "standard" }, { key: "tasks", span: 8, collapsed: false, mode: "standard" },
          { key: "resources", span: 4, collapsed: false, mode: "standard" }, { key: "outputs", span: 8, collapsed: false, mode: "standard" }],
        order: { agents: [], tasks: [], resources: [] },
      };
    }
    return state.layouts[spaceId];
  }

  // The sample workspace an earlier version opened on: whole Spaces, agents and tasks
  // marked as samples. What comes with a starter's first task is not that, and stays.
  const old = (item) => item.sample && !item.starter;
  const hasSample = () => ["spaces", "agents", "tasks", "resources"].some((kind) => state[kind].some(old));

  // ------------------------------------------------------------ changes

  function createSpace({ name, description = "", colour, home = false }) {
    const made = insert("spaces", { id: fresh(), name: name.trim() || "Untitled Space", description: description.trim(), colour: colour || SPACE_COLOURS[state.spaces.length % SPACE_COLOURS.length], created: Date.now(), ...(home ? { home: true } : {}) });
    changed({ kind: "space", text: `Created the Space ${made.name}`, space: made.id, ref: { type: "space", id: made.id } });
    return made;
  }

  function updateSpace(id, patch) {
    const one = space(id);
    if (!one) return;
    Object.assign(one, patch);
    changed();
  }

  function deleteSpace(id) {
    const one = space(id);
    if (!one) return;
    // The agents stay: they are their own, and only their place in this Space goes.
    const tasks = state.tasks.filter((item) => item.space === id).map((item) => item.id);
    const resources = state.resources.filter((item) => item.space === id).map((item) => item.id);
    state.assignments = state.assignments.filter((tie) => !tasks.includes(tie.task));
    state.attachments = state.attachments.filter((tie) => !tasks.includes(tie.task) && !resources.includes(tie.resource));
    for (const run of state.executions) if (run.space === id && !run.ended) stopRun(run.id);
    state.executions = state.executions.filter((run) => run.space !== id);
    state.artifacts = state.artifacts.filter((item) => item.space !== id);
    state.tasks = state.tasks.filter((item) => item.space !== id);
    state.resources = state.resources.filter((item) => item.space !== id);
    state.memberships = state.memberships.filter((tie) => tie.space !== id);
    state.workflows = state.workflows.filter((item) => item.space !== id);
    state.spaces = state.spaces.filter((item) => item.id !== id);
    delete state.layouts[id];
    changed({ kind: "space", text: `Deleted the Space ${one.name}` });
  }

  function createAgent({ name, role = "", capabilities = [], execution = "unsure", model = "local", instructions = "", template = "", starter = "", look = null }) {
    // Its face is chosen once and kept with it, so it is the same agent wherever and whenever it is drawn.
    const cast = window.noir.cast;
    const taken = state.agents.map((one) => one.look).filter(Boolean);
    const made = insert("agents", {
      id: fresh(), name: name.trim() || "New agent", role: role.trim(), capabilities: capabilities.filter((key) => CAPABILITIES[key]),
      execution: EXECUTION[execution] ? execution : "unsure", model: MODELS[model] ? model : "local", instructions: instructions.trim(), paused: false, created: Date.now(),
      look: look || (cast && cast.pick ? cast.pick(name, taken) : null),
      template,  // which template it was made from, if any: a custom agent has none
      starter,   // set only on the agents a new workspace is given
    });
    changed({ kind: "agent", text: `Created the agent ${made.name}`, ref: { type: "agent", id: made.id } });
    return made;
  }

  function updateAgent(id, patch) {
    const one = agent(id);
    if (!one) return;
    Object.assign(one, patch);
    changed();
  }

  function pause(id, on) {
    const one = agent(id);
    if (!one || one.paused === on) return;
    one.paused = on;
    changed({ kind: "agent", text: `${on ? "Paused" : "Resumed"} ${one.name}`, ref: { type: "agent", id } });
  }

  function deleteAgent(id) {
    const one = agent(id);
    if (!one) return;
    for (const run of state.executions) if (run.agent === id && !run.ended) stopRun(run.id);
    state.executions = state.executions.filter((run) => run.agent !== id);
    for (const item of tasksOf(id)) if (item.status === "assigned" || item.status === "running") item.status = "created";
    state.assignments = state.assignments.filter((tie) => tie.agent !== id);
    state.memberships = state.memberships.filter((tie) => tie.agent !== id);
    state.workflows = state.workflows.filter((item) => !item.steps.some((step) => step.agent === id));
    state.agents = state.agents.filter((item) => item.id !== id);
    changed({ kind: "agent", text: `Deleted the agent ${one.name}` });
  }

  function addToSpace(agentId, spaceId) {
    const who = agent(agentId);
    const where = space(spaceId);
    if (!who || !where || membership(spaceId, agentId)) return false;
    // It arrives with nothing: what it may use here is granted here, one resource at a time.
    insert("memberships", { id: fresh(), space: spaceId, agent: agentId, resources: [], added: Date.now() });
    changed({ kind: "agent", text: `Added ${who.name} to ${where.name}`, space: spaceId, ref: { type: "agent", id: agentId } });
    return true;
  }

  function removeFromSpace(agentId, spaceId) {
    const who = agent(agentId);
    const where = space(spaceId);
    if (!who || !where || !membership(spaceId, agentId)) return;
    for (const item of tasksOf(agentId)) {
      if (item.space !== spaceId) continue;
      const going = runOf(item.id);
      if (going) stopRun(going.id);
      state.assignments = state.assignments.filter((tie) => !(tie.task === item.id && tie.agent === agentId));
      if (item.status === "assigned" || item.status === "running") item.status = "created";
    }
    state.memberships = state.memberships.filter((tie) => !(tie.space === spaceId && tie.agent === agentId));
    state.workflows = state.workflows.filter((item) => !(item.space === spaceId && item.steps.some((step) => step.agent === agentId)));
    changed({ kind: "agent", text: `Removed ${who.name} from ${where.name}`, space: spaceId, ref: { type: "agent", id: agentId } });
  }

  function createTask({ space: spaceId, title, description = "", priority = "normal", suggested = "", brief = "" }) {
    // `brief` is everything that was asked, exactly as it was written: the title is only what the task goes by.
    const made = insert("tasks", { id: fresh(), space: spaceId, title: title.trim() || "Untitled task", description: description.trim(), priority: PRIORITIES[priority] ? priority : "normal", status: "created", created: Date.now(),
      ...(suggested ? { suggested } : {}), ...(brief.trim() ? { brief: brief.trim() } : {}) });
    changed({ kind: "task", text: `Created the task “${made.title}”`, space: spaceId, ref: { type: "task", id: made.id } });
    return made;
  }

  function updateTask(id, patch) {
    const one = task(id);
    if (!one) return;
    Object.assign(one, patch);
    changed();
  }

  function deleteTask(id) {
    const one = task(id);
    if (!one) return;
    const going = runOf(id);
    if (going) stopRun(going.id);
    state.executions = state.executions.filter((run) => run.task !== id);  // what it produced stays in the Space's outputs
    state.assignments = state.assignments.filter((tie) => tie.task !== id);
    state.attachments = state.attachments.filter((tie) => tie.task !== id);
    state.tasks = state.tasks.filter((item) => item.id !== id);
    changed({ kind: "task", text: `Deleted the task “${one.title}”`, space: one.space });
  }

  function assign(taskId, agentId) {
    // Giving a task to an agent is only that. Starting it is a step of its own.
    const what = task(taskId);
    const who = agent(agentId);
    if (!what || !who || !open(what)) return { ok: false, why: "That task can no longer be given to anyone." };
    if (!membership(what.space, agentId)) return { ok: false, why: `${who.name} is not in this Space.` };
    const before = assignee(taskId);
    if (before && before.id === agentId) return { ok: false, why: "" };
    if (runOf(taskId)) return { ok: false, why: `${before ? before.name : "Someone"} is working on it. Stop it first.` };
    state.assignments = state.assignments.filter((tie) => tie.task !== taskId);
    insert("assignments", { id: fresh(), task: taskId, agent: agentId, assigned: Date.now() });
    what.status = "assigned";
    changed({ kind: "task", text: before ? `Moved “${what.title}” from ${before.name} to ${who.name}` : `Assigned ${who.name} to “${what.title}”`, space: what.space, ref: { type: "task", id: taskId } });
    return { ok: true };
  }

  function unassign(taskId) {
    const what = task(taskId);
    const who = assignee(taskId);
    if (!what || !who) return;
    state.assignments = state.assignments.filter((tie) => tie.task !== taskId);
    if (what.status === "assigned") what.status = "created";
    changed({ kind: "task", text: `Took “${what.title}” back from ${who.name}`, space: what.space, ref: { type: "task", id: taskId } });
  }

  function cancelTask(id) {
    const one = task(id);
    if (!one || !active(one)) return;
    const going = runOf(id);
    if (going) stopRun(going.id);
    one.status = "cancelled";
    changed({ kind: "task", text: `Cancelled “${one.title}”`, space: one.space, ref: { type: "task", id } });
  }

  function createResource({ space: spaceId, name, kind = "folder", where = "", sample = false, shipped = "", starter = "" }) {
    // `sample`: content that came with the app and is not the user's. `shipped`: a folder
    // of the app's own, found afresh when it is read. `starter`: whose first task it came with.
    const made = insert("resources", { id: fresh(), space: spaceId, name: name.trim() || "Untitled", kind: RESOURCE_KINDS[kind] ? kind : "note", where: where.trim(), added: Date.now(),
      ...(sample ? { sample: true } : {}), ...(shipped ? { shipped } : {}), ...(starter ? { starter } : {}) });
    changed({ kind: "resource", text: `Added the resource ${made.name}`, space: spaceId, ref: { type: "resource", id: made.id } });
    return made;
  }

  function deleteResource(id) {
    const one = resource(id);
    if (!one) return;
    state.attachments = state.attachments.filter((tie) => tie.resource !== id);
    for (const tie of state.memberships) tie.resources = tie.resources.filter((other) => other !== id);
    state.resources = state.resources.filter((item) => item.id !== id);
    changed({ kind: "resource", text: `Removed the resource ${one.name}`, space: one.space });
  }

  function grant(resourceId, agentId) {
    const what = resource(resourceId);
    const who = agent(agentId);
    const tie = what && membership(what.space, agentId);
    if (!what || !who || !tie) return { ok: false, why: who && what ? `${who.name} is not in this Space.` : "" };
    if (tie.resources.includes(resourceId)) return { ok: false, why: `${who.name} can already use ${what.name}.` };
    tie.resources.push(resourceId);
    changed({ kind: "resource", text: `Gave ${who.name} access to ${what.name}`, space: what.space, ref: { type: "agent", id: agentId } });
    return { ok: true };
  }

  function revoke(resourceId, agentId) {
    const what = resource(resourceId);
    const who = agent(agentId);
    const tie = what && membership(what.space, agentId);
    if (!tie || !tie.resources.includes(resourceId)) return;
    tie.resources = tie.resources.filter((other) => other !== resourceId);
    changed({ kind: "resource", text: `Took ${what.name} away from ${who.name}`, space: what.space, ref: { type: "agent", id: agentId } });
  }

  function attach(resourceId, taskId) {
    const what = resource(resourceId);
    const to = task(taskId);
    if (!what || !to || what.space !== to.space) return { ok: false, why: "" };
    if (state.attachments.some((tie) => tie.resource === resourceId && tie.task === taskId)) return { ok: false, why: `${what.name} is already attached.` };
    insert("attachments", { id: fresh(), resource: resourceId, task: taskId });
    changed({ kind: "resource", text: `Attached ${what.name} to “${to.title}”`, space: to.space, ref: { type: "task", id: taskId } });
    return { ok: true };
  }

  function detach(resourceId, taskId) {
    const before = state.attachments.length;
    state.attachments = state.attachments.filter((tie) => !(tie.resource === resourceId && tie.task === taskId));
    if (state.attachments.length !== before) changed();
  }

  function createWorkflow({ space: spaceId, name, mode, steps }) {
    const made = insert("workflows", { id: fresh(), space: spaceId, name: name.trim() || "Untitled workflow", mode, steps, created: Date.now() });
    changed({ kind: "workflow", text: `Set up the workflow ${made.name}`, space: spaceId, ref: { type: "workflow", id: made.id } });
    return made;
  }

  function deleteWorkflow(id) {
    const one = workflow(id);
    if (!one) return;
    state.workflows = state.workflows.filter((item) => item.id !== id);
    changed({ kind: "workflow", text: `Deleted the workflow ${one.name}`, space: one.space });
  }

  // ------------------------------------------------------------ running a task
  //
  // Starting is its own step, taken by the user and never by a drop. The brief says who
  // the agent is, what the task is, and what goes with the task, each piece marked with
  // whether this agent may use it in this Space; the engine reads only what is allowed.

  // Where a resource really is. One that came with the app is found afresh each time, so it still works after the app has moved.
  const placeOf = (one) => (one.shipped ? (samples ? `${samples.replace(/[\\/]+$/, "")}/${one.shipped}` : "") : one.where);

  function canStart(taskId) {
    const what = task(taskId);
    const who = what && assignee(taskId);
    const no = (why) => ({ ok: false, why });
    if (!what) return no("");
    if (runOf(taskId)) return no("It is already running.");
    if (what.status === "completed" || what.status === "cancelled") return no(`This task is ${TASK_STATUS[what.status].toLowerCase()}.`);
    if (!who) return no("Assign an agent first.");
    if (who.paused) return no(`${who.name} is paused.`);
    if (!runtime.connected) return no(runtime.why || "Tasks can't be started right now.");
    if (state.executions.some((run) => run.agent === who.id && !run.ended)) return no(`${who.name} is working on another task.`);
    return { ok: true };
  }

  async function startTask(taskId, note = "") {
    const verdict = canStart(taskId);
    if (!verdict.ok) return verdict;
    const what = task(taskId);
    const who = assignee(taskId);
    const earlier = artifactsOf(taskId)[0];
    const may = membership(what.space, who.id).resources;
    // The record of every run is kept, the newest RUNS_KEPT of them: the oldest finished ones go first.
    const over = state.executions.filter((one) => one.ended).length - RUNS_KEPT + 1;
    if (over > 0) { const going = state.executions.filter((one) => one.ended).slice(0, over); state.executions = state.executions.filter((one) => !going.includes(one)); }
    const run = insert("executions", { id: fresh(), task: taskId, agent: who.id, space: what.space, state: "starting", started: Date.now(), ended: 0,
      way: "", model: "", steps: [], text: "", sources: [], approval: null, note, error: "", seconds: 0 });
    const was = what.status;
    what.status = "running";
    changed();
    const answer = await api.start({
      run: run.id, note, before: note && earlier ? earlier.text : "",
      agent: { name: who.name, role: who.role, instructions: who.instructions, capabilities: who.capabilities, execution: who.execution, model: who.model },
      // What was asked goes to the engine whole: the words as they were written, where they were kept.
      task: what.brief ? { title: what.brief, description: "" } : { title: what.title, description: what.description },
      resources: attached(taskId).map((one) => ({ name: one.name, kind: one.kind, where: placeOf(one), allowed: may.includes(one.id) })),
    });
    if (!answer.ok) {  // the engine wouldn't take it: nothing ran, so nothing is left behind
      state.executions = state.executions.filter((one) => one !== run);
      what.status = was;
      changed();
      return answer;
    }
    if (note && earlier) earlier.state = "earlier";
    changed({ kind: "run", text: `${who.name} started \u201c${what.title}\u201d`, space: what.space, ref: { type: "task", id: taskId } });
    return { ok: true };
  }

  function heard(event) {
    // What the engine says happened to a run. This is the only place a run moves on, and
    // the only place a task becomes running, review or failed.
    const run = state.executions.find((one) => one.id === event.run);
    if (!run || run.ended) return;
    const what = task(run.task);
    const who = agent(run.agent);
    const name = who ? who.name : "An agent";
    const title = what ? what.title : "a task";
    const about = { space: run.space, ref: what ? { type: "task", id: what.id } : null };
    const now = Date.now();
    if (event.type === "Text") {
      // Words arrive many times a second: they are drawn a few times a second, and saved when the answer is whole.
      run.text += event.text;
      if (!wordsTimer) wordsTimer = setTimeout(() => { wordsTimer = 0; listeners.forEach((listener) => listener()); }, 140);
      return;
    }
    // A step is kept as the engine told it: its words, the stage it belongs to, what was
    // read or found in it, and how far into the work it came by the engine's own clock.
    const told = () => ({ when: now, text: event.text, ...(event.stage ? { stage: event.stage } : {}), ...(event.detail ? { detail: event.detail } : {}), ...(typeof event.at === "number" ? { at: event.at } : {}) });
    if (event.type === "Queued") { run.state = "queued"; run.steps.push(told()); return changed(); }
    // The stages the engine says this run will go through come with its start; none is shown as reached until a step of it arrives.
    if (event.type === "Started") { Object.assign(run, { state: "running", way: event.way, model: event.model, began: now, stages: event.stages || [] }); return changed(); }
    if (event.type === "Step") { if (run.state !== "running") run.state = "running"; run.steps.push(told()); return changed(); }
    if (event.type === "Approval") {
      run.state = "asking";
      run.steps.push({ when: now, text: event.text, stage: "ask" });
      run.approval = { text: event.text, detail: event.detail, yes: event.yes, no: event.no };
      return changed({ kind: "run", text: `${name} needs a yes: ${event.text}`, ...about });
    }
    run.ended = now;
    run.approval = null;
    if (typeof event.at === "number") run.last = event.at;  // when it ended, by the engine's clock
    if (event.type === "Finished") {
      Object.assign(run, { state: "review", text: event.text, sources: event.sources || [], seconds: event.seconds || 0, model: event.model || run.model });
      if (what) what.status = "review";
      // A result keeps what it was made from and what was asked for, so it can be read again as it was, whatever changes later.
      const made = insert("artifacts", { id: fresh(), space: run.space, task: run.task, agent: run.agent, by: name, run: run.id, name: title, text: event.text, sources: run.sources, created: now, state: "review",
        material: event.material || [], note: run.note || "", way: run.way || "", seconds: run.seconds });
      return changed({ kind: "run", text: `${name} finished \u201c${title}\u201d. It is ready for review.`, space: run.space, ref: { type: "artifact", id: made.id } });
    }
    if (event.type === "Failed") {
      Object.assign(run, { state: "failed", error: event.text });
      if (what) what.status = "failed";
      return changed({ kind: "run", text: `\u201c${title}\u201d failed: ${event.text}`, ...about });
    }
    run.state = "stopped";  // stopped by the user, or a no
    // A version that was sent back and whose rewrite was stopped is still the newest there is: it is to review again.
    const last = what && run.note ? artifactsOf(what.id)[0] : null;
    if (last && last.state === "earlier") last.state = "review";
    if (what && what.status === "running") what.status = artifactsOf(what.id).some((one) => one.state === "review") ? "review" : assignee(what.id) ? "assigned" : "created";
    changed({ kind: "run", text: `Stopped \u201c${title}\u201d`, ...about });
  }

  function answerRun(runId, yes) {
    const run = state.executions.find((one) => one.id === runId);
    if (!run || run.ended || !run.approval) return;
    // What the user answered is part of the run's record, in the words of the button they pressed.
    run.steps.push({ when: Date.now(), text: `You answered: ${yes ? run.approval.yes : run.approval.no}`, stage: "ask", answer: yes });
    run.approval = null;
    run.state = yes ? "running" : "stopping";  // a no ends it: until the engine says it has stopped, it is neither asking nor working
    api.answer(runId, yes);
    changed();
  }

  function stopRun(runId) {
    if (api && api.stop) api.stop(runId);
  }

  function approve(taskId) {
    // The user has looked at the result and says it is done.
    const what = task(taskId);
    if (!what || what.status !== "review") return;
    what.status = "completed";
    const result = artifactsOf(taskId)[0];
    if (result) result.state = "approved";
    const run = runsOf(taskId)[0];
    if (run) run.state = "done";
    changed({ kind: "task", text: `Approved \u201c${what.title}\u201d`, space: what.space, ref: { type: "task", id: taskId } });
  }

  const sendBack = (taskId, note) => (note.trim() ? startTask(taskId, note.trim()) : Promise.resolve({ ok: false, why: "Say what should be different." }));

  function deleteArtifact(id) {
    const one = artifact(id);
    if (!one) return;
    state.artifacts = state.artifacts.filter((item) => item.id !== id);
    changed({ kind: "run", text: `Deleted the output \u201c${one.name}\u201d`, space: one.space });
  }

  // How a Space is laid out. None of this touches the things laid out.

  function setSection(spaceId, key, patch) {
    Object.assign(layout(spaceId).sections.find((section) => section.key === key), patch);
    changed();
  }

  function swapSections(spaceId, key, otherKey) {
    // Dropping one section on another makes them change places, sizes and all.
    const sections = layout(spaceId).sections;
    const a = sections.findIndex((section) => section.key === key);
    const b = sections.findIndex((section) => section.key === otherKey);
    if (a < 0 || b < 0 || a === b) return;
    [sections[a], sections[b]] = [sections[b], sections[a]];
    changed();
  }

  function moveBlock(spaceId, section, id, beforeId) {
    const all = { agents: members, tasks: tasksIn, resources: resourcesIn }[section](spaceId).map((item) => item.id).filter((other) => other !== id);
    const at = beforeId ? all.indexOf(beforeId) : all.length;
    all.splice(at < 0 ? all.length : at, 0, id);
    layout(spaceId).order[section] = all;
    changed();
  }

  function resetLayout(spaceId) {
    delete state.layouts[spaceId];
    changed();
  }

  function setPref(key, value) {
    state.prefs[key] = value;
    changed();
  }

  function setStarter(value) {
    state.starter = value;
    changed();
  }

  function setIntro(value) {
    state.intro = value;
    changed();
  }

  function clearSample() {
    const gone = (kind) => state[kind].filter(old).map((item) => item.id);
    const spaces = gone("spaces"), agents = gone("agents"), tasks = gone("tasks"), resources = gone("resources");
    state.memberships = state.memberships.filter((tie) => !spaces.includes(tie.space) && !agents.includes(tie.agent));
    for (const tie of state.memberships) tie.resources = tie.resources.filter((id) => !resources.includes(id));
    state.assignments = state.assignments.filter((tie) => !tasks.includes(tie.task) && !agents.includes(tie.agent));
    state.attachments = state.attachments.filter((tie) => !tasks.includes(tie.task) && !resources.includes(tie.resource));
    state.workflows = state.workflows.filter((item) => !spaces.includes(item.space) && !item.steps.some((step) => agents.includes(step.agent)));
    for (const run of state.executions) if (!run.ended && (tasks.includes(run.task) || agents.includes(run.agent))) stopRun(run.id);
    state.executions = state.executions.filter((run) => !tasks.includes(run.task) && !agents.includes(run.agent) && !spaces.includes(run.space));
    state.artifacts = state.artifacts.filter((item) => !spaces.includes(item.space));
    for (const kind of ["spaces", "agents", "tasks", "resources"]) state[kind] = state[kind].filter((item) => !old(item));
    for (const item of state.tasks) if (item.status === "assigned" && !assignee(item.id)) item.status = "created";
    for (const id of spaces) delete state.layouts[id];
    state.events = state.events.filter((event) => !event.sample);
    changed();
  }

  function reset() {
    // Everything goes, and the starters are not made again: an emptied workspace is the user's choice.
    for (const run of state.executions) if (!run.ended) stopRun(run.id);
    state = { ...blank(), starter: state.starter || { at: Date.now(), keys: [] } };
    changed();
  }

  return {
    CAPABILITIES, EXECUTION, MODELS, PRIORITIES, RESOURCE_KINDS, SPACE_COLOURS, LIFECYCLE, TASK_STATUS, AGENT_STATUS, SECTIONS, SPANS,
    start, on: (listener) => listeners.push(listener), isReady: () => ready, isKept: () => kept, inApp: () => Boolean(api), api: () => api,
    runtime: () => runtime, checkRuntime, canStart, startTask, heard, answerRun, stopRun, approve, sendBack, deleteArtifact,
    RUNS_KEPT, quietly, starter: () => state.starter, setStarter, intro: () => state.intro, setIntro, placeOf, taskState,
    artifact, artifactsOf, runOf, runsOf, runsBy,
    all: (kind) => state[kind], prefs: () => state.prefs, events: () => state.events,
    space, agent, task, resource, workflow, find, membership, members, spacesOf, tasksIn, resourcesIn, artifactsIn, workflowsIn,
    assignee, tasksOf, attached, tasksWith, access, allowed, agentStatus, currentTask, stats, attention, layout, hasSample, open, active,
    createSpace, updateSpace, deleteSpace, createAgent, updateAgent, pause, deleteAgent, addToSpace, removeFromSpace,
    createTask, updateTask, deleteTask, assign, unassign, cancelTask, createResource, deleteResource, grant, revoke, attach, detach,
    createWorkflow, deleteWorkflow, setSection, swapSections, moveBlock, resetLayout, setPref, clearSample, reset,
  };
})();
