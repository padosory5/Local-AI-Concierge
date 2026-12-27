"use strict";

// Plays one press of "Draft it" from Home, the question the window asks as it is closed for the first time, Settings' two
// lines about it, and where a pressed notice leads, for tests/test_workspace_ask_first.py. Every page script the window loads
// is played as it is, in index.html's own order, app.js included; the kit and the document are stand-ins made of plain
// objects, and the app's side one that writes nothing and remembers what it was asked. The listing is the engine's own and so
// are the events of a draft. NOIR_WEB names another copy of the page's scripts to play.
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const WEB = process.env.NOIR_WEB || path.join(__dirname, "..", "concierge", "ui", "workspace", "web");
const ORDER = [...fs.readFileSync(path.join(WEB, "index.html"), "utf8").matchAll(/<script src="(\w+\.js)">/g)].map((found) => found[1]).filter((one) => !["parts.js", "cast.js", "kit.js"].includes(one));
const SCRIPTS = new Map(ORDER.map((name) => [name, new vm.Script(fs.readFileSync(path.join(WEB, name), "utf8"), { filename: name })]));
const PLAY = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
// The plan the stand-in engine writes on (tests/test_plan_runs.ABOUT), so a run says the same as the agent it was given to.
const KEY = PLAY.about.key;
const ON = { name: PLAY.about.model, plan: PLAY.about.plan, company: PLAY.about.company };

class Fake {
  constructor(tag, cls, kids) {
    Object.assign(this, { tag, cls: cls || "", kids, dataset: {}, style: {}, attrs: {}, title: "", disabled: false, hidden: false, listeners: {}, scrollTop: 0, value: "", checked: false });
    this.classList = { add: (name) => { this.cls += ` ${name}`; }, remove() {}, toggle() {}, contains: (name) => this.cls.split(" ").includes(name) };
  }
  setAttribute(key, value) { this.attrs[key] = value; }
  addEventListener(type, run) { this.listeners[type] = run; }
  append(...more) { this.kids.push(...flat(more)); }
  replaceChildren(...kids) { if (kids.some((kid) => kid === null || kid === undefined)) throw new Error(`${this.cls}: a page would draw the word null`); this.kids = flat(kids); }
  focus() {}
  setSelectionRange() {}
  closest() { return null; }
  matches() { return false; }
  querySelector() { return null; }
  querySelectorAll() { return []; }
}
const flat = (kids) => kids.flat(Infinity).filter((kid) => kid !== null && kid !== undefined && kid !== false && kid !== "");
const words = (node) => (typeof node === "string" || typeof node === "number" ? String(node) : node instanceof Fake ? node.kids.map(words).join("") : Array.isArray(node) ? node.map(words).join("") : "");
const find = (node, test, out = []) => {
  if (Array.isArray(node)) { node.forEach((kid) => find(kid, test, out)); return out; }
  if (!(node instanceof Fake)) return out;
  if (test(node)) out.push(node);
  node.kids.forEach((kid) => find(kid, test, out));
  return out;
};
const has = (name) => (one) => one.cls.split(" ").includes(name);
const buttons = (node) => find(node, (one) => one.tag === "button");
const copy = (value) => JSON.parse(JSON.stringify(value));

function kit(rec) {
  const el = (tag, cls = "", ...kids) => new Fake(tag, cls, flat(kids));
  const plain = (tag) => () => new Fake(tag, "", []);
  const box = (tag) => (value = "", placeholder = "") => { const node = new Fake(tag, "", []); node.value = value; node.placeholder = placeholder; return node; };
  return {
    el, button: (cls, label, run, title = "") => { const node = new Fake("button", cls, flat([label])); node.run = run; node.title = title; return node; },
    icon: (name) => new Fake("icon", String(name), []), glyph: plain("glyph"), avatar: plain("avatar"), resourceIcon: plain("icon"), since: plain("since"), status: (kind, key) => new Fake("span", `status ${key}`, [key]),
    seconds: (n) => `${n} s`, time: () => "a time", day: () => "a day", ago: () => "a while ago", count: (n, one, many) => `${n} ${n === 1 ? one : many}`,
    toast: (text) => rec.toasts.push(text), input: box("input"), textarea: box("textarea"), select: plain("select"), field: plain("field"), choices: plain("choices"), menu: () => {},
    confirm: async (asked) => { rec.confirms.push({ title: asked.title, text: asked.text, yes: asked.yes }); return rec.answers.length ? rec.answers.shift() : true; },
    dialog: (spec) => { rec.dialogs.push(spec); return { close() {}, pane: new Fake("div", "", []) }; }, draggable: (node) => node, droppable: (node) => node, sync() {}, wear: () => ({}),
  };
}

async function open({ listing = PLAY.listing, background = PLAY.here, plan = true, hidden = [], text = "" } = {}) {
  const timers = [];
  const kept = { text, briefs: [], fetched: [], asked: [], background: [], closed: [], refuse: "", set: null };
  const rec = { toasts: [], confirms: [], answers: [], dialogs: [] };
  const api = {
    load: async () => ({ text: kept.text, kept: true }), save: async (next) => { kept.text = next; return true; }, samples: async () => "C:/Noir/samples",
    runtime: async () => ({ connected: true, why: "", model: "the built-in model" }), answer() {}, stop() {}, pick: async () => "",
    start: async (brief) => { kept.briefs.push(copy(brief)); return kept.refuse ? { ok: false, why: kept.refuse } : { ok: true, way: "text" }; },
    connections: async () => listing, check_connections: async () => listing, models: async () => null, skills: async () => ({ skills: [], where: "" }), open_link: async () => true, fit: async () => [],
    thing_asks: async (told) => { kept.asked.push(copy(told)); return { ok: true, title: "", place: "Canvas", questions: [], found: "", files: [], papers: [], hidden, intro: [], after: [], cant: [], how: [] }; },
    fetch_material: async (key, what) => { kept.fetched.push([key, what]); return { ok: true, name: `Instructions ${what}`, path: `C:\\data\\${what.replace(/\//g, "-")}.txt`, words: 80, minutes: 0, from: "Canvas", what: "Instructions" }; },
    ...(background ? { background: async () => copy(background), set_background: async (keep, starts) => { kept.background.push([keep, starts]); return copy(kept.set || { ok: true, ...background, ...(keep === null ? {} : { keep }), ...(starts === null ? {} : { starts }) }); } } : {}),
    close_answer: async (keep) => { kept.closed.push(keep); return { ok: true }; },
  };
  const nodes = {};
  const node = (id) => { if (!nodes[id]) nodes[id] = Object.assign(new Fake("div", id, []), { hidden: !["sidebar", "content"].includes(id) }); return nodes[id]; };
  const document = { getElementById: node, querySelector: () => null, querySelectorAll: () => [], addEventListener() {}, body: { classList: { contains: () => false, toggle() {}, add() {}, remove() {} } } };
  const location = { hash: "" }, history = { replaceState: (a, b, to) => { location.hash = to; } };
  const window = { noir: {}, pywebview: { api }, addEventListener() {}, location, history };
  const context = vm.createContext({ window, document, location, history, crypto: globalThis.crypto, setTimeout: (run) => { timers.push(run); return timers.length; }, clearTimeout: (id) => { if (id) timers[id - 1] = null; },
    setInterval() {}, console, URL, requestAnimationFrame() {}, navigator: {} });
  for (const [name, script] of SCRIPTS) {
    if (name === "blocks.js") window.noir.kit = kit(rec);
    script.runInContext(context);
  }
  const settle = async () => { for (let turn = 0; turn < 8; turn += 1) { await new Promise((done) => setImmediate(done)); for (let at = 0; at < timers.length; at += 1) { const run = timers[at]; timers[at] = null; if (run) run(); } } };
  await settle();
  const noir = window.noir, store = noir.store;
  if (!text) {
    noir.starter.skipAll();
    const writer = store.all("agents").find((one) => one.capabilities.includes("text"));
    if (plan) store.updateAgent(writer.id, { model: KEY, on: ON });
  }
  await settle();
  const content = () => node("content");
  // Home as it reads: each new thing with its buttons, and each row of the list with its own.
  const home = () => ({ route: noir.app.route(),
    news: find(content(), has("news-with")).map((one) => [words(find(one, has("news-what"))[0]), buttons(one).filter((each) => !has("news-row")(each)).map(words)]),
    rows: Object.fromEntries(find(content(), has("due-row")).map((one) => [words(find(one, has("due-title"))[0].kids[0]), { buttons: buttons(one).map(words).filter((each) => each && !store.all("spaces").some((space) => space.name === each)), noir: find(one, has("noir")).map(words) }])) });
  const press = async (label, about, within = "news-with") => {
    const row = find(content(), has(within)).find((one) => words(one).includes(about));
    if (!row) throw new Error(`no ${within} about "${about}"`);
    const hit = buttons(row).find((one) => words(one) === label);
    if (!hit) throw new Error(`no "${label}" beside "${about}": ${buttons(row).map(words)}`);
    const done = hit.run({ stopPropagation() {}, target: hit });
    return done;
  };
  const drafts = () => store.all("tasks").filter((one) => one.draft).length;
  const open_ = () => ({ route: noir.app.route(), title: words(find(content(), (one) => one.tag === "h2")[0]), tabs: find(content(), has("cw-tab")).map((one) => `${words(one)}${has("on")(one) ? " (on)" : ""}`),
    quiet: find(content(), has("part-quiet")).map(words) });
  return { noir, store, kept, rec, settle, home, press, drafts, thing: open_, content };
}

const hear = async (w, events) => { const run = w.kept.briefs[w.kept.briefs.length - 1].run; for (const event of events) w.store.heard({ ...copy(event), run }); await w.settle(); return run; };

async function main() {
  const out = {};
  const { fresh, second } = PLAY;

  // ---- one press from Home
  let w = await open();
  out.before = { ...w.home(), spaces: w.store.all("spaces").filter((one) => one.course).length };
  w.rec.answers = [false];
  await w.press("Draft it", fresh); await w.settle();
  out.noSpace = { confirms: w.rec.confirms.splice(0), spaces: w.store.all("spaces").filter((one) => one.course).length, briefs: w.kept.briefs.length, fetched: w.kept.fetched.length };
  w.rec.answers = [true, false];
  await w.press("Draft it", fresh); await w.settle();
  out.refused = { confirms: w.rec.confirms.splice(0), spaces: w.store.all("spaces").filter((one) => one.course).map((one) => one.name), briefs: w.kept.briefs.length, fetched: w.kept.fetched.length, drafts: w.drafts(), route: w.noir.app.route() };
  // Pressed twice in one breath: one draft.
  await Promise.all([w.press("Draft it", fresh), w.press("Draft it", fresh)]); await w.settle();
  out.started = { confirms: w.rec.confirms.splice(0), briefs: w.kept.briefs.length, brief: w.kept.briefs[0], fetched: w.kept.fetched.slice(), drafts: w.drafts(), toasts: w.rec.toasts.splice(0), asked: w.kept.asked.length, ...w.home() };
  const run = await hear(w, PLAY.events);
  out.drafted = { ...w.home(), told: w.noir.app.drafted(run), needs: find(w.content(), has("need")).map(words) };
  // The next one in the same course: one press and nothing asked.
  await w.press("Draft it", second, "due-row"); await w.settle();
  out.next = { confirms: w.rec.confirms.splice(0), briefs: w.kept.briefs.length, title: w.kept.briefs[1] && w.kept.briefs[1].task.title, route: w.noir.app.route() };
  await hear(w, PLAY.events);
  // Another course, on the same model: its own yes.
  w.rec.answers = [true, false];
  await w.press("Draft it", "Problem set 9", "due-row"); await w.settle();
  out.elsewhere = { confirms: w.rec.confirms.splice(0).map((one) => one.title), briefs: w.kept.briefs.length };
  out.can = Object.fromEntries(PLAY.listing.due.items.map((one) => [one.title, w.noir.coursework.canDraft(one)]));
  // Its writer moved to another model: what goes where is said again.
  const writer = w.store.all("agents").find((one) => one.capabilities.includes("text"));
  w.store.updateAgent(writer.id, { model: "codex:another", on: { ...ON, name: "Another" } });
  w.rec.answers = [false];
  await w.settle();
  await w.press("Draft it", PLAY.third, "due-row"); await w.settle();
  out.moved = { confirms: w.rec.confirms.splice(0).map((one) => one.title), briefs: w.kept.briefs.length };

  // Other work done for the course on that plan is no yes to a draft.
  w = await open();
  w.rec.answers = [true, false];
  await w.press("Draft it", fresh); await w.settle();
  const there = w.store.all("spaces").find((one) => one.course), hand = w.store.all("agents").find((one) => one.capabilities.includes("text"));
  const other = w.store.createTask({ space: there.id, title: "Tidy my notes" });
  w.store.assign(other.id, hand.id);
  await w.store.startTask(other.id); await hear(w, PLAY.events);
  out.otherWork = { ran: w.kept.briefs.length, plan: w.store.all("executions")[0].plan.key };
  w.rec.confirms.length = 0;
  w.rec.answers = [false];
  await w.press("Draft it", fresh); await w.settle();
  Object.assign(out.otherWork, { confirms: w.rec.confirms.map((one) => one.title), briefs: w.kept.briefs.length });

  // ---- where one press can't draft, the thing opens and says why
  w = await open({ plan: false });
  await w.press("Draft it", fresh); await w.settle();
  out.noPlan = { ...w.thing(), briefs: w.kept.briefs.length, confirms: w.rec.confirms.map((one) => one.title) };
  w = await open({ hidden: ["Mention bananas."] });
  await w.press("Draft it", fresh); await w.settle();
  out.hidden = { ...w.thing(), briefs: w.kept.briefs.length, toasts: w.rec.toasts, drafts: w.drafts(), confirms: w.rec.confirms.map((one) => one.title) };
  w = await open();
  w.kept.refuse = "The plan is signed out.";
  await w.press("Draft it", fresh); await w.settle();
  out.engineSaysNo = { ...w.thing(), drafts: w.drafts(), toasts: w.rec.toasts };

  // ---- closing the window, and what Settings says of it
  w = await open();
  const said = w.noir.app.closing();
  const dialog = w.rec.dialogs[0];
  dialog.actions[0].run(); dialog.actions[1].run();
  out.closing = { said, title: dialog.title, body: dialog.body.map(words), actions: dialog.actions.map((one) => one.label), primary: dialog.actions.filter((one) => one.kind === "primary").map((one) => one.label), answers: w.kept.closed };
  const lines = () => find(w.content(), has("set-line")).map((one) => { const box = find(one, (each) => each.tag === "input")[0]; return { words: words(one.kids[0]), small: words(one.kids[2]), on: box.checked, off: box.disabled, change: (to) => { box.checked = to; box.listeners.change(); } }; });
  const plain = () => lines().map(({ change, ...one }) => one);
  w.noir.app.go("settings"); await w.settle();
  out.settings = { before: plain(), sets: find(w.content(), has("set")).map((one) => words(one.kids[0])) };
  lines()[0].change(true); await w.settle();
  out.settings.kept = plain();
  w.kept.set = { ok: false, here: true, keep: true, starts: false, why: "Windows didn't let Noir set that. Nothing was changed." };
  lines()[1].change(true); await w.settle();
  Object.assign(out.settings, { refused: plain(), toasts: w.rec.toasts.slice(), calls: w.kept.background });
  w = await open({ background: { here: false, why: "", keep: false, starts: false } });
  w.noir.app.go("settings"); await w.settle();
  out.settings.elsewhere = find(w.content(), has("set")).map((one) => words(one.kids[0]));

  // ---- a notice pressed
  w = await open();
  w.noir.app.go("settings"); await w.settle();
  w.noir.app.noticed(PLAY.freshId); await w.settle();
  out.noticed = { thing: w.thing() };
  w.noir.app.noticed("canvas:assignment:91"); await w.settle();  // a second one, while the page is up with the first one open
  out.noticed.next = w.thing();
  w.noir.app.noticed("home"); await w.settle();
  out.noticed.home = w.noir.app.route();
  const task = w.noir.starter.taskOf("writer");
  await w.store.startTask(task.id);
  out.noticed.other = w.noir.app.drafted(w.kept.briefs[0].run);
  out.noticed.unknown = w.noir.app.drafted("no such run");
  process.stdout.write(JSON.stringify(out));
}

main().catch((error) => { process.stderr.write(String(error && error.stack || error)); process.exit(1); });
