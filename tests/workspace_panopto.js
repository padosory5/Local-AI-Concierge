"use strict";

// Plays, with no page, the two places a connection that signs in at the place itself and
// hands a task something to work from shows in the window: the Connections page (the form
// that says what to make at the place, the card that waits for the browser, and what it
// says when the sign-in came to nothing or ran out), and the Brief ("From <place>": the
// place's own list, one thing fetched when it is picked, and what the engine is then handed).
// The listings and answers are the engine's own: tests/test_workspace_panopto.py makes them
// with the real Connections on a stand-in place and hands their file over as the argument.
// The app's side here is a stand-in that remembers what it was asked. NOIR_WEB names another
// copy of the page's scripts to play.
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const WEB = process.env.NOIR_WEB || path.join(__dirname, "..", "concierge", "ui", "workspace", "web");
const read = (name) => new vm.Script(fs.readFileSync(path.join(WEB, name), "utf8"), { filename: name });
const DUE = read("due.js"), PAGE = read("connections.js"), LECTURES = read("lectures.js"), SITES = read("sites.js"), RULES = read("rules.js", "handing.js");
const DATA = ["store.js", "starter.js", "reading.js", "giving.js"].map(read);
const BRIEF = ["blocks.js", "brief.js"].map(read);
const TOLD = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const TYPED = TOLD.typed;

// Sunday 20 December 2026, ten past two in the afternoon, by this computer's own clock: the page's words are the same in any time zone.
const NOW = new Date(2026, 11, 20, 14, 10).getTime();
class Clock extends Date {
  constructor(...args) { if (args.length) super(...args); else super(NOW); }
  static now() { return NOW; }
}

// ------------------------------------------------------------ a page made of plain objects

const flat = (kids) => kids.flat(Infinity).filter((kid) => kid !== null && kid !== undefined && kid !== false && kid !== "");
class Fake {
  constructor(tag, cls, kids) {
    Object.assign(this, { tag, cls: cls || "", kids: kids || [], dataset: {}, style: {}, attrs: {}, title: "", disabled: false, hidden: false, listeners: {}, value: "", scrollHeight: 40, focused: 0 });
    this.classList = { add: (name) => { this.cls += ` ${name}`; }, remove() {}, toggle() {}, contains: (name) => this.cls.split(" ").includes(name) };
  }
  set className(next) { this.cls = next; }
  get className() { return this.cls; }
  set textContent(text) { this.kids = [String(text)]; }
  get children() { return this.kids; }
  setAttribute(key, value) { this.attrs[key] = value; }
  addEventListener(type, run) { this.listeners[type] = run; }
  append(...more) { for (const kid of flat(more)) { if (kid instanceof Fake) kid.parent = this; this.kids.push(kid); } }
  replaceChildren(...more) { this.kids = flat(more); }
  remove() { if (this.parent) this.parent.kids = this.parent.kids.filter((kid) => kid !== this); }
  querySelector() { return null; }
  focus() { this.focused += 1; }
  setSelectionRange() {}
}
const words = (node) => (typeof node === "string" || typeof node === "number" ? String(node) : node instanceof Fake ? node.kids.map(words).join("") : Array.isArray(node) ? node.map(words).join("") : "");
const find = (node, test, out = []) => {
  if (Array.isArray(node)) { node.forEach((kid) => find(kid, test, out)); return out; }
  if (!(node instanceof Fake)) return out;
  if (test(node)) out.push(node);
  node.kids.forEach((kid) => find(kid, test, out));
  return out;
};
const has = (name) => (node) => node.cls.split(" ").includes(name);
const buttons = (node) => find(node, (one) => one.tag === "button");
const pressed = (node) => buttons(node).map((one) => [words(one), one.disabled ? "off" : "on"]);
const said = (node, cls) => find(node, (one) => has(cls)(one) && !one.hidden).map(words);
const tick = (ms = 0) => new Promise((done) => setTimeout(done, ms));
const settle = async () => { for (let turn = 0; turn < 6; turn += 1) await new Promise((done) => setImmediate(done)); };
const copy = (value) => JSON.parse(JSON.stringify(value));
async function press(node, label, nth = 0) {
  const one = buttons(node).filter((button) => words(button) === label)[nth];
  if (!one) throw new Error(`no button "${label}" among ${JSON.stringify(pressed(node))}`);
  if (one.disabled) return "off";
  await one.run();
  await settle();
  return "pressed";
}

// ------------------------------------------------------------ the Connections page

const facts = (node) => find(node, has("fact")).map((fact) => fact.kids.filter((kid) => !(kid instanceof Fake) || kid.tag !== "button").map(words));
const cardOf = (card) => ({ name: words(find(card, (one) => one.tag === "h2")[0]), status: find(card, has("status")).map((one) => [one.cls, words(one)])[0],
  facts: facts(card), quiet: said(card, "part-quiet"), bad: said(card, "bad"), notices: said(card, "notice"), buttons: pressed(card) });

function formOf(asked) {
  const all = new Fake("root", "", flat([asked.body]));
  return {
    title: asked.title, picker: find(all, (one) => one.tag === "choices").length,
    fields: find(all, (one) => one.tag === "field").map((field) => ({ label: field.label, hint: field.hint, type: field.control.type, value: field.control.value,
      placeholder: field.control.placeholder, autocomplete: field.control.autocomplete || "" })),
    make: find(all, has("conn-make")).map((block) => ({ words: said(block, "part-quiet"), copy: find(block, has("conn-copy")).map((row) => [words(row.kids[0]), words(row.kids[1]), words(row.kids[2]), row.kids[2].title]) })),
    // What comes before which box, in the order drawn: what to make at the place stands above the setting that needs it.
    order: find(all, has("conn-fields"))[0].kids.map((kid) => (kid.tag === "field" ? kid.label : kid.cls)),
    told: facts(find(all, has("conn-told"))), quiet: find(all, (one) => has("part-quiet")(one) && !one.hidden && !find(all, has("conn-make")).some((block) => block.kids.includes(one))).map((one) => [one.cls, words(one)]),
    actions: asked.actions.map((action) => [action.label, action.kind || ""]),
  };
}
const type = (asked, label, text) => { find(new Fake("root", "", flat([asked.body])), (one) => one.tag === "field").find((field) => field.label === label).control.value = text; };

function window_(first, inApp = true) {
  const rec = { calls: [], toasts: [], dialogs: [], confirms: [], copied: [], went: [], renders: 0, yes: true, answers: {} };
  const answer = (name) => (typeof rec.answers[name] === "function" ? rec.answers[name]() : rec.answers[name]);
  const api = !inApp ? null : {
    connections: async () => { rec.calls.push(["connections"]); return copy(first); },
    check_connections: async () => { rec.calls.push(["check_connections"]); return answer("check"); },
    connect: async (key, way, values) => { rec.calls.push(["connect", key, way, copy(values)]); return answer("connect"); },
    disconnect: async (key) => { rec.calls.push(["disconnect", key]); return answer("disconnect"); },
    sign_in_place: async (key) => { rec.calls.push(["sign_in_place", key]); return answer("sign_in"); },
    stop_connecting: async (key) => { rec.calls.push(["stop_connecting", key]); return answer("stop"); },
    open_link: (link) => { rec.calls.push(["open_link", link]); },
  };
  const el = (tag, cls = "", ...kids) => new Fake(tag, cls, flat(kids));
  const kit = {
    el, button: (cls, label, run, title = "") => Object.assign(new Fake("button", cls, flat([label])), { run, title }),
    icon: (name) => new Fake("icon", name, []),
    field: (label, control, hint) => Object.assign(new Fake("field", "field", [control]), { label, control, hint: hint || "" }),
    input: (value = "", placeholder = "") => Object.assign(new Fake("input", "input", []), { value, placeholder, type: "text" }),
    choices: (options, value, { onChange } = {}) => Object.assign(new Fake("choices", "choices", []), { options, value, onChange }),
    dialog: (asked) => { rec.dialogs.push(asked); return { close() {}, pane: new Fake("div", "dialog", []) }; },
    confirm: async (asked) => { rec.confirms.push(asked); return rec.yes; },
    toast: (text) => rec.toasts.push(text), count: (n, one, many) => `${n} ${n === 1 ? one : many}`,
  };
  const window = { noir: { store: { api: () => api, inApp: () => Boolean(api), spaceFor: () => null, draftsOf: () => [], isReady: () => false }, courses: { line: () => null, startOn() {} }, kit, app: { render() { rec.renders += 1; }, go: (to) => rec.went.push(to) }, models: { cards: () => [], ensure() {} } } };
  const context = vm.createContext({ window, Date: Clock, console, navigator: { clipboard: { writeText: async (text) => { if (rec.noClipboard) throw new Error("no clipboard"); rec.copied.push(text); } } } });
  DUE.runInContext(context);
  PAGE.runInContext(context);
  RULES.runInContext(context);
  LECTURES.runInContext(context); SITES.runInContext(context);
  const connections = window.noir.connections;
  const cards = () => find(new Fake("root", "", flat([connections.page()])), has("conn")).map(cardOf);
  const card = (name = TOLD.name) => cards().find((one) => one.name === name);
  const page = () => new Fake("root", "", flat([connections.page()]));
  return { rec, connections, cards, card, page };
}

async function signingIn() {
  const { rec, connections, card, page } = window_(TOLD.before);
  connections.page();
  await settle();
  const out = { before: card(), duePanel: connections.duePanel(), dueCount: connections.dueCount() };
  await press(page(), `Connect ${TOLD.name}`);
  const asked = rec.dialogs[0];
  out.form = formOf(asked);
  // The values to type at the place are copied from here, each by its own button; a clipboard that refuses is said.
  const all = new Fake("root", "", flat([asked.body]));
  for (const one of buttons(all)) await one.run();
  rec.noClipboard = true;
  await buttons(all)[0].run();
  out.copied = { values: rec.copied.slice(), toasts: rec.toasts.splice(0) };
  // Refused before anything opens: the reason is said in the form, which stays, and nothing is taken.
  type(asked, out.form.fields[0].label, "not an address");
  rec.answers.connect = { ok: false, why: TOLD.refusedWhy };
  out.refused = { closes: (await asked.actions[1].run()) !== false, quiet: formOf(asked).quiet, toasts: rec.toasts.slice(), card: card().status };
  // Taken: the sign-in is now open in the browser, so the form closes and the card waits. What was typed went over once.
  for (const [at, field] of out.form.fields.entries()) type(asked, field.label, [TYPED.address, TYPED.client, TYPED.secret][at]);
  rec.answers.connect = { ok: true, waiting: true, opened: true, listing: copy(TOLD.waiting) };
  out.taken = { closes: (await asked.actions[1].run()) !== false, toasts: rec.toasts.splice(0), calls: rec.calls.filter((call) => call[0] === "connect"), card: card() };
  // Open the sign-in again, and a browser that wouldn't open.
  rec.answers.sign_in = { ok: true, waiting: true, opened: true, listing: copy(TOLD.waiting) };
  await press(page(), "Open the sign-in again");
  rec.answers.sign_in = { ok: true, waiting: true, opened: false, listing: copy(TOLD.waiting) };
  await press(page(), "Open the sign-in again");
  rec.answers.sign_in = { ok: false, why: "Something of Noir's own." };
  await press(page(), "Open the sign-in again");
  out.again = { toasts: rec.toasts.splice(0), calls: rec.calls.filter((call) => call[0] === "sign_in_place") };
  // The browser came back and the place took it: the app's side says so by itself, the card is connected, and it is said once.
  const renders = rec.renders;
  connections.heard(copy(TOLD.connected));
  connections.heard(copy(TOLD.connected));
  out.cameBack = { toasts: rec.toasts.splice(0), card: card(), drewAgain: rec.renders - renders, duePanel: connections.duePanel(), dueCount: connections.dueCount(),
    checked: rec.calls.filter((call) => call[0] === "check_connections").length };
  // Changing it: what is not a secret is filled in, the secret never is.
  await press(page(), "Change");
  out.change = formOf(rec.dialogs[1]);
  // Disconnecting asks first.
  rec.answers.disconnect = copy(TOLD.before);
  await press(page(), "Disconnect");
  out.disconnect = { asked: rec.confirms, calls: rec.calls.filter((call) => call[0] === "disconnect"), card: card() };
  out.secretSeen = JSON.stringify([connections.told(), out.cameBack, out.change, out.taken.card, out.taken.toasts, out.again]).includes(TYPED.secret);
  return out;
}

async function comingToNothing() {
  // A sign-in that came to nothing says why on the card, with the way to try again; one given up on is put away at the app's side.
  const { rec, connections, card, page } = window_(TOLD.waiting);
  connections.page();
  await settle();
  const out = { opened: { card: card(), checked: rec.calls.filter((call) => call[0] === "check_connections").length } };  // a window opened while a sign-in waits
  // It came back with something else while Noir waits: the card goes on waiting, and says what to check.
  connections.heard(copy(TOLD.sentBack));
  out.sentBack = { card: card(), toasts: rec.toasts.splice(0) };
  connections.heard(copy(TOLD.failed));
  out.failed = { card: card(), toasts: rec.toasts.splice(0) };
  connections.heard(copy(TOLD.waiting));
  rec.answers.stop = copy(TOLD.before);
  await press(page(), "Stop waiting");
  out.stopped = { card: card(), calls: rec.calls.filter((call) => call[0] === "stop_connecting"), toasts: rec.toasts.splice(0) };
  // A browser that wouldn't open is said when the form is closed.
  await press(page(), `Connect ${TOLD.name}`);
  rec.answers.connect = { ok: true, waiting: true, opened: false, listing: copy(TOLD.waiting) };
  await rec.dialogs[0].actions[1].run();
  out.noBrowser = rec.toasts.splice(0);
  return out;
}

async function signedOut() {
  // The place no longer takes the sign-in: the card says so and offers the place's own sign-in again, with nothing to type.
  const { rec, connections, card, page } = window_(TOLD.signedOut);
  connections.page();
  await settle();
  const out = { card: card() };
  rec.answers.sign_in = { ok: true, waiting: true, opened: true, listing: copy(TOLD.signingAgain) };
  await press(page(), "Sign in again");
  out.again = { calls: rec.calls.filter((call) => call[0] === "sign_in_place"), toasts: rec.toasts.splice(0), card: card() };
  connections.heard(copy(TOLD.connected));
  out.back = { card: card(), toasts: rec.toasts.splice(0) };
  // Beside a place that knows what is due, this one is no source of it.
  const both = window_(TOLD.both);
  both.connections.page();
  await settle();
  const panel = both.connections.duePanel();
  out.both = { source: panel ? words(find(panel, has("due-source"))[0]) : null, cards: both.cards().map((one) => [one.name, one.status[1], one.buttons.map((button) => button[0])]),
    checks: both.rec.calls.filter((call) => call[0] === "check_connections").length };
  return out;
}

// ------------------------------------------------------------ the Brief

async function brief({ listing = TOLD.connected, inApp = true, answers = {} } = {}) {
  const kept = { text: "", briefs: [], calls: [], answers: { material: copy(TOLD.material), fetch: copy(TOLD.fetched), ...answers }, hold: null };
  const answer = async (name) => {
    const told = typeof kept.answers[name] === "function" ? kept.answers[name]() : kept.answers[name];
    if (kept.hold) await new Promise((done) => { kept.release = done; });
    return copy(told);
  };
  const api = {
    load: async () => ({ text: kept.text, kept: true }), save: async (next) => { kept.text = next; return true; }, samples: async () => "C:/Noir/samples",
    runtime: async () => ({ connected: true, why: "", model: "the built-in model" }),
    start: async (told) => { kept.briefs.push(told); return { ok: true, way: "" }; }, answer() {}, stop() {},
    pick: async () => "", pick_files: async () => [],
    fit: async (briefs) => briefs.map(() => ({ fit: "yes", way: "text", why: "", line: "It can do this.", needs: "" })),
    skills: async () => ({ skills: [], where: "" }),
    connections: async () => { kept.calls.push(["connections"]); return copy(listing); },
    material: async (key) => { kept.calls.push(["material", key]); return answer("material"); },
    fetch_material: async (key, what) => { kept.calls.push(["fetch_material", key, what]); return answer("fetch"); },
  };
  if (inApp) api.describe = async () => [];
  const toasts = [];
  const layer = new Fake("div", "layer", []);
  const el = (tag, cls = "", ...kids) => new Fake(tag, cls, flat(kids));
  const plain = (tag) => () => new Fake(tag, "", []);
  const box = (tag) => (value = "") => { const node = new Fake(tag, "", []); node.value = value; return node; };
  const kit = {
    el, button: (cls, label, run, title = "") => { const node = new Fake("button", cls, flat([label])); node.run = run; node.title = title; return node; },
    icon: plain("icon"), glyph: plain("glyph"), avatar: plain("avatar"), resourceIcon: plain("icon"), since: plain("since"), status: (kind, key) => new Fake("span", `status ${key}`, [key]),
    seconds: (n) => `${n} s`, time: () => "a time", day: (iso) => `day(${iso})`, ago: () => "a while ago", count: (n, one, many) => `${n} ${n === 1 ? one : many}`,
    toast: (text) => toasts.push(text), input: box("input"), textarea: box("textarea"), select: (options, value) => { const node = new Fake("select", "", []); node.value = value; return node; },
    field: plain("field"), choices: plain("choices"), confirm: async () => true, menu: () => {}, dialog: () => ({ close() {}, pane: new Fake("div", "", []) }), draggable: (node) => node, droppable: (node) => node, sync() {}, wear: () => ({}),
  };
  const window = { noir: {}, pywebview: { api }, addEventListener() {} };
  const context = vm.createContext({ window, crypto: globalThis.crypto, setTimeout, clearTimeout, setInterval() {}, console, URL, navigator: {}, requestAnimationFrame() {}, document: { getElementById: () => layer } });
  for (const script of DATA) script.runInContext(context);
  window.noir.kit = kit;
  window.noir.app = { render() {}, go() {}, select() {}, selected: () => null, route: () => "", review() {} };
  window.noir.pages = { runs() {} };
  window.noir.forms = { addAgents() {} };
  for (const script of BRIEF) script.runInContext(context);
  await window.noir.store.start();
  const { store, starter } = window.noir;
  starter.skipAll();
  const home = starter.home().id;
  window.noir.brief.open({ space: home });
  await tick(20);
  const pane = () => layer.kids[0];
  const adders = () => { const zone = find(pane(), has("dropzone"))[0]; return zone ? pressed(zone).map((one) => one[0]) : null; };
  const panel = () => {
    const row = find(pane(), has("place-row"))[0];
    if (!row) return null;
    const link = find(row, (one) => one.tag === "input")[0];
    return { labels: find(row, (one) => one.tag === "span" && has("label")(one)).map(words), items: find(row, has("place-item")).map((one) => [words(one.kids[0]), words(one.kids[1]), one.disabled ? "off" : "on", one.title]),
      quiet: said(row, "part-quiet"), bad: said(row, "bad"), link: { placeholder: link.placeholder, value: link.value, type: link.type }, buttons: pressed(row).filter((one) => !find(row, has("place-item")).some((item) => words(item) === one[0])) };
  };
  const rows = () => find(pane(), has("mrow")).map((row) => { const text = find(row, has("mrow-words"))[0]; return [words(text.kids[0]), words(text.kids[1])]; });
  const item = async (name) => { const one = find(pane(), has("place-item")).find((node) => words(node.kids[0]) === name); if (one.disabled) return "off"; one.run(); await settle(); return "pressed"; };
  const link = () => find(find(pane(), has("place-row"))[0], (one) => one.tag === "input")[0];
  const ask = (text) => { const node = find(pane(), (one) => one.tag === "textarea")[0]; node.value = text; node.listeners.input(); };
  return { kept, toasts, store, home, pane, adders, panel, rows, item, link, ask, layer, giving: window.noir.giving };
}

async function fromAPlace() {
  const out = {};
  const w = await brief();
  out.adders = w.adders();
  out.asksNothingYet = w.kept.calls.slice();  // which places are connected is asked; nothing is asked of a place before its list is opened
  // Its list is asked for when it is opened, and is shown as the place gave it.
  w.kept.hold = true;
  const opening = press(w.pane(), `From ${TOLD.name}`);
  await settle();
  out.asking = { panel: w.panel(), adders: w.adders() };
  w.kept.hold = false; w.kept.release();
  await opening;
  out.listed = { panel: w.panel(), calls: w.kept.calls.slice(1) };
  // One is fetched when it is picked. While it is, nothing else can be picked.
  w.kept.hold = true;
  await w.item(TOLD.material.items[0].name);
  out.fetching = { panel: w.panel(), second: await w.item(TOLD.material.items[1].name), add: await press(w.pane(), "Add") };
  // Enter in the link box asks nothing either while one is being fetched.
  w.link().value = TOLD.link;
  w.link().listeners.keydown({ key: "Enter", preventDefault() {} });
  await settle();
  w.link().value = "";
  out.fetching.asked = w.kept.calls.filter((call) => call[0] === "fetch_material").length;
  w.kept.hold = false; w.kept.release();
  await settle();
  out.picked = { panel: w.panel(), rows: w.rows(), adders: w.adders(), calls: w.kept.calls.slice(2), toasts: w.toasts.splice(0) };
  // The same one again is already here.
  await press(w.pane(), `From ${TOLD.name}`);
  await w.item(TOLD.material.items[0].name);
  out.twice = { rows: w.rows().length, toasts: w.toasts.splice(0) };
  // One the place can't hand over is said in the panel, which stays; nothing is added.
  await press(w.pane(), `From ${TOLD.name}`);
  w.kept.answers.fetch = copy(TOLD.noCaptions);
  await w.item(TOLD.material.items[2].name);
  out.refused = { panel: w.panel(), rows: w.rows().length };
  // A link pasted for one that is not on the list: handed over as typed, by Add or by Enter. An empty box asks nothing.
  const asked = w.kept.calls.length;
  await press(w.pane(), "Add");
  out.empty = { asked: w.kept.calls.length - asked, focused: w.link().focused };
  w.kept.answers.fetch = copy(TOLD.second);
  w.link().value = `  ${TOLD.link}  `;
  let prevented = 0;
  w.link().listeners.keydown({ key: "a", preventDefault() { prevented += 1; } });
  w.link().listeners.keydown({ key: "Enter", ctrlKey: true, preventDefault() { prevented += 1; } });
  w.link().listeners.keydown({ key: "Enter", isComposing: true, preventDefault() { prevented += 1; } });
  const before = w.kept.calls.length;
  w.link().listeners.keydown({ key: "Enter", preventDefault() { prevented += 1; } });
  await settle();
  out.pasted = { calls: w.kept.calls.slice(before), prevented, rows: w.rows(), panel: w.panel() };
  // Cancel puts the list away; Paste text puts it away too.
  await press(w.pane(), `From ${TOLD.name}`);
  await press(w.pane(), "Cancel", 0);
  out.cancelled = { panel: w.panel(), adders: w.adders().length };
  await press(w.pane(), `From ${TOLD.name}`);
  await press(find(w.pane(), has("place-row"))[0], "Cancel");
  await press(w.pane(), "Paste text");
  out.pasting = { panel: w.panel(), box: find(w.pane(), has("paste-box")).length };
  await press(find(w.pane(), has("paste-row"))[0], "Cancel");
  // Given: each becomes a file of the Space where it was kept on this computer, attached to the task, and the engine is handed that place.
  w.ask("Notes on these two lectures.");
  await tick(340);
  await press(w.pane(), "Start now");
  await tick(20);
  const task = w.store.tasksIn(w.home).find((one) => one.brief === "Notes on these two lectures.");
  out.given = { closed: w.layer.kids.length === 0, resources: w.store.resourcesIn(w.home).filter((one) => !one.sample).map((one) => ({ name: one.name, kind: one.kind, where: one.where })),
    sent: (w.kept.briefs[0] || { resources: [] }).resources.map((one) => ({ name: one.name, kind: one.kind, where: one.where, allowed: one.allowed })), task: Boolean(task),
    saved: JSON.stringify(JSON.parse(w.kept.text || "{}")).includes(TYPED.secret) };

  // A place that can't list (the sign-in ran out): said in the panel, and the box for a link is still there.
  const out2 = await brief({ answers: { material: copy(TOLD.cannotList) } });
  await press(out2.pane(), `From ${TOLD.name}`);
  out.cannotList = out2.panel();
  // A place that lists nothing yet.
  const none = await brief({ answers: { material: { ok: true, items: [] } } });
  await press(none.pane(), `From ${TOLD.name}`);
  out.listsNothing = none.panel();
  // The Brief closed while a list was asked for: the answer is nobody's.
  const closing = await brief();
  closing.kept.hold = true;
  const late = press(closing.pane(), `From ${TOLD.name}`);
  await settle();
  await press(closing.pane(), "Cancel", 1);
  closing.kept.hold = false; closing.kept.release();
  await late;
  out.closedMeanwhile = { closed: closing.layer.kids.length === 0 };
  // In a practice run what is fetched is words, kept as a note of the Space.
  const practice = await brief({ answers: { fetch: copy(TOLD.practice) } });
  await press(practice.pane(), `From ${TOLD.name}`);
  await practice.item(TOLD.material.items[0].name);
  out.practice = { rows: practice.rows(), material: practice.giving.fromPlace(TOLD.practice) };
  // Not connected, or connected to a place that hands tasks nothing, or outside the app: no such button.
  out.notConnected = (await brief({ listing: TOLD.before })).adders();
  out.onlyDue = (await brief({ listing: TOLD.onlyDue })).adders();
  out.outside = (await brief({ inApp: false })).adders();
  out.fromPlace = w.giving.fromPlace(TOLD.fetched);
  return out;
}

(async () => {
  const out = { signingIn: await signingIn(), comingToNothing: await comingToNothing(), signedOut: await signedOut(), fromAPlace: await fromAPlace() };
  process.stdout.write(JSON.stringify(out));
})().catch((error) => { process.stderr.write(String(error && error.stack || error)); process.exit(1); });
