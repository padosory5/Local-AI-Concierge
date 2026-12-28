"use strict";

// Plays what the review of 26 December 2026 found in the window, for tests/test_workspace_found.py: what a list calls done, what stays
// open after a press, what Home says over overdue work, a box typed in while the page is drawn again, and a question asked twice.
// Every page script the window loads is played as it is, in index.html's own order, app.js included; the kit and the document are
// stand-ins made of plain objects, with a focus and a cursor of their own. NOIR_WEB names another copy of the page's scripts.
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const WEB = process.env.NOIR_WEB || path.join(__dirname, "..", "concierge", "ui", "workspace", "web");
const ORDER = [...fs.readFileSync(path.join(WEB, "index.html"), "utf8").matchAll(/<script src="(\w+\.js)">/g)].map((found) => found[1]).filter((one) => !["parts.js", "cast.js", "kit.js"].includes(one));
const PLAY = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));  // of whichever play was started: this one, or one that borrows this stand-in (workspace_break.js)
const copy = (value) => JSON.parse(JSON.stringify(value));
let focused = null;

class Fake {
  constructor(tag, cls, kids) {
    Object.assign(this, { tag, tagName: tag.toUpperCase(), cls: cls || "", kids, dataset: {}, style: {}, attrs: {}, title: "", disabled: false, hidden: false, listeners: {}, scrollTop: 0, value: "", checked: false, type: "", placeholder: "" });
    if (["input", "textarea"].includes(tag)) Object.assign(this, { selectionStart: 0, selectionEnd: 0, selectionDirection: "none" });
    this.classList = { add: (name) => { this.cls += ` ${name}`; }, remove() {}, toggle() {}, contains: (name) => this.cls.split(" ").includes(name) };
  }
  get textContent() { return words(this); }
  set textContent(said) { this.kids = [String(said)]; }
  setAttribute(key, value) { this.attrs[key] = value; }
  getAttribute(key) { return key in this.attrs ? this.attrs[key] : null; }
  addEventListener(type, run) { this.listeners[type] = run; }
  append(...more) { this.kids.push(...flat(more)); }
  replaceChildren(...kids) {
    if (kids.some((kid) => kid === null || kid === undefined)) throw new Error(`${this.cls}: a page would draw the word null`);
    this.kids = flat(kids);
    if (focused && !within(ROOTS.content, focused)) focused = null;  // as a page does: what is taken away has the focus no longer
  }
  focus() { focused = this; }
  setSelectionRange(from, to, way) { Object.assign(this, { selectionStart: from, selectionEnd: to, selectionDirection: way }); }
  contains(node) { return within(this, node); }
  closest() { return null; }
  matches(names) { return names.split(",").map((one) => one.trim()).includes(this.tag); }
  querySelector() { return null; }
  querySelectorAll(name) { return find(this, (one) => one !== this && one.tagName === String(name).toUpperCase()); }
}
const ROOTS = {};
const flat = (kids) => kids.flat(Infinity).filter((kid) => kid !== null && kid !== undefined && kid !== false && kid !== "");
const words = (node) => (typeof node === "string" || typeof node === "number" ? String(node) : node instanceof Fake ? node.kids.map(words).join("") : Array.isArray(node) ? node.map(words).join("") : "");
const find = (node, test, out = []) => {
  if (Array.isArray(node)) { node.forEach((kid) => find(kid, test, out)); return out; }
  if (!(node instanceof Fake)) return out;
  if (test(node)) out.push(node);
  node.kids.forEach((kid) => find(kid, test, out));
  return out;
};
const within = (root, node) => Boolean(root) && find(root, (one) => one === node).length > 0;
const has = (name) => (one) => one.cls.split(" ").includes(name);
const buttons = (node) => find(node, (one) => one.tag === "button");

function kit(rec) {
  const el = (tag, cls = "", ...kids) => new Fake(tag, cls, flat(kids));
  const plain = (tag) => () => new Fake(tag, "", []);
  const box = (tag) => (value = "", hint = "") => { const node = new Fake(tag, "", []); node.value = value; node.placeholder = hint; return node; };
  return {
    el, button: (cls, label, run, title = "") => { const node = new Fake("button", cls, flat([label])); node.run = run; node.title = title; return node; },
    icon: (name) => new Fake("icon", String(name), []), glyph: plain("glyph"), avatar: plain("avatar"), resourceIcon: plain("icon"), since: plain("since"), status: (kind, key) => new Fake("span", `status ${key}`, [key]),
    seconds: (n) => `${n} s`, time: () => "a time", day: () => "a day", ago: () => "a while ago", count: (n, one, many) => `${n} ${n === 1 ? one : many}`,
    toast: (text) => rec.toasts.push(text), input: box("input"), textarea: box("textarea"), select: plain("select"), field: plain("field"), choices: plain("choices"), menu: (anchor, items) => { rec.menus.push(items.filter(Boolean)); }, confirm: async (spec) => (rec.confirm ? rec.confirm(spec) : true),
    dialog: (spec) => { rec.dialogs.push(spec); return { close() {}, pane: new Fake("div", "", []) }; }, draggable: (node) => node, droppable: (node) => node, sync() {}, wear: () => ({}),
  };
}

async function open(listing, { fails = 0, runtime = { connected: true, why: "", model: "the built-in model" }, shut = "" } = {}) {
  const timers = [], rec = { toasts: [], dialogs: [], menus: [] }, kept = { listing: copy(listing), briefs: [], asked: 0, hold: null };
  const both = (test) => [kept.listing.due.items, kept.listing.due.undated, kept.listing.due.rest].flat().filter(Boolean).filter(test);
  const api = {
    load: async () => ({ text: "", kept: !shut, why: shut }), save: async () => !kept.full, samples: async () => "C:/Noir/samples", runtime: async () => runtime, answer() {}, stop() {}, pick: async () => "",
    connections: async () => { kept.asked += 1; if (kept.asked <= fails) throw new Error("not answered"); return copy(kept.listing); }, check_connections: async () => copy(kept.listing), models: async () => null, skills: async () => ({ skills: [], where: "" }), open_link: async () => true, fit: async () => [],
    start: async (brief) => { kept.briefs.push(copy(brief)); if (kept.hold) await kept.hold; return kept.refuse ? { ok: false, why: kept.refuse } : { ok: true, way: "text" }; },
    mark_done: async (id, on) => { both((one) => one.id === id).forEach((one) => { if (on) one.ticked = true; else delete one.ticked; }); return { ok: true, listing: copy(kept.listing) }; },
    ignore_thing: async (id, on) => { if (kept.no) return { ok: false, why: kept.no, listing: copy(kept.listing) }; both((one) => one.id === id).forEach((one) => { if (on) one.ignored = true; else delete one.ignored; }); return { ok: true, listing: copy(kept.listing) }; },
  };
  const node = (id) => { if (!ROOTS[id]) ROOTS[id] = Object.assign(new Fake("div", id, []), { hidden: !["sidebar", "content"].includes(id) }); return ROOTS[id]; };
  Object.keys(ROOTS).forEach((id) => delete ROOTS[id]);
  focused = null;
  const heard = {};
  const document = { getElementById: node, querySelector: () => null, querySelectorAll: () => [], addEventListener: (type, run) => { heard[type] = run; }, get activeElement() { return focused; }, body: { classList: { contains: () => false, toggle() {}, add() {}, remove() {} } } };
  const location = { hash: "" }, history = { replaceState: (a, b, to) => { location.hash = to; } };
  const window = { noir: {}, pywebview: { api }, addEventListener() {}, location, history };
  const context = vm.createContext({ window, document, location, history, crypto: globalThis.crypto, setTimeout: (run) => { timers.push(run); return timers.length; }, clearTimeout: (id) => { if (id) timers[id - 1] = null; }, setInterval() {}, console, URL, requestAnimationFrame() {} });
  for (const name of ORDER) {
    if (name === "blocks.js") window.noir.kit = kit(rec);
    vm.runInContext(fs.readFileSync(path.join(WEB, name), "utf8"), context, { filename: name });
  }
  const settle = async () => { for (let turn = 0; turn < 8; turn += 1) { await new Promise((done) => setImmediate(done)); for (let at = 0; at < timers.length; at += 1) { const run = timers[at]; timers[at] = null; if (run) run(); } } };
  await settle();
  const noir = window.noir, content = () => node("content");
  noir.starter.skipAll();
  await settle();
  const go = async (route) => { noir.app.go(route); await settle(); };
  const press = async (label, inside = content()) => { const hit = buttons(inside).find((one) => words(one) === label); if (!hit) throw new Error(`no "${label}" among ${JSON.stringify(buttons(inside).map(words))}`); const done = hit.run({ stopPropagation() {}, target: hit }); await settle(); return done; };
  const groups = () => find(content(), has("cw-group")).map(words);
  const says = () => find(content(), has("cw-course-head")).map((one) => [words(find(one, has("cw-course"))[0]), words(find(one, has("cw-course-says"))[0])]);
  const thing = () => words(find(find(content(), has("cw-detail")), (one) => one.tag === "h2")[0] || "");
  const home = () => ({ say: words(find(content(), (one) => one.tag === "h1")[0]), quiet: find(content(), has("panel")).map(words).map((one) => one.slice(0, 40)), news: find(content(), has("news-sub")).map(words) });
  return { noir, store: noir.store, kept, rec, settle, go, press, groups, says, thing, home, content, heard };
}

// The store by itself, with a clock that is moved on by hand: how it starts, and how it saves.
function bare({ inside = false, api = null } = {}) {
  const timers = [], heard = {};
  const window = { noir: {}, addEventListener: (type, run) => { (heard[type] = heard[type] || []).push(run); }, ...(inside ? { chrome: { webview: {} } } : {}), ...(api ? { pywebview: { api } } : {}) };
  vm.runInContext(fs.readFileSync(path.join(WEB, "store.js"), "utf8"), vm.createContext({ window, crypto: globalThis.crypto, setTimeout: (run, ms) => { timers.push({ run, ms }); return timers.length; }, clearTimeout: (id) => { if (id && timers[id - 1]) timers[id - 1].run = null; }, console }));
  const store = window.noir.store;
  const settle = async () => { for (let turn = 0; turn < 6; turn += 1) await new Promise((done) => setImmediate(done)); };
  return { store, window, settle, timers, pass: async (ms) => { for (const one of timers) if (one.run && one.ms <= ms) { const run = one.run; one.run = null; run(); } await settle(); },
    come: async (late) => { window.pywebview = { api: late }; const runs = heard.pywebviewready || []; heard.pywebviewready = []; runs.forEach((run) => run()); await settle(); } };
}
const side = (text, more = {}) => ({ load: async () => ({ text, kept: true }), save: async () => true, ...more });

async function kept(out) {
  const saved = JSON.stringify({ version: 1, spaces: [{ id: "s1", name: "BIO 201" }], agents: [], prefs: {} });
  let one = bare({ inside: true }); one.store.start(); await one.settle();
  await one.pass(4000); const early = one.store.isReady();
  await one.pass(10000); const gone = { ready: one.store.isReady(), kept: one.store.isKept() };
  await one.come(side(saved)); out.start = { early, gone, late: { kept: one.store.isKept(), spaces: one.store.all("spaces").length } };
  one = bare(); one.store.start(); await one.settle(); await one.pass(350); out.start.preview = one.store.isReady();
  one = bare({ api: side(JSON.stringify({ version: 1, spaces: [null, { id: "s1", name: "BIO 201" }], executions: null, tasks: {}, events: "x", layouts: [], prefs: 7 })) }); one.store.start(); await one.settle();
  out.start.odd = { ready: one.store.isReady(), spaces: one.store.all("spaces").length };
  const over = [];
  one = bare({ api: side("", { load: async () => { throw new Error("no answer"); }, save: async (text) => { over.push(text); return true; } }) }); one.store.start(); await one.settle(); out.start.none = { ready: one.store.isReady(), kept: one.store.isKept(), why: one.store.keptWhy() };
  await one.pass(250); one.store.createSpace({ name: "MATH 240" }); await one.pass(250); out.start.none.saved = over.length;
  one = bare({ api: side("", { load: async () => ({ text: "", kept: false, why: "Another program has it." }) }) }); one.store.start(); await one.settle(); out.start.shut = one.store.keptWhy();
  // Each save has its number, and a refusal is known until one works.
  const wrote = []; let answer = false, let_go = null;
  one = bare({ api: side(saved, { save: async (text, number) => { wrote.push([number, JSON.parse(text).spaces.length]); if (wrote.length === 1) await new Promise((done) => { let_go = done; }); return answer; } }) }); one.store.start(); await one.settle();
  await one.pass(250); one.store.createSpace({ name: "MATH 240" }); await one.pass(250); one.store.createSpace({ name: "PHIL 101" }); await one.pass(250);
  out.save = { while: wrote.slice() }; let_go(); await one.settle(); out.save.after = wrote.slice(); out.save.refused = one.store.unsaved();
  answer = true; one.store.createSpace({ name: "ENGL 110" }); await one.pass(250); out.save.then = one.store.unsaved();
  // A page drawn anew in the same window counts on from the saves the one before may still have under way.
  const later = []; one = bare({ api: side(saved, { load: async () => ({ text: saved, kept: true, after: 1000 }), save: async (text, number) => { later.push(number); return true; } }) }); one.store.start(); await one.settle(); one.store.createSpace({ name: "MATH 240" }); await one.pass(250); out.save.anew = later;
}

async function main() {
  const out = {};
  await kept(out);
  // ---- by a calendar link, which can't tell what was handed in
  let w = await open(PLAY.feed);
  await w.go("coursework");
  { const listed = copy(PLAY.feed), one = listed.due.items.find((item) => item.id === PLAY.passed); one.part = { name: "Lab notebooks", by: "syllabus", weight: "15" }; const other = await open(listed); await other.go("coursework");
    const line = buttons(other.content()).find((node) => words(node).startsWith("Date passed, not ticked")); line.run({ stopPropagation() {}, preventDefault() {} }); await other.settle(); out.passedRow = find(other.content(), has("cw-row")).map(words).filter((row) => row.startsWith("Lab report 3")); w = await open(PLAY.feed); await w.go("coursework"); }
  const lab = () => w.noir.connections.told().due.items.find((one) => one.id === PLAY.passed);
  out.feed = { state: lab().state, groups: w.groups(), says: Object.fromEntries(w.says()) };
  await w.press("To hand in");
  const first = w.thing();
  await w.press("Mark done");
  out.ticked = { first, still: w.thing(), buttons: buttons(w.content()).map(words).filter((one) => /done/i.test(one)) };
  await w.press("All"); await w.press("To hand in"); out.ticked.after = w.thing();
  await w.go("home"); out.feed.home = w.home();

  // ---- by a whole reading
  w = await open(PLAY.whole);
  out.overdue = w.home();
  w = await open(PLAY.calm); out.calm = w.home().say;
  await w.press("Make a Space for each course"); out.each = { title: (w.rec.dialogs.slice(-1)[0] || {}).title, said: w.rec.toasts.slice() };
  w.noir.courses.sheet("CHEM 142", "canvas"); out.each.lectures = { title: w.rec.dialogs.slice(-1)[0].title, said: w.rec.toasts.slice() };
  w.rec.dialogs.slice(-1)[0].actions[1].run(); await w.settle(); w.noir.courses.sheet("CHEM 142", "canvas"); out.each.then = w.rec.toasts.slice(-1)[0];
  { const page = new Fake("div", "", [w.noir.review.prose("Use `x**2` *here*.\n\n```\nfor n in range(3):\n    print(n)\n```\n\n| a | b |\n| --- | --- |\n| 1 | 2 |")]), tags = (tag) => find(page, (one) => one.tag === tag).map(words);
    out.drawn = { slanted: tags("i"), code: tags("code"), pre: tags("pre"), cells: tags("td"), rows: tags("tr").length };
    const says = (item) => words(w.noir.sites.dates(item)); const site = { source: "websites", due: PLAY.three[0].due, day: false, title: "HW 3", course: "MATH 240", said: "HW 3 due Fri" };
    out.siteWords = [says(site), says({ ...site, unsure: true }), says({ ...site, source: "canvas", site_dated: true })]; }
  w = await open(PLAY.unmarked); out.unmarked = find(w.content(), has("side-fine")).map(words);
  // What Settings says of the places, and a filter asked for from Home while another thing is open.
  await w.go("settings"); out.settings = [words(w.content())]; w.noir.handing.fills = () => true; w.noir.app.render(); out.settings.push(words(w.content()));
  w = await open(PLAY.whole); { const graded = [...PLAY.whole.due.items, ...PLAY.whole.due.rest].filter((one) => one.graded).map((one) => one.title); w.noir.coursework.open(PLAY.asked); await w.go("coursework"); const at = w.thing(); w.noir.coursework.show("grades"); await w.settle(); w.noir.app.render(); out.seeThem = [graded.includes(at), graded.includes(w.thing())]; }
  // An exam whose day has passed, started on: "Due", then the day, whatever the list says of it.
  { const sat = { ...PLAY.three[0], id: "canvas:sat", title: "Midterm 1", sort: "exam", due: PLAY.lates[0].due, state: "" }; w.noir.brief.open = (told) => { out.sat = told.written; }; w.noir.courses.startOn(sat);
    const real = w.noir.due.when; w.noir.due.when = () => "was 10:00"; w.noir.brief.open = (told) => { out.satToday = told.written; }; w.noir.courses.startOn(sat); w.noir.due.when = real; }
  w = await open(PLAY.ungraded); out.ungraded = find(w.content(), has("side-fine")).map(words);
  w = await open(PLAY.old); await w.go("coursework"); out.old = { says: Object.fromEntries(w.says()), missing: w.noir.courses.list().map((one) => one.name) };
  w.noir.courses.sheet(PLAY.only); out.old.sheet = { title: w.rec.dialogs[0].title, rows: find(w.rec.dialogs[0].body, has("course-name")).map(words), yes: w.rec.dialogs[0].actions[1].label };
  w.rec.dialogs[0].actions[1].run(); await w.settle(); out.old.made = w.store.all("spaces").filter((one) => one.course).map((one) => one.course.name);
  w.noir.courses.sheet(PLAY.only); out.old.again = w.rec.toasts.slice(-1)[0];
  w = await open(PLAY.late); out.late = w.home().news;

  // ---- not answered at first
  w = await open(PLAY.whole, { fails: 2 });
  out.unread = { home: w.home() };
  await w.go("coursework"); out.unread.page = words(w.content()).slice(0, 60);
  await w.go("home"); await w.go("coursework"); out.unread.then = w.groups().length > 0;

  // ---- a box typed in while the page is drawn again
  w = await open(PLAY.whole); await w.go("coursework");
  const item = w.noir.connections.told().due.items.find((one) => one.id === PLAY.asked);
  w.noir.courses.make({ source: item.source, name: item.course }, "");
  const space = w.store.spaceFor(item.source, item.course);
  w.store.createResource({ space: space.id, name: "Instructions", kind: "note", where: "Say what it asks.", about: w.store.aboutThing(item) });
  w.noir.coursework.open(item.id); await w.go("home"); await w.go("coursework");
  const box = () => find(w.content(), (one) => one.tag === "input" && /^Ask about/.test(one.placeholder))[0];
  const before = box();
  before.value = "What does it"; before.listeners.input({}); before.focus(); before.setSelectionRange(4, 6, "forward");
  w.noir.app.render();
  out.typing = { anew: box() !== before, focused: focused === box(), at: [box().selectionStart, box().selectionEnd, box().selectionDirection], words: box().value };
  w.heard.compositionstart({ target: box() }); const composing = box(); w.noir.app.render(); out.typing.composing = box() === composing;
  w.heard.compositionend({}); await w.settle(); out.typing.afterwards = box() !== composing && focused === box();
  const chip = buttons(w.content()).find((one) => words(one) === "Exams"); chip.focus(); w.noir.app.render(); out.typing.button = focused !== chip && words(focused) === "Exams";
  focused = null; w.noir.app.render(); out.typing.none = focused === null;
  // The end of a letter that was never told: once another box has the keyboard, the page is drawn again all the same.
  box().focus(); w.heard.compositionstart({ target: box() }); focused = null; const left = box(); w.noir.app.render(); out.typing.unended = box() !== left;
  // Two buttons worded alike, and the first gone: the keyboard isn't put on the other one.
  { const real = w.noir.pages.render, same = () => buttons(w.content()).filter((one) => words(one) === "Alike"); let many = 2;
    w.noir.pages.render = (route) => [...real(route), ...Array.from({ length: many }, () => w.noir.kit.button("btn", "Alike", () => {}))];
    w.noir.app.render(); same()[0].focus(); w.noir.app.render(); const both = focused === same()[0]; many = 1; w.noir.app.render();
    out.typing.twin = [both, focused === null]; w.noir.pages.render = real; w.noir.app.render(); }

  // ---- asked twice, and typed on
  let let_go; w.kept.hold = new Promise((done) => { let_go = done; });
  box().value = "What do I hand in?"; box().listeners.input({});
  const ask = buttons(w.content()).find((one) => words(one) === "Ask");
  ask.run(); ask.run(); await w.settle();
  box().value = "And by when"; box().listeners.input({});
  let_go(); w.kept.hold = null; await w.settle();
  out.twice = { asked: w.kept.briefs.map((one) => one.task.title), bad: find(w.content(), has("bad")).map(words), box: box().value };
  w.store.heard({ type: "Finished", run: w.kept.briefs[0].run, text: "A page.", answer: "A page.", sources: [], seconds: 1 }); await w.settle();
  w.kept.refuse = "The built-in model isn't running."; await w.press("Ask"); out.twice.refused = { bad: find(w.content(), has("bad")).map(words), box: box().value };

  // ---- a plan and no model on this computer; and what is said when nothing can be kept
  w = await open(PLAY.whole, { runtime: { connected: false, why: "Ollama isn't running.", model: "" } });
  { const writer = w.store.all("agents").find((one) => one.capabilities.includes("text")), home_ = w.store.all("spaces")[0];
    const made = (draft) => { const task = w.store.createTask({ space: home_.id, title: "A draft", description: "", agent: writer.id }); if (!w.store.assignee(task.id)) w.store.assign(task.id, writer.id); if (draft) task.draft = { since: "", until: "" }; return w.store.canStart(task.id); };
    out.noModel = { here: made(true).ok }; w.store.updateAgent(writer.id, { model: "codex:made-up", on: { name: "Made up", plan: "a plan", company: "a company" } }); Object.assign(out.noModel, { draft: made(true).ok, task: made(false) }); }
  w = await open(PLAY.whole, { shut: "Another program has Noir's saved work open." });
  out.shut = { notice: find(w.content(), has("notice")).map(words), foot: words(ROOTS.sidebar).includes("Nothing is being saved") };
  w = await open(PLAY.whole); w.kept.full = true; w.store.createSpace({ name: "Too much" }); await w.settle();
  out.full = { notice: find(w.content(), has("notice")).map(words), foot: words(ROOTS.sidebar).includes("Not saved") };
  w.kept.full = false; w.store.createSpace({ name: "Room again" }); await w.settle(); out.full.after = find(w.content(), has("notice")).length;

  // ---- the week, with one name in three courses
  const summary = (items) => w.noir.due.summary(items, Date.parse(PLAY.now));
  out.week = { three: summary(PLAY.three).text, late: summary(PLAY.lates).text, one: summary(PLAY.three.slice(0, 1)).text, sat: summary(PLAY.three.slice(0, 2).map((item) => ({ ...item, id: `${item.id}x`, title: "Midterm 1", sort: "exam" }))).text };
  process.stdout.write(JSON.stringify(out));
}

module.exports = { PLAY, ROOTS, copy, words, find, has, buttons, open };
if (require.main === module) main().catch((error) => { process.stderr.write(String(error && error.stack || error)); process.exit(1); });
