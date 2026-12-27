"use strict";

// Plays the Connections page and what is due (connections.js, due.js) with no page, for a place that is checked for the
// user after a sign-in in a window the app's side opens, and prints what was drawn as JSON for
// tests/test_workspace_gradescope.py. The listings a page is told are the engine's own: that test makes them with the
// real Connections against a made-up Gradescope and hands their file over as the argument, with the moment they were made at.
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const WEB = process.env.NOIR_WEB || path.join(__dirname, "..", "concierge", "ui", "workspace", "web");
const read = (name) => new vm.Script(fs.readFileSync(path.join(WEB, name), "utf8"), { filename: name });
const DUE = read("due.js"), PAGE = read("connections.js"), LECTURES = read("lectures.js"), SITES = read("sites.js"), RULES = read("rules.js", "handing.js");
const TOLD = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));

// The engine's own moment, and a little after it: what a page says of times is worked out from this clock alone.
const NOW = Date.parse(TOLD.now);
let clock = NOW + 60000;
class Clock extends Date {
  constructor(...args) { if (args.length) super(...args); else super(clock); }
  static now() { return clock; }
}

// ------------------------------------------------------------ a page made of plain objects

const flat = (kids) => kids.flat(Infinity).filter((kid) => kid !== null && kid !== undefined && kid !== false && kid !== "");
class Fake {
  constructor(tag, cls = "", kids = []) { Object.assign(this, { tag, cls: cls || "", kids, title: "", disabled: false, hidden: false }); }
  set className(next) { this.cls = next; }
  get className() { return this.cls; }
  set textContent(text) { this.kids = [String(text)]; }
  setAttribute(name, value) { this[`@${name}`] = String(value); }
  addEventListener(type, run) { (this.on = this.on || {})[type] = run; }
  replaceChildren(...kids) { this.kids = flat(kids); }
  append(...more) { this.kids.push(...flat(more)); }
}
const words = (node) => (typeof node === "string" || typeof node === "number" ? String(node) : node instanceof Fake ? node.kids.map(words).join("") : "");
const find = (node, test, out = []) => {
  if (!(node instanceof Fake)) return out;
  if (test(node)) out.push(node);
  node.kids.forEach((kid) => find(kid, test, out));
  return out;
};
const root = (nodes) => new Fake("root", "", flat([nodes]));
const has = (name) => (node) => node.cls.split(" ").includes(name);
const buttons = (node) => find(node, (one) => one.tag === "button");
const press = (node, label, nth = 0) => buttons(node).filter((one) => words(one) === label)[nth].run();

function kit(rec) {
  const el = (tag, cls = "", ...kids) => new Fake(tag, cls, flat(kids));
  return {
    el,
    button: (cls, label, run, title = "") => Object.assign(new Fake("button", cls, flat([label])), { run, title }),
    icon: (name) => new Fake("icon", name, []),
    field: (label, control, hint) => Object.assign(new Fake("field", "field", [control]), { label, control, hint: hint || "" }),
    input: (value = "", placeholder = "") => Object.assign(new Fake("input", "input", []), { value, placeholder, type: "text" }),
    textarea: (value = "", placeholder = "", rows = 3) => Object.assign(new Fake("textarea", "input", []), { value, placeholder, rows }),
    select: (options, value) => Object.assign(new Fake("select", "input", []), { options, value }),
    choices: (options, value, { onChange } = {}) => Object.assign(new Fake("choices", "choices", []), { options, value, onChange }),
    dialog: (asked) => { rec.dialogs.push(asked); return { close() {}, pane: { querySelector: () => null } }; },
    confirm: async (asked) => { rec.confirms.push(asked); return rec.yes; },
    toast: (text) => rec.toasts.push(text),
    count: (n, one, many) => `${n} ${n === 1 ? one : many}`,
  };
}

// ------------------------------------------------------------ what was drawn, as plain facts

const facts = (node) => find(node, (one) => has("fact")(one) && !has("conn-list")(one)).map((fact) => fact.kids.map(words));
const quiet = (node) => find(node, (one) => has("part-quiet")(one) && !one.hidden && one.tag === "p").map((one) => [one.cls, one.kids.filter((kid) => !(kid instanceof Fake && kid.tag === "button")).map(words).join("")]);
const pressed = (node) => buttons(node).map((one) => [words(one), one.cls, one.disabled ? "off" : "on"]);

function cardOf(connections, name = "Gradescope") {
  const card = find(root(connections.page()), has("conn")).find((one) => words(find(one, (each) => each.tag === "h2")[0]) === name);
  if (!card) return null;
  return {
    node: card, status: find(card, has("status")).map((one) => [one.cls, words(one)])[0], facts: facts(card), quiet: quiet(card), notices: find(card, has("notice")).map(words), buttons: pressed(card),
    ways: find(card, has("conn-way")).map((way) => ({ name: words(find(way, has("conn-way-name"))[0]), quiet: quiet(way).map((one) => one[1]), buttons: pressed(way) })),
    lists: find(card, has("conn-list")).map((line) => {
      const picker = find(line, (one) => one.tag === "select")[0];
      return { name: words(find(line, has("fact-label"))[0]), said: words(find(line, has("fact-value"))[0]), goes: find(line, has("conn-goes")).map((one) => one.kids.filter((kid) => kid.tag !== "select").map(words).join(""))[0] ?? null,
        options: picker ? picker.options.map(([value, label]) => (value.startsWith("\u0000") ? [value.slice(1), label] : [value, label])) : null, value: picker ? picker.value.replace("\u0000", "") : null,
        title: picker ? picker.title : "", buttons: pressed(line).map((one) => one[0]) };
    }),
  };
}
const shown = (card) => { if (!card) return null; const { node, ...rest } = card; return rest; };
const picker = (card, course) => find(find(card.node, has("conn-list")).find((line) => words(find(line, has("fact-label"))[0]) === course), (one) => one.tag === "select")[0];
const pick = async (card, course, value) => { const one = picker(card, course); one.value = value; await one.on.change(); };

function sheetOf(asked) {
  const all = root(asked.body);
  const tick = find(all, (one) => one.tag === "input" && one.type === "checkbox")[0];
  return {
    title: asked.title, facts: facts(all), warning: find(all, has("conn-weigh")).map(words)[0] || "", quiet: quiet(all),
    fields: find(all, (one) => one.tag === "field").map((field) => ({ label: field.label, hint: field.hint, value: field.control.value, type: field.control.type })),
    agree: find(all, has("check-line")).map(words)[0] || "", ticked: tick ? tick.checked : null, actions: asked.actions.map((action) => [action.label, action.kind || ""]),
  };
}
const tickBox = (asked, on = true) => { find(root(asked.body), (one) => one.tag === "input" && one.type === "checkbox")[0].checked = on; };
const type = (asked, label, text) => { find(root(asked.body), (one) => one.tag === "field").find((field) => field.label === label).control.value = text; };
const go = (asked) => asked.actions.find((action) => action.kind === "primary").run();

// A row's tags, in the order a row is read: New, where it stands (its grade, its score, the place's own word), what sort of thing
// it is, the places that list it, and what Noir has made of it. On the page the first and the sort are beside its name and the
// rest are a cell of their own (due-status), so a wide window lays them out as a column.
function tagsOf(row) {
  const named = find(row, has("due-title"))[0].kids.slice(1);
  const stands = (find(row, has("due-status"))[0] || { kids: [] }).kids;
  const place = (one) => Boolean(one["@data-place"]), noir = has("noir");
  return [...named.filter(has("new")), ...stands.filter((one) => !place(one) && !noir(one)), ...named.filter((one) => !has("new")(one)), ...stands.filter(place), ...stands.filter(noir)];
}

function panelOf(panel, from = null) {
  if (!panel) return null;
  const week = from ? from.week() : null;  // Home's own headline and the sentence under it, in code's words
  const out = { title: words(find(panel, (one) => one.tag === "h2")[0]), badge: find(panel, has("badge")).map(words)[0] || "", source: words(find(panel, has("due-source"))[0]),
    summary: week && !words(find(panel, (one) => one.tag === "h2")[0]).startsWith("Due in ") ? [week.head, week.text] : null, rows: [],
    troubles: find(panel, (one) => one.tag === "p" && has("bad")(one)).map((one) => ({ text: one.kids.filter((kid) => !(kid instanceof Fake)).map(words).join(""), buttons: buttons(one).map(words) })) };
  let group = "";
  for (const kid of panel.kids) {
    if (!(kid instanceof Fake)) continue;
    if (has("due-group")(kid)) group = words(kid);
    if (!has("due-row")(kid)) continue;
    const title = find(kid, has("due-title"))[0];
    const tick = buttons(kid).find(has("due-tick"));
    out.rows.push({ group, title: words(title.kids[0]), tags: tagsOf(kid).map((one) => [one.cls, words(one)]), sub: words(find(kid, has("due-sub"))[0]),
      tick: tick ? [tick["@aria-pressed"], tick.title] : null, buttons: buttons(kid).filter((one) => !has("due-tick")(one)).map(words) });
  }
  return out;
}
const rowOf = (panel, title) => panel.rows.find((row) => row.title === title) || null;

// ------------------------------------------------------------ a window

const settle = async () => { for (let turn = 0; turn < 5; turn += 1) await new Promise((done) => setImmediate(done)); };
const copy = (value) => JSON.parse(JSON.stringify(value));

function open(first) {
  const rec = { calls: [], toasts: [], dialogs: [], confirms: [], went: [], renders: 0, yes: true, answers: {} };
  const answer = async (name) => copy((typeof rec.answers[name] === "function" ? await rec.answers[name]() : rec.answers[name]) ?? null);
  const api = {
    connections: async () => { rec.calls.push(["connections"]); return copy(first); },
    check_connections: async (...asked) => { rec.calls.push(["check_connections", ...asked]); return answer("check"); },
    connect: async (key, way, values) => { rec.calls.push(["connect", key, way, copy(values)]); return answer("connect"); },
    disconnect: async (key) => { rec.calls.push(["disconnect", key]); return answer("disconnect"); },
    sign_in_place: async (key) => { rec.calls.push(["sign_in_place", key]); return answer("signIn"); },
    stop_connecting: async (key) => { rec.calls.push(["stop_connecting", key]); return answer("stop"); },
    match_course: async (key, ident, course, of) => { rec.calls.push(["match_course", key, ident, course, of]); return answer("match"); },
    open_link: (link) => { rec.calls.push(["open_link", link]); },
    mark_done: async (ident, done) => { rec.calls.push(["mark_done", ident, done]); return answer("mark"); },
    paste_list: async (key, course, text, of, keep) => { rec.calls.push(["paste_list", key, course, text.length, of, keep]); return answer(keep ? "keep" : "preview"); },
    remove_list: async (key, course) => { rec.calls.push(["remove_list", key, course]); return answer("remove"); },
  };
  const courseKey = (name) => String(name || "").normalize("NFC").toLowerCase().split(/\s+/).join("");
  const window = { noir: { store: { api: () => api, inApp: () => true, courseKey, spaceFor: () => null, draftsOf: () => [], isReady: () => false }, courses: { line: () => null, startOn() {} }, kit: kit(rec),
    app: { render() { rec.renders += 1; }, go: (to) => rec.went.push(to) }, models: { cards: () => [], ensure() {} } } };
  const context = vm.createContext({ window, Date: Clock, console });
  DUE.runInContext(context);
  PAGE.runInContext(context);
  RULES.runInContext(context);
  LECTURES.runInContext(context); SITES.runInContext(context);
  return { rec, due: window.noir.due, connections: window.noir.connections };
}

async function opened(first) {
  const here = open(first);
  here.connections.page();
  await settle();
  return here;
}
const called = (rec, name) => rec.calls.filter((call) => call[0] === name);

// ------------------------------------------------------------ the plays

async function offered() {
  // Nothing connected: each way with what it does. Signing in says everything first, and nothing is asked until the box is ticked.
  const { rec, connections } = await opened(TOLD.before);
  const out = { card: shown(cardOf(connections)), askedAtOpen: copy(rec.calls) };
  press(cardOf(connections).node, "Sign in to Gradescope");
  const asked = rec.dialogs[rec.dialogs.length - 1];
  out.sheet = sheetOf(asked);
  out.unticked = { stays: (await go(asked)) === false, said: sheetOf(asked).quiet, calls: called(rec, "connect").length };
  // Ticked: handed to the app's side with what the sheet holds, and the yes. The app's side may still refuse, and that is said in the sheet.
  tickBox(asked);
  rec.answers.connect = { ok: false, why: "Gradescope could not be opened here." };
  out.refused = { stays: (await go(asked)) === false, said: sheetOf(asked).quiet, call: called(rec, "connect")[0] };
  rec.answers.connect = TOLD.began;
  out.went = { closes: (await go(asked)) !== false, call: called(rec, "connect")[1], toasts: copy(rec.toasts), card: shown(cardOf(connections)) };
  // While it waits: the window can be shown again, or the wait ended. Neither hands this page an address.
  rec.answers.signIn = TOLD.again;
  await press(cardOf(connections).node, "Show the sign-in window");
  await settle();
  out.shownAgain = { calls: called(rec, "sign_in_place"), toast: rec.toasts[rec.toasts.length - 1] };
  // Signed in: the app's side tells the page, with nobody asking.
  connections.heard(copy(TOLD.checked));
  out.signedIn = { toast: rec.toasts[rec.toasts.length - 1], card: shown(cardOf(connections)) };
  // And had the wait been ended instead.
  const other = await opened(TOLD.waiting);
  other.rec.answers.stop = TOLD.before;
  await press(cardOf(other.connections).node, "Stop waiting");
  await settle();
  out.stopped = { calls: called(other.rec, "stop_connecting"), card: shown(cardOf(other.connections)), toasts: other.rec.toasts };
  // Another Gradescope's address typed into the sheet goes with the yes.
  const third = await opened(TOLD.before);
  press(cardOf(third.connections).node, "Sign in to Gradescope");
  const sheet = third.rec.dialogs[0];
  type(sheet, sheetOf(sheet).fields[0].label, "www.gradescope.ca");
  tickBox(sheet);
  third.rec.answers.connect = TOLD.began;
  await go(sheet);
  out.typed = called(third.rec, "connect")[0];
  return out;
}

async function checked() {
  // Connected: when it was last checked and will be again, and each course with which of the user's courses it is.
  const { rec, connections } = await opened(TOLD.checked);
  rec.answers.check = TOLD.checked;
  await settle();
  const out = { card: shown(cardOf(connections)), atOpen: copy(rec.calls), canvas: shown(cardOf(connections, "Canvas")).buttons.map((one) => one[0]) };
  // The course no place names alike is asked about; the answer is the app's side's to keep.
  rec.answers.match = { ok: true, listing: TOLD.matched };
  await pick(cardOf(connections), "MATH 240", "Math for engineers");
  await settle();
  out.matched = { calls: called(rec, "match_course"), card: shown(cardOf(connections)) };
  await pick(cardOf(connections), "MATH 240", "\u0000own");
  await pick(cardOf(connections), "BIO 201", "\u0000own");
  out.own = called(rec, "match_course").slice(1);
  const before = rec.calls.length;
  // Check now is the user asking; pressed again while it reads, nothing more is asked.
  let release;
  rec.answers.check = () => new Promise((done) => { release = () => done(TOLD.matched); });
  press(cardOf(connections).node, "Check now");
  out.checking = shown(cardOf(connections)).buttons[0];
  cardOf(connections).node && buttons(cardOf(connections).node).find((one) => words(one) === "Checking…").run();
  release();
  await settle();
  out.checkNow = rec.calls.slice(before);
  // Paste a list instead opens the paste sheet, which says what adding a list would end.
  press(cardOf(connections).node, "Paste a list instead");
  const sheet = rec.dialogs[rec.dialogs.length - 1];
  const all = root(sheet.body);
  rec.answers.preview = TOLD.previewEnds;
  const box = find(all, (one) => one.tag === "textarea")[0];
  box.value = "x".repeat(TOLD.pastedChars);
  await box.on.input();
  await settle();
  out.paste = { title: sheet.title, note: quiet(all)[0][1], found: find(all, has("paste-found")).map((one) => one.kids.map(words))[0], call: called(rec, "paste_list")[0] };
  // Sign out asks first.
  rec.yes = false;
  await press(cardOf(connections).node, "Sign out");
  await settle();
  out.signOutNo = { asked: copy(rec.confirms[rec.confirms.length - 1]), calls: called(rec, "disconnect").length };
  rec.yes = true;
  rec.answers.disconnect = TOLD.before;
  await press(cardOf(connections).node, "Sign out");
  await settle();
  out.signOut = { calls: called(rec, "disconnect"), card: shown(cardOf(connections)) };
  return out;
}

async function fresh() {
  // What a place listed for the first time since yesterday is said first on Home and marked on its row.
  clock = Date.parse(TOLD.newerAt) + 60000;
  const { rec, connections } = await opened(TOLD.newer);
  rec.answers.check = TOLD.newer;
  await settle();
  const out = { home: panelOf(connections.duePanel(), connections), course: panelOf(connections.duePanel({ name: "Math for engineers", source: "canvas" }), connections) };
  rec.answers.mark = { ok: true, listing: TOLD.ticked };
  const row = find(root([connections.duePanel()]), has("due-row")).find((one) => words(find(one, has("due-title"))[0].kids[0]) === "Problem set 12");
  press(row, "Open");
  out.opened = called(rec, "open_link");
  await buttons(row).find(has("due-tick")).run();
  await settle();
  out.ticked = { calls: called(rec, "mark_done"), row: rowOf(panelOf(connections.duePanel(), connections), "Problem set 12") };
  out.count = words(connections.dueCount());
  // Two days on it is no longer news, with nothing read again.
  clock += 2 * 86400000;
  const newTags = (panel) => panel.rows.flatMap((one) => one.tags.filter((tag) => tag[0].split(" ").includes("new")));
  out.later = { summary: panelOf(connections.duePanel(), connections).summary, tags: newTags(panelOf(connections.duePanel(), connections)) };
  // Before anything new was posted, nothing is called new.
  clock = NOW + 60000;
  const quietHome = await opened(TOLD.matched);
  out.nothingNew = { summary: panelOf(quietHome.connections.duePanel(), quietHome.connections).summary, tags: newTags(panelOf(quietHome.connections.duePanel(), quietHome.connections)) };
  const { due } = quietHome;
  const at = Date.parse(TOLD.now);
  out.seen = { today: due.seen(TOLD.now, at + 3600000), yesterday: due.seen(new Date(at - 86400000).toISOString(), at), never: due.seen("", at),
    isNew: [due.isNew({ first: TOLD.now, state: "not_handed_in" }, at), due.isNew({ first: TOLD.now, state: "handed_in" }, at), due.isNew({ first: TOLD.now, ticked: true, state: "" }, at),
      due.isNew({ first: "", state: "" }, at), due.isNew({ first: "nonsense" }, at), due.isNew({ first: new Date(at - 3 * 86400000).toISOString() }, at), due.isNew({ first: TOLD.now, kind: "event" }, at),
      due.isNew({ first: new Date(at - 86400000).toISOString(), state: "not_handed_in" }, at)],
    news: [due.news([{ first: TOLD.now, title: "A", source: "gradescope" }, { first: TOLD.now, title: "B", source: "canvas", also: ["Gradescope"] }, { first: TOLD.now, title: "C", source: "gradescope" },
      { first: TOLD.now, title: "D", source: "gradescope" }, { first: TOLD.now, title: "E", source: "gradescope" }, { first: TOLD.now, title: "F", source: "elsewhere" }, { title: "G", source: "gradescope" }], at, { gradescope: "Gradescope" })] };
  return out;
}

async function troubled() {
  // Signed out, turned away, a course unread, and a sign-in that came to nothing: each said as what it is, with what to do.
  clock = Date.parse(TOLD.outAt) + 60000;
  const out = {};
  {
    const { rec, connections } = await opened(TOLD.out);
    rec.answers.check = TOLD.out;
    await settle();
    out.out = { card: shown(cardOf(connections)), home: panelOf(connections.duePanel(), connections), atOpen: copy(rec.calls) };
    rec.answers.signIn = TOLD.signingAgain;
    await press(root([connections.duePanel()]), "Sign in again");
    await settle();
    out.out.fromHome = { calls: called(rec, "sign_in_place"), toast: rec.toasts[rec.toasts.length - 1], card: shown(cardOf(connections)) };
    connections.heard(copy(TOLD.back));
    out.out.back = { toast: rec.toasts[rec.toasts.length - 1], status: cardOf(connections).status, troubles: panelOf(connections.duePanel(), connections).troubles };
  }
  {
    const { rec, connections } = await opened(TOLD.out);
    rec.answers.signIn = { ok: false, why: "There is no window to sign in to Gradescope in here." };
    await press(cardOf(connections).node, "Sign in again");
    await settle();
    out.noWindow = rec.toasts[rec.toasts.length - 1];
  }
  {
    const { rec, connections } = await opened(TOLD.stopped);
    rec.answers.check = TOLD.stopped;
    await settle();
    out.stopped = { card: shown(cardOf(connections)), home: panelOf(connections.duePanel(), connections).troubles, atOpen: copy(rec.calls) };
    // From Home's own line, and from the card: each is the user asking.
    await press(root([connections.duePanel()]), "Check now");
    await settle();
    out.stopped.fromHome = called(rec, "check_connections").slice(-1)[0];
    rec.answers.check = TOLD.back;
    await press(cardOf(connections).node, "Check now");
    await settle();
    out.stopped.asked = called(rec, "check_connections").slice(-1)[0];
    out.stopped.after = cardOf(connections).status;
  }
  {
    const { connections } = await opened(TOLD.unread);
    out.unread = shown(cardOf(connections)).lists.map((one) => [one.name, one.said]);
  }
  {
    const { connections } = await opened(TOLD.failed);
    out.failed = shown(cardOf(connections));
  }
  {
    // Connected by a pasted list: the other way is still offered under it, with what it does. It was pasted at the
    // engine's own moment, so it is drawn then: drawn hours later, "pasted 18:00" was "pasted yesterday 18:00" on a
    // computer whose day had turned by then, and this held only in some time zones.
    clock = NOW + 60000;
    const { rec, connections } = await opened(TOLD.pasted);
    out.pasted = { card: shown(cardOf(connections)) };
    press(cardOf(connections).node, "Sign in to Gradescope");
    out.pasted.sheet = rec.dialogs[rec.dialogs.length - 1].title;
    out.pasted.takes = sheetOf(rec.dialogs[rec.dialogs.length - 1]).quiet;
    connections.heard(copy(TOLD.pastedWaiting));
    out.pasted.waiting = shown(cardOf(connections));
    // The wait given up on (the window closed, or Stop waiting): the pasted list is what is connected, as before, and nothing is said to have connected.
    connections.heard(copy(TOLD.pasted));
    out.pasted.gaveUp = copy(rec.toasts);
    // And when the sign-in came through instead, it is said once.
    connections.heard(copy(TOLD.pastedWaiting));
    connections.heard(copy(TOLD.checked));
    out.pasted.signedIn = copy(rec.toasts);
  }
  return out;
}

(async () => {
  const out = { offered: await offered(), checked: await checked(), fresh: await fresh(), troubled: await troubled() };
  process.stdout.write(JSON.stringify(out));
})().catch((error) => { process.stderr.write(String(error && error.stack || error)); process.exit(1); });
