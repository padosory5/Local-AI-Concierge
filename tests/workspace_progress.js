"use strict";

// Plays the workspace's data scripts with no page through runs as the engine tells them,
// stage by stage, and prints the trail at each moment as JSON for
// tests/test_workspace_progress.py: what is done, what it is at, what is still to come.
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const WEB = path.join(__dirname, "..", "concierge", "ui", "workspace", "web");
const SOURCES = ["store.js", "starter.js", "reading.js"].map((name) => new vm.Script(fs.readFileSync(path.join(WEB, name), "utf8"), { filename: name }));
const L = { given: "Read what goes with the task", folder: "Read the folder's documents", find: "Find the passages that matter", search: "Search the web", pages: "Open the pages and note what each says", write: "Write the answer" };
const plan = (...keys) => keys.map((key) => ({ key, label: L[key] }));

async function open(text = "") {
  const kept = { text, briefs: [], stops: [] };
  const api = {
    load: async () => ({ text: kept.text, kept: true }), save: async (next) => { kept.text = next; return true; }, samples: async () => "C:/Noir/samples",
    runtime: async () => ({ connected: true, why: "", model: "the built-in model" }),
    start: async (brief) => { kept.briefs.push(brief); return { ok: true, way: "" }; }, answer() {}, stop: (run) => { kept.stops.push(run); }, pick: async () => "",
  };
  const window = { noir: {}, pywebview: { api }, addEventListener() {} };
  const context = vm.createContext({ window, crypto: globalThis.crypto, setTimeout, clearTimeout, console });
  for (const script of SOURCES) script.runInContext(context);
  await window.noir.store.start();
  const { store, starter, reading } = window.noir;
  const hear = (type, more = {}) => store.heard({ type, run: kept.briefs[kept.briefs.length - 1].run, ...more });
  const saved = async () => { await new Promise((done) => setTimeout(done, 320)); return kept.text; };
  return { store, starter, reading, kept, hear, saved };
}

// The trail as the page draws it, without the times of this side's clock.
const shape = (reading, run) => {
  const view = reading.trail(run);
  return { rows: view.rows.map((row) => ({ key: row.key, label: row.label, state: row.state, seconds: row.seconds, lines: row.lines.map((line) => line.text), ticking: row.since !== null,
    details: row.lines.filter((line) => line.detail).map((line) => line.detail.kind) })), now: view.now, step: view.step, total: view.total, ticking: view.since !== null, ended: view.ended };
};

async function main() {
  const out = {};

  // A folder's documents, stage by stage.
  const a = await open();
  const task = a.starter.taskOf("analyst");
  const run = () => a.store.runOf(task.id) || a.store.runsOf(task.id)[0];
  const docs = {};
  await a.starter.run("analyst");
  docs.handedOver = shape(a.reading, run());  // the engine has said nothing yet
  a.hear("Started", { way: "documents", model: "the built-in model", stages: plan("folder", "find", "write"), at: 0 });
  docs.started = shape(a.reading, run());
  a.hear("Step", { text: "Reading the 2 files in Sample studies", stage: "folder", detail: { kind: "files", items: ["study-a.txt", "study-b.txt"], more: 0 }, at: 0.01 });
  docs.reading = shape(a.reading, run());
  a.hear("Step", { text: "Found 2 matching passages in study-b.txt, study-a.txt", stage: "find", detail: { kind: "passages", items: [{ file: "study-b.txt", text: "Sitting time fell by 38 minutes." }, { file: "study-a.txt", text: "Sat 64 minutes less." }] }, at: 0.42 });
  docs.found = shape(a.reading, run());
  a.hear("Step", { text: "Loading the model into memory", stage: "wake", at: 0.43 });
  docs.waking = shape(a.reading, run());
  a.hear("Step", { text: "Writing the answer from them", stage: "write", detail: { kind: "model", note: "the built-in model" }, at: 2.9 });
  a.hear("Text", { text: "Study-b found " });
  docs.writing = shape(a.reading, run());
  docs.agentWhile = a.store.agentStatus(a.starter.agentOf("analyst"));
  a.hear("Finished", { text: "Study-b found less sitting.", sources: [], material: [], seconds: 4.6, model: "the built-in model", at: 4.61 });
  docs.finished = shape(a.reading, run());
  docs.kept = run().steps.map((step) => ({ text: step.text, stage: step.stage || "", at: step.at, detail: step.detail ? step.detail.kind : "" }));
  out.documents = docs;

  // Saved and opened again: the record of the run is still there, as it was.
  const again = await open(await a.saved());
  const kept = again.store.runsOf(again.starter.taskOf("analyst").id)[0];
  out.reopened = { same: JSON.stringify(shape(again.reading, kept)) === JSON.stringify(docs.finished), files: kept.steps[0].detail.items, passages: kept.steps[1].detail.items.length, runs: again.store.all("executions").length };

  // The web: a question first, then the search.
  const b = await open();
  const scout = b.starter.taskOf("scout");
  const brun = () => b.store.runOf(scout.id) || b.store.runsOf(scout.id)[0];
  const web = {};
  await b.starter.run("scout");
  b.hear("Approval", { text: "Search the web for this?", detail: "It will search the web: a short search made from the task's words goes to a search engine, and the pages it finds are opened. Nothing else leaves this computer.", yes: "Search", no: "Cancel" });
  web.asking = shape(b.reading, brun());
  b.store.answerRun(brun().id, true);
  web.answered = shape(b.reading, brun());
  b.hear("Started", { way: "web", model: "the built-in model", stages: plan("search", "pages", "write"), at: 0 });
  b.hear("Step", { text: "Searching the web and the news", stage: "search", detail: { kind: "sent", note: "standing desk reviews" }, at: 0.01 });
  web.searching = shape(b.reading, brun());
  b.hear("Step", { text: "Got 6 results", stage: "search", detail: { kind: "results", items: [{ title: "Desk Review", address: "https://example.org/desks" }], more: 5 }, at: 3.2 });
  web.got = shape(b.reading, brun());
  b.hear("Step", { text: "Opening 2 pages: example.org, desks.example", stage: "pages", at: 3.3 });
  b.hear("Step", { text: "Reading example.org", stage: "pages", at: 4.1 });
  b.hear("Step", { text: "Read 1 of 2 pages", stage: "pages", at: 5.0, detail: { kind: "pages", items: [
    { title: "Desk Review", address: "https://example.org/desks", read: true, went: "published 1 December 2026 \u00b7 3 lines noted" },
    { title: "Desks compared", address: "https://desks.example/compared", read: false, went: "not opened: the site refused" }] } });
  web.read = shape(b.reading, brun());
  b.hear("Failed", { text: "The model stopped answering.", at: 5.2 });
  web.failed = shape(b.reading, brun());
  web.task = scout.status;
  out.web = web;

  // Stopped part-way, a no, and waiting for the model.
  const c = await open();
  const writer = c.starter.taskOf("writer");
  const crun = () => c.store.runOf(writer.id) || c.store.runsOf(writer.id)[0];
  await c.starter.run("writer");
  c.hear("Started", { way: "text", model: "m", stages: plan("given", "write"), at: 0 });
  c.hear("Step", { text: "Read the note Sample introduction", stage: "given", detail: { kind: "read", items: [{ name: "Sample introduction", what: "note", words: 92 }] }, at: 0.01 });
  c.hear("Queued", { text: "Waiting for the model: another task is using it", stage: "queue", at: 0.02 });
  out.queued = { trail: shape(c.reading, crun()), said: c.store.taskState(writer) };
  c.hear("Stopped", { at: 1.5 });
  out.stopped = shape(c.reading, crun());
  await c.starter.run("writer");  // a second run of the same task: the first stays in its history
  c.hear("Started", { way: "text", model: "m", stages: plan("given", "write"), at: 0 });
  c.hear("Finished", { text: "Done.", sources: [], material: [], seconds: 0.9, model: "m", at: 0.9 });
  out.history = c.store.runsOf(writer.id).map((one) => ({ state: one.state, steps: one.steps.length, rows: shape(c.reading, one).rows.map((row) => `${row.key}:${row.state}`) }));
  await c.starter.run("scout");
  c.hear("Approval", { text: "Search the web for this?", detail: "", yes: "Search", no: "Cancel" });
  c.store.answerRun(c.kept.briefs[c.kept.briefs.length - 1].run, false);
  out.saidNo = shape(c.reading, c.store.runOf(c.starter.taskOf("scout").id));

  // A record from before stages were told is still read: a plain list of what it did.
  out.old = shape(a.reading, { state: "review", ended: 5, seconds: 4.4, steps: [{ when: 1, text: "Read the note Draft" }, { when: 2, text: "Writing the answer" }], text: "" });

  // Only so many records are kept, the oldest finished ones going first.
  const d = await open();
  const many = d.starter.taskOf("writer");
  const first = [];
  for (let n = 0; n < d.store.RUNS_KEPT + 3; n++) {
    await d.starter.run("writer");
    if (n < 2) first.push(d.kept.briefs[d.kept.briefs.length - 1].run);
    d.hear("Stopped");
  }
  out.cap = { kept: d.store.all("executions").length, limit: d.store.RUNS_KEPT, firstGone: first.every((id) => !d.store.all("executions").some((one) => one.id === id)), task: many.status };

  process.stdout.write(JSON.stringify(out));
}

main().catch((error) => { console.error(error); process.exit(1); });
