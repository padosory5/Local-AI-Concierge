"use strict";

// Plays the workspace's data scripts with no page, for tests/test_workspace_sendback.py: a starter's
// task is run and the engine's real events for it are heard, the result is sent back with a note,
// the engine's real events for the send-back are heard, and the workspace is saved and opened again.
// After the first run any number of things can be done in turn (`then`): a send-back with a note, a
// start with no note (Try again, Start) when the note is "", either refused by the engine when
// `refuse` is set, each followed by the engine's events for it.
// Asked by a JSON file named on the command line; answers with JSON.
//   {"key": "writer", "first": [events], "note": "...", "second": [events]}
//   {"key": "writer", "first": [events], "then": [{"note": "...", "events": [events], "refuse": false}, ...]}
//     -> {"sent": what the first of them answered, "answers": [what each answered], "briefs": [every brief
//         the engine was handed], "status": the task's, "runs": [...], "versions": [...],
//         "reopened": {"status": ..., "runs": [...], "versions": [...]}}
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const WEB = path.join(__dirname, "..", "concierge", "ui", "workspace", "web");
const SOURCES = ["store.js", "starter.js", "reading.js"].map((name) => new vm.Script(fs.readFileSync(path.join(WEB, name), "utf8"), { filename: name }));

async function open(text = "") {
  const kept = { text, briefs: [], refuse: false };
  const api = {
    load: async () => ({ text: kept.text, kept: true }), save: async (next) => { kept.text = next; return true; }, samples: async () => "C:/Noir/samples",
    runtime: async () => ({ connected: true, why: "", model: "the built-in model" }),
    start: async (brief) => {  // the engine takes every brief it is handed, but one it is told to refuse
      kept.briefs.push(brief);
      if (kept.refuse) { kept.refuse = false; return { ok: false, why: "The engine would not take it." }; }
      return { ok: true, way: "" };
    }, answer() {}, stop() {}, pick: async () => "",
  };
  const window = { noir: {}, pywebview: { api }, addEventListener() {} };
  const context = vm.createContext({ window, crypto: globalThis.crypto, setTimeout, clearTimeout, console });
  for (const script of SOURCES) script.runInContext(context);
  await window.noir.store.start();
  const settled = () => new Promise((done) => setTimeout(done, 320));  // the store writes a quarter of a second after the last change
  return { ...window.noir, kept, settled };
}

const plain = (value) => JSON.parse(JSON.stringify(value));
const records = (noir, taskId) => plain({
  status: noir.store.task(taskId).status,
  runs: noir.store.runsOf(taskId).reverse().map((run) => ({ id: run.id, state: run.state, note: run.note, sentBack: run.sentBack, text: run.text })),
  versions: noir.store.artifactsOf(taskId).reverse().map((one) => ({ id: one.id, run: one.run, state: one.state, text: one.text, answer: one.answer, code_wrote: one.code_wrote,
    from: one.from, note: one.note, sources: one.sources })),
});

async function main() {
  const asked = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
  const noir = await open();
  const task = noir.starter.taskOf(asked.key);
  const hear = (events) => { const run = noir.kept.briefs[noir.kept.briefs.length - 1].run; for (const event of events) noir.store.heard({ ...event, run }); };
  await noir.starter.run(asked.key);
  hear(asked.first);
  const answers = [];
  for (const next of asked.then || [{ note: asked.note, events: asked.second || [] }]) {
    noir.kept.refuse = Boolean(next.refuse);
    // A note sends the newest version back, as the review page's Send back does; no note starts the task again, as Try again does.
    const answer = next.note ? await noir.store.sendBack(task.id, next.note) : await noir.store.startTask(task.id);
    answers.push(answer);
    if (answer.ok) hear(next.events || []);
  }
  await noir.settled();
  const out = { sent: answers[0], answers, briefs: plain(noir.kept.briefs), ...records(noir, task.id) };
  const again = await open(noir.kept.text);
  await again.settled();
  out.reopened = records(again, task.id);
  return out;
}

main().then((out) => process.stdout.write(JSON.stringify(out)), (error) => { console.error(error); process.exit(1); });
