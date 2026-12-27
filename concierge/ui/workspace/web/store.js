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
  // What an agent runs on: this computer, or one model of a plan the user connected and switched on (the school
  // pilot, step 2). An agent's `model` is "local" or the plan model's key ("<plan>:<model>"), and with a plan's goes
  // `on`: who that is in words (name, plan, company), kept when it was chosen so a block can say it without asking
  // the app's side. Which plans there are is the app's side's to say (models.js). "auto" was offered here until
  // step 2 and never ran anywhere but on this computer: an agent saved with it reads as this computer.
  const MODELS = {
    local: { label: "On this computer", about: "The built-in model." },
  };
  const isPlan = (key) => typeof key === "string" && key.includes(":");
  function runsOn(one) {
    if (!one || !isPlan(one.model)) return { plan: false, key: "local", label: MODELS.local.label };
    const on = one.on || {};
    return { plan: true, key: one.model, name: on.name || one.model.split(":").slice(1).join(":"), through: on.plan || "", company: on.company || "",
      label: on.name ? `${on.name} · ${on.plan}` : one.model.split(":").slice(1).join(":") };
  }
  const PRIORITIES = { low: "Low", normal: "Normal", high: "High" };
  const RESOURCE_KINDS = { folder: "Folder", file: "File", link: "Link", note: "Note" };
  const SPACE_COLOURS = ["#7C8CA8", "#65B88B", "#D5A75D", "#B58BC2", "#C98A7A", "#6FAFB8"];
  // A task goes one way through these. "running" and beyond are set by a runtime, never by a page.
  const LIFECYCLE = ["created", "assigned", "running", "review", "completed"];
  // The last three are not stages of a task but what its run is waiting on, as the engine
  // or the user said: a task waiting for a yes is never shown as running.
  // "incomplete" stands off the line, as "failed" does: its answer ran out of the model's room before it was done (R1).
  const TASK_STATUS = { created: "Created", assigned: "Assigned", running: "Running", review: "Review", completed: "Completed", failed: "Failed", cancelled: "Cancelled",
    incomplete: "Incomplete", asking: "Needs your yes", queued: "Waiting its turn", stopping: "Stopping" };
  // "review" on an agent is the specification's word for an agent that needs the user's approval: it is said as that.
  const AGENT_STATUS = { idle: "Idle", working: "Working", waiting: "Waiting its turn", review: "Needs your yes", error: "Error", paused: "Paused" };
  const SECTIONS = { agents: "Agents", tasks: "Tasks", resources: "Resources", outputs: "Outputs" };
  const SPANS = { 4: "Narrow", 6: "Half", 8: "Wide", 12: "Full" };
  // What the store says when a decision has nothing to act on, or a run ends where nothing waits for it (R1, milestone 3).
  const WAITS_FOR_REVIEW = "Its result waits for your review. Approve it, or send it back with a note.";
  const NOTHING_IN_REVIEW = "Nothing waits for your review.";
  const AFTER_CANCEL = "It ended after the task was cancelled.";
  // How a run ended once its task had been cancelled, where the engine gave no reason of its own: it was never "stopped before it finished".
  const ENDED_AFTER_CANCEL = { finished: "It finished after the task was cancelled, so nothing was put up for review.",
    incomplete: "It ran out of room after the task was cancelled, so what it wrote was not kept as a version." };
  // A task in review whose agent went can be approved but not sent back, since nobody can be given it (r1-design 2.3).
  // Asked of a Space where nobody may read its documents.
  const NO_DRAFTER = "Nobody in this Space works on text, so nobody can write a draft. Add an agent that does.";
  const NOTHING_TO_DRAFT_FROM = "Nothing here says what it asks. Add its instructions first: a draft is written from them.";
  const NOT_YOURS_TO_CHANGE = "Only the draft that waits for you can be changed.";
  const NO_ASKER = "Nobody here can answer from documents yet. Give an agent that reads folders a folder of this Space first.";
  const NOBODY_ASSIGNED = "Nobody is assigned to this task now, so it can't be sent back. It can still be approved.";
  const CLOSED = "Noir was closed while this was running.";
  // A task of the user's own left behind when the sample Space it was in was cleared: nobody is in that Space.
  const GONE_SPACE = "Its Space is gone, so it can't be started. Delete it, and make the task again in a Space.";

  let state = blank();
  let api = null;      // the app's own side, when the page runs inside the app
  let kept = false;    // whether what is made here is still there next time
  let keptWhy = "";    // why not, where the app's side says so (another program holds the file)
  let unsaved = false; // the last save was refused or never answered: said on the page until one works
  let saves = 0;       // each save has its number, by which the app's side never puts an older one over a newer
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

  async function save() {
    if (!api || keptWhy) return;  // what is kept couldn't be read: this page has an empty workspace, which would take its place
    const mine = (saves += 1);
    let done = true;
    try { done = (await api.save(JSON.stringify(state), mine)) !== false; } catch (error) { done = false; }
    if (mine !== saves || unsaved === !done) return;  // a newer one is on its way, and says how it stands
    unsaved = !done;  // work went on being lost with nothing said, once a workspace had grown past what is kept
    listeners.forEach((listener) => listener());
  }

  function quietly(work, event) {
    // Several changes that are one thing to the user: one line in the activity, one save, one drawing.
    hush += 1;
    try { work(); } finally { hush -= 1; }
    changed(event);
  }

  function sound(read) {
    // The workspace as this page can use it: a list that is none, or a line of one that is nothing, stops no window (one changed by hand left it empty for good).
    const made = { ...blank(), ...read, prefs: { ...blank().prefs, ...(read.prefs && typeof read.prefs === "object" ? read.prefs : {}) } };
    for (const [key, usual] of Object.entries(blank())) {
      if (Array.isArray(usual)) made[key] = Array.isArray(made[key]) ? made[key].filter((one) => one && typeof one === "object") : usual;
    }
    if (!made.layouts || typeof made.layouts !== "object" || Array.isArray(made.layouts)) made.layouts = {};
    return made;
  }

  async function start() {
    // Inside the app the saved workspace is asked for; in a plain browser there is nobody to ask. The app's own window is known by
    // what its engine puts in every page: there the way to the app's side is waited for longer, since on a cold start it can come late.
    const there = () => (window.pywebview && window.pywebview.api && window.pywebview.api.load ? window.pywebview.api : null);
    const inside = Boolean(window.pywebview || (window.chrome && window.chrome.webview) || (window.webkit && window.webkit.messageHandlers));
    api = await new Promise((done) => {
      if (there()) return done(there());
      window.addEventListener("pywebviewready", () => done(there()), { once: true });
      setTimeout(() => done(there()), inside ? 10000 : 350);
    });
    // Later than that still: the saved workspace takes the place of the empty one this page went on with.
    if (!api) window.addEventListener("pywebviewready", () => { if (!api && there()) start(); }, { once: true });
    let text = "";
    if (api) {
      try {
        const loaded = await api.load();
        text = loaded.text || "";
        kept = Boolean(loaded.kept);
        keptWhy = loaded.why || "";
        saves = Math.max(saves, loaded.after || 0);  // past every save an earlier page of this window may still have under way
      } catch (error) {
        keptWhy = "Noir couldn't read your saved work. Close Noir and open it again.";
      }
      state = blank();
    }
    try {
      const read = text ? JSON.parse(text) : null;
      if (read && read.version === VERSION) state = sound(read);
    } catch (error) {
      state = blank();
    }
    // A workspace that has just been made is given its starter agents, once. One that was
    // saved before, whatever is or isn't in it, is the user's and is left as it is.
    if (!text && window.noir.starter) window.noir.starter.provision();
    if (api && api.samples) samples = await api.samples();
    // A run that was going when the window last closed did not finish: it ends as a stopped one does, saying
    // why, so nothing is shown as working that isn't and a version a send-back took is back in review.
    for (const run of state.executions) if (!run.ended) end(run, "stopped", {}, CLOSED);
    putRight();
    if (api && api.runtime) runtime = await api.runtime();
    ready = true;
    changed();
  }

  function putRight() {
    // States an earlier window could save, which nothing would ever move on from: each is put right once, on
    // opening. Nothing else in a saved file is changed. The first three are the design's (r1-design.md 2.2); the
    // review of this milestone found the other three still opening with no way on (its faults 6 and 7, as saved).
    // An incomplete task with a version in review is one no window saved; a file made by hand opens in review too.
    for (const one of state.tasks) {
      const waiting = artifactsOf(one.id).filter((version) => version.state === "review");
      // Two versions in review (a fresh start after a stopped send-back): the newer stays, the older is earlier.
      for (const older of waiting.slice(1)) older.state = "earlier";
      // Running with no run (a sample agent was cleared from under it) stands where a stopped run would leave it.
      const adrift = one.status === "running" && !runOf(one.id);
      // A completed task with a version still in review (the same, then Approve): that version is earlier.
      if (one.status === "completed" && waiting.length) waiting[0].state = "earlier";
      // A failed, incomplete, created or assigned task with a version in review, or one adrift with one: the task is in review.
      else if (waiting.length && (adrift || ["failed", "incomplete", "created", "assigned"].includes(one.status))) one.status = "review";
      // In review with nothing in review (the version was deleted), or adrift with nothing: given back, as deleting
      // the version leaves a task today. A start is refused while a task is in review, so it had no way on.
      else if (!waiting.length && (adrift || one.status === "review")) one.status = assignee(one.id) ? "assigned" : "created";
      // Nobody's, in a state that can't be given to anyone (its agent went after it failed): created again, as today.
      if (letGo(one) && !assignee(one.id)) one.status = "created";
    }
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
  // A step of a run is selected as "<run>:<node>": it is there for as long as its run's record is.
  const step = (id) => state.executions.find((one) => one.id === String(id).split(":")[0]) || null;
  const find = (type, id) => ({ space, agent, task, resource, workflow, artifact, step }[type] || (() => null))(id);

  function ordered(spaceId, section, items) {
    // The order blocks were put in is part of the layout, not of the things themselves.
    const order = layout(spaceId).order[section] || [];
    const place = (item) => { const at = order.indexOf(item.id); return at < 0 ? order.length : at; };
    return items.slice().sort((a, b) => place(a) - place(b));
  }

  const membership = (spaceId, agentId) => state.memberships.find((one) => one.space === spaceId && one.agent === agentId) || null;
  const members = (spaceId) => ordered(spaceId, "agents", state.memberships.filter((one) => one.space === spaceId).map((one) => agent(one.agent)).filter(Boolean));
  const spacesOf = (agentId) => state.memberships.filter((one) => one.agent === agentId).map((one) => space(one.space)).filter(Boolean);
  // A question asked of a Space's documents is a task too, run like any, and kept apart: it is listed under the
  // Space's Ask box, never among its tasks, and its answer is not an output waiting for a decision.
  const tasksIn = (spaceId) => ordered(spaceId, "tasks", state.tasks.filter((one) => one.space === spaceId && !one.question));
  const questionsIn = (spaceId) => state.tasks.filter((one) => one.space === spaceId && one.question).reverse();
  const resourcesIn = (spaceId) => ordered(spaceId, "resources", state.resources.filter((one) => one.space === spaceId));
  // Outputs, newest first. A result that was sent back and written again is kept with its task, not shown here.
  const artifactsIn = (spaceId) => state.artifacts.filter((one) => one.space === spaceId && one.state !== "earlier" && one.state !== "answer").reverse();
  // Newest first, by the order they were made in: two made in the same instant must not change places.
  const artifactsOf = (taskId) => state.artifacts.filter((one) => one.task === taskId).reverse();
  const runOf = (taskId) => state.executions.find((run) => run.task === taskId && !run.ended) || null;
  const runsOf = (taskId) => state.executions.filter((run) => run.task === taskId).reverse();
  // The one version of a task that waits for the user's decision: there is at most one, and only while the
  // task is in review (a cancelled task's version waits for nobody). Approve and Send back act on it alone.
  function inReview(taskId) {
    const what = task(taskId);
    return what && what.status === "review" ? artifactsOf(taskId).find((one) => one.state === "review") || null : null;
  }
  // The task's newest run, when it was a send-back of the version now in review that did not finish: that
  // version is back in review, and Send back on it, with this run's note, is the way on.
  function rewriteOf(taskId) {
    const back = inReview(taskId);
    const run = runsOf(taskId)[0];
    return back && run && run.ended && run.sentBack === back.id ? run : null;
  }
  // A failure that still stands: the newest run of a task that is still failed. Tried again, or the task gone, it is history.
  const stillFailed = (run) => run.state === "failed" && runsOf(run.task)[0] === run && (task(run.task) || {}).status === "failed";
  const runsBy = (agentId) => state.executions.filter((run) => run.agent === agentId).reverse();
  const workflowsIn = (spaceId) => state.workflows.filter((one) => one.space === spaceId);
  const assignee = (taskId) => { const tie = state.assignments.find((one) => one.task === taskId); return tie ? agent(tie.agent) : null; };
  // Everything an agent holds, its questions too: what is let go of when it leaves. Its work, below, is
  // its tasks alone: what became of a question is said under the box it was asked in, never as the agent's own.
  const heldBy = (agentId) => state.assignments.filter((one) => one.agent === agentId).map((one) => task(one.task)).filter(Boolean);
  const tasksOf = (agentId) => heldBy(agentId).filter((one) => !one.question);
  const attached = (taskId) => state.attachments.filter((one) => one.task === taskId).map((one) => resource(one.resource)).filter(Boolean);
  const tasksWith = (resourceId) => state.attachments.filter((one) => one.resource === resourceId).map((one) => task(one.task)).filter(Boolean);
  const access = (spaceId, agentId) => { const tie = membership(spaceId, agentId); return tie ? tie.resources.map(resource).filter(Boolean) : []; };
  const allowed = (resourceId) => state.memberships.filter((one) => one.resources.includes(resourceId)).map((one) => agent(one.agent)).filter(Boolean);
  const open = (one) => one.status === "created" || one.status === "assigned";
  // What can still be cancelled, and what an agent still has in hand: an incomplete task waits for the user, as one in review does.
  const active = (one) => open(one) || one.status === "running" || one.status === "review" || one.status === "incomplete";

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
    const tasks = state.tasks.filter((one) => !one.question);  // a question answered is no task completed
    return {
      agents: state.agents.length,
      working: state.agents.filter((one) => agentStatus(one) === "working").length,
      pending: tasks.filter(open).length,
      completed: tasks.filter((one) => one.status === "completed").length,
      review: tasks.filter((one) => one.status === "review").length,  // finished, and waiting for the user to read them
      incomplete: tasks.filter((one) => one.status === "incomplete").length,  // ran out of room: never counted as waiting for review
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
      if (one.question) continue;  // what became of a question is said under the Ask box it was asked in; its yes, above, is asked like any
      const who = assignee(one.id);
      const about = { type: "task", id: one.id, space: one.space, title: one.title, agent: who ? who.id : "" };
      if (one.status === "review") items.push({ kind: "review", ...about, why: reviewWhy(one.id) });
      else if (one.status === "incomplete") items.push({ kind: "incomplete", ...about, why: "Incomplete: ran out of room" });
      else if (one.status === "failed") items.push({ kind: "failed", ...about, why: "Failed" });
      else if (one.status === "created") items.push({ kind: "unassigned", ...about, why: "No agent assigned" });
    }
    return items;
  }

  function reviewWhy(taskId) {
    // A send-back that did not finish shows nowhere else once its version is back in review: its row says so.
    const run = rewriteOf(taskId);
    if (run && run.state === "incomplete") return "Ready for your review. The rewrite you asked for ran out of room";
    if (run && run.state === "failed") return `Ready for your review. The rewrite you asked for failed: ${run.error}`;
    return "Ready for your review";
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

  function createSpace({ name, description = "", colour, home = false, course = null, keeps = "" }) {
    // `course`: the course this Space is for, as a connected place names it ({source, name}), so what is due in it is shown
    // here and "Start on it" opens here. `keeps`: the folder its results are kept in when the user keeps one as a file.
    const made = insert("spaces", { id: fresh(), name: name.trim() || "Untitled Space", description: description.trim(), colour: colour || SPACE_COLOURS[state.spaces.length % SPACE_COLOURS.length], created: Date.now(), ...(home ? { home: true } : {}),
      ...(course && String(course.name || "").trim() ? { course: { source: String(course.source || ""), name: String(course.name).trim() } } : {}), ...(keeps ? { keeps } : {}) });
    changed({ kind: "space", text: `Created the Space ${made.name}`, space: made.id, ref: { type: "space", id: made.id } });
    return made;
  }

  function updateSpace(id, patch) {
    const one = space(id);
    if (!one) return;
    Object.assign(one, patch);
    if (!one.course || !String(one.course.name || "").trim()) delete one.course;  // tied to no course: nothing left of one
    changed();
  }

  // The Space a course has, by the course's name as the place writes it: the first one tied to it.
  // A course is one course however its spaces and capitals are written ("BIO 201", "bio  201", "BIO201"), as the engine's
  // course_key has it; never more ("Intro to C" and "Intro to C++" are two).
  const courseKey = (name) => String(name || "").normalize("NFC").toLowerCase().split(/\s+/).join("");
  // A course's Space, from whichever place lists the course: tied to the place that named it first, a row both places list (the
  // other place's) left the Space, and the course was offered for a second Space. Where two are tied to it, the one of that place.
  const spaceFor = (source, name) => {
    if (!name) return null;
    const all = state.spaces.filter((one) => one.course && courseKey(one.course.name) === courseKey(name));
    return all.find((one) => !one.course.source || !source || one.course.source === source) || all[0] || null;
  };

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

  function createAgent({ name, role = "", capabilities = [], execution = "unsure", model = "local", on = null, instructions = "", template = "", starter = "", look = null }) {
    // Its face is chosen once and kept with it, so it is the same agent wherever and whenever it is drawn.
    const cast = window.noir.cast;
    const taken = state.agents.map((one) => one.look).filter(Boolean);
    const made = insert("agents", {
      id: fresh(), name: name.trim() || "New agent", role: role.trim(), capabilities: capabilities.filter((key) => CAPABILITIES[key]),
      execution: EXECUTION[execution] ? execution : "unsure", model: isPlan(model) ? model : "local", ...(isPlan(model) && on ? { on } : {}),
      instructions: instructions.trim(), paused: false, created: Date.now(),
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
    if (!isPlan(one.model)) delete one.on;  // who a plan's model is, kept only while the agent runs on one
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
    const theirs = heldBy(id);
    // Its tasks are nobody's now: a run of its own ends here at once, as a stopped one does (a send-back's
    // task goes back to review), and what it had that can be given to someone else is created again.
    state.assignments = state.assignments.filter((tie) => tie.agent !== id);
    for (const run of state.executions) if (run.agent === id && !run.ended) { stopRun(run.id); end(run, "stopped"); }
    state.executions = state.executions.filter((run) => run.agent !== id);
    for (const item of theirs) if (letGo(item)) item.status = "created";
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
    const theirs = heldBy(agentId).filter((item) => item.space === spaceId);
    state.assignments = state.assignments.filter((tie) => !(tie.agent === agentId && theirs.some((item) => item.id === tie.task)));
    for (const run of state.executions) {
      if (run.agent !== agentId || run.space !== spaceId || run.ended) continue;
      stopRun(run.id);
      end(run, "stopped", {}, `${who.name} was removed from ${where.name} while this was running.`);
    }
    for (const item of theirs) if (letGo(item)) item.status = "created";
    state.memberships = state.memberships.filter((tie) => !(tie.space === spaceId && tie.agent === agentId));
    state.workflows = state.workflows.filter((item) => !(item.space === spaceId && item.steps.some((step) => step.agent === agentId)));
    changed({ kind: "agent", text: `Removed ${who.name} from ${where.name}`, space: spaceId, ref: { type: "agent", id: agentId } });
  }

  // A task whose agent has gone and which someone else could be given: one in review keeps its decision,
  // and a completed or cancelled one is over (r1-design 2.2). A running one is left only by a run that never was.
  const letGo = (item) => ["assigned", "running", "incomplete", "failed"].includes(item.status);

  function createTask({ space: spaceId, title, description = "", priority = "normal", suggested = "", brief = "", skill = null, question = false, about = null, lecture = null }) {
    // `about`: the thing a course site lists that this is about (an assignment, an exam), as it was known then.
    // `lecture`: the lecture its notes are of, by the place that keeps it and its id there.
    // `brief` is everything that was asked, exactly as it was written: the title is only what the task goes by.
    // `skill`: the skill it was started from, as it stood then (its name, whether what goes with the task is read
    // whole, what to gather, whether the result is one to keep as a file), so the task is the same whatever becomes of the skill.
    const made = insert("tasks", { id: fresh(), space: spaceId, title: title.trim() || "Untitled task", description: description.trim(), priority: PRIORITIES[priority] ? priority : "normal", status: "created", created: Date.now(),
      ...(suggested ? { suggested } : {}), ...(brief.trim() ? { brief: brief.trim() } : {}), ...(skill && skill.id ? { skill: { id: skill.id, name: skill.name || skill.id, reads: skill.reads || "", gather: skill.gather || [], keeps: skill.keeps || "" } } : {}),
      ...(question ? { question: true } : {}), ...(about && about.id ? { about: aboutThing(about) } : {}),
      ...(lecture && lecture.id ? { lecture: { key: String(lecture.key || ""), id: String(lecture.id), name: String(lecture.name || ""), course: String(lecture.course || "") } } : {}) });
    changed(question ? null : { kind: "task", text: `Created the task “${made.title}”`, space: spaceId, ref: { type: "task", id: made.id } });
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
    // Ended first, so a version a send-back took is back in review and stays in the Space's outputs, reading Kept.
    if (going) { stopRun(going.id); end(going, "stopped"); }
    state.executions = state.executions.filter((run) => run.task !== id);  // what it produced stays in the Space's outputs
    state.assignments = state.assignments.filter((tie) => tie.task !== id);
    state.attachments = state.attachments.filter((tie) => tie.task !== id);
    state.tasks = state.tasks.filter((item) => item.id !== id);
    // A question's answer is no output of the Space: it goes with its question.
    if (one.question) state.artifacts = state.artifacts.filter((item) => item.task !== id);
    changed({ kind: "task", text: one.question ? `Deleted the question “${one.title}”` : `Deleted the task “${one.title}”`, space: one.space });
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

  function createResource({ space: spaceId, name, kind = "folder", where = "", sample = false, shipped = "", starter = "", about = null, from = null }) {
    // `sample`: content that came with the app and is not the user's. `shipped`: a folder
    // of the app's own, found afresh when it is read. `starter`: whose first task it came with.
    // `about`: the thing a course site lists that it was added for (its instructions). `from`: the
    // connected place it is filled from by itself, and for which course (a course's lectures).
    const made = insert("resources", { id: fresh(), space: spaceId, name: name.trim() || "Untitled", kind: RESOURCE_KINDS[kind] ? kind : "note", where: where.trim(), added: Date.now(),
      ...(sample ? { sample: true } : {}), ...(shipped ? { shipped } : {}), ...(starter ? { starter } : {}), ...(about && about.id ? { about: aboutThing(about) } : {}),
      ...(from && from.key ? { from: { key: String(from.key), course: String(from.course || ""), ...(from.lecture ? { lecture: String(from.lecture) } : {}) } } : {}) });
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
    // Whether a fresh run (Start, Try again) can begin. While a result waits for review it can't: that
    // version is decided on first, or a second version would come into review beside it (R1's rule 2).
    const what = task(taskId);
    if (what && what.status === "review" && !runOf(taskId)) return { ok: false, why: WAITS_FOR_REVIEW };
    return free(taskId);
  }

  function free(taskId) {
    // What every start needs, a send-back's included: the task open to work, someone to do it, an engine to do it with.
    const what = task(taskId);
    const who = what && assignee(taskId);
    const no = (why) => ({ ok: false, why });
    if (!what) return no("");
    if (runOf(taskId)) return no("It is already running.");
    if (what.status === "completed" || what.status === "cancelled") return no(`This task is ${TASK_STATUS[what.status].toLowerCase()}.`);
    // Start read the agent's place in the task's Space, and threw where that Space had gone with the sample data.
    if (!state.spaces.some((one) => one.id === what.space)) return no(GONE_SPACE);
    if (!who) return no("Assign an agent first.");
    if (who.paused) return no(`${who.name} is paused.`);
    // A draft is one call to the plan it is written on: it needs no model on this computer.
    if (!runtime.connected && !(api && what.draft && isPlan(who.model))) return no(runtime.why || "Tasks can't be started right now.");
    if (state.executions.some((run) => run.agent === who.id && !run.ended)) return no(`${who.name} is working on another task.`);
    return { ok: true };
  }

  // What of a version goes back with a note (R1, milestone 2): the model's own words (`answer`), never the
  // text the version shows, which opens with code's lines and, for the web, names a site after each point.
  // Where it holds none of the model's words, none goes, and the engine is told why, from the version's own
  // record: code wrote it, its words were only excerpt numbers, or it was saved before versions kept them.
  function sentWith(version) {
    if (typeof version.answer !== "string") return { before: "", before_why: "older" };
    if (version.answer.trim()) return { before: version.answer };
    return { before: "", before_why: version.code_wrote ? "code" : "no_words" };
  }

  function startTask(taskId, note = "") {
    // A fresh run: Start, Try again, and Try again with a note, which only an incomplete task is offered. A
    // fresh run's note goes with the task and its material alone: nothing of an earlier version is sent.
    const verdict = canStart(taskId);
    if (!verdict.ok) return Promise.resolve(verdict);
    const text = note.trim();
    if (text && task(taskId).status !== "incomplete") return Promise.resolve({ ok: false, why: "Only an incomplete task is tried again with a note." });
    return launch(taskId, text, null);
  }

  function sendBack(taskId, note) {
    // The version in review is written again from its own words and the note. Only that version is ever sent back.
    if (!note.trim()) return Promise.resolve({ ok: false, why: "Say what should be different." });
    const back = inReview(taskId);
    if (!back) return Promise.resolve({ ok: false, why: NOTHING_IN_REVIEW });
    // "Assign an agent first" would be untrue here: a task in review can't be given to anyone.
    if (!assignee(taskId)) return Promise.resolve({ ok: false, why: NOBODY_ASSIGNED });
    const verdict = free(taskId);
    if (!verdict.ok) return Promise.resolve(verdict);
    return launch(taskId, note.trim(), back);
  }

  const aboutOf = (what) => {
    const where = space(what.space), course = (what.about && what.about.course) || (where && where.course && where.course.name) || "";
    return course ? { course, ...(what.about ? { thing: what.about.id } : {}) } : {};
  };

  async function launch(taskId, note, back) {
    const what = task(taskId);
    const who = assignee(taskId);
    const may = membership(what.space, who.id).resources;
    // The record of every run is kept, the newest RUNS_KEPT of them: the oldest finished ones go first.
    const over = state.executions.filter((one) => one.ended).length - RUNS_KEPT + 1;
    if (over > 0) { const going = state.executions.filter((one) => one.ended).slice(0, over); state.executions = state.executions.filter((one) => !going.includes(one)); }
    // A send-back's run says which version it took, and the version it makes says which one it came from.
    const run = insert("executions", { id: fresh(), task: taskId, agent: who.id, space: what.space, state: "starting", started: Date.now(), ended: 0,
      way: "", model: "", steps: [], text: "", sources: [], approval: null, note, error: "", seconds: 0, ...(back ? { sentBack: back.id } : {}), ...(what.question ? { question: true } : {}) });
    const was = what.status;
    what.status = "running";
    // The version taken is being written again: it waits for nobody meanwhile. Marked now, before the engine
    // answers, since its events can come before its answer does; put back if the engine won't take it.
    if (back) back.state = "earlier";
    changed();
    const answer = await api.start({
      run: run.id, note, ...(back ? sentWith(back) : { before: "" }),
      // Which course it is for, and which thing of it: the app's side holds it to what the user said that course lets AI do.
      ...aboutOf(what), ...(what.question ? { question: true } : {}),
      agent: { name: who.name, role: who.role, instructions: who.instructions, capabilities: who.capabilities, execution: who.execution, model: who.model },
      // What was asked goes to the engine whole: the words as they were written, where they were kept.
      task: what.brief ? { title: what.brief, description: "" } : { title: what.title, description: what.description },
      // A task started from a skill that reads all of what goes with it: the engine reads a long text whole, part by part.
      ...(what.skill && what.skill.reads ? { reads: what.skill.reads, gather: what.skill.gather || [] } : {}),
      // A first draft of an assignment: the days its lectures are chosen between, and, sent back, the draft as it stood,
      // part by part, with whose each part is. The engine gives the user's own parts back word for word.
      ...(what.draft ? { draft: { since: what.draft.since || "", until: what.draft.until || "", ...(what.about ? { thing: what.about.id, title: what.about.title, course: what.about.course } : {}), ...(what.draft.questions && what.draft.questions.length ? { questions: what.draft.questions } : {}),
        ...(back && back.draft ? { before: back.draft.parts.map((part) => ({ part: part.part, answer: part.answer, by: part.by })) } : {}) } } : {}),
      resources: attached(taskId).map((one) => ({ name: one.name, kind: one.kind, where: placeOf(one), allowed: may.includes(one.id) })),
    });
    if (!answer.ok) {  // the engine wouldn't take it: nothing ran, so nothing is left behind
      state.executions = state.executions.filter((one) => one !== run);
      if (task(taskId) === what && what.status === "running") what.status = was;
      if (back && back.state === "earlier") back.state = "review";
      changed();
      return answer;
    }
    changed({ kind: "run", text: what.question ? `Asked ${who.name}: “${what.title}”` : `${who.name} started “${what.title}”`, space: what.space, ref: { type: "task", id: taskId } });
    return { ok: true };
  }

  // ------------------------------------------------------------ asking a Space's documents
  //
  // A question is asked of the documents an agent of the Space may read there: a task of its own kind, given to
  // that agent with those folders and started at once, by the same start and the same engine as any. Its answer
  // needs no decision, so it is not put up for review: it is the task's version, marked as an answer, and the
  // task is over. Nothing here reads a document or decides how the question is answered: the engine does.

  function askers(spaceId) {
    // Who here can answer from documents, and from which: an agent that reads folders, with folders of this Space it may use.
    return members(spaceId).filter((one) => one.capabilities.includes("documents"))
      .map((one) => ({ agent: one, folders: access(spaceId, one.id).filter((item) => item.kind === "folder") }))
      .filter((one) => one.folders.length);
  }

  // A thing a course site lists (an assignment, an exam), as what was added or asked about it keeps it: its id there, with its
  // name and course, since an id moves when a course is renamed or a second place lists the thing.
  // The day a thing is due, on this computer's calendar: "" where it has no date.
  const dayOfThing = (thing) => {
    if (!thing || !thing.due) return "";
    if (thing.day) return String(thing.due).slice(0, 10);
    const at = new Date(thing.due);
    return Number.isNaN(at.getTime()) ? "" : `${at.getFullYear()}-${String(at.getMonth() + 1).padStart(2, "0")}-${String(at.getDate()).padStart(2, "0")}`;
  };
  const aboutThing = (thing) => ({ id: String(thing.id), title: String(thing.title || ""), course: String(thing.course || ""), ...(thing.day && typeof thing.day === "string" ? { day: thing.day } : dayOfThing(thing) ? { day: dayOfThing(thing) } : {}) });
  // The same thing under another id (its other place's, once the first is disconnected) is known by its name and its course.
  // The name as the app's side pairs two places' names: capitals, spaces and punctuation set aside, but not between two
  // digits ("HW 1.2" is not "HW 12"). By capitals and spacing alone, what was added on "Lab Report #3" was lost when that
  // row became the other place's "Lab report 3".
  const nameKey = (title) => {
    let out = "";
    let gap = false;
    for (const ch of String(title || "").normalize("NFC").toLowerCase()) {
      if (/[\p{L}\p{N}\p{M}]/u.test(ch)) {
        if (gap && /\p{Nd}$/u.test(out) && /\p{Nd}/u.test(ch)) out += ".";
        out += ch;
        gap = false;
      } else gap = true;
    }
    return out;
  };
  // And by its day, where both have one: a weekly quiz of one name is a different thing each week, and by name and course
  // alone what was pasted for the first showed under every later one, and a question about one was listed under all.
  // Never where one place gives each a number of its own, and the numbers differ: two "Peer review"s of one course, one day or none,
  // were one thing by name, and the checked draft of the first was ready to go into the second's page (review, 26 December 2026).
  const NUMBERED = /^(.+):(\d+)$/;
  const another = (one, other) => { const [mine, theirs] = [NUMBERED.exec(one), NUMBERED.exec(other)]; return Boolean(mine && theirs && mine[1] === theirs[1] && mine[2] !== theirs[2]); };
  const isAbout = (about, thing) => Boolean(about && thing) && ([thing.id, ...(thing.merged || [])].includes(about.id)
    || (![thing.id, ...(thing.merged || [])].some((id) => another(about.id, id)) && Boolean(nameKey(about.title)) && nameKey(about.title) === nameKey(thing.title) && courseKey(about.course) === courseKey(thing.course)
      && (!about.day || !dayOfThing(thing) || about.day === dayOfThing(thing))));
  // What was added for it in a Space (its instructions, as a file or as pasted words), the questions asked about it, and the tasks started on it.
  const materialOf = (spaceId, thing) => state.resources.filter((one) => one.space === spaceId && isAbout(one.about, thing));
  const questionsAbout = (thing) => state.tasks.filter((one) => one.question && isAbout(one.about, thing)).reverse();
  const worksOn = (thing) => state.tasks.filter((one) => !one.question && isAbout(one.about, thing)).reverse();

  function answerers(spaceId, thing) {
    // Who can answer a question about one thing, and from what. Two ways, kept apart (`from`): "added", from what was added for
    // the thing (its instructions), by an agent that works on text; and "folders", from the folders an agent that reads folders
    // may read here (the course's lectures). The first there is, is the one asked unless the user chooses the other.
    // One agent was first asked with both at once. Played with the real engine and built-in model (21 Dec 2026, the probes in
    // evals/school/coursework): with the instructions beside a folder of lectures, "Which zone is it about?" was answered "the
    // excerpts do not contain information about Problem set 5", three times of three, the folder's agent being told to answer
    // only from its numbered excerpts; with the instructions kept as files in a folder it reads, the long lecture took every
    // excerpt and 3 of 6 questions were right. Each way alone is asked what it reads well.
    const material = materialOf(spaceId, thing).filter((one) => one.kind !== "folder");
    const added = material.length ? members(spaceId).filter((one) => one.capabilities.includes("text")).map((one) => ({ from: "added", agent: one, folders: [], material })) : [];
    return [...added, ...askers(spaceId).map((one) => ({ ...one, from: "folders", material: [] }))];
  }

  const NOTHING_TO_ANSWER_FROM = "There is nothing here to answer from yet. Add this assignment's instructions, or give an agent that reads folders a folder of this Space.";

  function answererFor(spaceId, thing, from = "", agentId = "") {
    // The one a question would go to, of those that can answer it that way: the one named, else the first that is free,
    // else the first. The page says who that is before anything is asked: said as the first of them whatever it was at,
    // the line named an agent on this computer while the question went to one that runs on a plan.
    const every = thing ? answerers(spaceId, thing) : askers(spaceId);
    const way = thing && every.some((one) => one.from === from) ? from : thing && every[0] ? every[0].from : "";
    const all = thing ? every.filter((one) => one.from === way) : every;
    return all.find((each) => each.agent.id === agentId) || all.find((each) => !each.agent.paused && !state.executions.some((run) => run.agent === each.agent.id && !run.ended)) || all[0] || null;
  }

  async function ask(spaceId, text, agentId = "", thing = null, from = "") {
    // `thing`: the question is about one thing a course site lists. It is kept with it. `from` says which way it is answered
    // ("added": from what was added for that thing, which then goes with the question and is given to the agent that answers,
    // in this Space, as anything it reads is; "folders": from the folders an agent may read here). With none said, the first there is.
    const words = String(text || "").trim();
    if (!words) return { ok: false, why: "Write the question first." };
    const one = answererFor(spaceId, thing, from, agentId);
    if (!one) return { ok: false, why: thing ? NOTHING_TO_ANSWER_FROM : NO_ASKER };
    // What it goes by in a small place, its first sentence, as any task's; the whole question is what the engine is handed.
    const { title, description } = window.noir.giving ? window.noir.giving.titleOf(words) : { title: words.slice(0, 80), description: "" };
    let made = null;
    const given = [];  // what this question gave the agent to read, to be taken back if nothing runs
    const tie = membership(spaceId, one.agent.id);
    quietly(() => {
      made = createTask({ space: spaceId, title, description, brief: words, question: true, about: thing });
      insert("assignments", { id: fresh(), task: made.id, agent: one.agent.id, assigned: Date.now() });
      made.status = "assigned";
      for (const piece of one.material || []) if (tie && !tie.resources.includes(piece.id)) { tie.resources.push(piece.id); given.push(piece.id); }  // may read it, here only
      for (const given of [...one.folders, ...(one.material || [])]) insert("attachments", { id: fresh(), resource: given.id, task: made.id });
    });
    const started = await startTask(made.id);
    if (!started.ok) {
      // Nothing ran: the question is not left behind as a task nobody started. Why is said where it was asked.
      // Nor is what it would have read left given: the agent read nothing.
      quietly(() => {
        state.assignments = state.assignments.filter((each) => each.task !== made.id); state.attachments = state.attachments.filter((each) => each.task !== made.id); state.tasks = state.tasks.filter((item) => item !== made);
        if (tie) tie.resources = tie.resources.filter((id) => !given.includes(id));
      });
      return started;
    }
    return { ok: true, task: made };
  }

  // ------------------------------------------------------------ a first draft of an assignment
  //
  // A draft is a task like any other, about one thing a course site lists, done by an agent of the course's Space
  // that works on text. It is given, in that Space, what was added for the thing (its instructions) and the Space's
  // folders, and the engine's own code chooses which of their files the draft rests on. The engine writes it in one
  // call and flags what code can decide (concierge/drafting.py). It comes back as parts and is put up for review
  // like any result. Nothing here reads a file, chooses a lecture or judges a draft.

  const drafters = (spaceId) => members(spaceId).filter((one) => one.capabilities.includes("text"));
  function drafterFor(spaceId, agentId = "") {
    // Who a draft would go to: the one named, else one that runs on a plan and is free, else one on a plan, else the
    // first that works on text (which the engine then refuses, with why: a draft is written on a plan's model).
    const all = drafters(spaceId);
    const busy = (one) => one.paused || state.executions.some((run) => run.agent === one.id && !run.ended);
    return all.find((one) => one.id === agentId) || all.find((one) => isPlan(one.model) && !busy(one)) || all.find((one) => isPlan(one.model)) || all[0] || null;
  }
  const draftsOf = (thing) => state.tasks.filter((one) => one.draft && isAbout(one.about, thing)).reverse();
  // What a draft is given: what was added for the thing, and the folders of its Space.
  const draftGiven = (spaceId, thing) => [...materialOf(spaceId, thing).filter((one) => one.kind !== "folder"), ...resourcesIn(spaceId).filter((one) => one.kind === "folder")];

  // Whether this agent has drafted here before, on what it runs on now: what a draft gives it, and where that goes, was
  // said and agreed to then, once for each Space.
  const draftedHere = (spaceId, who) => state.executions.some((run) => {
    const what = task(run.task);
    return run.agent === who.id && run.space === spaceId && what && what.draft && run.plan && run.plan.key === who.model;
  });

  async function draft(spaceId, thing, { since = "", agentId = "", questions = [] } = {}) {
    // Start a first draft of one thing, or start its draft again where the last try made none. What the agent is given
    // for it, in this Space, is said by the page before this is called; it is given here, and taken back if nothing runs.
    // `since`: the day the one before it of its kind was due, where one is listed. `questions`: the labels of the page's own
    // questions, where the app's side found them, so the writer answers each by its own number.
    const given = draftGiven(spaceId, thing);
    if (!given.some((one) => one.kind !== "folder")) return { ok: false, why: NOTHING_TO_DRAFT_FROM };
    let made = draftsOf(thing).find((one) => one.space === spaceId && one.status !== "completed" && one.status !== "cancelled") || null;
    const who = (made && assignee(made.id)) || drafterFor(spaceId, agentId);
    if (!who) return { ok: false, why: NO_DRAFTER };
    const tie = membership(spaceId, who.id);
    const isNew = !made;
    const mine = [];  // what this start gave the agent to read, to be taken back if nothing runs
    quietly(() => {
      if (!made) made = createTask({ space: spaceId, title: thing.title, brief: `A first draft of ${thing.title}${thing.course ? `, for ${thing.course}` : ""}.`, about: thing });
      const labels = (Array.isArray(questions) ? questions : []).map((one) => String(one || "").slice(0, 24)).filter(Boolean).slice(0, 60);
      made.draft = { since: String(since || ""), until: dayOfThing(thing), ...(labels.length ? { questions: labels } : {}) };
      if (!assignee(made.id)) { insert("assignments", { id: fresh(), task: made.id, agent: who.id, assigned: Date.now() }); if (made.status === "created") made.status = "assigned"; }
      for (const piece of given) {
        if (tie && !tie.resources.includes(piece.id)) { tie.resources.push(piece.id); mine.push(piece.id); }  // may read it, here only
        if (!state.attachments.some((each) => each.task === made.id && each.resource === piece.id)) insert("attachments", { id: fresh(), resource: piece.id, task: made.id });
      }
    });
    const started = await startTask(made.id);
    if (!started.ok) {
      // Nothing ran: a draft nobody started is not left behind, nor is what it would have read left given.
      quietly(() => {
        if (isNew) { state.assignments = state.assignments.filter((each) => each.task !== made.id); state.attachments = state.attachments.filter((each) => each.task !== made.id); state.tasks = state.tasks.filter((item) => item !== made); }
        if (tie) tie.resources = tie.resources.filter((id) => !mine.includes(id));
      });
      return started;
    }
    return { ok: true, task: made };
  }

  // ------------------------------------------------------------ notes of a lecture
  //
  // A task like any other, started from a skill as it stands and given the lecture's own file: made on the user's press, on
  // the course's page. The lecture it is of is kept with it, so that page can say its notes are there.

  const notesOf = (key, id) => state.tasks.filter((one) => one.lecture && one.lecture.key === key && one.lecture.id === id && one.status !== "cancelled").pop() || null;

  async function notes(spaceId, lecture, got, skill, agentId) {
    // `got`: what the app's side hands over of it, a file's place or, in a practice run, the words. A try that came to
    // nothing is started again as the task it was.
    const who = agent(agentId);
    const tie = membership(spaceId, agentId);
    if (!who || !tie || !skill || !skill.ask) return { ok: false, why: "" };
    const before = notesOf(lecture.key, lecture.id);
    let made = before && before.space === spaceId && !artifactsOf(before.id).length ? before : null;
    const isNew = !made;
    let piece = state.resources.find((one) => one.space === spaceId && one.from && one.from.lecture === lecture.id && one.from.key === lecture.key) || null;
    const newPiece = !piece;
    let mine = false;  // whether this start gave the agent the file to read, to be taken back if nothing runs
    quietly(() => {
      if (!piece) piece = createResource({ space: spaceId, name: lecture.name, kind: got.kind === "file" ? "file" : "note", where: got.path || got.text || "", from: { key: lecture.key, course: lecture.course, lecture: lecture.id } });
      if (!made) made = createTask({ space: spaceId, title: `Notes on ${lecture.name}`, brief: skill.ask, skill, lecture });
      if (!assignee(made.id)) insert("assignments", { id: fresh(), task: made.id, agent: agentId, assigned: Date.now() });
      if (made.status === "created") made.status = "assigned";
      if (!tie.resources.includes(piece.id)) { tie.resources.push(piece.id); mine = true; }  // may read it, here only
      if (!state.attachments.some((each) => each.task === made.id && each.resource === piece.id)) insert("attachments", { id: fresh(), resource: piece.id, task: made.id });
    });
    const started = await startTask(made.id);
    if (!started.ok) {
      quietly(() => {
        if (isNew) { state.assignments = state.assignments.filter((each) => each.task !== made.id); state.attachments = state.attachments.filter((each) => each.task !== made.id); state.tasks = state.tasks.filter((item) => item !== made); }
        if (mine) tie.resources = tie.resources.filter((id) => id !== piece.id);
        if (newPiece) state.resources = state.resources.filter((one) => one !== piece);
      });
      return started;
    }
    return { ok: true, task: made };
  }

  function draftChanges() {
    // What the user changed in drafts, and what they asked to have changed, for the app's side to learn how they write from
    // (concierge/writing.py). Only a part that was Noir's in the version it was changed from: their own words are no draft of Noir's.
    const titleOf = (what, otherwise) => (what && what.about && what.about.title) || (what && what.title) || otherwise;
    const changes = [];
    for (const one of state.artifacts) {
      const from = one.edited && one.draft && one.from ? artifact(one.from) : null;
      if (!from || !from.draft) continue;
      const asks = (one.material || []).map((each) => each.text || "").join("\n");
      one.draft.parts.forEach((part, at) => {
        const was = from.draft.parts[at];
        if (was && was.by === "noir" && part.by !== "noir") changes.push({ id: `${one.id}/${at}`, draft: one.task, title: titleOf(task(one.task), one.name), before: was.answer, after: part.answer, asks, pasted: Boolean(part.pasted) });
      });
    }
    const notes = state.executions.filter((run) => run.note && run.sentBack && (task(run.task) || {}).draft)
      .map((run) => ({ id: run.id, draft: run.task, title: titleOf(task(run.task), ""), says: run.note }));
    return { changes, notes };
  }

  function ownVersion(one) {
    // The user's own version of a draft, to be changed: the one that is already theirs, or a copy that takes the place of Noir's,
    // which is kept as it was written. It stands where that one stood: waiting for them, or checked.
    if (one.edited) return one;
    const mine = insert("artifacts", { id: fresh(), space: one.space, task: one.task, agent: "", by: "You", run: "", name: one.name, text: "", sources: one.sources || [], created: Date.now(),
      state: one.state, material: one.material || [], note: "", way: one.way || "", seconds: 0, answer: "", from: one.id, edited: true,
      draft: { ...one.draft, parts: one.draft.parts.map((part) => ({ ...part })), flags: (one.draft.flags || []).map((flag) => ({ ...flag })) } });
    one.state = "earlier";
    return mine;
  }
  const rewritten = (mine) => {
    mine.answer = mine.draft.parts.map((each) => each.answer).filter(Boolean).join("\n\n");
    mine.text = window.noir.giving ? window.noir.giving.draftText(mine.draft) : mine.answer;
  };

  function addCredit(versionId, name, text, wrote) {
    // The user's line on how they used AI, as a part of their own at the end of the draft, or in place of the one there. It may be
    // added to a draft they checked already: it changes nothing they read, and is what is left to do before handing it in.
    // `wrote`: the line as code had it, so the page can tell when the draft's record has moved on.
    const one = artifact(versionId);
    const words = String(text || "").trim();
    if (!one || !one.draft || !(inReview(one.task) === one || one.state === "approved")) return { ok: false, why: NOT_YOURS_TO_CHANGE };
    if (!words) return { ok: false, why: "Write the line first." };
    const mine = ownVersion(one);
    const part = { part: name, answer: words, rests_on: "", needs: "", unsure: false, why: "", by: "you", wrote };
    const at = mine.draft.parts.findIndex((each) => each.part === name);
    if (at < 0) mine.draft.parts.push(part); else mine.draft.parts[at] = part;
    rewritten(mine);
    const what = task(one.task);
    changed({ kind: "task", text: `You said how you used AI in “${what ? what.title : one.name}”`, space: one.space, ref: { type: "artifact", id: mine.id } });
    return { ok: true, version: mine };
  }

  function settlePart(versionId, at, name, how, text = "", pasted = false) {
    // What the user does, as they hand a checked draft in, about a question that still needs something of them: writes it ("write"), leaves
    // it out ("leave"), puts it back ("back"), or sends it as it stands ("as_is"). `at` is -1 for a question the draft has no part for.
    const one = artifact(versionId);
    const words = String(text || "").trim();
    if (!one || !one.draft || (at >= 0 && !one.draft.parts[at]) || !(inReview(one.task) === one || one.state === "approved")) return { ok: false, why: NOT_YOURS_TO_CHANGE };
    if (how === "write" && !words) return { ok: false, why: "Write it first, or leave it out." };
    if (at < 0 && !["write", "leave"].includes(how)) return { ok: false, why: NOT_YOURS_TO_CHANGE };
    const mine = ownVersion(one);
    if (at < 0) mine.draft.parts.push({ part: name, answer: "", rests_on: "", needs: "", unsure: false, why: "", by: "you" });
    const part = mine.draft.parts[at < 0 ? mine.draft.parts.length - 1 : at];
    if (how === "write") {
      Object.assign(part, { answer: words, by: part.by === "you" ? "you" : "changed", needs: "", unsure: false, why: "", left: false, ...(pasted ? { pasted: true } : {}) });
      mine.draft.flags = mine.draft.flags.filter((flag) => flag.part !== part.part);
    } else if (how === "as_is") part.needs = "";  // their word that nothing more goes in: the words stay Noir's
    else part.left = how === "leave";
    rewritten(mine);
    const what = task(one.task);
    changed(mine === one ? null : { kind: "task", text: `You changed the draft of “${what ? what.title : one.name}”`, space: one.space, ref: { type: "artifact", id: mine.id } });
    return { ok: true, version: mine };
  }

  function editPart(versionId, at, text, pasted = false) {
    // The user's own words in a draft. Only the version that waits for them, or the one they checked, can be changed, and what Noir wrote is kept
    // as it wrote it: the first change makes a version of the user's own from it, which waits in its place, and later
    // changes are made to that one. The part is theirs from then on: when the draft is sent back, the engine gives it
    // back word for word, and what code flagged about Noir's words there no longer applies. `pasted`: text was pasted into
    // it, so it shows nothing of how they write.
    const one = artifact(versionId);
    const words = String(text || "").trim();
    if (!one || !one.draft || !one.draft.parts[at] || !(inReview(one.task) === one || one.state === "approved")) return { ok: false, why: NOT_YOURS_TO_CHANGE };
    if (!words) return { ok: false, why: "Write the part first. To drop it, tell Noir what to change." };
    if (words === one.draft.parts[at].answer) return { ok: true, version: one };
    const mine = ownVersion(one);
    const part = mine.draft.parts[at];
    Object.assign(part, { answer: words, by: part.by === "you" ? "you" : "changed", unsure: false, why: "", ...(pasted ? { pasted: true } : {}) });
    mine.draft.flags = mine.draft.flags.filter((flag) => flag.part !== part.part);
    rewritten(mine);
    const what = task(one.task);
    changed(mine === one ? null : { kind: "task", text: `You changed the draft of “${what ? what.title : one.name}”`, space: one.space, ref: { type: "artifact", id: mine.id } });
    return { ok: true, version: mine };
  }

  function heard(event) {
    // What the engine says happened to a run. This is the only place a run moves on, and
    // the only place a task becomes running, review, incomplete or failed.
    const run = state.executions.find((one) => one.id === event.run);
    if (!run || run.ended) return;
    const what = task(run.task);
    const who = agent(run.agent);
    const name = who ? who.name : "An agent";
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
    // A run whose answer is written on a plan says so with its start: who writes, through which plan, at which company.
    if (event.type === "Started") { Object.assign(run, { state: "running", way: event.way, model: event.model, began: now, stages: event.stages || [], ...(event.plan ? { plan: event.plan } : {}) }); return changed(); }
    if (event.type === "Step") { if (run.state !== "running") run.state = "running"; run.steps.push(told()); return changed(); }
    if (event.type === "Approval") {
      run.state = "asking";
      run.steps.push({ when: now, text: event.text, stage: "ask" });
      run.approval = { text: event.text, detail: event.detail, yes: event.yes, no: event.no };
      // What a yes would set going, where the engine says it with the question: still only a plan, none of it reached.
      if (event.stages && !(run.stages || []).length) Object.assign(run, { stages: event.stages, way: event.way || run.way });
      return changed({ kind: "run", text: `${name} needs a yes: ${event.text}`, ...about });
    }
    const how = { Finished: "finished", Incomplete: "incomplete", Failed: "failed" }[event.type] || "stopped";  // stopped by the user, or a no
    changed(end(run, how, event));
  }

  // Every way a run ends comes here (R1's rule 3): an end the engine told (`heard`), the window closed while
  // it went (`start`), its task deleted, its agent deleted or removed, the sample agents cleared. `how` is
  // "finished", "incomplete", "failed" or "stopped"; `event` is what the engine said, if it said anything;
  // `why` is the window's own reason for an end the engine never told. It moves the run, the task and the
  // versions together and hands back the line for the activity, which the caller writes down.
  function end(run, how, event = {}, why = "") {
    const now = Date.now();
    const what = task(run.task);
    const back = run.sentBack ? artifact(run.sentBack) : null;  // the version a send-back took, if it is still there
    const who = agent(run.agent);
    const name = who ? who.name : "An agent";
    const title = what ? what.title : "a task";
    const about = { space: run.space, ref: what ? { type: "task", id: what.id } : null };
    run.ended = now;
    run.approval = null;
    if (typeof event.at === "number") run.last = event.at;  // when it ended, by the engine's clock
    if (why) run.error = why;
    // What the engine told of the end is kept on the run's record as it came, whatever then becomes of it.
    if (how === "finished" || how === "incomplete") {
      Object.assign(run, { text: typeof event.text === "string" ? event.text : run.text, sources: event.sources || [], seconds: event.seconds || 0, model: event.model || run.model });
      // Written on a plan: who wrote, what the plan's app counted, and what was sent, by name, as the engine said it.
      if (event.plan) run.plan = event.plan;
      // The engine's whole account of what became of each source, kept as it came; nothing on the screen draws it.
      if (event.coverage) run.coverage = event.coverage;
    }
    // Ran out of room: why, in the engine's words with its counts, how far it got, and a broken form's whole reply.
    if (how === "incomplete") Object.assign(run, { why: event.why || "", cut_off: event.cut_off || null, ...(event.raw ? { raw: event.raw } : {}) });
    if (how === "failed") {
      // With why it failed comes the stage it was in, which may be one it had told no step of yet, and what kind of trouble it was.
      Object.assign(run, { error: event.text || "", ...(event.stage ? { stuck: event.stage } : {}) });
      for (const key of ["cause", "used", "call", "raw", "ollama", "said"]) if (event[key] !== undefined) run[key] = event[key];
    }
    if (what && what.status === "cancelled") {
      // Cancelled stays cancelled, whatever end then arrives: no version is made, and the version a send-back took
      // goes back to the state it had. What the run wrote stays on its record.
      run.state = "stopped";
      run.steps.push({ when: now, text: AFTER_CANCEL });
      if (!run.error && ENDED_AFTER_CANCEL[how]) run.error = ENDED_AFTER_CANCEL[how];
      if (back && back.state === "earlier") back.state = "review";
      return { kind: "run", text: `“${title}” ended after it was cancelled`, ...about };
    }
    run.state = { finished: "review", incomplete: "incomplete", failed: "failed" }[how] || "stopped";
    let made = null;
    if (how === "finished" || how === "incomplete") {
      // A result keeps what it was made from and what was asked for, so it can be read again as it was, whatever changes later.
      // With it go the model's own words apart from code's lines (`answer`, what a send-back gives the model), whether code
      // wrote it, and, for a send-back, the version it came from. An incomplete one keeps why and how far it got: it is
      // kept and read, and never decided on.
      made = insert("artifacts", { id: fresh(), space: run.space, task: run.task, agent: run.agent, by: name, run: run.id, name: title, text: run.text, sources: run.sources, created: now,
        state: how === "finished" ? (what && what.question ? "answer" : "review") : "incomplete", material: event.material || [], note: run.note || "", way: run.way || "", seconds: run.seconds,
        ...(typeof event.answer === "string" ? { answer: event.answer } : {}), ...(event.code_wrote ? { code_wrote: true } : {}), ...(run.sentBack ? { from: run.sentBack } : {}),
        ...(event.parts ? { parts: event.parts } : {}),  // noted part by part: how many parts the engine read it in
        ...(event.draft ? { draft: event.draft } : {}),  // a first draft: its parts, whose each is, what it rests on, what code flagged
        ...(how === "incomplete" ? { why: run.why, cut_off: run.cut_off } : {}) });
    }
    // A send-back that does not finish puts the version it took back in review, so it is never left earlier and hidden.
    if (how !== "finished" && back && back.state === "earlier") back.state = "review";
    if (what) what.status = settled(what.id, how);
    // A question answered waits for nothing: its answer is no version for review, and the run that answered it is done.
    // The question itself is not completed, a word only approving gives: it stands as asked, and can be asked again.
    if (how === "finished" && what && what.question) { run.state = "done"; return { kind: "run", text: `${name} answered “${title}”`, space: run.space, ref: { type: "task", id: what.id } }; }
    if (how === "finished") return { kind: "run", text: `${name} finished “${title}”. It is ready for review.`, space: run.space, ref: { type: "artifact", id: made.id } };
    if (how === "incomplete") return { kind: "run", text: `${name} ran out of room on “${title}”. What it wrote is kept.`, space: run.space, ref: { type: "artifact", id: made.id } };
    if (how === "failed") return { kind: "run", text: `“${title}” failed: ${run.error}`, ...about };
    return { kind: "run", text: `Stopped “${title}”`, ...about };
  }

  function settled(taskId, how) {
    // Where a task stands once a run of it is over, from the versions there are: in review if one is, else as
    // the run ended. A send-back's version is back in review by now unless it finished; one deleted meanwhile is not.
    if (artifactsOf(taskId).some((one) => one.state === "review")) return "review";
    return { incomplete: "incomplete", failed: "failed" }[how] || (assignee(taskId) ? "assigned" : "created");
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
    // The user has looked at the result and says it is done: the version in review, and the run that made it.
    const what = task(taskId);
    const result = inReview(taskId);
    if (!result) return { ok: false, why: NOTHING_IN_REVIEW };
    what.status = "completed";
    result.state = "approved";
    const run = state.executions.find((one) => one.id === result.run);  // if its record is still kept
    if (run) run.state = "done";
    changed({ kind: "task", text: `Approved “${what.title}”`, space: what.space, ref: { type: "task", id: taskId } });
    return { ok: true };
  }

  function keptAs(versionId, told) {
    // A version the user kept as a file: where, as the app's side wrote it, and what was put beside it. The window
    // writes nothing itself, and this is set only from that side's answer to the user's own press.
    const one = artifact(versionId);
    if (!one || !told || !told.path) return;
    one.kept = { path: told.path, also: told.also || [], when: Date.now() };
    changed({ kind: "task", text: `Kept “${one.name}” as ${told.path}`, space: one.space, ref: { type: "artifact", id: one.id } });
  }

  function deleteArtifact(id) {
    const one = artifact(id);
    if (!one) return;
    // The version in review gone, nothing waits for a decision: the task is given back as a stopped fresh run leaves it.
    const what = inReview(one.task) === one ? task(one.task) : null;
    state.artifacts = state.artifacts.filter((item) => item.id !== id);
    if (what) what.status = assignee(what.id) ? "assigned" : "created";
    changed({ kind: "run", text: `Deleted the output “${one.name}”`, space: one.space });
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
    // A sample agent's tasks that stay are nobody's now, as when an agent is deleted: their runs end here, as a
    // stopped one does (a send-back's task goes back to review), and what could be given to someone else is created again.
    const theirs = state.assignments.filter((tie) => agents.includes(tie.agent) && !tasks.includes(tie.task)).map((tie) => task(tie.task)).filter(Boolean);
    state.assignments = state.assignments.filter((tie) => !tasks.includes(tie.task) && !agents.includes(tie.agent));
    state.attachments = state.attachments.filter((tie) => !tasks.includes(tie.task) && !resources.includes(tie.resource));
    state.workflows = state.workflows.filter((item) => !spaces.includes(item.space) && !item.steps.some((step) => agents.includes(step.agent)));
    for (const run of state.executions) if (!run.ended && (tasks.includes(run.task) || agents.includes(run.agent) || spaces.includes(run.space))) { stopRun(run.id); end(run, "stopped"); }
    state.executions = state.executions.filter((run) => !tasks.includes(run.task) && !agents.includes(run.agent) && !spaces.includes(run.space));
    state.artifacts = state.artifacts.filter((item) => !spaces.includes(item.space));
    for (const kind of ["spaces", "agents", "tasks", "resources"]) state[kind] = state[kind].filter((item) => !old(item));
    for (const item of theirs) if (letGo(item) && !assignee(item.id)) item.status = "created";
    for (const item of state.tasks) if (item.status === "assigned" && !assignee(item.id)) item.status = "created";
    // A task of the user's own whose result went with a sample Space has nothing in review: it is given back.
    for (const item of state.tasks) if (item.status === "review" && !inReview(item.id)) item.status = assignee(item.id) ? "assigned" : "created";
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
    CAPABILITIES, EXECUTION, MODELS, isPlan, runsOn, PRIORITIES, RESOURCE_KINDS, SPACE_COLOURS, LIFECYCLE, TASK_STATUS, AGENT_STATUS, SECTIONS, SPANS,
    AFTER_CANCEL, NOBODY_ASSIGNED, NO_ASKER, NOTHING_TO_ANSWER_FROM, NO_DRAFTER, NOTHING_TO_DRAFT_FROM, drafters, drafterFor, draftsOf, draftGiven, draftedHere, draft, notesOf, notes, editPart, addCredit, settlePart, draftChanges, dayOfThing, questionsIn, askers, ask, answererFor, spaceFor, courseKey, aboutThing, isAbout, materialOf, questionsAbout, worksOn, answerers,
    start, on: (listener) => listeners.push(listener), isReady: () => ready, isKept: () => kept, keptWhy: () => keptWhy, unsaved: () => unsaved, inApp: () => Boolean(api), api: () => api,
    runtime: () => runtime, checkRuntime, canStart, startTask, heard, answerRun, stopRun, approve, sendBack, deleteArtifact, inReview, rewriteOf, sentWith, keptAs,
    RUNS_KEPT, quietly, starter: () => state.starter, setStarter, intro: () => state.intro, setIntro, placeOf, taskState,
    artifact, artifactsOf, runOf, runsOf, runsBy, stillFailed,
    all: (kind) => state[kind], prefs: () => state.prefs, events: () => state.events,
    space, agent, task, resource, workflow, find, membership, members, spacesOf, tasksIn, resourcesIn, artifactsIn, workflowsIn,
    assignee, tasksOf, attached, tasksWith, access, allowed, agentStatus, currentTask, stats, attention, layout, hasSample, open, active,
    createSpace, updateSpace, deleteSpace, createAgent, updateAgent, pause, deleteAgent, addToSpace, removeFromSpace,
    createTask, updateTask, deleteTask, assign, unassign, cancelTask, createResource, deleteResource, grant, revoke, attach, detach,
    createWorkflow, deleteWorkflow, setSection, swapSections, moveBlock, resetLayout, setPref, clearSample, reset,
  };
})();
