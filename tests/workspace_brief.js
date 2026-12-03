"use strict";

// Plays the workspace's data scripts with no page through giving an agent work: the words
// kept whole, what goes with them made into resources of the Space, access given only to
// the agent chosen, started or saved for later. Prints what came of each as JSON for
// tests/test_workspace_brief.py.
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const WEB = path.join(__dirname, "..", "concierge", "ui", "workspace", "web");
const SOURCES = ["store.js", "starter.js", "reading.js", "giving.js"].map((name) => new vm.Script(fs.readFileSync(path.join(WEB, name), "utf8"), { filename: name }));
const LONG = "Pull out the key numbers from these two studies and tell me where they disagree.\n\nKeep it to five points. Say which file each number comes from, and flag anything my interview notes contradict.\n\n  - no guessing\n  - plain words";

async function open(text = "", refuse = "") {
  const kept = { text, briefs: [], refuse };
  const api = {
    load: async () => ({ text: kept.text, kept: true }), save: async (next) => { kept.text = next; return true; }, samples: async () => "C:/Noir/samples",
    runtime: async () => ({ connected: true, why: "", model: "the built-in model" }),
    start: async (brief) => { kept.briefs.push(brief); return kept.refuse ? { ok: false, why: kept.refuse } : { ok: true, way: "" }; },
    answer() {}, stop() {}, pick: async () => "",
  };
  const window = { noir: {}, pywebview: { api }, addEventListener() {} };
  const context = vm.createContext({ window, crypto: globalThis.crypto, setTimeout, clearTimeout, console });
  for (const script of SOURCES) script.runInContext(context);
  await window.noir.store.start();
  const { store, starter, reading, giving } = window.noir;
  starter.skipAll();
  const home = starter.home().id;
  const who = Object.fromEntries(starter.ORDER.map((key) => [key, starter.agentOf(key)]));
  const hear = (type, more = {}) => store.heard({ type, run: kept.briefs[kept.briefs.length - 1].run, ...more });
  const saved = async () => { await new Promise((done) => setTimeout(done, 320)); return kept.text; };
  // What a task is, with what goes with it and who may use each piece.
  const look = (task) => task && ({
    title: task.title, description: task.description, brief: task.brief || "", status: task.status, who: (store.assignee(task.id) || {}).name || "", space: task.space,
    goesWith: store.attached(task.id).map((one) => ({ name: one.name, kind: one.kind, where: one.shipped ? "(shipped)" : one.where, may: store.allowed(one.id).map((agent) => agent.name) })),
  });
  const access = () => Object.fromEntries(starter.ORDER.map((key) => [key, store.access(home, who[key].id).map((one) => one.name).sort()]));
  return { store, starter, reading, giving, kept, home, who, hear, saved, look, access };
}

async function main() {
  const out = {};

  // The words: what a task goes by, and what is kept.
  const a = await open();
  const G = a.giving;
  out.titles = {
    short: G.titleOf("Tighten this paragraph."), two: G.titleOf("Tighten this paragraph. Keep my tone, and stay under 60 words."),
    noStop: G.titleOf("make this friendlier"), long: G.titleOf(LONG), max: G.MAX_TITLE,
    run: G.titleOf("Pull out every number that appears in both of these studies and say for each one which of the two files it came from and whether they agree"),
  };
  out.long = { paste: G.isLong("x".repeat(G.LONG_PASTE)), lines: G.isLong(Array(G.LONG_LINES).fill("a").join("\n")), short: G.isLong("A short request.") };

  // Started at once, with text pasted as material.
  const before = a.access();
  const note = G.pasted("Your order is delayed. We will tell you when it ships.", [], a.home);
  const events = a.store.events().length;
  const started = await G.give({ space: a.home, text: "Rewrite this so it sounds friendlier.", agent: a.who.writer.id, materials: [note], start: true });
  out.started = { result: { started: started.started, why: started.why }, task: a.look(started.task), access: a.access(), before, sent: a.kept.briefs[0], lines: a.store.events().slice(0, a.store.events().length - events).map((one) => one.text) };
  out.secondPaste = G.pasted("More.", [note], a.home).name;
  // The run then goes as any other: its trail, its review.
  a.hear("Started", { way: "text", model: "m", stages: [{ key: "given", label: "Read what goes with the task" }, { key: "write", label: "Write the answer" }], at: 0 });
  a.hear("Step", { text: "Read the note Pasted text", stage: "given", at: 0.01 });
  a.hear("Finished", { text: "Your order is running late. We will let you know the moment it ships.", sources: [], material: [{ name: "Pasted text", kind: "note", text: note.where }], seconds: 1.2, model: "m", at: 1.2 });
  const view = a.reading.of(started.task.id);
  out.afterRun = { status: started.task.status, brief: view.brief, can: view.can, compare: view.compare.map((one) => one.key), trail: a.reading.trail(view.run).rows.map((row) => `${row.key}:${row.state}`) };

  // Saved for later, with something already in the Space and a file and a folder from the computer.
  const b = await open();
  const studies = b.store.resourcesIn(b.home).find((one) => one.kind === "folder");
  const mats = [b.giving.fromSpace(studies), b.giving.fromComputer({ path: "C:\\Users\\me\\Documents\\interview-notes.txt", name: "interview-notes.txt", kind: "file" }),
    b.giving.fromComputer({ path: "C:\\Users\\me\\Documents\\Older studies", name: "Older studies", kind: "folder" })];
  out.willBeGiven = b.giving.grants(b.home, b.who.analyst.id, mats);
  out.willBeGivenWriter = b.giving.grants(b.home, b.who.writer.id, mats);
  const counts = () => ({ tasks: b.store.all("tasks").length, resources: b.store.all("resources").length, runs: b.store.all("executions").length });
  const was = counts();
  const kept = await b.giving.give({ space: b.home, text: LONG, agent: b.who.analyst.id, materials: mats, start: false });
  out.saved = { result: { started: kept.started, why: kept.why }, task: b.look(kept.task), access: b.access(), was, now: counts(), handedToEngine: b.kept.briefs.length };
  const again = await open(await b.saved());
  const same = again.store.all("tasks").find((one) => one.brief === LONG);
  out.reopened = { task: again.look(same), access: again.access(), canStart: again.store.canStart(same.id).ok };
  await again.store.startTask(same.id);  // started later, from its block: the engine is handed the same whole request
  out.startedLater = again.kept.briefs[0];

  // Saved with nobody chosen: nothing is given to anyone.
  const c = await open();
  const lone = await c.giving.give({ space: c.home, text: "Summarize these notes.", agent: "", materials: [c.giving.pasted("Notes.", [], c.home)], start: true });
  out.unassigned = { result: { started: lone.started }, task: c.look(lone.task), access: c.access(), handedToEngine: c.kept.briefs.length };

  // The engine will not start it: the task is still there, saved, with the reason.
  const d = await open("", "Web Scout is not able to do that.");
  const refused = await d.giving.give({ space: d.home, text: "Tighten this.", agent: d.who.scout.id, materials: [], start: true });
  out.refused = { result: { started: refused.started, why: refused.why }, task: d.look(refused.task), runs: d.store.all("executions").length };

  // What can't be given: no words, an agent that isn't in the Space, something from another Space.
  const e = await open();
  const other = e.store.createSpace({ name: "Other" });
  const elsewhere = e.store.createResource({ space: other.id, name: "Private notes", kind: "note", where: "Not for this Space." });
  const stranger = e.store.createAgent({ name: "Stranger", capabilities: ["text"] });
  const n = () => e.store.all("tasks").length;
  const start = n();
  const empty = await e.giving.give({ space: e.home, text: "   ", agent: e.who.writer.id, materials: [], start: true });
  const outsider = await e.giving.give({ space: e.home, text: "Do this.", agent: stranger.id, materials: [], start: true });
  const crossed = await e.giving.give({ space: e.home, text: "Use my private notes.", agent: e.who.writer.id, materials: [e.giving.fromSpace(elsewhere)], start: false });
  out.notGiven = { empty: empty.task, outsider: outsider.task, made: n() - start, crossed: e.look(crossed.task), writerMayUse: e.store.access(e.home, e.who.writer.id).map((one) => one.name), handedToEngine: e.kept.briefs.length };

  // Whom to suggest, from the engine's answers.
  const [w, r, s] = [a.who.writer, a.who.analyst, a.who.scout];
  const all = [w, r, s];
  const v = (...fits) => Object.fromEntries(all.map((one, at) => [one.id, fits[at] && { fit: fits[at] }]));
  const name = (id) => (all.find((one) => one.id === id) || { name: "" }).name;
  out.rank = { yesFirst: name(G.rank(all, v("no", "yes", "caution"))), cautionOverNo: name(G.rank(all, v("no", "no", "caution"))), nobody: name(G.rank(all, v("no", "no", "no"))),
    order: name(G.rank(all, v("yes", "yes", "yes"))), unanswered: name(G.rank(all, {})) };
  a.store.pause(w.id, true);
  out.rank.freeFirst = name(G.rank(all, v("yes", "yes", "no")));
  a.store.pause(w.id, false);

  // The same thing added twice is there once; the question put to the engine holds no file's words.
  const twice = G.add([], [mats[1], mats[1], G.fromSpace(studies), G.fromSpace(studies)]);
  out.once = twice.length;
  out.asked = b.giving.briefFor(b.who.analyst, LONG, mats);
  // What each starter would be asked for a few requests: the real engine answers these in the test.
  const ask = (text, materials) => Object.fromEntries(b.starter.ORDER.map((key) => [key, b.giving.briefFor(b.who[key], text, materials)]));
  out.requests = {
    rewrite: ask("Rewrite this so it sounds friendlier.", [note]),
    studies: ask("Pull out the key numbers from these two studies.", [b.giving.fromSpace(studies)]),
    search: ask("Search the web for reviews of the Uplift V3 desk and sum up the complaints.", []),
    today: ask("Rewrite this email about today's meeting so it is shorter.", [note]),
  };

  // Changing what was asked keeps it whole.
  const edited = started.task;
  a.store.updateTask(edited.id, { ...G.titleOf("Make it warmer. And shorter."), brief: "Make it warmer. And shorter." });
  out.edited = a.look(edited);

  process.stdout.write(JSON.stringify(out));
}

main().catch((error) => { console.error(error); process.exit(1); });
