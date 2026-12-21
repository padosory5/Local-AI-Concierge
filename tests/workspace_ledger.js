"use strict";

// Plays the workspace's data scripts with no page, for tests/test_workspace_ledger.py: runs
// the engine really told are heard by the store and saved as the window saves them, and a
// saved workspace is opened again as the window opens it. Asked by a JSON file named on the
// command line; answers with JSON.
//   {"mode": "play", "runs": {"writer": [events], "analyst": [events], "scout": [events]}}
//     -> {"text": what the store saved}
//   {"mode": "reopen", "text": a saved workspace}
//     -> {"runs": {starter: the run as the store holds it}, "views": {starter: what the
//         pages read of it}, "text": what the store saved again once it was open}
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const WEB = path.join(__dirname, "..", "concierge", "ui", "workspace", "web");
const SOURCES = ["store.js", "starter.js", "reading.js"].map((name) => new vm.Script(fs.readFileSync(path.join(WEB, name), "utf8"), { filename: name }));

async function open(text = "") {
  const kept = { text, briefs: [], saves: 0 };
  const api = {
    load: async () => ({ text: kept.text, kept: true }), save: async (next) => { kept.text = next; kept.saves += 1; return true; }, samples: async () => "C:/Noir/samples",
    runtime: async () => ({ connected: true, why: "", model: "the built-in model" }),
    start: async (brief) => { kept.briefs.push(brief); return { ok: true, way: "" }; }, answer() {}, stop() {}, pick: async () => "",
  };
  const window = { noir: {}, pywebview: { api }, addEventListener() {} };
  const context = vm.createContext({ window, crypto: globalThis.crypto, setTimeout, clearTimeout, console });
  for (const script of SOURCES) script.runInContext(context);
  await window.noir.store.start();
  const settled = () => new Promise((done) => setTimeout(done, 320));  // the store writes a quarter of a second after the last change
  return { ...window.noir, kept, settled };
}

// What the pages read of a run: the trail, the operations screen's nodes and the review.
// None of them may change with the ledger, since the window shows nothing new.
const views = (noir, taskId, run) => JSON.parse(JSON.stringify({ trail: noir.reading.trail(run), flow: noir.reading.flow(run), review: noir.reading.of(taskId) }));

async function main() {
  const asked = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
  if (asked.mode === "play") {
    const noir = await open();
    for (const [key, events] of Object.entries(asked.runs)) {
      await noir.starter.run(key);
      const run = noir.kept.briefs[noir.kept.briefs.length - 1].run;
      for (const event of events) noir.store.heard({ ...event, run });  // the engine's events, as the bridge passes them, under this run's id
    }
    await noir.settled();
    return { text: noir.kept.text };
  }
  const noir = await open(asked.text);
  const runs = {};
  const seen = {};
  for (const key of noir.starter.ORDER) {
    const task = noir.starter.taskOf(key);
    const run = task ? noir.store.runsOf(task.id)[0] : null;
    if (!run) continue;
    runs[key] = run;
    seen[key] = views(noir, task.id, run);
  }
  await noir.settled();
  return { runs: JSON.parse(JSON.stringify(runs)), views: seen, text: noir.kept.text, saves: noir.kept.saves };
}

main().then((out) => process.stdout.write(JSON.stringify(out)), (error) => { console.error(error); process.exit(1); });
