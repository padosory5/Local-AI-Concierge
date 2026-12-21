"use strict";

// What a new workspace starts with, and the short introduction to it.
//
// Three ideas are kept apart here:
//   a template   a reusable configuration: a name, what it is for, what it can do. The
//                "New agent" form can start from one. This is the seed of a library.
//   a starter    an agent made from a template for a new workspace, once. It is a real,
//                saved agent like any other: it can be renamed, changed or removed, and
//                it does not come back by itself.
//   a custom     an agent the user made from scratch. Nothing here touches those.
//
// A new workspace is given one Space, the three starters in it, and one task for each
// that can be started as it is. Every one of those tasks goes down a road the engine
// really has (text, a folder's documents, one web search), and the web one still asks
// first: nothing here goes round the runtime's own rules. The introduction is a card
// with three short steps, each of which starts one of those real tasks; it can be
// skipped a step at a time or altogether, and it never comes back unasked.
window.noir = window.noir || {};
window.noir.starter = (() => {
  const store = window.noir.store;

  const TEMPLATES = {
    writer: {
      name: "Writer", category: "Writing and text editing",
      role: "Improves, rewrites, sums up and polishes text you give it.",
      capabilities: ["text"], execution: "auto", look: { style: "bob", hair: "blonde" },
      suggests: ["Tighten this introduction while keeping my original tone.", "Rewrite this email to sound more professional.", "Summarize these notes.", "Improve the clarity of this paragraph."],
    },
    analyst: {
      name: "Research Analyst", category: "Document analysis",
      role: "Reads the documents you choose and pulls out what matters, naming the file each point came from.",
      capabilities: ["documents"], execution: "auto", look: { style: "long", hair: "black" },
      suggests: ["Find the key findings from these two documents.", "Extract the key numbers from these two studies.", "Compare these research papers.", "Find evidence for a claim in this folder."],
    },
    scout: {
      name: "Web Scout", category: "Web research",
      role: "Searches the web and gathers what several sources say, with links. It asks before it searches.",
      capabilities: ["web"], execution: "unsure", look: { style: "buns", hair: "teal" },
      suggests: ["Find three recent reviews of standing desks.", "Compare current AI tools.", "Find recent developments in a technology."],
    },
  };
  const ORDER = ["writer", "analyst", "scout"];
  const SPACE = { name: "Personal Workspace", description: "Your personal space to organize agents, manage tasks, and explore what Noir can do." };
  const WELCOME = ["Welcome to Noir. Your AI workspace is ready.", "I've prepared three agents to help you get started. You can give them tasks, organize them into Spaces, and watch their work happen.", "Let's start with your first agent."];
  const CLOSING = "That's the idea: give agents work, and see what they accomplish.";
  // Sample content. It is marked as a sample wherever it shows, and it is not the user's.
  const SAMPLE_TEXT = "Have you ever stopped to wonder whether or not standing desks are actually really worth all of the considerable hype that they have been getting in recent years? In this article, which draws on a number of different studies, we are going to take a careful and considered look at what the evidence that is currently available to us actually says, and we will also try to work out what it might mean for you and for the way that you choose to set up the place where you work each day.";
  // What goes with each starter's first task. `shipped` names a folder that comes with
  // the app; where it is on this computer is asked of the app when a task starts.
  const FIRST = {
    writer: { task: TEMPLATES.writer.suggests[0], about: "Under 60 words.", resource: { name: "Sample introduction", kind: "note", where: SAMPLE_TEXT } },
    analyst: { task: TEMPLATES.analyst.suggests[0], about: "What each one found, in a line or two, with the numbers.", resource: { name: "Sample studies", kind: "folder", where: "", shipped: "studies" } },
    scout: { task: TEMPLATES.scout.suggests[0], about: "One line on what each review concluded.", resource: null },
  };
  const STEPS = {
    writer: { title: "Meet Writer", about: "Writer improves, rewrites, sums up and polishes text. It works on this computer, and nothing you give it leaves it.", run: "Run this task" },
    analyst: { title: "Meet Research Analyst", about: "Research Analyst reads the documents in a folder and pulls out what matters, naming the file each point came from. Point it at a folder of your own, or try it on two sample documents that come with Noir.", run: "Run it on the samples" },
    scout: { title: "Meet Web Scout", about: "Web Scout searches the web and gathers what several sources say. A search sends the task's words to a search engine, so it asks you first.", run: "Run this task" },
  };
  // One thing to try with an agent nobody made from a template, by what it can do, and
  // what the task's own words should bring with them for that to work.
  const TRY = { text: "Rewrite this email to sound more professional.", documents: "Find the key points in these documents.", web: "Find recent developments in a technology." };
  const BRING = {
    text: "Paste the text it should work on here.",
    documents: "Say what to look for. After creating the task, attach the folder it should read.",
    web: "Say what to look for. It asks before it searches.",
  };

  const agentOf = (key) => store.all("agents").find((one) => one.starter === key) || null;
  const home = () => store.all("spaces").find((one) => one.home) || null;

  function taskOf(key) {
    // A starter's first task: the one still standing, if it was ever cancelled and made again.
    const all = store.all("tasks").filter((one) => one.suggested === key);
    return all.filter((one) => one.status !== "cancelled").pop() || all.pop() || null;
  }

  function ensure(key, space) {
    // One starter, with its first task and what goes with it. Whatever of it is already
    // there is left exactly as it is; only what is missing is made.
    const template = TEMPLATES[key];
    const first = FIRST[key];
    let agent = agentOf(key);
    if (!agent) agent = store.createAgent({ name: template.name, role: template.role, capabilities: template.capabilities, execution: template.execution, template: key, starter: key, look: template.look });
    store.addToSpace(agent.id, space.id);
    let task = taskOf(key);
    if (!task || task.status === "cancelled" || task.space !== space.id) task = store.createTask({ space: space.id, title: first.task, description: first.about, suggested: key });
    if (!store.open(task)) return agent;  // it has run, or is running: that is its own story now
    if (!store.assignee(task.id)) store.assign(task.id, agent.id);
    if (first.resource && !store.attached(task.id).length) {
      const resource = store.resourcesIn(space.id).find((one) => one.starter === key) || store.createResource({ space: space.id, ...first.resource, sample: true, starter: key });
      store.attach(resource.id, task.id);
    }
    // What goes with its first task is what it may use: access is per Space and starts empty.
    const may = store.access(space.id, agent.id);
    for (const file of store.attached(task.id)) if (!may.includes(file)) store.grant(file.id, agent.id);
    return agent;
  }

  const missing = () => ORDER.filter((key) => !agentOf(key));

  function addMissing() {
    // Asked for by the user, in Settings: bring back the starters that are not there.
    // One that is there is not touched, whatever has been changed about it.
    const keys = missing();
    if (!keys.length) return 0;
    store.quietly(() => {
      const space = home() || store.createSpace({ ...SPACE, home: true });
      keys.forEach((key) => ensure(key, space));
      if (!store.starter()) store.setStarter({ at: Date.now(), keys: ORDER.slice() });
    }, { kind: "space", text: keys.length === 1 ? `Added the starter agent ${TEMPLATES[keys[0]].name}` : `Added ${keys.length} starter agents` });
    return keys.length;
  }

  function restore(key) {
    // Asked for from a step of the introduction whose agent, task or sample is gone.
    store.quietly(() => ensure(key, home() || store.createSpace({ ...SPACE, home: true })), { kind: "agent", text: `Put ${TEMPLATES[key].name} and its first task back` });
  }

  function provision() {
    // Once, for a workspace that has just been made. One that has been provisioned
    // before is left untouched, whatever is or isn't in it now.
    if (store.starter()) return false;
    store.quietly(() => {
      const space = store.createSpace({ ...SPACE, home: true });
      ORDER.forEach((key) => ensure(key, space));
      store.setStarter({ at: Date.now(), keys: ORDER.slice() });
      store.setIntro({ step: 0, done: [], skipped: [], finished: false });
    }, { kind: "space", text: "Set up your Personal Workspace with three starter agents" });
    return true;
  }

  // ------------------------------------------------------------ the introduction

  function step() {
    const intro = store.intro();
    return intro && !intro.finished && ORDER[intro.step] ? ORDER[intro.step] : "";
  }

  function status(key) {
    // Where this step's task really is, read from the task and its run and nothing else.
    const agent = agentOf(key);
    const task = taskOf(key);
    const gone = (why) => ({ state: "gone", why, agent, task });
    if (!agent) return gone(`${TEMPLATES[key].name} is no longer in this workspace.`);
    if (!task || task.status === "cancelled") return gone(`${agent.name}'s first task is no longer here.`);
    const run = store.runOf(task.id);
    // Asking only while its question is still unanswered: once answered it is working, or about to be told it was stopped.
    if (run) return { state: run.approval ? "asking" : "running", agent, task, run };
    const last = store.runsOf(task.id)[0] || null;
    // Its result is the version the task waits on, or the one approved: never an incomplete one or one sent back, so
    // with the approved version deleted there is none to show. The run shown is the one that made it, or the one that
    // was approved: after a rewrite that did not finish, the newest run is the rewrite, and its time is not this result's.
    const versions = store.artifactsOf(task.id);
    if (task.status === "review" || task.status === "completed") {
      const result = store.inReview(task.id) || versions.find((one) => one.state === "approved") || null;
      const made = store.runsOf(task.id).find((one) => (result ? one.id === result.run : one.state === "done"));
      return { state: "done", agent, task, run: made || null, result };
    }
    const who = store.assignee(task.id);
    if (!who || who.id !== agent.id) return gone(`Its first task is no longer assigned to ${agent.name}.`);
    const may = store.access(task.space, agent.id);
    if (FIRST[key].resource && !store.attached(task.id).some((file) => may.includes(file))) return gone(`What goes with its first task has been removed, or ${agent.name} may no longer use it.`);
    if (task.status === "failed") return { state: "failed", agent, task, run: last, can: store.canStart(task.id) };
    // Its answer ran out of room: a state of its own, tried again from here, with what it wrote kept to read.
    if (task.status === "incomplete") return { state: "incomplete", agent, task, run: last, result: versions.find((one) => one.state === "incomplete") || null, can: store.canStart(task.id) };
    return { state: "ready", agent, task, can: store.canStart(task.id) };
  }

  function move(mark) {
    const intro = store.intro();
    if (!intro || intro.finished) return;
    const key = ORDER[intro.step];
    const other = mark === "done" ? "skipped" : "done";
    const next = { ...intro, [mark]: [...intro[mark].filter((one) => one !== key), key], [other]: intro[other].filter((one) => one !== key), step: intro.step + 1 };
    next.finished = next.step >= ORDER.length;
    store.setIntro(next);
  }

  const next = () => { const key = step(); if (key) move(status(key).state === "done" ? "done" : "skipped"); };  // on from a step, saying truly whether its task was done
  const skip = () => move("skipped");
  const skipAll = () => { const intro = store.intro(); if (intro && !intro.finished) store.setIntro({ ...intro, finished: true, left: true }); };
  const close = () => { const intro = store.intro(); if (intro && intro.finished) store.setIntro({ ...intro, closed: true }); };  // the last card has been read

  function restart() {
    // Only on request. Nothing is made by this: a step whose agent has been removed says so, and offers to put it back.
    store.setIntro({ step: 0, done: [], skipped: [], finished: false });
  }

  const run = (key) => { const task = taskOf(key); return task ? store.startTask(task.id) : Promise.resolve({ ok: false, why: "That task has been removed." }); };

  async function useFolder(key) {
    // The user's own folder in place of the sample one: chosen by them, added as a
    // resource of theirs, given to this agent, and put on the task.
    const task = taskOf(key);
    const agent = agentOf(key);
    const chosen = task && agent && store.inApp() ? await store.api().pick(true) : "";
    if (!chosen) return false;
    store.quietly(() => {
      const made = store.createResource({ space: task.space, name: chosen.split(/[\\/]/).filter(Boolean).pop() || "My documents", kind: "folder", where: chosen });
      for (const old of store.attached(task.id)) if (old.kind === "folder") store.detach(old.id, task.id);
      store.grant(made.id, agent.id);
      store.attach(made.id, task.id);
    }, { kind: "resource", text: `Gave ${agent.name} a folder of yours to read`, space: task.space, ref: { type: "task", id: task.id } });
    return true;
  }

  function suggestion(agent) {
    // One thing to try with this agent next: an idea of its template's that it has not
    // been given yet, or one that fits what it can do. Nothing for an agent that can't run a task.
    const can = agent.capabilities.find((key) => store.CAPABILITIES[key] && store.CAPABILITIES[key].works);
    if (!can) return null;
    const had = store.tasksOf(agent.id).map((one) => one.title);
    const template = TEMPLATES[agent.template];
    const title = template ? template.suggests.find((one) => !had.includes(one)) : had.includes(TRY[can]) ? "" : TRY[can];
    return title ? { title, bring: BRING[can] } : null;
  }

  return {
    TEMPLATES, ORDER, SPACE, WELCOME, CLOSING, STEPS, FIRST, provision, addMissing, missing, restore, agentOf, taskOf, home,
    step, status, next, skip, skipAll, close, restart, run, useFolder, suggestion,
  };
})();
