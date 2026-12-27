"use strict";

// Plays the workspace's shell with no page, for tests/test_workspace_shell.py: the real app.js and pages.js, with every
// page script the window loads, in index.html's own order. The kit is a stand-in that makes plain objects instead of
// elements, and the document a stand-in with the few things the shell asks of it, so what is drawn can be read and its
// buttons pressed. Asked by a JSON file named on the command line; answers with JSON, one entry for each scene asked for.
//   {"scenes": {"<name>": {"listing": what Connections says (or null), "plans": what Plans says (or null),
//                          "runtime": {...}, "kept": true, "hash": "", "events": the engine's events for one run (optional),
//                          "visit": ["route", ...], "press": [["route", "label"], ...]}}}
// For each scene: where the window opened, the side list, the page, then the same after each visit and each press.
// NOIR_WEB names another copy of the page's scripts to play.
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const WEB = process.env.NOIR_WEB || path.join(__dirname, "..", "concierge", "ui", "workspace", "web");
const ORDER = [...fs.readFileSync(path.join(WEB, "index.html"), "utf8").matchAll(/<script src="(\w+\.js)">/g)].map((found) => found[1]);
const NOT_PLAYED = ["parts.js", "cast.js", "kit.js"];  // the faces' drawings and real elements: the stand-in kit takes their place

// ------------------------------------------------------------ a page made of plain objects

class Fake {
  constructor(tag, cls, kids) {
    Object.assign(this, { tag, cls: cls || "", kids, dataset: {}, style: {}, attrs: {}, title: "", disabled: false, hidden: false, listeners: {}, scrollTop: 0 });
    this.classList = { add: (name) => { this.cls += ` ${name}`; }, remove() {}, toggle() {}, contains: (name) => this.cls.split(" ").includes(name) };
  }
  setAttribute(key, value) { this.attrs[key] = value; }
  addEventListener(type, run) { this.listeners[type] = run; }
  append(...more) { this.kids.push(...flat(more)); }
  // On a real page a null handed to replaceChildren is drawn as the word "null": here it is an error, so a test sees it.
  replaceChildren(...kids) { if (kids.some((kid) => kid === null || kid === undefined)) throw new Error(`${this.cls}: a page would draw the word null`); this.kids = flat(kids); }
  focus() {}
  setSelectionRange() {}
  closest() { return null; }
  matches() { return false; }
  querySelector() { return null; }
  querySelectorAll() { return []; }
}
const flat = (kids) => kids.flat(Infinity).filter((kid) => kid !== null && kid !== undefined && kid !== false && kid !== "");
const words = (node) => (typeof node === "string" || typeof node === "number" ? String(node) : node instanceof Fake ? node.kids.map(words).join("") : "");
const find = (node, test, out = []) => {
  if (!(node instanceof Fake)) return out;
  if (test(node)) out.push(node);
  node.kids.forEach((kid) => find(kid, test, out));
  return out;
};
const has = (node, name) => node.cls.split(" ").includes(name);

function kit(toasts) {
  const el = (tag, cls = "", ...kids) => new Fake(tag, cls, flat(kids));
  const plain = (tag) => () => new Fake(tag, "", []);
  return {
    el, button: (cls, label, run, title = "") => { const node = new Fake("button", cls, flat([label])); node.run = run; node.title = title; return node; },
    icon: (name) => new Fake("icon", String(name), []), glyph: (state) => new Fake("glyph", state, []), avatar: plain("avatar"), resourceIcon: plain("icon"), since: plain("since"),
    seconds: (n) => `${n} s`, time: () => "a time", day: () => "a day", ago: () => "a while ago", count: (n, one, many) => `${n} ${n === 1 ? one : many}`,
    status: (kind, key) => new Fake("span", `status ${key}`, [key]), toast: (text) => toasts.push(text), dialog: () => ({ close() {}, pane: new Fake("div", "", []) }),
    input: (value = "", hint = "") => { const node = new Fake("input", "", []); node.value = value; node.placeholder = hint; return node; },
    textarea: (value = "") => { const node = new Fake("textarea", "", []); node.value = value; return node; },
    select: plain("select"), field: plain("field"), choices: plain("choices"), confirm: async () => true, menu: () => {}, draggable: (node) => node, droppable: (node) => node, sync() {}, wear: () => ({}),
  };
}

// ------------------------------------------------------------ one window

async function open(asked) {
  const timers = [];
  const flush = () => { for (let at = 0; at < timers.length; at += 1) { const run = timers[at]; timers[at] = null; if (run) run(); } };
  const briefs = [], toasts = [], opened = [], keys = [];
  const runtime = asked.runtime || { connected: true, why: "", model: "the built-in model" };
  const api = {
    load: async () => ({ text: "", kept: asked.kept !== false }), save: async () => true, samples: async () => "C:/Noir/samples",
    runtime: async () => runtime, start: async (brief) => { briefs.push(brief); return { ok: true, way: "" }; }, answer() {}, stop() {}, pick: async () => "",
    connections: async () => asked.listing || null, check_connections: async () => asked.listing || null, models: async () => asked.plans || null,
    skills: async () => ({ skills: [], where: "" }), open_link: async (link) => { opened.push(link); return true; }, fit: async () => ({ fit: "yes", why: "" }),
  };
  const nodes = {};
  const node = (id) => { if (!nodes[id]) nodes[id] = Object.assign(new Fake("div", id, []), { hidden: !["sidebar", "content"].includes(id) }); return nodes[id]; };
  const marks = new Set();
  const document = {
    getElementById: node, querySelector: () => null, querySelectorAll: () => [], addEventListener: (type, run) => { if (type === "keydown") keys.push(run); },
    body: { classList: { contains: (name) => marks.has(name), toggle: (name, on) => { on ? marks.add(name) : marks.delete(name); }, add: (name) => marks.add(name), remove: (name) => marks.delete(name) } },
  };
  const location = { hash: asked.hash || "" };
  const history = { replaceState: (a, b, to) => { location.hash = to; } };
  const window = { noir: {}, pywebview: asked.preview ? undefined : { api }, addEventListener() {}, location, history };
  const context = vm.createContext({ window, document, location, history, crypto: globalThis.crypto, setTimeout: (run) => { timers.push(run); return timers.length; }, clearTimeout: (id) => { if (id) timers[id - 1] = null; },
    setInterval() {}, console, URL, requestAnimationFrame() {}, navigator: {} });
  for (const name of ORDER.filter((one) => !NOT_PLAYED.includes(one))) {
    if (name === "blocks.js") window.noir.kit = kit(toasts);  // the kit stands where kit.js would be: after the sums, before the first script that draws
    new vm.Script(fs.readFileSync(path.join(WEB, name), "utf8"), { filename: name }).runInContext(context);
  }
  // app.js starts the store itself; the store hears its app side, and the page is drawn when it is ready.
  for (let turn = 0; turn < 6; turn += 1) { await new Promise((done) => setImmediate(done)); flush(); }
  const noir = window.noir;

  const read = () => {
    const side = node("sidebar"), content = node("content");
    const page = content.kids[0];
    const tabs = find(side, (one) => one.tag === "button");
    const buttons = page ? find(page, (one) => one.tag === "button") : [];
    const first = (name) => (page ? find(page, (one) => has(one, name))[0] : null);
    return {
      route: noir.app.route(), hash: location.hash,
      tabs: tabs.map((one) => words(one)), icons: tabs.map((one) => (find(one, (kid) => kid.tag === "icon")[0] || {}).cls || ""), lit: tabs.filter((one) => has(one, "on")).map(words),
      side: words(side), foot: find(side, (one) => has(one, "side-line")).map(words),
      page: page ? page.cls : "", back: (buttons.filter((one) => has(one, "back")).map(words)[0]) || "",
      title: words(first("page-title") ? find(first("page-title"), (one) => one.tag === "h1")[0] : first("h-say")),
      say: words(first("h-say")), day: words(first("h-day")), needs: find(page || side, (one) => has(one, "need")).map(words), needsHead: words(first("needs-head")),
      first: words(first("first")), panel: Boolean(first("due")), working: words(first("h-working")),
      sets: page ? find(page, (one) => has(one, "set")).map((one) => words(one)) : [], advanced: words(first("set-adv")),
      // Settings' own pages, as words across its top: every word, and the one that is open.
      across: page ? find(page, (one) => has(one, "tab")).map(words) : [], open: page ? find(page, (one) => has(one, "tab") && has(one, "on")).map(words) : [],
      week: words(first("h-week")), news: page ? find(page, (one) => has(one, "news-row")).map(words) : [], stand: page ? find(page, (one) => has(one, "stand-row")).map(words) : [],
      fine: page ? find(page, (one) => has(one, "side-fine")).map(words) : [],
      buttons: buttons.map(words), words: page ? words(page) : "",
      inspector: !node("inspector").hidden, inspecting: marks.has("inspecting"), brief: Boolean(noir.brief.isOpen()), command: Boolean(noir.command.isOpen()), toasts: [...toasts],
    };
  };
  const settle = async () => { for (let turn = 0; turn < 4; turn += 1) { await new Promise((done) => setImmediate(done)); flush(); } };
  const press = async (label, nth = 0) => {
    const page = node("content").kids[0];
    const all = [...find(node("sidebar"), (one) => one.tag === "button"), ...(page ? find(page, (one) => one.tag === "button") : [])].filter((one) => words(one) === label);
    if (!all[nth]) throw new Error(`no button "${label}" on ${noir.app.route()}`);
    await all[nth].run({ stopPropagation() {}, target: all[nth] });
    await settle();
  };
  const key = async (name, ctrl = true) => {
    const event = { key: name, ctrlKey: ctrl, metaKey: false, defaultPrevented: false, preventDefault() { this.defaultPrevented = true; }, target: { matches: () => false } };
    for (const run of keys) run(event);
    await settle();
    return event.defaultPrevented;
  };
  return { noir, read, press, key, settle, briefs, opened };
}

async function scene(asked) {
  const at = await open(asked);
  const out = { opened: at.read(), visits: {}, presses: [], keys: {} };
  if (asked.events) {
    // One of the workspace's own first tasks is started, and the engine's events for it are heard: a result then waits for review.
    const task = at.noir.starter.taskOf("writer");
    await at.noir.store.startTask(task.id);
    for (const event of asked.events) at.noir.store.heard({ ...event, run: at.briefs[at.briefs.length - 1].run });
    await at.settle();
    out.task = task.id;
    out.heard = at.read();
  }
  for (const to of asked.visit || []) {
    const route = to === "space" ? `space/${at.noir.store.all("spaces")[0].id}` : to === "review" ? `review/${out.task}` : to;
    try { at.noir.app.go(route); await at.settle(); out.visits[to] = at.read(); } catch (error) { out.visits[to] = { threw: String(error && error.stack || error) }; }
  }
  for (const [from, label] of asked.press || []) {
    at.noir.app.go(from === "review" ? `review/${out.task}` : from);
    await at.settle();
    try { await at.press(label); out.presses.push({ from, label, ...at.read() }); } catch (error) { out.presses.push({ from, label, threw: String(error && error.stack || error) }); }
  }
  if (asked.keys) {
    at.noir.app.go("home");
    await at.settle();
    out.keys.k = { taken: await at.key("k"), ...at.read() };
    out.keys.j = { taken: await at.key("j"), ...at.read() };
  }
  return out;
}

async function main() {
  const asked = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
  const out = {};
  for (const [name, one] of Object.entries(asked.scenes)) out[name] = await scene(one);
  process.stdout.write(JSON.stringify(out));
}

main().catch((error) => { process.stderr.write(String(error && error.stack || error)); process.exit(1); });
