"use strict";

// Plays the workspace's scripts with no page, for tests/test_workspace_states.py (R1, milestone 3): a task is
// started, sent back, approved, cancelled, deleted, its agent removed, the window closed and opened again, and
// the engine's events are heard, one step at a time as a script says. After every step it hands back where the
// task, its runs and its versions stand, what the pages would offer (the task's block, the review page's bar,
// Operations' columns and cards, Home's rows), and every rule that does not hold:
//   at most one version of a task is in review, and a task in review has exactly one;
//   a cancelled task stays cancelled;
//   with no run going, saving and opening again changes nothing.
// The pages that draw (blocks.js, review.js, ops.js) are played against a stand-in for the kit that makes plain
// objects instead of elements, so their buttons can be read and pressed. Timers are the harness's own, so a save
// is written the moment it is asked for. Asked by a JSON file named on the command line; answers with JSON.
//   {"key": "writer", "older": a saved workspace to open first (optional), "steps": [{"do": ..., ...}, ...]}
// A step that starts a run may carry "early": the engine's events for it, heard before the engine answers the start.
// With "page": true the review page is left as the user has it from step to step (the version it holds, its box):
// nothing is drawn for another version and none of its buttons is pressed but by a step, and each step says what
// is on it (`onPage`). The rules are checked on the workspace as it is opened too (`openedWrong`).
// With "drawn": true the page is drawn the way the app draws it and no other way: at every change of the store and
// every render, on the route the stand-in for the app holds ("go" asks for the review as app.js does, "leave" goes
// elsewhere). A step then reads and presses the page as it was last drawn, and says every version drawn during it
// (`drew`), so a wrong page shown for one draw is seen. NOIR_WEB names another copy of the page's scripts to play.
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const WEB = process.env.NOIR_WEB || path.join(__dirname, "..", "concierge", "ui", "workspace", "web");
const read = (name) => new vm.Script(fs.readFileSync(path.join(WEB, name), "utf8"), { filename: name });
const DATA = ["store.js", "starter.js", "reading.js", "due.js"].map(read);
const PAGES = ["blocks.js", "review.js", "connections.js", "rules.js", "handing.js", "lectures.js", "sites.js", "ops.js", "guide.js"].map(read);

// ------------------------------------------------------------ a page made of plain objects

class Fake {
  constructor(tag, cls, kids) {
    Object.assign(this, { tag, cls: cls || "", kids, dataset: {}, style: {}, attrs: {}, title: "", disabled: false, listeners: {} });
    this.classList = { add: (name) => { this.cls += ` ${name}`; }, remove() {}, toggle() {}, contains: (name) => this.cls.split(" ").includes(name) };
  }
  setAttribute(key, value) { this.attrs[key] = value; }
  addEventListener(type, run) { this.listeners[type] = run; }
  append(...more) { this.kids.push(...flat(more)); }
  focus() {}
  setSelectionRange() {}
}
const flat = (kids) => kids.flat(Infinity).filter((kid) => kid !== null && kid !== undefined && kid !== false && kid !== "");
// A box reads as what is written in it, so a note the page puts in the box for the user can be read.
const words = (node) => (typeof node === "string" || typeof node === "number" ? String(node)
  : node instanceof Fake ? ((node.tag === "input" || node.tag === "textarea") && node.value ? `[${node.value}]` : "") + node.kids.map(words).join("") : "");
const find = (node, test, out = []) => {
  if (!(node instanceof Fake)) return out;
  if (test(node)) out.push(node);
  node.kids.forEach((kid) => find(kid, test, out));
  return out;
};
const buttons = (node) => find(node, (one) => one.tag === "button").map((one) => ({ label: words(one), disabled: one.disabled, title: one.title, press: one.run }));

function kit(toasts, dialogs, held) {
  const el = (tag, cls = "", ...kids) => new Fake(tag, cls, flat(kids));
  const plain = (tag) => (...args) => new Fake(tag, "", []);
  const made = {
    el, button: (cls, label, run, title = "") => { const node = new Fake("button", cls, flat([label])); node.run = run; node.title = title; return node; },
    icon: plain("icon"), glyph: (state) => new Fake("glyph", state, []), avatar: plain("avatar"), resourceIcon: plain("icon"), since: plain("since"),
    seconds: (n) => `${n} s`, time: () => "a time", day: () => "a day", ago: () => "a while ago", count: (n, one, many) => `${n} ${n === 1 ? one : many}`,
    status: (kind, key) => new Fake("span", `status ${key}`, [key]), toast: (text) => toasts.push(text), dialog: (asked) => { dialogs.push(asked); held.dialog = asked; return { close() {}, pane: {} }; },
    input: (value = "") => { const node = new Fake("input", "", []); node.value = value; return node; }, textarea: (value = "") => { const node = new Fake("textarea", "", []); node.value = value; return node; },
    select: plain("select"), field: plain("field"), choices: plain("choices"), confirm: async () => true, menu: () => {}, draggable: (node) => node, droppable: (node) => node, sync() {}, wear: () => ({}),
  };
  return made;
}

// ------------------------------------------------------------ the workspace

const timers = [];
const setTimer = (run) => { timers.push(run); return timers.length; };
const clearTimer = (id) => { if (id) timers[id - 1] = null; };
function flush() { for (let at = 0; at < timers.length; at += 1) { const run = timers[at]; timers[at] = null; if (run) run(); } }

async function open(text = "", drawn = false) {
  const kept = { text, briefs: [], refuse: false, stopped: [], early: null };
  // The app's part in the review page, as app.js has it: the route, the version asked for by its id told to the
  // review page each time it is asked for, and the page drawn again at every change of the store and every render.
  const shown = { on: drawn, route: "", drawn: null, draws: [] };
  const draw = () => {
    if (!shown.on) return;
    const [name, id, version] = shown.route.split("/");
    shown.drawn = name === "review" ? window.noir.review.page(id, version || "") : null;
    shown.draws.push(shown.drawn);
  };
  const go = (to) => { if (!shown.on || shown.route === to) return; shown.route = to; draw(); };
  const api = {
    load: async () => ({ text: kept.text, kept: true }), save: async (next) => { kept.text = next; return true; }, samples: async () => "C:/Noir/samples",
    runtime: async () => ({ connected: true, why: "", model: "the built-in model" }),
    start: async (brief) => {
      kept.briefs.push(brief);
      // The engine's events can come before its answer to the start does: these are heard first.
      if (kept.early) { const early = kept.early; kept.early = null; for (const event of early) window.noir.store.heard({ ...event, run: brief.run }); }
      if (kept.refuse) { kept.refuse = false; return { ok: false, why: "The engine would not take it." }; }
      return { ok: true, way: "" };
    },
    answer() {}, stop: (run) => kept.stopped.push(run), pick: async () => "",
  };
  const toasts = [], dialogs = [], reviews = [], held = { dialog: null };
  const window = { noir: {}, pywebview: { api }, addEventListener() {} };
  const context = vm.createContext({ window, crypto: globalThis.crypto, setTimeout: setTimer, clearTimeout: clearTimer, setInterval() {}, console, URL, requestAnimationFrame() {}, navigator: {} });
  for (const script of DATA) script.runInContext(context);
  window.noir.kit = kit(toasts, dialogs, held);
  const review = (task, version = "") => {
    reviews.push({ task, version });
    if (!shown.on) return;
    const to = version ? `review/${task}/${version}` : `review/${task}`;
    if (window.noir.review.ask) window.noir.review.ask(task, version);
    if (shown.route === to) draw(); else go(to);
  };
  window.noir.app = { review, render: draw, go, select() {}, selected: () => null, route: () => shown.route };
  window.noir.pages = { runs() {} };
  window.noir.brief = { open() {}, isOpen: () => false };
  for (const script of PAGES) script.runInContext(context);
  await window.noir.store.start();
  flush();
  window.noir.store.on(draw);
  return { ...window.noir, kept, toasts, dialogs, reviews, held, shown };
}

const plain = (value) => JSON.parse(JSON.stringify(value === undefined ? null : value));
const COLLECTIONS = ["spaces", "agents", "memberships", "tasks", "assignments", "resources", "attachments", "artifacts", "executions"];
const whole = (noir) => plain(Object.fromEntries(COLLECTIONS.map((kind) => [kind, noir.store.all(kind)])));

async function main() {
  const asked = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
  let noir = await open(asked.older ? JSON.stringify(asked.older) : "", Boolean(asked.drawn));
  let taskId = asked.key ? noir.starter.taskOf(asked.key).id : "";
  const labels = new Map();  // every run and version is named in the order it was first seen: r1, v1, ...
  const label = (kind, id) => {
    if (!id) return null;
    if (!labels.has(id)) labels.set(id, `${kind}${[...labels.keys()].filter((one) => labels.get(one)[0] === kind).length + 1}`);
    return labels.get(id);
  };
  const cancelled = new Set();
  const out = { opened: whole(noir), openedWrong: rules(noir.store, cancelled), steps: [] };
  // An older file's versions and runs are named first, in the order they were saved.
  if (taskId) { noir.store.artifactsOf(taskId).slice().reverse().forEach((one) => label("v", one.id)); noir.store.runsOf(taskId).slice().reverse().forEach((one) => label("r", one.id)); }

  for (const step of asked.steps) {
    const store = noir.store;
    const task = () => store.task(taskId);
    const going = () => store.runOf(taskId);
    const version = (name) => store.all("artifacts").find((one) => labels.get(one.id) === name);
    let answer = null;
    const before = noir.shown.draws.length;
    const page = () => (asked.drawn ? noir.shown.drawn || [new Fake("none", "", [])] : noir.review.page(taskId, ""));
    if (step.early) noir.kept.early = step.early;
    if (step.do === "run") { taskId = noir.starter.taskOf(step.key).id; answer = await noir.starter.run(step.key); }
    else if (step.do === "start") answer = await store.startTask(taskId, step.note || "");
    else if (step.do === "sendBack") answer = await store.sendBack(taskId, step.note);
    else if (step.do === "approve") answer = store.approve(taskId);
    else if (step.do === "cancel") store.cancelTask(taskId);
    else if (step.do === "stop") store.stopRun(going().id);
    else if (step.do === "answer") store.answerRun(going().id, step.yes);
    else if (step.do === "refuse") noir.kept.refuse = true;
    else if (step.do === "hear") {
      // The engine's events, under the id of the run it is telling of: the one going, else the one named.
      const run = step.run ? store.all("executions").find((one) => labels.get(one.id) === step.run) : going();
      for (const event of step.events) store.heard({ ...event, run: run.id });
    }
    else if (step.do === "deleteVersion") store.deleteArtifact(version(step.version).id);
    else if (step.do === "deleteTask") store.deleteTask(taskId);
    else if (step.do === "deleteAgent") store.deleteAgent(store.assignee(taskId).id);
    else if (step.do === "removeAgent") { const who = store.assignee(taskId); store.removeFromSpace(who.id, task().space); }
    else if (step.do === "assign") {
      const who = noir.starter.agentOf(step.key);
      store.addToSpace(who.id, task().space);
      answer = store.assign(taskId, who.id);
    }
    else if (step.do === "sample") {
      // A sample agent of an earlier version's sample workspace, given a task of the user's own in the same Space.
      const where = task() ? task().space : store.all("spaces")[0].id;
      const who = store.createAgent({ name: "Sample helper", capabilities: ["text"], execution: "auto" });
      store.updateAgent(who.id, { sample: true });
      store.addToSpace(who.id, where);
      const made = store.createTask({ space: where, title: "Tidy this paragraph", description: "Our team are meeting on Tuesday at ten." });
      store.assign(made.id, who.id);
      taskId = made.id;
    }
    else if (step.do === "sampleSpace") {
      // A task of the user's own in an earlier version's sample Space, given to a starter agent.
      const where = store.createSpace({ name: "Sample Space" });
      store.updateSpace(where.id, { sample: true });
      const who = noir.starter.agentOf(step.key || "writer");
      store.addToSpace(who.id, where.id);
      const made = store.createTask({ space: where.id, title: "Tidy this paragraph", description: "Our team are meeting on Tuesday at ten." });
      store.assign(made.id, who.id);
      taskId = made.id;
    }
    else if (step.do === "write") {
      // A note written in the review page's box, as typing it does.
      const box = find(page()[0], (one) => one.tag === "input")[0];
      answer = { written: Boolean(box) };
      if (box) { box.value = step.note; box.listeners.input(); }
    }
    else if (step.do === "enter") {
      // Enter pressed in the review page's box, as the keyboard does.
      const box = find(page()[0], (one) => one.tag === "input")[0];
      answer = { box: Boolean(box) };
      if (box) await box.listeners.keydown({ key: "Enter", isComposing: false });
    }
    else if (step.do === "go") noir.app.review(taskId, step.version ? version(step.version).id : "");  // the review asked for, as a button does
    else if (step.do === "leave") noir.app.go("operations");
    else if (step.do === "sampleOwn") {
      // A task of the user's own in an earlier version's sample Space, given to that Space's own sample agent.
      const where = store.createSpace({ name: "Sample Space" });
      store.updateSpace(where.id, { sample: true });
      const who = store.createAgent({ name: "Sample helper", capabilities: ["text"], execution: "auto" });
      store.updateAgent(who.id, { sample: true });
      store.addToSpace(who.id, where.id);
      const made = store.createTask({ space: where.id, title: "Tidy this paragraph", description: "Our team are meeting on Tuesday at ten." });
      store.assign(made.id, who.id);
      taskId = made.id;
    }
    else if (step.do === "clearSample") store.clearSample();
    else if (step.do === "reopen") {
      // The window closed and opened again: what was saved is opened as the app opens it.
      flush();
      noir = await open(noir.kept.text, Boolean(asked.drawn));
    }
    else if (step.do === "press") {
      // A button the pages draw, pressed as the user would: on the task's block, the review page's bar, or a card on Operations.
      const shown = see(noir, taskId, label, step.version ? store.all("artifacts").find((one) => labels.get(one.id) === step.version) : null, asked.drawn ? page() : null);
      // `nth` takes a later button of the same label: a version's tab and the comparison's choice of it read alike.
      const found = (shown[step.where] || []).filter((one) => one.label === step.label)[step.nth || 0];
      answer = found ? { pressed: true, why: found.disabled ? "disabled" : "" } : { pressed: false };
      if (found && !found.disabled && found.press) await found.press();
    }
    else if (step.do === "dialog") {
      // The last dialog a button opened, its box written in and its own primary button pressed.
      const asked = noir.held.dialog;
      const box = asked.body.find((one) => one && (one.tag === "textarea" || one.tag === "input"));
      if (box) box.value = step.note;
      answer = await asked.actions.find((one) => one.kind === "primary").run();
    }
    flush();
    // The workspace as it is after the step: a reopen step has put another in its place.
    const after = noir.store;
    // Names for anything new, oldest first, so they read in the order things happened.
    after.all("executions").forEach((one) => { if (one.task === taskId) label("r", one.id); });
    after.all("artifacts").forEach((one) => { if (one.task === taskId) label("v", one.id); });
    const now = snapshot(noir, taskId, label, asked.page || asked.drawn, asked.drawn ? page() : null);
    // Every version the page showed while the step went, one for each time it was drawn.
    const drew = asked.drawn ? noir.shown.draws.slice(step.do === "reopen" ? 0 : before).map((top) => (top ? versionOn(noir, taskId, label, top) : null)) : undefined;
    // The rules that hold at every step.
    const wrong = rules(after, cancelled);
    if (!after.all("executions").some((one) => !one.ended)) {
      flush();
      const again = await open(noir.kept.text);
      if (JSON.stringify(whole(again)) !== JSON.stringify(whole(noir))) wrong.push("opened again, the workspace is not what was saved");
    }
    out.steps.push({ did: step.do, answer: plain(answer), ...now, drew, wrong, toasts: noir.toasts.splice(0), reviews: noir.reviews.splice(0), dialogs: noir.dialogs.splice(0).map((one) => one.title) });
  }
  out.closed = whole(noir);
  out.briefs = plain(noir.kept.briefs);
  return out;
}

function rules(store, cancelled) {
  // What holds of every task, whatever was done: on the workspace as it is opened, and after every step.
  const wrong = [];
  for (const one of store.all("tasks")) {
    const waiting = store.artifactsOf(one.id).filter((it) => it.state === "review");
    if (waiting.length > 1) wrong.push(`two versions of “${one.title}” are in review`);
    if (one.status === "review" && waiting.length !== 1) wrong.push(`“${one.title}” is in review with ${waiting.length} versions to review`);
    if (!["review", "cancelled"].includes(one.status) && waiting.length) wrong.push(`“${one.title}” is ${one.status} with a version in review`);
    if (one.status === "review" && !store.inReview(one.id)) wrong.push(`“${one.title}” is in review and inReview is empty`);
    if (cancelled.has(one.id) && one.status !== "cancelled") wrong.push(`“${one.title}” was cancelled and is ${one.status} now`);
    if (one.status === "cancelled") cancelled.add(one.id);
    if (one.status === "running" && !store.runOf(one.id)) wrong.push(`“${one.title}” is running with no run`);
    // Nobody's, and of a state that can't be given to anyone: no way on but Delete.
    if (["assigned", "incomplete", "failed"].includes(one.status) && !store.assignee(one.id)) wrong.push(`“${one.title}” is ${one.status} with nobody assigned`);
  }
  return wrong;
}

function see(noir, taskId, label, pick, last = null) {
  // What the pages offer for the task: its block's buttons, the review page's bar, and Operations' columns and cards.
  const { store, blocks, review, ops } = noir;
  const what = store.task(taskId);
  const seen = { block: [], bar: [], note: [], page: [], cards: [], columns: [], says: [] };
  if (!what) return seen;
  seen.block = buttons(blocks.startRow(what) || new Fake("none", "", []));
  const view = noir.reading.of(taskId, pick ? pick.id : "");
  if (view) {
    const drawn = last || review.page(taskId, pick ? pick.id : "");
    seen.bar = buttons(drawn[0]);
    seen.note = find(drawn[0], (one) => one.cls === "review-note").flatMap(buttons);
    seen.page = buttons(new Fake("page", "", flat(drawn)));  // every button on it, the version tabs included
  }
  // Workflow lists every job and draws the one that is open (22 December 2026): each of this task's jobs is opened in turn, and
  // the card of one that is over is read as it is drawn there.
  const mine = new Set(store.all("executions").filter((one) => one.task === taskId).map((one) => one.id));
  const drawnOpen = [];
  for (const id of ops.jobs().filter((one) => mine.has(one))) { ops.show(id); drawnOpen.push(...flat(ops.page())); }
  ops.show("");
  const page = new Fake("page", "", drawnOpen);
  for (const card of find(page, (one) => one.tag === "div" && one.cls.startsWith("outc ") && one.dataset.type === "step")) {
    const run = store.all("executions").find((one) => one.id === card.dataset.id.split(":")[0]);
    if (run && run.task === taskId) {
      seen.cards.push(...buttons(card).map((one) => ({ ...one, run: label("r", run.id) })));
      // What the card says of the run: its words, its glyph, the line at its foot, what its foot is made of, and
      // every word of the panel that opens when the card is clicked (`panel`), with what its head says the step stands as (`head`).
      const foot = find(card, (one) => one.cls === "outc-foot")[0];
      seen.says.push({ run: label("r", run.id), key: card.cls.split(" ")[1], text: words(find(card, (one) => one.cls.startsWith("outc-text"))[0]), foot: words(foot.kids[0]), tags: foot.kids.map((one) => one.tag),
        panel: words(new Fake("panel", "", flat([ops.inspect(run, card.dataset.id).body]))), head: words(new Fake("head", "", flat([ops.inspect(run, card.dataset.id).head]))) });
    }
  }
  return seen;
}

function versionOn(noir, taskId, label, top) {
  // Which version a drawn review page is showing, by the number its bar says.
  const at = top.length < 2 ? null : /Version (\d+) of (\d+)/.exec(words(top[0]));
  const shown = at ? noir.reading.versions(taskId)[Number(at[1]) - 1] : null;
  return shown ? label("v", shown.artifact.id) : null;
}

function onPage(noir, taskId, label, last = null) {
  // The review page as the user has it: the version on it, what it is said to be, its buttons, its box and its banners.
  const top = last || noir.review.page(taskId, "");
  if (top.length < 2) return null;
  const all = new Fake("page", "", flat(top));
  return { version: versionOn(noir, taskId, label, top), status: words(find(top[0], (one) => one.cls.startsWith("status "))[0]),
    bar: buttons(top[0]).map((one) => ({ label: one.label, disabled: one.disabled, title: one.title || "" })),
    note: find(top[0], (one) => one.cls === "review-note").flatMap(buttons).map((one) => one.label),
    box: find(top[0], (one) => one.tag === "input").map((one) => one.value)[0] ?? null,
    // The tabs shown as chosen: the version's, and Result or Before and after where there are both.
    pressed: find(all, (one) => one.tag === "button" && one.attrs["aria-pressed"] === "true").map(words),
    banners: find(all, (one) => one.cls === "banner").map(words) };
}

function snapshot(noir, taskId, label, kept, last = null) {
  const { store, reading, ops } = noir;
  const what = store.task(taskId);
  const runs = store.all("executions").filter((one) => one.task === taskId).map((one) => ({
    name: label("r", one.id), state: one.state, ended: Boolean(one.ended), sentBack: label("v", one.sentBack), note: one.note, error: one.error || "",
    why: one.why || "", cut_off: one.cut_off || null, raw: one.raw || "", cause: one.cause || "", text: one.text, steps: (one.steps || []).map((it) => it.text), coverage: Boolean(one.coverage),
  }));
  const versions = store.all("artifacts").filter((one) => one.task === taskId).map((one) => ({
    name: label("v", one.id), state: one.state, run: label("r", one.run), from: label("v", one.from), answer: one.answer, why: one.why || "", cut_off: one.cut_off || null,
    text: one.text, standing: reading.word(one), shownInOutputs: store.artifactsIn(one.space).includes(one),
  }));
  if (!what) return { status: null, runs, versions, gone: true };
  const view = reading.of(taskId);
  const shownFor = (one) => {
    const it = reading.of(taskId, one.id);
    return { shown: label("v", it.shown.artifact.id), standing: it.standing.key, words: it.standing.words, can: it.can, retry: it.retry };
  };
  const seen = see(noir, taskId, label, null, last);
  const page = view ? onPage(noir, taskId, label, last) : null;
  // With the page kept as the user has it, nothing is drawn for another version and no button of it is pressed here.
  const bars = kept ? {} : Object.fromEntries(store.artifactsOf(taskId).map((one) => [label("v", one.id), buttons(noir.review.page(taskId, one.id)[0]).map((it) => it.label)]));
  if (!kept) noir.review.page(taskId, "");  // back to the page's own choice
  // The introduction's step for this task, if it is a starter's first: its state, and the run and result it shows.
  const key = noir.starter.ORDER.find((one) => (noir.starter.taskOf(one) || {}).id === taskId);
  const step = key ? noir.starter.status(key) : null;
  const card = key ? noir.guide.card() : null;
  return {
    onPage: page, says: seen.says, introWords: card ? words(card) : "",
    intro: step ? { state: step.state, run: step.run ? label("r", step.run.id) : null, result: step.result ? label("v", step.result.id) : null } : null,
    status: what.status, shownStatus: store.taskState(what), inReview: label("v", (store.inReview(taskId) || {}).id), rewrite: label("r", (store.rewriteOf(taskId) || {}).id), runs, versions,
    canStart: store.canStart(taskId), attention: store.attention().filter((one) => one.id === taskId).map((one) => ({ kind: one.kind, why: one.why })), stats: store.stats(),
    review: view ? { opens: label("v", view.shown.artifact.id), first: label("v", view.first.artifact.id), can: view.can, retry: view.retry, standing: view.standing.key,
      sends: view.sends, rewrite: view.rewrite, previous: (view.compare.find((one) => one.key === "previous") || {}).label || null, sentBack: view.versions.map((one) => one.sentBack) } : null,
    reviewOf: Object.fromEntries(store.artifactsOf(taskId).map((one) => [label("v", one.id), shownFor(one)])),
    block: seen.block.map((one) => ({ label: one.label, disabled: one.disabled })), bar: seen.bar.map((one) => one.label), bars, barWords: kept ? "" : barWords(noir, taskId),
    inHand: store.all("executions").filter((one) => one.task === taskId && ops.inHand(one)).map((one) => label("r", one.id)),
    cards: seen.cards.map((one) => ({ run: one.run, label: one.label, disabled: one.disabled })),
    standing: Object.fromEntries(store.all("executions").filter((one) => one.task === taskId).map((one) => [label("r", one.id), ops.standing(one, reading.flow(one)).words])),
    reviewNode: Object.fromEntries(store.all("executions").filter((one) => one.task === taskId).map((one) => { const node = reading.flow(one).nodes.slice(-1)[0]; return [label("r", one.id), { status: node.status, line: node.line }]; })),
    agentNow: store.assignee(taskId) ? ops.agentNow(store.assignee(taskId)).words : null,
  };
}

function barWords(noir, taskId) {
  // Every word the review page's bar and banners say on the page's own version, Send back's box opened where it can be.
  const { review, reading } = noir;
  const view = reading.of(taskId);
  if (!view) return "";
  const top = review.page(taskId, "");
  const send = buttons(top[0]).find((one) => one.label === "Send back");
  if (send) { send.press(); const opened = review.page(taskId, ""); send.press(); return words(new Fake("page", "", flat(opened))); }
  return words(new Fake("page", "", flat(top)));
}

main().then((out) => process.stdout.write(JSON.stringify(out)), (error) => { console.error(error); process.exit(1); });
