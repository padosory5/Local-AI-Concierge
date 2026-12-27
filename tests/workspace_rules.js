"use strict";

// Plays what each course lets the user use AI for: Home's once-only list and what needs them, the course's page, the question with its
// six answers, the assignment where a draft isn't allowed, and the line that says how AI was used, for tests/test_workspace_rules.py.
// Every page script the window loads is played as it is, in index.html's own order, app.js included; the kit and the document are
// stand-ins made of plain objects. The app's side starts from what the real concierge/ai_rules.py said (PLAY.told) and keeps an answer as
// it does. The listing and the events of a draft are the engine's own. NOIR_WEB names another copy of the page's scripts.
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
      rec.dialogs.push(one);
      return one;
    }, draggable: (node) => node, droppable: (node) => node, sync() {}, wear: () => ({}),
  };
}

async function open({ listing = PLAY.listing, background = PLAY.here, plan = true, hidden = [], text = "", now = PLAY.told, own = null } = {}) {
  const timers = [];
  const kept = { now: copy(now), rules: [], own, agreed: [], after: null, text, briefs: [], fetched: [], asked: [], background: [], closed: [], refuse: "", set: null };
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
    close_answer: async (keep) => { kept.closed.push(keep); return { ok: true }; },
  };
  const nodes = {};
  const node = (id) => { if (!nodes[id]) nodes[id] = Object.assign(new Fake("div", id, []), { hidden: !["sidebar", "content"].includes(id) }); return nodes[id]; };
  const document = { getElementById: node, querySelector: () => null, querySelectorAll: () => [], addEventListener() {}, body: { classList: { contains: () => false, toggle() {}, add() {}, remove() {} } } };
  const location = { hash: "" }, history = { replaceState: (a, b, to) => { location.hash = to; } };
  const window = { noir: {}, pywebview: { api }, addEventListener() {}, location, history };
  const context = vm.createContext({ window, document, location, history, crypto: globalThis.crypto, setTimeout: (run) => { timers.push(run); return timers.length; }, clearTimeout: (id) => { if (id) timers[id - 1] = null; },
    setInterval() {}, console, URL, requestAnimationFrame() {}, navigator: { clipboard: { writeText: async (words) => { kept.copied = words; } } } });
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
  const at = (w, route) => { w.noir.app.go(route); return w.settle(); };
  const hit = (node, label) => { const got = buttons(node).find((one) => words(one) === label); if (!got) throw new Error(`no "${label}": ${buttons(node).map(words)}`); return got; };
  const press = async (w, node, label) => { const got = hit(node, label); if (got.disabled) throw new Error(`"${label}" is off`); got.run({ stopPropagation() {}, target: got }); await w.settle(); return got; };
  const last = (w) => w.rec.dialogs[w.rec.dialogs.length - 1] || null;
  const foot = (one) => one.spec.actions.map((each) => (each instanceof Fake ? { label: words(each), off: each.disabled } : { label: each.label }));
  const sheet = (w) => { const one = last(w); return one && { title: one.spec.title, open: one.open, note: one.spec.note, quote: find(one.spec.body, (each) => each.tag === "q").map(words), from: find(one.spec.body, (each) => each.tag === "small").map(words),
    text: find(one.spec.body, has("dialog-text")).map(words), picks: find(one.spec.body, has("air-pick")).map((each) => [words(each.kids[0]), words(each.kids[1]), each.attrs["aria-pressed"]]), foot: foot(one) }; };
  const pick = async (w, label, save = true) => {
    const one = last(w); const got = find(one.spec.body, has("air-pick")).find((each) => words(each.kids[0]) === label);
    if (!got) throw new Error(`no pick "${label}"`);
    got.run(); if (save) { one.spec.actions[1].run(); await w.settle(); }
  };
  const notNow = async (w) => { last(w).close(); await w.settle(); };
  const said = (w, what) => w.kept.rules.filter((one) => one[0] === what).map((one) => one[1]);
  const airs = (node) => find(node, has("air")).map((one) => ({ quote: find(one, (each) => each.tag === "q").map(words), from: find(one, (each) => each.tag === "small").map(words),
    rows: find(one, has("air-row")).map((each) => [words(each.kids[0]), words(each.kids[1]), has("off")(each)]), says: find(one, (each) => each.tag === "p" || each.tag === "b").map(words), buttons: buttons(one).map(words) }));
  const homeSays = (w) => ({ head: words(find(w.content(), has("h-say"))[0]), needs: find(w.content(), has("need")).filter(has("row")).map((one) => [words(find(one, has("row-words"))[0]), words(find(one, has("row-why"))[0]), buttons(one).map(words)]),
    count: find(w.content(), has("needs-head")).map(words), lines: find(w.content(), has("air-line")).map((one) => [words(one.kids[0]), words(one.kids[1]), has("need")(one.kids[1])]), fine: find(w.content(), has("side-fine")).map(words).filter((one) => one.includes("syllabus")) });
  const answer = (w, course, as, more = {}) => { Object.assign(w.kept.now.courses.find((one) => one.course === course), { answer: as, when: "2027-01-12T22:05:00Z", ...more }); };
  const fresh = async (set = () => {}, more = {}) => { const now = copy(PLAY.told); set(now); const w = await open({ now, ...more }); return w; };
  const page = async (w, course) => { w.noir.coursework.about({ source: "canvas", course }); await w.settle(); return { heads: find(w.content(), has("cw-head")).map(words), air: airs(w.content())[0] || null, route: w.noir.app.route() }; };
  const essay = async (w) => { w.noir.coursework.open(PLAY.freshId); await at(w, "coursework"); };
  const spaces = async (w) => { const c = w.noir.courses; c.missing().forEach((one) => c.make(one, "")); await w.settle(); };
  const tab = async (w) => { const all = find(w.content(), has("cw-tab")); all[1].run(); await w.settle(); return words(all[1]); };
  const thing = (w) => ({ tabs: find(w.content(), has("cw-tab")).map((one) => `${words(one)}${has("on")(one) ? " (on)" : ""}`), air: airs(find(w.content(), has("cw-main"))), buttons: buttons(find(w.content(), has("cw-main"))).map(words), acts: buttons(find(w.content(), has("cw-acts"))[0]).map(words),
    quiet: find(find(w.content(), has("cw-main")), has("part-quiet")).map(words), ask: find(w.content(), has("cw-ask")).map((one) => ({ quiet: find(one, has("part-quiet")).map(words), off: find(one, (each) => each.tag === "input").map((each) => each.disabled), go: buttons(one).filter((each) => words(each) === "Ask").map((each) => each.disabled) })) });
  const rowOf = (w, title) => w.home().rows[title];

  // ---- Home: told once, and what needs them
  let w = await fresh();
  out.home = homeSays(w);
  await press(w, w.content(), "Got it");
  out.gotIt = { ...homeSays(w), seen: said(w, "seen").length };
  // A course that comes with new words is told again, and one whose answered words changed needs them.
  w.kept.now.courses.find((one) => one.course === "ENGL 110").fresh = true;
  answer(w, "BIO 201", "", { was: "fine", means: "ask" });
  w.noir.connections.heard(PLAY.listing); await w.settle();
  out.changed = homeSays(w);
  await press(w, find(w.content(), has("need")).filter(has("row")).find((one) => words(one).includes("BIO 201")), "Read it");
  out.changedSheet = sheet(w);

  // ---- the question: six answers, none picked, and Save waits
  w = await fresh();
  await press(w, find(w.content(), has("need")).filter(has("row"))[0], "Read it");
  out.sheet = sheet(w);
  last(w).spec.actions[1].run(); await w.settle();
  out.nothingPicked = { said: said(w, "say").length, open: last(w).open };
  await pick(w, "Fine", false); await pick(w, "It differs by assignment", false);
  out.picked = sheet(w);
  await notNow(w);
  out.notNow = { said: said(w, "say").length, needs: homeSays(w).needs.length };
  await press(w, find(w.content(), has("need")).filter(has("row"))[0], "Read it");
  w.kept.no = "Pick one of the answers first."; await pick(w, "Fine");
  out.refused = { open: last(w).open, off: foot(last(w))[1].off, toasts: w.rec.toasts.splice(0) };
  w.kept.no = ""; await pick(w, "It differs by assignment");
  out.saved = { said: said(w, "say").slice(-1)[0], open: last(w).open, home: homeSays(w) };

  // ---- a course's page, as each stands
  w = await fresh();
  out.pages = { read: await page(w, "ENGL 110"), silent: await page(w, "MATH 240"), ask: await page(w, "BIO 201"), unsure: await page(w, "CHEM 238") };
  await page(w, "ENGL 110"); await press(w, find(w.content(), has("air"))[0], "That's right");
  out.right = { said: said(w, "say").slice(-1)[0], page: await page(w, "ENGL 110") };
  await press(w, find(w.content(), has("air"))[0], "Change it");
  out.changing = sheet(w); await pick(w, "Fine, if I say how I used it");
  out.pages.say = await page(w, "ENGL 110");
  await page(w, "BIO 201"); await press(w, find(w.content(), has("air"))[0], "That's right");
  out.pages.asked = await page(w, "BIO 201");
  await press(w, find(w.content(), has("air"))[0], "My instructor agreed");
  out.pages.agreed = await page(w, "BIO 201"); out.agreed = said(w, "agreed");
  w = await fresh((now) => {
    Object.assign(now.courses.find((one) => one.course === "ENGL 110"), { reading: true, means: "" });
    Object.assign(now.courses.find((one) => one.course === "MATH 240"), { state: "unread", unread: ["Syllabus.pdf", "Policies.pdf"] });
    Object.assign(now.courses.find((one) => one.course === "BIO 201"), { answer: "none", when: "2027-01-12T22:05:00Z", lines: Array.from({ length: 9 }, (_, n) => `Sentence ${n + 1} on AI.`), from: ["its syllabus", "the page “Policies”"] });
    now.courses = now.courses.filter((one) => one.course !== "CHEM 238");
  });
  out.homeOdd = homeSays(w).lines; out.homeOddNeeds = homeSays(w).needs;
  out.pages.reading = await page(w, "ENGL 110"); out.pages.unread = await page(w, "MATH 240"); out.pages.unknown = await page(w, "CHEM 238"); out.pages.none = await page(w, "BIO 201");
  await press(w, find(w.content(), has("air"))[0], "and 4 more sentences");
  out.wholeRule = airs(w.content())[0].quote;

  // ---- Draft it, from Home, where nothing was said yet
  w = await fresh();
  out.offered = rowOf(w, "Essay draft").buttons;
  w.press("Draft it", "Essay draft", "due-row"); await w.settle();
  out.firstAsked = { sheet: sheet(w), confirms: w.rec.confirms.length };
  await notNow(w);
  out.leftOpen = { asked: w.rec.dialogs.length, briefs: w.kept.briefs.length, confirms: w.rec.confirms.length, spaces: w.store.all("spaces").filter((one) => one.course).length, route: w.noir.app.route() };
  w.press("Draft it", "Essay draft", "due-row"); await w.settle(); await pick(w, "Fine");
  out.goesOn = { confirms: w.rec.confirms.splice(0), brief: w.kept.briefs.map((one) => [one.course, one.thing, Boolean(one.draft)]) };
  const no = await fresh();
  no.press("Draft it", "Essay draft", "due-row"); await no.settle(); await pick(no, "Not in what I hand in");
  out.saidNo = { briefs: no.kept.briefs.length, confirms: no.rec.confirms.length, row: rowOf(no, "Essay draft").buttons };
  // Where its syllabus says nothing, a draft is asked for as before, and the question says so; where none was read, that.
  for (const [name, state] of [["silent", "silent"], ["unread", "unread"]]) {
    const one = await fresh((now) => { Object.assign(now.courses.find((each) => each.course === "ENGL 110"), { state, lines: [], means: "", mark: "" }); });
    one.press("Draft it", "Essay draft", "due-row"); await one.settle();
    out[name] = { dialogs: one.rec.dialogs.length, text: one.rec.confirms.slice(-1)[0].text, briefs: one.kept.briefs.length };
  }

  // ---- the assignment, where a draft isn't allowed
  w = await fresh((now) => { Object.assign(now.courses.find((one) => one.course === "ENGL 110"), { answer: "study", when: "2027-01-12T22:05:00Z" }); });
  await spaces(w); out.rowNo = rowOf(w, "Essay draft").buttons;
  await essay(w); out.tabNo = await tab(w); out.no = thing(w);
  await press(w, find(w.content(), has("air-chips"))[0], "Explain what it wants");
  out.chip = w.kept.briefs.map((one) => ({ course: one.course, thing: one.thing, question: one.question, asks: one.task.title, draft: Boolean(one.draft) }));
  await press(w, find(w.content(), has("cw-main"))[0], "change it for ENGL 110");
  out.changeFrom = sheet(w); await pick(w, "Fine"); out.allowedNow = thing(w);
  // With numbered questions the tab is theirs: each is shown, with no box waiting for an answer.
  w = await fresh((now) => { Object.assign(now.courses.find((one) => one.course === "ENGL 110"), { answer: "study", when: "2027-01-12T22:05:00Z" }); });
  w.kept.read = PLAY.numbered; await spaces(w); await essay(w); await tab(w);
  out.numbered = { ...thing(w), questions: find(w.content(), has("cw-q")).length, waiting: find(w.content(), has("none")).length };

  // ---- ask first; no AI at all; it differs; an assignment's own words
  w = await fresh((now) => { Object.assign(now.courses.find((one) => one.course === "ENGL 110"), { answer: "ask", when: "2027-01-12T22:05:00Z" }); });
  await spaces(w); out.rowAsk = rowOf(w, "Essay draft").buttons; await essay(w); await tab(w); out.askFirst = thing(w);
  await press(w, find(w.content(), has("cw-main"))[0], "My instructor agreed");
  out.askThen = { agreed: said(w, "agreed"), page: thing(w) };
  await press(w, find(w.content(), has("cw-main"))[0], "Draft it"); out.askText = w.rec.confirms.slice(-1)[0].text;

  w = await fresh((now) => { Object.assign(now.courses.find((one) => one.course === "ENGL 110"), { answer: "none", when: "2027-01-12T22:05:00Z" }); });
  await spaces(w); out.rowNone = rowOf(w, "Essay draft").buttons; await essay(w); await tab(w); out.none = thing(w);

  w = await fresh((now) => { Object.assign(now.courses.find((one) => one.course === "ENGL 110"), { answer: "differs", when: "2027-01-12T22:05:00Z" }); });
  await spaces(w); out.rowDiffers = rowOf(w, "Essay draft").buttons; await essay(w); await tab(w); out.differs = thing(w);
  await press(w, find(w.content(), has("cw-main"))[0], "Say what it allows"); out.differsSheet = sheet(w);
  await pick(w, "Fine"); out.differsSaid = { said: said(w, "say").slice(-1)[0], page: thing(w) };

  w = await fresh((now) => { Object.assign(now.courses.find((one) => one.course === "ENGL 110"), { answer: "fine", when: "2027-01-12T22:05:00Z" }); }, { own: PLAY.own });
  await spaces(w); await essay(w); await tab(w); out.own = thing(w);
  await press(w, find(w.content(), has("cw-main"))[0], "Say what it allows"); out.ownSheet = sheet(w); await pick(w, "Not in what I hand in"); out.ownNo = thing(w);
  await press(w, find(w.content(), has("cw-main"))[0], "change it for this one"); await pick(w, "Only if I ask first"); out.ownAsk = thing(w);
  await press(w, find(w.content(), has("cw-main"))[0], "My instructor agreed"); out.ownAgreed = { agreed: said(w, "agreed"), page: thing(w) };
  w.kept.own = { lines: ["No AI on this one."], mark: "other" }; w.noir.connections.heard({ ...PLAY.listing, connections: PLAY.listing.connections.map((one) => ({ ...one, state: { ...one.state, checked: "2027-01-13T08:00:00Z", own: one.state.own ? { ...one.state.own, mark: "2" } : one.state.own } })) }); await w.settle();
  out.ownChanged = thing(w);
  // From Home, an assignment's own words are asked about before its draft, whatever the course allows.
  w = await fresh((now) => { Object.assign(now.courses.find((one) => one.course === "ENGL 110"), { answer: "fine", when: "2027-01-12T22:05:00Z" }); }, { own: PLAY.own });
  w.press("Draft it", "Essay draft", "due-row"); await w.settle(); out.ownFromHome = { sheet: sheet(w), briefs: w.kept.briefs.length };
  await pick(w, "Fine, if I say how I used it"); out.ownFromHome.then = { briefs: w.kept.briefs.length, text: w.rec.confirms.slice(-1)[0].text };

  // ---- one assignment's answer, with no words of its own, against its course's, by which was said last; and two things of one name
  {
    const item = PLAY.listing.due.items.find((one) => one.id === PLAY.freshId);
    const as = async (course, when, mark, own) => { const each = await fresh((now) => { Object.assign(now.courses.find((one) => one.course === "ENGL 110"), { answer: course, when }); now.things = { [item.id]: { answer: "fine", mark, when: "2027-01-12T22:05:00Z", agreed: false } }; });
      return each.noir.rules.verdict(item, own); };
    const none = { ai: { lines: [], mark: "" } }, words = { ai: { lines: ["Fine here."], mark: "m1" } };
    out.since = { later: (await as("none", "2027-01-12T22:10:00Z", "", none)).state, study: (await as("study", "2027-01-12T22:10:00Z", "", none)).state, earlier: (await as("none", "2027-01-12T22:00:00Z", "", none)).state,
      ownWords: (await as("none", "2027-01-12T22:10:00Z", "m1", words)).state, more: (await as("differs", "2027-01-12T22:10:00Z", "", none)).state };
    const each = await fresh(), about = (id, title = "Peer review") => ({ id, title, course: "ENGL 110", day: "2027-01-20" });
    const is = (one, id, merged) => each.store.isAbout(one, { ...about(id), day: true, due: "2027-01-20", ...(merged ? { merged } : {}) });
    out.same = { itself: is(about("canvas:assignment:1"), "canvas:assignment:1"), another: is(about("canvas:assignment:1"), "canvas:assignment:2"), place: is(about("canvas:assignment:1"), "gradescope:engl110:peerreview"),
      both: is(about("canvas:assignment:1"), "canvas:assignment:2", ["gradescope:engl110:peerreview"]), through: is(about("gradescope:engl110:peerreview"), "canvas:assignment:2", ["gradescope:engl110:peerreview"]) };
  }

  // ---- saying how it was used
  w = await fresh((now) => { Object.assign(now.courses.find((one) => one.course === "ENGL 110"), { answer: "say", when: "2027-01-12T22:05:00Z" }); });
  w.press("Draft it", "Essay draft", "due-row"); await w.settle(); out.sayText = w.rec.confirms.slice(-1)[0].text;
  await essay(w); out.whileWritten = airs(find(w.content(), has("cw-main"))).length;
  await hear(w, PLAY.events);
  const card = () => { const one = find(w.content(), has("cw-main")).flatMap((each) => find(each, has("air"))).find((each) => words(each).includes("Written by code")); return one ? { head: words(one.kids[0]), line: find(one, (each) => each.tag === "textarea")[0].value, quote: find(one, (each) => each.tag === "q").map(words), buttons: buttons(one).map(words), node: one } : null; };
  const show = () => { const one = card(); return one && { ...one, node: undefined }; };
  const edit = async (n, text) => { const all = buttons(w.content()).filter((one) => words(one) === "Rewrite this part"); all[n].run(); await w.settle(); const box = find(w.content(), (one) => one.tag === "textarea")[0]; box.value = text; box.listeners.input({}); await press(w, w.content(), "Keep my words"); };
  const parts = () => { const v = w.store.all("artifacts").find((one) => one.draft && ["review", "approved"].includes(one.state)); return { state: v.state, parts: v.draft.parts.map((one) => [one.part, one.by]), text: v.text, answer: v.answer, last: v.draft.parts.slice(-1)[0].answer, edited: Boolean(v.edited), from: v.from || "" }; };
  out.credit = { first: show() };
  await edit(0, PLAY.light); out.credit.edited = show();
  await edit(1, "All my own words here, nothing left of what stood before."); out.credit.rewrote = show();
  await press(w, card().node, "Copy it"); out.credit.copied = w.kept.copied;
  const box = find(card().node, (one) => one.tag === "textarea")[0]; box.value = `${box.value} I checked it with a friend.`; box.listeners.input({}); w.noir.app.render(); await w.settle();
  out.credit.typed = show().line;
  await press(w, card().node, "Add it to the draft"); out.credit.added = { card: show(), ...parts(), learned: w.store.draftChanges().changes.length };
  await edit(2, "And this one too, every word of it mine."); out.credit.moved = show();
  await press(w, w.content(), "I've checked it"); out.credit.approved = { ...parts(), card: show() };
  await press(w, card().node, "Put it in place"); out.credit.replaced = { card: show(), ...parts(), task: w.store.draftsOf({ id: PLAY.freshId, title: "Essay draft", course: "ENGL 110" })[0].status, changes: w.store.draftChanges().changes.map((one) => one.after) };
  // Where the course wants nothing said, nothing is offered.
  w = await fresh((now) => { Object.assign(now.courses.find((one) => one.course === "ENGL 110"), { answer: "fine", when: "2027-01-12T22:05:00Z" }); });
  w.press("Draft it", "Essay draft", "due-row"); await w.settle(); await essay(w); await hear(w, PLAY.events); out.credit.fine = show();
  // Sent back once more: the line comes back word for word as theirs, and is offered again since a second call wrote some of it.
  w = await fresh((now) => { Object.assign(now.courses.find((one) => one.course === "ENGL 110"), { answer: "say", when: "2027-01-12T22:05:00Z" }); });
  w.press("Draft it", "Essay draft", "due-row"); await w.settle(); await essay(w); await hear(w, PLAY.events);
  await press(w, card().node, "Add it to the draft"); out.credit.same = show();
  { const wish = find(w.content(), (one) => one.tag === "input" && one.placeholder === "Tell Noir what to change")[0]; wish.value = "Shorter"; wish.listeners.input({}); await press(w, w.content(), "Send"); }
  out.credit.sent = w.kept.briefs.slice(-1)[0].draft.before; await hear(w, PLAY.again);
  out.credit.again = { ...show(), ...parts() };
  // Added to a checked draft that is Noir's as it wrote it: a version of their own, checked as that one was, and Noir's kept.
  w = await fresh((now) => { Object.assign(now.courses.find((one) => one.course === "ENGL 110"), { answer: "say", when: "2027-01-12T22:05:00Z" }); });
  w.press("Draft it", "Essay draft", "due-row"); await w.settle(); await essay(w); await hear(w, PLAY.events);
  w.store.ask(w.store.all("spaces").find((one) => one.course).id, "What does it want?", "", w.noir.connections.told().due.items.find((one) => one.id === PLAY.freshId)); await w.settle();
  w.store.all("executions").slice(-1)[0].state = "done"; w.store.all("executions").slice(-1)[0].ended = 5; w.noir.app.render(); await w.settle();
  out.credit.questions = show().line;
  await press(w, w.content(), "I've checked it"); await press(w, card().node, "Add it to the draft");
  out.credit.checked = { ...parts(), states: w.store.all("artifacts").filter((one) => one.draft).map((one) => [one.state, one.draft.parts.length]) };
  w.kept.now.courses.find((one) => one.course === "ENGL 110").answer = "study"; w.noir.rules.heard(); await w.settle();
  out.draftNotAllowed = thing(w);

  // ---- a Space's own box, where questions were asked before they said no AI at all
  w = await fresh();
  const bio = w.noir.courses.make({ source: "canvas", name: "BIO 201" }, "C:\\Notes\\BIO"); await w.settle();
  await w.store.ask(bio.id, "What is osmosis?"); await w.settle(); await at(w, `space/${bio.id}`);
  const box_ = () => find(w.content(), has("asking")).map((one) => ({ off: find(one, (each) => each.tag === "input").map((each) => Boolean(each.disabled)), go: buttons(one).filter((each) => words(each) === "Ask").map((each) => Boolean(each.disabled)), quiet: words(find(one, has("part-quiet"))[0]) }));
  out.space = { before: box_() };
  answer(w, "BIO 201", "none"); w.noir.rules.heard(); await w.settle(); out.space.none = box_();

  // ---- a course the course site calls something else since: what was made under the old name is held to its rule
  { const was = PLAY.told.courses.find((one) => one.course === "BIO 201"), now = { ...PLAY.told, courses: PLAY.told.courses.map((one) => (one === was ? { ...one, key: "bio201a", course: "BIO 201 A", also: ["BIO 201"], answer: "none" } : one)) };
    w = await open({ now }); out.renamed = { off: w.noir.rules.off("BIO 201"), other: w.noir.rules.off("ENGL 110") }; }

  // ---- with an app's side that can't say, everything is as it was
  const bare = await open({ now: null });
  out.bare = { home: homeSays(bare), row: rowOf(bare, "Essay draft").buttons, page: (await page(bare, "ENGL 110")).heads };
  process.stdout.write(JSON.stringify(out));
}

main().catch((error) => { process.stderr.write(String(error && error.stack || error)); process.exit(1); });
