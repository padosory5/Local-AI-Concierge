"use strict";

// Plays how the user writes: Settings' lines about it, picking work of their own, two drafts to choose between, the page that
// shows what was learned, and what a draft says of it, for tests/test_workspace_writing.py. Every page script the window loads
// is played as it is, in index.html's own order, app.js included; the kit and the document are stand-ins made of plain
// objects. The app's side is one that remembers what it was asked and answers with what the real concierge/writing.py said
// (PLAY.told). The listing and the events of a draft are the engine's own. NOIR_WEB names another copy of the page's scripts.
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

async function open({ listing = PLAY.listing, background = PLAY.here, plan = true, hidden = [], text = "", now = PLAY.told.nothing, says = {} } = {}) {
  const timers = [];
  const kept = { now: copy(now), says: { offers: [{ offers: copy(PLAY.offers) }], ...says }, writing: [], agreed: [], after: null, text, briefs: [], fetched: [], asked: [], background: [], closed: [], refuse: "", set: null };
  const rec = { toasts: [], confirms: [], answers: [], dialogs: [] };
  const api = {
    load: async () => ({ text: kept.text, kept: true }), save: async (next) => { kept.text = next; return true; }, samples: async () => "C:/Noir/samples",
    runtime: async () => ({ connected: true, why: "", model: "the built-in model" }), answer() {}, stop() {}, pick: async () => "",
    start: async (brief) => { kept.briefs.push(copy(brief)); return kept.refuse ? { ok: false, why: kept.refuse } : { ok: true, way: "text" }; },
    connections: async () => listing, check_connections: async () => listing, models: async () => null, skills: async () => ({ skills: [], where: "" }), open_link: async () => true, fit: async () => [],
    thing_asks: async (told) => { kept.asked.push(copy(told)); return { ok: true, title: "", place: "Canvas", questions: [], found: "", files: [], papers: [], hidden, intro: [], after: [], cant: [], how: [] }; },
    fetch_material: async (key, what) => { kept.fetched.push([key, what]); return { ok: true, name: `Instructions ${what}`, path: `C:\\data\\${what.replace(/\//g, "-")}.txt`, words: 80, minutes: 0, from: "Canvas", what: "Instructions" }; },
    ...(background ? { background: async () => copy(background), set_background: async (keep, starts) => { kept.background.push([keep, starts]); return copy(kept.set || { ok: true, ...background, ...(keep === null ? {} : { keep }), ...(starts === null ? {} : { starts }) }); } } : {}),
    writing: async (what, told) => {
      kept.writing.push([what, copy(told === undefined ? null : told)]);
      const next = (kept.says[what] || []).length > 1 ? kept.says[what].shift() : (kept.says[what] || [null])[0];
      return copy(typeof next === "function" ? await next(told) : next === null ? kept.now : next);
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
  const T = PLAY.told;
  const type = (node, value) => { node.value = value; if (node.listeners.input) node.listeners.input({}); };
  const tick = (box, on = true) => { box.checked = on; box.listeners.change({}); };
  const at = (w, route) => { w.noir.app.go(route); return w.settle(); };
  const section = (w) => find(w.content(), has("set")).filter((one) => words(one).startsWith("How you write")).map((one) => ({ says: find(one, (each) => each.tag === "p").map(words), buttons: buttons(one).map(words) }))[0];
  const hit = (node, label) => { const got = buttons(node).find((one) => words(one) === label); if (!got) throw new Error(`no "${label}": ${buttons(node).map(words)}`); return got; };
  const press = async (w, node, label) => { const got = hit(node, label); if (got.disabled) throw new Error(`"${label}" is off`); const done = got.run({ stopPropagation() {}, target: got }); await w.settle(); return done; };
  const last = (w) => w.rec.dialogs[w.rec.dialogs.length - 1];
  const foot = (w) => last(w).spec.actions.map((one) => (one instanceof Fake ? { label: words(one), off: one.disabled } : { label: one.label }));
  const sheet = (w) => { const one = last(w); return { title: one.spec.title, open: one.open, note: one.spec.note, groups: find(one.spec.body, has("own-group")).map(words),
    rows: find(one.spec.body, has("own-row")).map((row) => ({ name: words(row.kids[1]), n: words(row.kids[2]), says: words(row.kids[3]), on: row.kids[0].checked })),
    offers: find(one.spec.body, has("cw-offer")).map((each) => [words(each.kids[0]), buttons(each).map(words)]), quiet: find(one.spec.body, has("part-quiet")).map(words), buttons: buttons(one.spec.body).map(words), foot: foot(w) }; };
  const asked = (w, what) => w.kept.writing.filter((one) => one[0] === what).map((one) => one[1]);

  // ---- nothing known yet: Settings, and picking work of their own
  let w = await open({ listing: PLAY.grew });
  out.homeQuiet = words(w.content()).includes(PLAY.says);
  await at(w, "settings");
  out.first = { section: section(w), order: find(w.content(), has("set")).map((one) => words(one.kids[0])) };
  await press(w, w.content(), "Show Noir how");
  out.sheet = sheet(w);
  const boxes = () => find(last(w).spec.body, has("own-row")).map((row) => row.kids[0]);
  tick(boxes()[0]); tick(boxes()[1]); tick(boxes()[1], false);
  out.ticked = foot(w);
  await press(w, last(w).spec.body, "Paste something");
  const fields = () => find(last(w).spec.body, has("own-paste"))[0].kids;
  type(fields()[1], "Four words of it.");
  await press(w, last(w).spec.body, "Add it");
  out.short = { toasts: w.rec.toasts.splice(0), rows: sheet(w).rows.length };
  type(fields()[0], "  My   post "); type(fields()[1], PLAY.long);
  await press(w, last(w).spec.body, "Add it");
  w.kept.says.file = [{ files: [{ name: "Essay 1", text: "An essay of mine.", words: 210, from: "file" }], why: "Noir can't read any words in photo.png." }];
  await press(w, last(w).spec.body, "Add a file");
  out.added = { ...sheet(w), toasts: w.rec.toasts.splice(0) };
  // The place can list more after a yes of its own: pressed here, it is asked again when the place has been read.
  w.kept.after = PLAY.listing;
  await press(w, last(w).spec.body, "List them");
  out.agreed = { keys: w.kept.agreed, toasts: w.rec.toasts.splice(0), offers: sheet(w).offers.length, asked: asked(w, "offers").length, rows: sheet(w).rows.length };

  // ---- kept, then two drafts at once, and which one sounds like them
  w.kept.says.take = [{ ...T.picked, ok: false, why: "Noir keeps at most 12 pieces." }, { ...T.picked, ok: true, why: "" }];
  await last(w).spec.actions[1].run(); await w.settle();
  out.refusedTake = { toasts: w.rec.toasts.splice(0), open: last(w).open };
  let release = null;
  w.kept.says.compare = [() => new Promise((done) => { release = () => done(PLAY.pair); })];
  last(w).spec.actions[1].run(); await w.settle();
  out.took = { picked: asked(w, "take")[1].picked, sheets: w.rec.dialogs.map((one) => [one.spec.title, one.open]) };
  out.writing = { body: words(last(w).spec.body), foot: foot(w), model: asked(w, "compare") };
  release(); await w.settle();
  out.pair = { body: find(last(w).spec.body, (one) => one.tag === "p").map(words), columns: find(last(w).spec.body, has("own-pair"))[0].kids.map((one) => words(one)), foot: foot(w), stops: asked(w, "stop").length };
  w.kept.says.choose = [{ ...T.full, ok: true, why: "" }]; w.kept.now = copy(T.full);
  const second = find(last(w).spec.body, has("own-pair"))[0].kids[1];
  await press(w, second, "This one sounds like me");
  out.chose = { asked: asked(w, "choose"), toasts: w.rec.toasts.splice(0), route: w.noir.app.route(), open: last(w).open, stops: asked(w, "stop").length };

  // ---- what was learned, on its page
  const page = (each) => ({ route: each.noir.app.route(), title: words(find(each.content(), (one) => one.tag === "h1")[0]), back: find(each.content(), has("back")).map(words), rows: find(each.content(), has("learn")).map((one) => one.kids.map(words)),
    quotes: find(each.content(), (one) => one.tag === "q").length, use: find(each.content(), has("own-add")).flatMap((one) => one.kids).filter((one) => one instanceof Fake && one.tag === "input").map((one) => one.checked),
    fine: find(each.content(), has("set-fine")).map(words), off: find(each.content(), has("own-off")).map((one) => [words(one.kids[0]), buttons(one).map(words)]), foot: find(each.content(), has("own-foot")).map((one) => buttons(one).map(words))[0], notice: find(each.content(), has("notice")).map(words) });
  out.page = page(w);
  await press(w, find(w.content(), has("learn"))[0], "Not me");
  await press(w, find(w.content(), has("learn")).slice(-1)[0], "Take it off");
  tick(find(w.content(), has("own-add")).flatMap((one) => one.kids).find((one) => one instanceof Fake && one.tag === "input"), false); await w.settle();
  w.rec.answers = [false, true];
  await press(w, w.content(), "Forget all of it");
  const before = asked(w, "forget").length;
  await press(w, w.content(), "Forget all of it");
  out.acts = { refuse: asked(w, "refuse"), drop: asked(w, "drop"), use: asked(w, "use"), forgot: [before, asked(w, "forget").length], asks: w.rec.confirms.splice(0).map((one) => one.title) };
  await at(w, "settings");
  out.lit = w.noir.app.route();

  // ---- the page where the pieces wait, and Settings' line for each
  out.waits = {};
  for (const name of ["picked", "without", "cant", "off", "practice", "nothing"]) {
    const one = await open({ now: T[name] });
    await at(one, "settings"); const said = section(one);
    await at(one, "writing");
    out.waits[name] = { section: said, page: page(one) };
    if (name === "without") { await press(one, one.content(), "Use them anyway"); out.waits.anyway = asked(one, "use pieces").length; }
  }
  // Nobody writes on a plan: nothing can be compared, and nothing leaves.
  const none = await open({ plan: false, now: T.picked });
  await at(none, "writing");
  out.noPlan = { page: page(none) };
  await press(none, none.content(), "Add more");
  out.noPlan.note = last(none).spec.note;
  find(last(none).spec.body, has("own-row"))[0].kids[0].checked = true; find(last(none).spec.body, has("own-row"))[0].kids[0].listeners.change({});
  none.kept.says.take = [{ ...T.picked, ok: true, why: "" }];
  await last(none).spec.actions[1].run(); await none.settle();
  out.noPlan.took = { toasts: none.rec.toasts, compares: asked(none, "compare").length, route: none.noir.app.route() };

  // ---- the two drafts come to nothing, are stopped, or can't be told apart
  out.trouble = {};
  for (const [name, answer, pick] of [["said", { ok: false, why: "Your Claude plan is used up for now." }, null], ["cant", PLAY.pair, "I can't tell"], ["with", PLAY.pair, "first"], ["without", PLAY.pair, "first"]]) {
    const one = await open({ now: T.picked, says: { compare: [answer], choose: [{ ...T[name === "cant" ? "cant" : name === "with" ? "full" : "without"], ok: true, why: "" }] } });
    await at(one, "writing"); await press(one, one.content(), "Compare two drafts");
    const shown = { body: words(last(one).spec.body), foot: foot(one) };
    if (pick === "I can't tell" || !pick) { last(one).spec.actions[0].run(); await one.settle(); } else await press(one, find(last(one).spec.body, has("own-pair"))[0].kids[0], "This one sounds like me");
    out.trouble[name] = { ...shown, chose: asked(one, "choose"), open: last(one).open, toasts: one.rec.toasts, stops: asked(one, "stop").length };
  }
  { const one = await open({ now: T.picked, says: { compare: [() => new Promise(() => {})] } });
    await at(one, "writing"); hit(one.content(), "Compare two drafts").run(); await one.settle();
    last(one).spec.actions[0].run(); await one.settle();
    out.trouble.stopped = { stops: asked(one, "stop").length, open: last(one).open, chose: asked(one, "choose").length, toasts: one.rec.toasts }; }

  // ---- on a draft
  w = await open({ now: T.full });
  w.rec.answers = [true, true];
  await w.press("Draft it", PLAY.fresh, "due-row"); await w.settle();
  out.question = w.rec.confirms.splice(0).slice(-1)[0].text;
  out.brief = w.kept.briefs[0].draft;
  await hear(w, PLAY.events);
  w.noir.coursework.open(PLAY.freshId); await at(w, "coursework");
  const drawn = () => ({ picked: find(w.content(), has("picked")).map((one) => [words(one.kids[1]), buttons(one).map(words)]), foot: find(w.content(), has("part-quiet")).map(words).filter((one) => one.startsWith("Written to sound")), asks: asked(w, "learn").length });
  out.draft = drawn();
  await press(w, w.content(), "How you write"); out.toPage = w.noir.app.route(); await at(w, "coursework");
  const edit = async (text, pasted = "") => {
    await press(w, w.content(), "Rewrite this part");
    const box = find(w.content(), (one) => one.tag === "textarea")[0];
    if (pasted) box.listeners.paste({ clipboardData: { getData: () => pasted } });
    type(box, text);
    // What this change taught comes back with it, as the app's side says it.
    w.kept.says.learn = [(told) => { const ids = (told.changes || []).map((one) => one.id); if (ids.length) w.kept.now = { ...T.full, habits: T.full.habits.map((one, n) => ({ ...one, at: n ? one.at : ids[ids.length - 1] })) }; return w.kept.now; }];
    await press(w, w.content(), "Keep my words");
  };
  await edit("In my own words now.");
  out.edited = { ...drawn(), sent: asked(w, "learn").slice(-1)[0] };
  await press(w, find(w.content(), has("picked"))[0], "Not me");
  out.notMe = asked(w, "refuse");
  await edit("In my own words now, and more.", "just three words");
  out.again = asked(w, "learn").slice(-1)[0];
  await edit("In my own words now, and more again.", PLAY.long);
  out.pasted = asked(w, "learn").slice(-1)[0];
  type(find(w.content(), (one) => one.tag === "input" && one.placeholder === "Tell Noir what to change")[0], "Keep it shorter");
  await press(w, w.content(), "Send");
  out.sentBack = { sent: asked(w, "learn").slice(-1)[0], brief: w.kept.briefs[1].draft };
  // Opened again, every change is handed over once, whatever was handed over before.
  const again = await open({ text: w.kept.text, now: T.off });
  again.noir.coursework.open(PLAY.freshId); await at(again, "coursework");
  out.reopened = { sent: asked(again, "learn"), picked: find(again.content(), has("picked")).length };
  // What Noir drafted for them is no sample of how they write alone: it isn't offered, typed there or not.
  await at(again, "writing"); await press(again, again.content(), "Add more");
  out.drafted = sheet(again).rows.map((one) => one.name);
  // Their own words changed once more, and a note about any other task, are nothing to learn from.
  const more = JSON.parse(w.kept.text);
  const edited = more.artifacts.find((one) => one.edited);
  more.artifacts.push({ ...copy(edited), id: "third", from: edited.id, state: "earlier", draft: { ...copy(edited.draft), parts: edited.draft.parts.map((part) => ({ ...part, answer: `${part.answer} Once more.` })) } });
  more.executions.push({ ...copy(more.executions[0]), id: "plain", task: more.tasks.find((one) => !one.draft).id, note: "Shorter, please", sentBack: "third" });
  const third = await open({ text: JSON.stringify(more), now: T.off });
  await at(third, "settings");
  out.third = asked(third, "learn")[0];
  // The card of the place has its own button for it.
  const carded = await open({ listing: PLAY.grew });
  await at(carded, "connections");
  out.card = find(carded.content(), has("cw-offer")).map((each) => [words(each.kids[0]), buttons(each).map(words)]);
  process.stdout.write(JSON.stringify(out));
}

main().catch((error) => { process.stderr.write(String(error && error.stack || error)); process.exit(1); });
