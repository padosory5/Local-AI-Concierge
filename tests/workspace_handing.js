"use strict";

// Plays handing a checked draft in: what goes, how the course wants it said, the questions that still need something, the file, the press
// and what is left to do after it, the helper's filling, and what Home and Settings say, for tests/test_workspace_handing.py. Every page
// script the window loads is played as it is, in index.html's own order; the kit and the document are stand-ins made of plain objects. How
// a thing stands, the steps and the record of what was opened are what the real concierge/hand_in.py said (PLAY.looks, PLAY.opens, PLAY.told).
// NOIR_WEB names another copy of the page's scripts.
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
  get textContent() { return words(this); }
  set textContent(said) { this.kids = [String(said)]; }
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
    dialog: (spec) => {
      const one = { spec, open: true, close() { if (!one.open) return; one.open = false; if (spec.closed) spec.closed(); }, pane: new Fake("div", "", []) };
      Object.defineProperty(one.pane, "isConnected", { get: () => one.open });
      rec.dialogs.push(one);
      return one;
    }, draggable: (node) => node, droppable: (node) => node, sync() {}, wear: () => ({}),
  };
}

// What would go, as the app's side hands it back: marked here so a test can tell the page's own copy from what it was told.
const wrote = (pieces) => ({ html: pieces.map((one) => `<p>${one.head}|${one.text}</p>`).join(""), text: pieces.map((one) => `${one.head}|${one.text}`).join("\n"), formulas: pieces.some((one) => one.text.includes("$x^2$")) });

async function open({ listing = PLAY.listing, background = PLAY.here, plan = true, hidden = [], text = "", now = PLAY.told, own = null } = {}) {
  const timers = [];
  const kept = { now: copy(now), rules: [], own, agreed: [], after: null, text, briefs: [], fetched: [], asked: [], background: [], closed: [], refuse: "", set: null, hands: [], files: [], look: "essay", opens: "typed", picks: [], filled: [], opened: copy(PLAY.told_hands), copied: [], heard: {}, clip: "whole" };
  const rec = { toasts: [], confirms: [], answers: [], dialogs: [] };
  const api = {
    load: async () => ({ text: kept.text, kept: true }), save: async (next) => { kept.text = next; return true; }, samples: async () => "C:/Noir/samples",
    runtime: async () => ({ connected: true, why: "", model: "the built-in model" }), answer() {}, stop() {}, pick: async () => "",
    start: async (brief) => { kept.briefs.push(copy(brief)); return kept.refuse ? { ok: false, why: kept.refuse } : { ok: true, way: "text" }; },
    connections: async () => listing, check_connections: async () => listing, models: async () => null, skills: async () => ({ skills: [], where: "" }), open_link: async () => true, fit: async () => [],
    thing_asks: async (told) => { kept.asked.push(copy(told)); return { ok: true, title: "", place: "Canvas", questions: [], found: "", files: [], papers: [], hidden, ai: kept.own || { lines: [], mark: "" }, intro: [], after: [], cant: [], how: [], ...copy(kept.read || {}) }; },
    fetch_material: async (key, what) => { kept.fetched.push([key, what]); return { ok: true, name: `Instructions ${what}`, path: `C:\\data\\${what.replace(/\//g, "-")}.txt`, words: 80, minutes: 0, from: "Canvas", what: "Instructions" }; },
    ...(background ? { background: async () => copy(background), set_background: async (keep, starts) => { kept.background.push([keep, starts]); return copy(kept.set || { ok: true, ...background, ...(keep === null ? {} : { keep }), ...(starts === null ? {} : { starts }) }); } } : {}),
    course_whole: async (sources, name) => copy(PLAY.sheets[name] || { ok: false, why: "" }),
    ai_rules: async (what, told) => {
      kept.rules.push([what, copy(told === undefined ? null : told)]);
      if (kept.side) await kept.side;
      if (!kept.now) return null;
      const day = "2027-01-12T22:05:00Z";
      const row = told && told.course ? kept.now.courses.find((one) => one.course === told.course) : null;
      if (what === "say" && kept.no) return { ...copy(kept.now), ok: false, why: kept.no };
      if (what === "say" && told.thing) kept.now.things[told.thing] = { answer: told.answer, mark: told.mark, when: day, agreed: false };
      else if (what === "say" && row) Object.assign(row, { answer: told.answer, when: day, agreed: false, was: "" });
      if (what === "agreed") (told.thing ? kept.now.things[told.thing] : row).agreed = true;
      if (what === "seen") kept.now.courses.forEach((one) => { one.fresh = false; });
      return { ...copy(kept.now), ok: true, why: "" };
    },
    agree_place: async (key) => { kept.agreed.push(key); return { ok: true, listing: kept.after || listing }; },
    pick_files: async () => kept.picks.splice(0, 1).filter(Boolean),
    show_helper: async () => true, open_file: async (path) => { kept.files.push(path); return true; },
    hand_in: async (what, told) => {
      kept.hands.push([what, copy(told === undefined ? null : told)]);
      if (what === "look") return { ...copy(PLAY.looks[kept.look]), ...wrote(told.pieces), nothing: told.pieces.length ? "" : "There is nothing in this draft to hand in yet." };
      if (what === "pdf") return copy(kept.pdf || PLAY.pdf);
      if (what === "open") return copy(kept.open || PLAY.opens[told.way === "typed" ? kept.opens : "file"]);
      if (what === "filled") return copy(kept.filled.length > 1 ? kept.filled.shift() : kept.filled[0] || { how: "", says: "" });
      if (what === "fill") { if (kept.no) return { ...copy(kept.opened), ok: false, why: kept.no }; kept.opened.fill = { ...kept.opened.fill, on: told.on, agreed: true, ...(kept.fill || {}) }; return { ...copy(kept.opened), ok: true, why: "" }; }
      if (what === "drop") kept.opened.opened = kept.opened.opened.filter((one) => !one.ids.some((id) => told.ids.includes(id)));
      return copy(kept.opened);
    },
    close_answer: async (keep) => { kept.closed.push(keep); return { ok: true }; },
  };
  const nodes = {};
  const node = (id) => { if (!nodes[id]) nodes[id] = Object.assign(new Fake("div", id, []), { hidden: !["sidebar", "content"].includes(id) }); return nodes[id]; };
  const document = { getElementById: node, querySelector: () => null, querySelectorAll: () => [], addEventListener() {}, body: { classList: { contains: () => false, toggle() {}, add() {}, remove() {} } } };
  const location = { hash: "" }, history = { replaceState: (a, b, to) => { location.hash = to; } };
  const window = { noir: {}, pywebview: { api }, addEventListener: (type, run) => { kept.heard[type] = run; }, location, history };
  const context = vm.createContext({ window, document, location, history, crypto: globalThis.crypto, setTimeout: (run) => { timers.push(run); return timers.length; }, clearTimeout: (id) => { if (id) timers[id - 1] = null; },
    setInterval() {}, console, URL, requestAnimationFrame() {}, Blob, ClipboardItem: class { constructor(kinds) { this.kinds = kinds; } },
    navigator: { clipboard: {
      write: async ([item]) => { if (kept.clip !== "whole") throw new Error("not allowed"); const said = {}; for (const [kind, blob] of Object.entries(item.kinds)) said[kind] = await blob.text(); kept.copied.push(said); },
      writeText: async (text) => { if (kept.clip === "none") throw new Error("not allowed"); kept.copied.push(text); } } } });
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
  const ITEM = PLAY.freshId;
  const at = (w, route) => { w.noir.app.go(route); return w.settle(); };
  const hit = (node, label) => { const got = buttons(node).find((one) => words(one) === label); if (!got) throw new Error(`no "${label}": ${buttons(node).map(words)}`); return got; };
  const press = async (w, node, label) => { const got = hit(node, label); if (got.disabled) throw new Error(`"${label}" is off`); got.run({ stopPropagation() {}, target: got }); await w.settle(); return got; };
  const last = (w) => w.rec.dialogs[w.rec.dialogs.length - 1] || null;
  const body = (w) => last(w).spec.body;
  const foot = (one) => one.spec.actions.map((each) => (each instanceof Fake ? { label: words(each), off: each.disabled } : { label: each.label }));
  const said = (w, what) => w.kept.hands.filter((one) => one[0] === what).map((one) => one[1]);
  const main_ = (w) => find(w.content(), has("cw-main"))[0];
  const done = (w) => find(w.content(), has("hin-done")).map((one) => ({ says: find(one, (each) => each.tag === "p").map(words), buttons: buttons(one).map(words) }));
  const answer = (w, as) => { const row = w.kept.now.courses.find((one) => one.course === "ENGL 110"); Object.assign(row, { answer: as, when: "2027-01-12T22:05:00Z" }); w.noir.rules.heard(); };
  // The sheet as it reads: what goes, what holds it, the ways with the one chosen, and whether the button waits and for what.
  const sheet = (w) => {
    const one = last(w), node = one.spec.body;
    return { title: one.spec.title, open: one.open, facts: find(node, has("hin-facts")).map(words), bold: find(find(node, has("hin-facts")), (each) => each.tag === "b").map(words),
      paper: find(node, has("hin-paper")).flatMap((each) => each.kids.map(words)), goods: find(node, has("hin-good")).map(words), ways: find(node, has("hin-way")).map((each) => [words(each), each.attrs["aria-pressed"]]),
      holds: find(node, has("hin-q")).map((each) => ({ says: words(each).slice(0, 90), buttons: buttons(each).map(words) })), pages: find(node, has("hin-page")).map(words), own: find(node, has("hin-own")).map(words),
      says: find(node, has("hin-says")).map(words), bad: find(node, has("bad")).map(words), note: words(one.spec.note), foot: foot(one) };
  };
  const after = (w) => { const one = last(w), node = one.spec.body; return { title: one.spec.title, text: find(node, has("dialog-text")).map(words), steps: find(node, has("hin-step")).map((each) => words(each.kids[1])), keys: find(node, (each) => each.tag === "kbd").map(words),
    buttons: buttons(node).map(words), offer: find(node, has("hin-offer")).map(words), bad: find(node, has("bad")).map(words), note: words(one.spec.note), foot: foot(one) }; };
  const way = async (w, label) => { const got = find(body(w), has("hin-way")).find((one) => words(one) === label); if (!got) throw new Error(`no way "${label}"`); got.run(); await w.settle(); };
  const go = async (w) => { const one = last(w).spec.actions.find((each) => each instanceof Fake && each.cls.includes("mine")); if (one.disabled) throw new Error("the button waits"); one.run(); await w.settle(); };
  const write = async (w, text) => { const box = find(body(w), (one) => one.tag === "textarea")[0]; box.value = text; if (box.listeners.input) box.listeners.input({}); await w.settle(); };
  const pieces = (w) => said(w, "look").slice(-1)[0].pieces;
  const versions = (w) => w.store.all("artifacts").filter((one) => one.draft).map((one) => ({ state: one.state, by: one.by, parts: one.draft.parts.map((part) => [part.part, part.by, part.answer.slice(0, 24), Boolean(part.left), part.needs]) }));

  async function drafted({ events = PLAY.events, rule = "fine", read = null, check = true, sheetUp = true, ...more } = {}) {
    // The essay drafted on a plan, read and checked, on the Assignments page, with its hand-in sheet open.
    const w = await open(more);
    if (read) w.kept.read = read;
    answer(w, rule); await w.settle();
    w.press("Draft it", "Essay draft", "due-row"); await w.settle();
    await hear(w, events);
    w.noir.coursework.open(ITEM); await at(w, "coursework");
    if (check) await press(w, w.content(), "I've checked it");
    if (check && sheetUp) await press(w, w.content(), "Hand it in");
    w.rec.toasts.splice(0);
    return w;
  }

  // ---- where it is offered
  let w = await drafted({ check: false, events: PLAY.short });
  out.short = { can: w.noir.handing.can(PLAY.listing.due.items.find((one) => one.id === ITEM)), done: done(w), states: versions(w).map((one) => one.state) };
  w = await drafted({ check: false });
  out.unread = done(w);
  await press(w, w.content(), "I've checked it");
  out.checked = { done: done(w), edits: buttons(main_(w)).map(words).filter((one) => one === "Rewrite this part").length, asked: w.kept.hands.map((one) => one[0]) };
  answer(w, "study"); await w.settle(); out.notAllowed = done(w);
  answer(w, "fine"); await w.settle();

  // ---- the sheet, as the first picture has it
  await press(w, w.content(), "Hand it in");
  out.sheet = sheet(w); out.look = said(w, "look")[0];
  await way(w, "A file of my own"); out.own = sheet(w);
  w.kept.picks = ["C:\\Users\\me\\scan of page 2.pdf"]; await press(w, body(w), "Choose a file"); out.ownChosen = sheet(w);
  w.kept.picks = [null]; await press(w, body(w), "Choose another"); out.ownStays = sheet(w).own;
  await go(w); out.ownOpened = { ask: said(w, "open")[0], copied: w.kept.copied.slice(), after: after(w) };

  // ---- the press: what is copied, what is asked for, and what is left to do
  w = await drafted();
  const before = w.rec.dialogs.length;
  await go(w);
  out.pressed = { copied: w.kept.copied.slice(), ask: said(w, "open")[0], closed: !w.rec.dialogs[before - 1].open, after: after(w), order: w.kept.hands.map((one) => one[0]).slice(-2), done: done(w) };
  await press(w, body(w), "Copy it again"); await press(w, body(w), "Open the page again");
  out.again = { copied: w.kept.copied.length, opened: said(w, "open").length, toasts: w.rec.toasts.splice(0) };
  w = await drafted(); w.kept.clip = "plain"; await go(w); out.plainCopy = { copied: w.kept.copied.slice(), title: after(w).title };
  w = await drafted(); w.kept.clip = "none"; await go(w); out.noCopy = after(w);
  // The page isn't opened: the sheet stays, and says why.
  w = await drafted(); w.kept.open = { ok: false, why: "Your browser couldn't be opened." }; await go(w); out.refused = sheet(w);

  // ---- how the course wants it said comes first
  w = await drafted({ rule: "say" });
  out.wants = sheet(w);
  await write(w, "I used it for a first draft and rewrote it."); await press(w, body(w), "Add it"); await w.settle();
  out.added = { sheet: sheet(w), pieces: pieces(w), versions: versions(w).map((one) => [one.state, one.by]) };
  w = await drafted({ rule: "say" }); await way(w, "A file of my own"); w.kept.picks = ["C:\\Users\\me\\mine.pdf"]; await press(w, body(w), "Choose a file"); out.ownSaid = sheet(w);
  w = await drafted({ rule: "say" }); await press(w, body(w), "I say it elsewhere"); out.elsewhere = { sheet: sheet(w), pieces: pieces(w).length };

  // ---- a question that still needs something holds it
  w = await drafted({ events: PLAY.needing });
  out.holds = sheet(w);
  await press(w, body(w), "Write it"); out.writing = sheet(w).holds;
  await write(w, "  "); await press(w, body(w), "Keep my words"); out.empty = { holds: sheet(w).holds.length, toasts: w.rec.toasts.splice(0) };
  await write(w, "It burned for two hours in our lab."); await press(w, body(w), "Keep my words");
  out.wrote = { sheet: sheet(w), pieces: pieces(w), versions: versions(w), status: w.store.draftsOf({ id: ITEM, title: "Essay draft", course: "ENGL 110" })[0].status };
  w = await drafted({ events: PLAY.needing }); await press(w, body(w), "Leave it out");
  out.left = { sheet: sheet(w), pieces: pieces(w).map((one) => one.head), page: find(main_(w), has("cw-part")).slice(-1).map(words) };
  await press(w, body(w), "Put it back"); out.back = sheet(w).holds;
  await press(w, body(w), "It's fine as it is"); out.asIs = { sheet: sheet(w), pieces: pieces(w).map((one) => one.head), by: versions(w).slice(-1)[0].parts.slice(-1)[0] };
  // The page asks four questions and the draft answers three.
  w = await drafted({ read: PLAY.numbered });
  out.missing = sheet(w); await press(w, body(w), "Write it"); await write(w, "The fourth, in my own words."); await press(w, body(w), "Keep my words");
  out.fourth = { pieces: pieces(w), versions: versions(w).slice(-1)[0] };
  w = await drafted({ read: PLAY.numbered }); await press(w, body(w), "Leave it out"); out.leftFourth = { goods: sheet(w).goods, pieces: pieces(w).map((one) => one.head), off: sheet(w).foot[1].off };
  // Numbered by the page in its own way, and a post with no numbers at all.
  w = await drafted({ read: { ...PLAY.numbered, questions: PLAY.numbered.questions.slice(0, 3).map((one, n) => ({ ...one, label: `Problem ${n + 1}-1` })) }, events: PLAY.named }); out.named = pieces(w).map((one) => one.head);
  w = await drafted({ events: PLAY.post }); out.post = { pieces: pieces(w), paper: sheet(w).paper };
  w = await drafted({ events: PLAY.post, rule: "say" }); await press(w, body(w), "Add it"); out.postSaid = pieces(w).map((one) => one.head);

  // ---- as a file
  w = await drafted(); w.kept.look = "file"; await way(w, "As a PDF");
  out.pdf = { sheet: sheet(w), ask: said(w, "pdf"), alts: find(body(w), (one) => one.tag === "img").map((one) => one.alt) };
  await way(w, "Typed into the page"); await way(w, "As a PDF"); out.pdfOnce = said(w, "pdf").length;
  await press(w, body(w), "Read the PDF"); out.pdfRead = w.kept.files;
  await go(w); out.pdfOpened = { ask: said(w, "open")[0], copied: w.kept.copied.slice(), title: after(w).title };
  w = await drafted({ sheetUp: false }); w.kept.look = "paper"; await press(w, w.content(), "Hand it in"); out.paper = sheet(w);
  w = await drafted({ sheetUp: false, events: PLAY.needing }); w.kept.look = "paper"; await press(w, w.content(), "Hand it in"); out.paperHeld = sheet(w);
  w = await drafted({ sheetUp: false }); w.kept.look = "paper"; w.kept.pdf = { ok: false, why: "Making a PDF needs a browser on this computer." }; await press(w, w.content(), "Hand it in"); out.noPdf = sheet(w);
  // With formulas the PDF is the way it opens on, where the place takes one.
  w = await drafted({ events: PLAY.formulas }); out.formulas = sheet(w); await way(w, "Typed into the page"); out.formulasTyped = sheet(w).says.slice(-1)[0];
  // They are drawn as formulas wherever a draft is shown, and told from money the way the app's side tells them.
  out.drawn = [body(w), main_(w)].map((node) => find(node, has("site-math")).map(words));
  out.told = PLAY.maths.map((text) => { const got = w.noir.reading.formulas(text); return [got.words, got.held.map((one) => [one.text, one.block])]; });
  out.prose = words(w.noir.review.prose("**So $x^2$** is it, for $5 and $10.\n\n$$\ny_1\n$$\n- one of $n$"));

  // ---- how it stands: places, holds, and what a place takes instead
  for (const name of ["two", "unsure", "shut", "elsewhere", "docx", "gone", "none", "reply", "helper", "points"]) {
    w = await drafted({ sheetUp: false }); w.kept.look = name; await press(w, w.content(), "Hand it in");
    out[`at_${name}`] = sheet(w);
    if (name === "two") { await way(w, "Gradescope"); out.at_two_other = sheet(w); await go(w); out.at_two_opened = said(w, "open")[0].key; }
  }
  w = await drafted(); const asks = said(w, "look").length;
  w.noir.connections.heard(PLAY.listing); await w.settle();
  out.heard = { looks: said(w, "look").slice(asks).map((one) => one.ask), listed: w.kept.hands.filter((one) => one[0] === "").length };
  await press(w, body(w), "Change it"); out.change = { open: last(w).open, route: w.noir.app.route() };

  // ---- afterwards: the assignment, Home, and what is dropped
  const hands = (row) => ({ ...copy(PLAY.told_hands), opened: [row] });
  for (const name of ["waiting", "not_in", "in"]) {
    w = await drafted({ sheetUp: false }); w.kept.opened = hands(PLAY.rows[name]); w.noir.handing.heard(); await w.settle();
    const page = done(w); await at(w, "home");
    out[`now_${name}`] = { page, head: words(find(w.content(), has("h-say"))[0]).split(".")[0], needs: find(w.content(), has("need")).filter(has("row")).map((one) => [words(find(one, has("row-words"))[0]), words(find(one, has("row-why"))[0]), buttons(one).map(words)]),
      news: find(w.content(), has("news-row")).map((one) => [words(one.kids[0]), words(one.kids[1])]).slice(0, 1) };
    if (name === "not_in") {
      await press(w, find(w.content(), has("need")).filter(has("row"))[0], "Open it again"); out.fromHome = { route: w.noir.app.route(), title: last(w).spec.title };
      last(w).close(); await at(w, "home");
      await press(w, find(w.content(), has("need")).filter(has("row"))[0], "Leave it"); out.dropped = { ask: said(w, "drop"), needs: find(w.content(), has("need")).filter(has("row")).length };
    }
    if (name === "in") { find(w.content(), has("news-row"))[0].run(); await w.settle(); out.newsLeads = w.noir.app.route(); }
  }
  // Ticked done by the user, or put away, or of a term that is over: a page left open is nothing to bring up.
  out.ticked = [];
  for (const change of [{ ticked: true }, { ignored: true }, { past: "2026-fall", rest: true }, {}]) {
    w = await open({ listing: { ...PLAY.listing, due: { ...PLAY.listing.due, items: PLAY.listing.due.items.map((one) => (one.id === ITEM ? { ...one, ...change } : one)) } } });
    w.kept.opened = hands(PLAY.rows.not_in); w.noir.handing.heard(); await w.settle(); await at(w, "home"); out.ticked.push(find(w.content(), has("need")).filter(has("row")).map(words).filter((one) => one.includes("handed in yet")).length);
  }
  // Coming back from the browser, its place is asked; with nothing opened, nothing is.
  w = await open(); await w.kept.heard.focus(); out.focusNothing = said(w, "back").length;
  w.kept.opened = hands(PLAY.rows.waiting); w.noir.handing.heard(); await w.settle(); await w.kept.heard.focus(); out.focus = said(w, "back").length;

  // ---- the helper that puts it in
  w = await drafted(); await go(w); await press(w, body(w), "Show me how");
  const fillSheet = () => ({ title: last(w).spec.title, told: find(body(w), (one) => one.tag === "li").map(words), warning: find(body(w), has("conn-weigh")).map(words), foot: foot(last(w)), open: last(w).open });
  out.fillSheet = fillSheet();
  const tick = find(body(w), (one) => one.tag === "input")[0]; tick.checked = true; tick.listeners.change({});
  out.fillTicked = foot(last(w)); last(w).spec.actions[1].run(); await w.settle();
  out.fillOn = { ask: said(w, "fill"), title: last(w).spec.title, steps: find(body(w), (one) => one.tag === "li").map(words), buttons: buttons(body(w)).map(words), note: last(w).spec.note };
  w = await drafted(); w.kept.look = "helper"; w.kept.opens = "helper"; w.kept.filled = [PLAY.filled.opened, PLAY.filled.opened, PLAY.filled.filled]; await go(w);
  out.helped = { ...after(w), polls: said(w, "filled").length, order: said(w, "filled")[0] };
  w = await drafted(); w.kept.opens = "helper"; w.kept.filled = [PLAY.filled.person]; await go(w); out.person = { text: after(w).text, polls: said(w, "filled").length };
  // Among the settings.
  const settings = async (w2) => { await at(w2, "settings"); const one = find(w2.content(), has("set")).find((each) => words(each).startsWith("Handing in")); return one ? { text: find(one, has("set-line")).map(words), on: find(one, (each) => each.tag === "input")[0].checked, buttons: buttons(one).map(words), node: one } : null; };
  const flip = async (w2) => { const one = await settings(w2); const box = find(one.node, (each) => each.tag === "input")[0]; box.checked = !box.checked; box.listeners.change({}); await w2.settle(); };
  const shown = async (w2) => { const one = await settings(w2); return one && { ...one, node: undefined }; };
  w = await open(); out.set = { off: await shown(w) };
  await flip(w); out.set.asks = { title: last(w).spec.title, sent: said(w, "fill").length };
  w.kept.opened.fill = { ...w.kept.opened.fill, on: true, agreed: true }; w.noir.handing.heard(); await w.settle(); out.set.waiting = await shown(w);
  w.kept.opened.fill = { ...w.kept.opened.fill, there: true, sites: ["canvas.practice.example"] }; w.noir.handing.heard(); await w.settle(); out.set.ready = await shown(w);
  await flip(w); out.set.offAgain = { sent: said(w, "fill"), shown: await shown(w) };
  await flip(w); out.set.onAgain = { sent: said(w, "fill").length, toasts: w.rec.toasts.splice(0) };
  w.kept.opened.fill = { ...w.kept.opened.fill, old: true }; w.noir.handing.heard(); await w.settle(); out.set.old = await shown(w);
  w.kept.opened.fill = { ...w.kept.opened.fill, here: false }; w.noir.handing.heard(); await w.settle(); out.set.notHere = await shown(w);
  // ---- which question each part goes in under, and a page opened again for one handed in before (review, 26 December 2026)
  w = await drafted({ events: PLAY.odd }); out.odd = pieces(w).map((one) => one.head);
  out.heads = {}; for (const [name, events] of Object.entries(PLAY.heads)) { w = await drafted({ events }); out.heads[name] = pieces(w).map((one) => one.head); }
  w = await drafted({ events: PLAY.roman, read: { ...PLAY.numbered, questions: PLAY.numbered.questions.slice(0, 2) } }); out.roman = { heads: pieces(w).map((one) => [one.head, one.text]), holds: sheet(w).holds };
  w = await drafted({ events: PLAY.subs, read: { ...PLAY.numbered, questions: PLAY.numbered.questions.slice(0, 2) } });
  out.subs = { heads: pieces(w).map((one) => [one.head, one.text]), holds: sheet(w).holds }; last(w).close();
  out.subs.page = find(main_(w), has("cw-qa")).map((one) => find(one, has("cw-part")).map((each) => words(find(each, has("cw-part-body"))[0]).replace("Rewrite this part", "")));
  w = await drafted({ events: PLAY.needing }); await press(w, body(w), "Write it"); await write(w, "Somebody else's words, copied in from a page of theirs.");
  { const box = find(body(w), (one) => one.tag === "textarea")[0]; box.listeners.paste({ clipboardData: { getData: () => "Somebody else's words, copied in from a page of theirs." } }); }
  await press(w, body(w), "Keep my words"); out.pastedIn = w.store.all("artifacts").filter((one) => one.draft).slice(-1)[0].draft.parts.slice(-1)[0].pasted;
  w = await drafted({ sheetUp: false }); w.kept.opened.opened = [{ ...PLAY.rows.waiting, before: true, says: "You opened its page today 14:10. Canvas has the one you handed in before, and Noir has seen nothing newer there." }]; w.noir.handing.heard(); await w.settle();
  out.before = done(w);
  process.stdout.write(JSON.stringify(out));
}

main().catch((error) => { process.stderr.write(String(error && error.stack || error)); process.exit(1); });
