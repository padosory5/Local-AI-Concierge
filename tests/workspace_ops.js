"use strict";

// Plays the workspace's data scripts with no page through runs as the engine tells them,
// and prints each run as the operations screen draws it (reading.flow: connected nodes,
// and what hangs under each) as JSON for tests/test_workspace_ops.py.
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const WEB = path.join(__dirname, "..", "concierge", "ui", "workspace", "web");
const SOURCES = ["store.js", "starter.js", "reading.js"].map((name) => new vm.Script(fs.readFileSync(path.join(WEB, name), "utf8"), { filename: name }));
const L = { given: "Read what goes with the task", folder: "Read the folder's documents", find: "Find the passages that matter", search: "Search the web", pages: "Open the pages and note what each says", write: "Write the answer" };
const plan = (...keys) => keys.map((key) => ({ key, label: L[key] }));
const model = { kind: "model", note: "the built-in model" };

async function open() {
  const kept = { text: "", briefs: [] };
  const api = {
    load: async () => ({ text: kept.text, kept: true }), save: async (next) => { kept.text = next; return true; }, samples: async () => "C:/Noir/samples",
    runtime: async () => ({ connected: true, why: "", model: "the built-in model" }),
    start: async (brief) => { kept.briefs.push(brief); return { ok: true, way: "" }; }, answer() {}, stop() {}, pick: async () => "",
  };
  const window = { noir: {}, pywebview: { api }, addEventListener() {} };
  const context = vm.createContext({ window, crypto: globalThis.crypto, setTimeout, clearTimeout, console, URL });
  for (const script of SOURCES) script.runInContext(context);
  await window.noir.store.start();
  const { store, starter, reading } = window.noir;
  const hear = (key, type, more = {}) => store.heard({ type, run: (store.runOf(starter.taskOf(key).id) || {}).id, ...more });
  return { store, starter, reading, kept, hear };
}

// A run as the screen draws it, without this side's clock.
const shape = (reading, run) => {
  const view = reading.flow(run);
  return { nodes: view.nodes.map((node) => ({ id: node.id, key: node.key, you: node.you, label: node.label, status: node.status, line: node.line, seconds: node.seconds, ticking: node.since !== null,
    asks: Boolean(node.approval), kids: node.kids.map((kid) => ({ id: kid.id, status: kid.status, text: kid.text, sub: kid.sub || "", page: Boolean(kid.page), title: kid.title || "", at: kid.at })) })),
    state: view.state, ended: view.ended, now: view.now };
};

async function main() {
  const out = {};
  const a = await open();
  const run = (key) => { const task = a.starter.taskOf(key); return a.store.runOf(task.id) || a.store.runsOf(task.id)[0]; };
  const page = (n, title) => ({ title, address: `https://www.example${n}.org/news` });
  const [one, two, three] = [page(1, "AI lab opens a new centre"), page(2, "Chip maker ships AI parts"), page(3, "AI rules proposed")];

  // The web: a question first, with the plan a yes would set going; then every page as it goes.
  const web = {};
  await a.starter.run("scout");
  web.handedOver = shape(a.reading, run("scout"));
  a.hear("scout", "Approval", { text: "Search the web for this?", detail: "It will search the web.", yes: "Search", no: "Cancel", way: "web", stages: plan("search", "pages", "write") });
  web.asking = shape(a.reading, run("scout"));
  web.taskWhileAsking = a.store.taskState(a.starter.taskOf("scout"));
  a.store.answerRun(run("scout").id, true);
  web.answered = shape(a.reading, run("scout"));
  a.hear("scout", "Started", { way: "web", model: "the built-in model", stages: plan("search", "pages", "write"), at: 0 });
  a.hear("scout", "Step", { text: "Searching the web and the news", stage: "search", detail: { kind: "sent", note: "AI news December 2026" }, at: 2.48 });
  a.hear("scout", "Step", { text: "Got 15 results", stage: "search", detail: { kind: "results", items: [one, two, three], more: 12 }, at: 5.12 });
  web.searched = shape(a.reading, run("scout"));
  a.hear("scout", "Step", { text: "Opening 3 pages: example1.org, example2.org, example3.org", stage: "pages", detail: { kind: "picked", items: [one, two, three] }, at: 5.88 });
  web.picked = shape(a.reading, run("scout"));
  a.hear("scout", "Step", { text: "Not opened: example3.org (the site refused)", stage: "pages", detail: { kind: "page", ...three, read: false, went: "not opened: the site refused" }, at: 6.3 });
  a.hear("scout", "Step", { text: "Reading example1.org", stage: "pages", detail: { kind: "page", ...one, reading: true }, at: 6.37 });
  web.reading = shape(a.reading, run("scout"));
  a.hear("scout", "Step", { text: "Noted 6 lines from example1.org", stage: "pages", detail: { kind: "page", ...one, read: true, went: "published 1 December 2026 \u00b7 6 lines noted" }, at: 7.3 });
  a.hear("scout", "Step", { text: "Reading example2.org", stage: "pages", detail: { kind: "page", ...two, reading: true }, at: 7.33 });
  web.second = shape(a.reading, run("scout"));

  // Meanwhile another agent's task waits its turn at the model, and a third one's is stopped half way.
  const docs = {};
  await a.starter.run("analyst");
  a.hear("analyst", "Started", { way: "documents", model: "the built-in model", stages: plan("folder", "find", "write"), at: 0 });
  a.hear("analyst", "Queued", { text: "Waiting for the model: another task is using it", stage: "queue", at: 0.01 });
  docs.queued = shape(a.reading, run("analyst"));
  docs.agent = a.store.agentStatus(a.starter.agentOf("analyst"));

  a.hear("scout", "Step", { text: "Noted 4 lines from example2.org", stage: "pages", detail: { kind: "page", ...two, read: true, went: "4 lines noted" }, at: 8.2 });
  a.hear("scout", "Step", { text: "Read 2 of 3 pages; 1 older than the task asks for", stage: "pages", detail: { kind: "pages", items: [
    { ...one, read: true, went: "published 1 December 2026 \u00b7 6 lines noted" }, { ...two, read: true, went: "read: older than the task asks for" }, { ...three, read: false, went: "not opened: the site refused" }] }, at: 8.21 });
  a.hear("scout", "Step", { text: "Writing the answer from the notes", stage: "write", detail: model, at: 8.22 });
  web.writing = shape(a.reading, run("scout"));
  a.hear("scout", "Finished", { text: "- A lab opened. (example1.org)", sources: [], seconds: 9.9, model: "the built-in model", at: 9.9 });
  web.finished = shape(a.reading, run("scout"));
  a.store.approve(a.starter.taskOf("scout").id);
  web.approved = shape(a.reading, run("scout"));

  a.hear("analyst", "Step", { text: "Reading the 2 files in Sample studies", stage: "folder", detail: { kind: "files", items: ["study-a.txt", "study-b.txt"], more: 0 }, at: 3.1 });
  a.hear("analyst", "Step", { text: "Took all of study-a.txt, study-b.txt: together they are short enough to read whole", stage: "find", detail: { kind: "passages", items: [{ file: "study-a.txt", text: "We followed 120 office workers." }, { file: "study-b.txt", text: "This study ran for twelve months." }] }, at: 3.12 });
  docs.found = shape(a.reading, run("analyst"));
  a.hear("analyst", "Failed", { text: "Ollama stopped answering.", at: 3.5 });
  docs.failed = shape(a.reading, run("analyst"));
  // Tried again, it is asked about first and the user says no: the run ends at the question, with what they answered.
  await a.starter.run("analyst");
  a.hear("analyst", "Approval", { text: "Start this task?", detail: "Research Analyst is set to ask before it starts.", yes: "Go ahead", no: "Cancel", way: "documents", stages: plan("folder", "find", "write") });
  a.store.answerRun(run("analyst").id, false);
  docs.refusing = shape(a.reading, run("analyst"));
  a.hear("analyst", "Stopped", { at: 0 });
  docs.refused = shape(a.reading, a.store.runsOf(a.starter.taskOf("analyst").id)[0]);

  // Text: what goes with the task is read, the answer written, and the result waits for the user; sent back, it is a version kept.
  const text = {};
  await a.starter.run("writer");
  a.hear("writer", "Started", { way: "text", model: "the built-in model", stages: plan("given", "write"), at: 0 });
  a.hear("writer", "Step", { text: "Read the first 1,008 words of Sample introduction, of 1,738: that is what the built-in model has room for", stage: "given", detail: { kind: "read", items: [{ name: "Sample introduction", what: "note", words: 1008 }] }, at: 0.01 });
  a.hear("writer", "Step", { text: "Loading the model into memory", stage: "write", at: 0.02 });
  a.hear("writer", "Step", { text: "Writing the answer", stage: "write", detail: model, at: 2.4 });
  text.writing = shape(a.reading, run("writer"));
  a.hear("writer", "Finished", { text: "A shorter introduction.", sources: [], seconds: 2.9, model: "the built-in model", at: 2.9 });
  const first = run("writer");
  text.review = shape(a.reading, first);
  await a.store.sendBack(a.starter.taskOf("writer").id, "Shorter still.");
  text.sentBack = shape(a.reading, first);
  a.hear("writer", "Started", { way: "text", model: "the built-in model", stages: plan("given", "write"), at: 0 });
  a.hear("writer", "Step", { text: "Read the note Sample introduction", stage: "given", detail: { kind: "read", items: [{ name: "Sample introduction", what: "note", words: 92 }] }, at: 0.01 });
  a.store.stopRun(run("writer").id);
  a.hear("writer", "Stopped", { at: 0.4 });
  text.stopped = shape(a.reading, a.store.runsOf(a.starter.taskOf("writer").id)[0]);
  text.firstAfterStop = shape(a.reading, first);

  // A run that gives up in a stage it had told no step of: the engine says which, and that one failed.
  const task = a.store.createTask({ space: a.starter.home().id, title: "Sum up these notes.", brief: "Sum up these notes." });
  a.store.assign(task.id, a.starter.agentOf("writer").id);
  await a.store.startTask(task.id);
  const blank = () => a.store.runOf(task.id) || a.store.runsOf(task.id)[0];
  a.store.heard({ type: "Started", run: blank().id, way: "text", model: "the built-in model", stages: plan("given", "write"), at: 0 });
  a.store.heard({ type: "Failed", run: blank().id, text: "Empty notes has no words that can be read.", stage: "given", at: 0.01 });
  text.blank = shape(a.reading, blank());
  // The same when a stage before it was told: the folder went away after the wait for the model.
  const later = a.store.createTask({ space: a.starter.home().id, title: "What did the study find?", brief: "What did the study find?" });
  a.store.assign(later.id, a.starter.agentOf("analyst").id);
  await a.store.startTask(later.id);
  const gone = () => a.store.runOf(later.id) || a.store.runsOf(later.id)[0];
  a.store.heard({ type: "Started", run: gone().id, way: "documents", model: "the built-in model", stages: plan("folder", "find", "write"), at: 0 });
  a.store.heard({ type: "Queued", run: gone().id, text: "Waiting for the model: another task is using it", stage: "queue", at: 0.01 });
  a.store.heard({ type: "Failed", run: gone().id, text: "Older studies is no longer where it was.", stage: "folder", at: 9.2 });
  docs.gone = shape(a.reading, gone());

  // Of many finished runs only a few are shown. A failure nobody has tried again stays in front of newer work.
  const over = () => a.store.all("executions").filter((run) => run.ended && !(run.state === "review")).sort((x, y) => y.ended - x.ended);
  const titles = (runs) => runs.map((run) => a.store.task(run.task).title);
  out.shown = { standing: titles(over().filter(a.store.stillFailed)).sort(), newest: over()[0].state,
    two: titles(a.reading.shown(over(), 2, a.store.stillFailed)).sort(), all: a.reading.shown(over(), 99, a.store.stillFailed).length === over().length,
    plain: a.reading.shown(over(), 2, () => false).map((run) => run.id).join() === over().slice(0, 2).map((run) => run.id).join() };
  // Tried again, the old failure is one finished run like any other: the task's newest run speaks for it.
  await a.store.startTask(task.id);
  out.shown.afterAgain = titles(over().filter(a.store.stillFailed));
  a.store.heard({ type: "Stopped", run: a.store.runOf(task.id).id, at: 0.2 });

  // One node, or one thing under it, found again by the id the screen gave it; and a step is found by the store like anything selected.
  const scout = a.store.runsOf(a.starter.taskOf("scout").id)[0];
  const got = a.reading.part(scout, "2.1");
  out.part = { node: got.node.key, kid: got.kid.text, title: got.kid.title, whole: a.reading.part(scout, "1").kid, none: a.reading.part(scout, "9").node,
    found: a.store.find("step", `${scout.id}:2.1`) === scout, gone: a.store.find("step", "nothing:0") };
  // A record from before each page was told: the summary alone still names every page and how it went.
  out.old = shape(a.reading, { id: "old", task: "", state: "done", ended: 5, seconds: 4, stages: plan("search", "pages", "write"), steps: [
    { text: "Searching the web", stage: "search", detail: { kind: "sent", note: "desks" }, at: 0.01, when: 1 }, { text: "Opening 2 pages: example1.org, example2.org", stage: "pages", at: 1, when: 2 },
    { text: "Reading example1.org", stage: "pages", at: 1.5, when: 3 }, { text: "Read 1 of 2 pages", stage: "pages", detail: { kind: "pages", items: [{ ...one, read: true, went: "6 lines noted" }, { ...two, read: false, went: "not opened: no answer in time" }] }, at: 3, when: 4 },
    { text: "Writing the answer from the notes", stage: "write", detail: model, at: 3.1, when: 5 }] });
  Object.assign(out, { web, docs, text });
  console.log(JSON.stringify(out));
}

main().catch((error) => { console.error(error); process.exit(1); });
