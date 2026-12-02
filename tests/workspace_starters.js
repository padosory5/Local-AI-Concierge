"use strict";

// Plays the workspace's own data scripts (store.js and starter.js) with no page: as a
// workspace that has just been made, one opened again, one from before there were
// starter agents, and the introduction run and skipped. What came of each is printed as
// JSON for tests/test_workspace_starters.py to check. Run by that test with Node; the
// first argument is where the sample documents are.
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const WEB = path.join(__dirname, "..", "concierge", "ui", "workspace", "web");
const SAMPLES = process.argv[2] || "";
const SOURCES = ["store.js", "starter.js"].map((name) => new vm.Script(fs.readFileSync(path.join(WEB, name), "utf8"), { filename: name }));

async function open(text = "") {
  // One opening of the window: on a saved workspace, or on none. `kept` stands in for
  // the app's side: what was saved, and every task handed to the engine.
  const kept = { text, briefs: [], answers: [], stops: [], pick: "" };
  const api = {
    load: async () => ({ text: kept.text, kept: true }),
    save: async (next) => { kept.text = next; return true; },
    samples: async () => SAMPLES,
    runtime: async () => ({ connected: true, why: "", model: "the built-in model" }),
    start: async (brief) => { kept.briefs.push(brief); return { ok: true, way: "" }; },
    answer: (run, yes) => { kept.answers.push([run, yes]); },
    stop: (run) => { kept.stops.push(run); },
    pick: async () => kept.pick,
  };
  const window = { noir: {}, pywebview: { api }, addEventListener() {} };
  const context = vm.createContext({ window, crypto: globalThis.crypto, setTimeout, clearTimeout, console });
  for (const script of SOURCES) script.runInContext(context);
  await window.noir.store.start();
  // What is made is written a moment later, so several changes are one write.
  const saved = async () => { await new Promise((done) => setTimeout(done, 320)); return kept.text; };
  return { store: window.noir.store, starter: window.noir.starter, kept, saved };
}

const name = (one) => (one ? one.name : null);

function picture({ store, starter }) {
  return {
    spaces: store.all("spaces").map((one) => ({ id: one.id, name: one.name, description: one.description, home: Boolean(one.home), members: store.members(one.id).map(name) })),
    agents: store.all("agents").map((one) => ({
      id: one.id, name: one.name, role: one.role, starter: one.starter || "", template: one.template || "", capabilities: one.capabilities, execution: one.execution,
      look: one.look || null, status: store.agentStatus(one), suggestion: (starter.suggestion(one) || {}).title || "",
    })),
    tasks: store.all("tasks").map((one) => ({ id: one.id, title: one.title, status: one.status, suggested: one.suggested || "", who: name(store.assignee(one.id)), goesWith: store.attached(one.id).map(name), space: one.space })),
    resources: store.all("resources").map((one) => ({ id: one.id, name: one.name, kind: one.kind, sample: Boolean(one.sample), shipped: one.shipped || "", starter: one.starter || "", where: store.placeOf(one), may: store.allowed(one.id).map(name) })),
    runs: store.all("executions").length, outputs: store.all("artifacts").length,
    events: store.events().map((one) => one.text),
    starter: store.starter(), intro: store.intro(), step: starter.step(), missing: starter.missing(), hasOldSample: store.hasSample(),
  };
}

const BEFORE = {  // a workspace saved by the version before starter agents: one Space, one agent of the user's own
  version: 1, spaces: [{ id: "s1", name: "Mine", description: "", colour: "#7C8894", created: 1 }],
  agents: [{ id: "a1", name: "Helper", role: "Helps.", capabilities: ["text", "sort_files"], execution: "ask", model: "local", instructions: "", paused: false, created: 1 }],
  memberships: [{ id: "m1", space: "s1", agent: "a1", resources: [], added: 1 }],
  tasks: [{ id: "t1", space: "s1", title: "A task of mine", description: "", priority: "normal", status: "assigned", created: 1 }],
  assignments: [{ id: "g1", task: "t1", agent: "a1", assigned: 1 }], resources: [], attachments: [], workflows: [], artifacts: [], executions: [], events: [], layouts: {}, prefs: { pinned: false },
};
const EMPTY = { ...BEFORE, spaces: [], agents: [], memberships: [], tasks: [], assignments: [] };

async function main() {
  const out = {};

  // A workspace that has just been made.
  const first = await open("");
  out.fresh = picture(first);
  const saved = await first.saved();
  out.freshSaved = JSON.parse(saved);
  out.capabilities = Object.fromEntries(Object.entries(first.store.CAPABILITIES).map(([key, one]) => [key, one.works]));
  out.templates = first.starter.TEMPLATES;
  out.firsts = first.starter.FIRST;
  out.space = first.starter.SPACE;
  out.welcome = first.starter.WELCOME;
  out.order = first.starter.ORDER;

  // The same workspace opened again, and provisioning asked for outright.
  const second = await open(saved);
  out.again = picture(second);
  out.provisionedAgain = second.starter.provision();
  out.addedWhenNoneMissing = second.starter.addMissing();
  out.afterAskingAgain = picture(second);

  // A starter the user deleted stays deleted, and one they changed stays changed; asked
  // for in Settings, only what is missing comes back.
  const third = await open(saved);
  third.store.deleteAgent(third.starter.agentOf("writer").id);
  third.store.updateAgent(third.starter.agentOf("scout").id, { name: "Finder", role: "Mine now.", execution: "ask" });
  const fourth = await open(await third.saved());
  out.removed = picture(fourth);
  out.added = fourth.starter.addMissing();
  out.afterAdding = picture(fourth);
  out.addedAgain = fourth.starter.addMissing();
  out.afterAddingAgain = picture(fourth);

  // A workspace from before, and an empty saved one: both are left exactly as they are.
  const old = await open(JSON.stringify(BEFORE));
  out.existing = picture(old);
  out.existingSaved = JSON.parse(await old.saved());
  out.existingAdded = old.starter.addMissing();  // the user took the offer
  old.starter.restart();
  out.existingAfter = picture(old);
  out.empty = picture(await open(JSON.stringify(EMPTY)));

  // The introduction, step by step, with the engine's words played in.
  const intro = await open("");
  const at = () => ({ step: intro.starter.step(), ...Object.fromEntries(intro.starter.ORDER.map((key) => [key, intro.starter.status(key).state])), intro: JSON.parse(JSON.stringify(intro.store.intro())) });
  const steps = { start: at() };
  await intro.starter.run("writer");
  const run = intro.kept.briefs[0].run;
  steps.handedOver = at();
  intro.store.heard({ type: "Started", run, way: "text", model: "the built-in model" });
  intro.store.heard({ type: "Step", run, text: "Writing the answer" });
  steps.working = at();
  intro.store.heard({ type: "Finished", run, text: "Are standing desks worth the hype?", sources: [], seconds: 4.4, model: "the built-in model" });
  steps.finished = at();
  steps.result = (intro.starter.status("writer").result || {}).text || "";
  intro.starter.next();
  steps.next = at();
  intro.starter.skip();  // Skip this step: Research Analyst
  steps.skipped = at();
  await intro.starter.run("scout");
  const search = intro.kept.briefs[1].run;
  intro.store.heard({ type: "Approval", run: search, text: "Search the web for this?", detail: "It goes to a search engine.", yes: "Search", no: "Don't search" });
  steps.asking = at();
  intro.store.answerRun(search, false);
  steps.answered = at();  // the no has been said, and the engine has not yet said it stopped
  intro.store.heard({ type: "Stopped", run: search });
  steps.saidNo = at();
  intro.starter.next();  // on from the last step with its task not done: that is a skip, said truly
  steps.end = at();
  out.introAnswers = intro.kept.answers.map(([, yes]) => yes);
  intro.starter.close();
  steps.closed = at();
  out.intro = steps;
  out.introAfter = picture(intro);
  const reopened = await open(await intro.saved());
  out.introReopened = { step: reopened.starter.step(), intro: reopened.store.intro(), agents: reopened.store.all("agents").length };
  reopened.starter.restart();  // "Show the introduction again"
  out.introRestarted = { step: reopened.starter.step(), agents: reopened.store.all("agents").length, tasks: reopened.store.all("tasks").length, spaces: reopened.store.all("spaces").length, writer: reopened.starter.status("writer").state, analyst: reopened.starter.status("analyst").state };

  // Skipping all of it, at once.
  const leaver = await open("");
  leaver.starter.skipAll();
  out.left = { step: leaver.starter.step(), intro: leaver.store.intro(), agents: leaver.store.all("agents").length, tasks: leaver.store.all("tasks").map((one) => one.status) };
  const back = await open(await leaver.saved());
  out.leftReopened = { step: back.starter.step(), intro: back.store.intro(), agents: back.store.all("agents").length };

  // What each starter's first task hands the engine, as it is.
  const three = await open("");
  for (const key of three.starter.ORDER) await three.starter.run(key);
  out.briefs = Object.fromEntries(three.starter.ORDER.map((key, index) => [key, three.kept.briefs[index]]));

  // What went with a first task is removed, or its agent is: the step says so, and puts it back when asked.
  const gone = await open("");
  gone.store.deleteResource(gone.store.all("resources").find((one) => one.starter === "writer").id);
  gone.store.deleteAgent(gone.starter.agentOf("analyst").id);
  gone.store.cancelTask(gone.starter.taskOf("scout").id);
  out.gone = Object.fromEntries(gone.starter.ORDER.map((key) => [key, gone.starter.status(key)].map((one) => (typeof one === "string" ? one : { state: one.state, why: one.why }))));
  for (const key of gone.starter.ORDER) gone.starter.restore(key);
  out.putBack = { states: Object.fromEntries(gone.starter.ORDER.map((key) => [key, gone.starter.status(key).state])), ...picture(gone) };

  // "Delete everything" is the user's choice: opened again, the starters do not come back.
  const wiped = await open("");
  wiped.store.reset();
  out.wiped = picture(await open(await wiped.saved()));

  // A folder of the user's own in place of the samples.
  const own = await open("");
  own.kept.pick = "C:\\Users\\me\\Papers";
  out.ownFolderTaken = await own.starter.useFolder("analyst");
  await own.starter.run("analyst");
  out.ownFolder = { brief: own.kept.briefs[0], resources: picture(own).resources };

  process.stdout.write(JSON.stringify(out));
}

main().catch((error) => { console.error(error); process.exit(1); });
