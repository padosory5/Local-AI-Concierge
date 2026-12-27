"use strict";

// Plays what is due (due.js) and the Connections page (connections.js) with no page, and
// prints what they worked out and drew as JSON for tests/test_workspace_due.py.
// The listings a page is told are the real ones: test_workspace_due.py makes them with the
// engine's own Connections in a practice run and hands their file over as the argument.
// Every moment here is built from this computer's own clock, so the sums come out the same
// in any time zone.
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const WEB = process.env.NOIR_WEB || path.join(__dirname, "..", "concierge", "ui", "workspace", "web");
const read = (name) => new vm.Script(fs.readFileSync(path.join(WEB, name), "utf8"), { filename: name });
const DUE = read("due.js"), PAGE = read("connections.js"), LECTURES = read("lectures.js"), SITES = read("sites.js"), RULES = read("rules.js", "handing.js");
const TOLD = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));

// Saturday 19 December 2026, ten past two in the afternoon.
const NOW = new Date(2026, 11, 19, 14, 10).getTime();
const AFTER_MIDNIGHT = new Date(2026, 11, 20, 0, 5).getTime();
let clock = NOW;
class Clock extends Date {
  constructor(...args) { if (args.length) super(...args); else super(clock); }
  static now() { return clock; }
}

const at = (month, day, hour, minute = 0, year = 2026) => new Date(year, month - 1, day, hour, minute).toISOString().replace(".000Z", "Z");
const thing = (title, due, state = "", more = {}) => ({ id: `canvas:${title}`, source: "canvas", title, course: "", due, day: !due.includes("T"), kind: "assignment", link: "", state, ...more });
const ITEMS = [
  thing("Final project", at(12, 27, 12), "not_handed_in", { course: "BIO 201" }),
  thing("Lab report 3", at(12, 17, 23, 59), "missing", { course: "BIO 201", link: "https://canvas.school.test/courses/1/assignments/1" }),
  thing("Old essay", at(12, 10, 9), "not_handed_in", { course: "ENGL 110" }),
  thing("Morning quiz", at(12, 19, 9), "handed_in", { course: "MATH 240" }),
  thing("Morning lecture", at(12, 19, 10), "", { kind: "event" }),
  thing("Problem set 9", at(12, 19, 23, 59), "not_handed_in", { course: "MATH 240", link: "https://canvas.school.test/courses/2/assignments/2" }),
  thing("Missed this morning", at(12, 19, 8), "missing"),
  thing("Reading response", at(12, 21, 17), "handed_in", { course: "ENGL 110" }),
  thing("Quiz 6", at(12, 20, 14), "not_handed_in", { course: "BIO 201" }),
  thing("Lab safety day", "2026-12-22", "", { kind: "event" }),
  thing("Essay draft", at(12, 26, 23, 59), "not_handed_in", { course: "ENGL 110" }),
  thing("Field trip form", at(12, 23, 12), "excused"),
  thing("Bring calculator", "2026-12-24", "done", { kind: "note" }),
  thing("Classes start", "2027-01-04", "", { kind: "event" }),
  thing("Yesterday's review session", at(12, 18, 15), "", { kind: "event" }),
  thing("Handed in yesterday", "2026-12-18", "handed_in"),
  thing("Open house today", "2026-12-19", "", { kind: "event" }),
  thing("No date that can be read", "some day soon"),
  null,
];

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
const press = (node, label) => buttons(node).find((one) => words(one) === label).run();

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
    // The form's main button is found again when another way in is chosen, and given that way's word: what it then says is what is read here.
    dialog: (asked) => { rec.dialogs.push(asked); return { close() {}, pane: { querySelector: (what) => (what === ".dialog-foot .btn.primary" ? { set textContent(label) { asked.actions.find((action) => action.kind === "primary").label = label; } } : null) } }; },
    confirm: async (asked) => { rec.confirms.push(asked); return rec.yes; },
    toast: (text) => rec.toasts.push(text),
    count: (n, one, many) => `${n} ${n === 1 ? one : many}`,
  };
}

// ------------------------------------------------------------ what was drawn, as plain facts

const facts = (node) => find(node, has("fact")).map((fact) => fact.kids.map(words));
const quiet = (node) => find(node, (one) => has("part-quiet")(one) && !one.hidden).map((one) => [one.cls, words(one)]);
const pressed = (node) => buttons(node).map((one) => [words(one), one.disabled ? "off" : "on"]);

function pageOf(nodes) {
  const all = root(nodes);
  return {
    title: words(find(all, (one) => one.tag === "h1")[0]),
    notices: find(all, (one) => has("notice")(one) || has("empty")(one)).map(words),
    cards: find(all, has("conn")).map((card) => ({
      name: words(find(card, (one) => one.tag === "h2")[0]), status: find(card, has("status")).map((one) => [one.cls, words(one)])[0],
      facts: facts(card), quiet: quiet(card), buttons: pressed(card) })),
  };
}

function formOf(asked) {
  const all = root(asked.body);
  const picker = find(all, (one) => one.tag === "choices")[0];
  return {
    title: asked.title, ways: picker ? picker.options : null, way: picker ? picker.value : "",
    fields: find(all, (one) => one.tag === "field").map((field) => ({ label: field.label, hint: field.hint, type: field.control.type, value: field.control.value,
      placeholder: field.control.placeholder, autocomplete: field.control.autocomplete || "" })),
    facts: facts(all), quiet: quiet(all), actions: asked.actions.map((action) => [action.label, action.kind || ""]),
  };
}
const type = (asked, label, text) => { find(root(asked.body), (one) => one.tag === "field").find((field) => field.label === label).control.value = text; };
const choose = (asked, way) => { const picker = find(root(asked.body), (one) => one.tag === "choices")[0]; picker.value = way; picker.onChange(way); };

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
  const out = { cls: panel.cls, title: words(find(panel, (one) => one.tag === "h2")[0]), badge: find(panel, has("badge")).map(words)[0] || "", source: words(find(panel, has("due-source"))[0]),
    groups: [], notes: quiet(panel), empty: find(panel, has("empty")).map(words), more: find(panel, has("due-more")).map(words)[0] || "", refresh: find(panel, has("icon-btn")).map((one) => [one.title, one.disabled ? "off" : "on"]) };
  // The week in code's words is Home's own headline now (connections.week): its first line, and the sentence under it. A course's
  // panel has none.
  const week = from && !out.title.startsWith("Due in ") ? from.week() : null;
  out.summary = week ? [week.head, week.text] : null;
  out.offers = find(panel, has("due-offer")).map((one) => ({ text: words(find(one, has("due-what"))[0]), buttons: buttons(one).map(words) }));
  out.hidden = find(panel, has("due-hidden")).map((one) => [words(one.kids[0]), buttons(one).map(words)]);
  out.folds = [];
  for (const kid of panel.kids) {
    if (!(kid instanceof Fake)) continue;
    if (has("due-group")(kid)) out.groups.push({ label: words(kid), rows: [], fold: "" });
    if (has("due-events")(kid)) { out.groups[out.groups.length - 1].fold = words(kid); out.folds.push(words(kid)); }
    if (has("due-row")(kid)) {
      const title = find(kid, has("due-title"))[0];
      const tick = buttons(kid).find(has("due-tick"));
      const tags = tagsOf(kid);
      out.groups[out.groups.length - 1].rows.push({ title: words(title.kids[0]), tag: tags.find((one) => !has("from")(one)) ? [tags.find((one) => !has("from")(one)).cls, words(tags.find((one) => !has("from")(one)))] : null,
        from: tags.filter(has("from")).map(words)[0] || "", sub: words(find(kid, has("due-sub"))[0]), done: has("done")(kid),
        tick: tick ? tick["@aria-pressed"] : null, buttons: buttons(kid).filter((one) => !has("due-tick")(one)).map(words) });
    }
  }
  return out;
}
const countOf = (node) => (node ? { cls: node.cls, words: words(node), title: node.title } : null);

// ------------------------------------------------------------ a window

const settle = async () => { for (let turn = 0; turn < 5; turn += 1) await new Promise((done) => setImmediate(done)); };
const copy = (value) => JSON.parse(JSON.stringify(value));
const withItems = (listing, items = ITEMS.filter(Boolean)) => { const next = copy(listing); next.due.items = items; return next; };

function open(first, inApp = true, spaces = []) {
  const rec = { calls: [], toasts: [], dialogs: [], confirms: [], went: [], renders: 0, yes: true, answers: {}, held: null };
  const answer = (name) => (typeof rec.answers[name] === "function" ? rec.answers[name]() : rec.answers[name]);
  const api = !inApp ? null : {
    connections: async () => { rec.calls.push(["connections"]); return copy(first); },
    check_connections: async () => { rec.calls.push(["check_connections"]); return answer("check"); },
    connect: async (key, way, values) => { rec.calls.push(["connect", key, way, copy(values)]); return answer("connect"); },
    disconnect: async (key) => { rec.calls.push(["disconnect", key]); return answer("disconnect"); },
    open_link: (link) => { rec.calls.push(["open_link", link]); },
    mark_done: async (ident, done) => { rec.calls.push(["mark_done", ident, done]); return answer("mark"); },
    choose_series: async (source, course, title, choice) => { rec.calls.push(["choose_series", source, course, title, choice]); return answer("series"); },
    paste_list: async (key, course, text, of, keep) => { rec.calls.push(["paste_list", key, course, text.length, of, keep]); return answer(keep ? "keep" : "preview"); },
    remove_list: async (key, course) => { rec.calls.push(["remove_list", key, course]); return answer("remove"); },
  };
  // The store here has nothing but the way to the app's side: were the page to keep anything of a connection in the workspace, it would fail.
  // What the agents run on is drawn under the same page by models.js, which is played by workspace_models.js: here it draws nothing.
  // The store's own rule for a course's Space, as store.js has it (workspace_school.js plays store.js itself): one course whichever place lists it.
  const courseKey = (name) => String(name || "").normalize("NFC").toLowerCase().split(/\s+/).join("");
  const spaceFor = (source, name) => { const all = spaces.filter((one) => courseKey(one.course.name) === courseKey(name)); return all.find((one) => !one.course.source || !source || one.course.source === source) || all[0] || null; };
  const window = { noir: { store: { api: () => api, inApp: () => Boolean(api), courseKey, spaceFor, draftsOf: () => [], isReady: () => false }, courses: { line: () => null, startOn() {} }, kit: kit(rec), app: { render() { rec.renders += 1; }, go: (to) => rec.went.push(to) }, models: { cards: () => [], ensure() {} } } };
  const context = vm.createContext({ window, Date: Clock, console });
  DUE.runInContext(context);
  PAGE.runInContext(context);
  RULES.runInContext(context);
  LECTURES.runInContext(context); SITES.runInContext(context);
  return { rec, due: window.noir.due, connections: window.noir.connections };
}

// ------------------------------------------------------------ the sums

function sums() {
  const { due } = open(TOLD.before);
  const names = (items) => items.map((item) => item.title);
  const sum = (now) => { const all = due.groups(ITEMS, now); return { overdue: names(all.overdue), today: names(all.today), week: names(all.week), later: names(all.later), todo: all.todo }; };
  const say = (now) => { const all = due.groups(ITEMS, now); return Object.fromEntries([...all.overdue, ...all.today, ...all.week, ...all.later].map((item) => [item.title, [due.when(item, now), due.tag(item, now)]])); };
  return {
    now: sum(NOW), said: say(NOW), afterMidnight: sum(AFTER_MIDNIGHT), saidAfterMidnight: say(AFTER_MIDNIGHT),
    nothing: [due.groups([], NOW), due.groups(null, NOW)].map((all) => [all.overdue.length + all.today.length + all.week.length + all.later.length, all.todo]),
    read: { today: due.at(at(12, 19, 13, 5), NOW), yesterday: due.at(at(12, 18, 22), NOW), earlier: due.at(at(12, 15, 9, 30), NOW), never: due.at("", NOW), nonsense: due.at("when?", NOW) },
    week: due.WEEK_DAYS,
  };
}

// ------------------------------------------------------------ the page

async function nothingConnected() {
  const { rec, connections } = open(TOLD.before);
  const first = pageOf(connections.page());  // before the app's side has answered
  const [panel, count] = [connections.duePanel(), connections.dueCount()];
  await settle();
  return { first, page: pageOf(connections.page()), panel: panelOf(panel, connections), count: countOf(count), later: [panelOf(connections.duePanel(), connections), countOf(connections.dueCount())], calls: rec.calls, renders: rec.renders };
}

async function connecting() {
  const { rec, connections } = open(TOLD.before);
  connections.page();
  await settle();
  press(root(connections.page()), "Connect Canvas");
  const asked = rec.dialogs[0];
  // As it opens: on the place's first way in, the one that asks least of the user. That way says something of itself first, on a
  // sheet of its own, so the form asks nothing for it. The way with a key to type is chosen here.
  const out = { first: formOf(asked) };
  choose(asked, "token");
  out.form = formOf(asked);
  // Refused: the reason is said in the form, which stays, and nothing is taken.
  type(asked, "Your school's Canvas address", "canvas.school.test");
  type(asked, "Access token", "made-up-token-7391");
  rec.answers.connect = { ok: false, why: "Canvas didn't accept that token." };
  out.refused = { closes: (await asked.actions[1].run()) !== false, form: formOf(asked), toasts: [...rec.toasts], page: pageOf(connections.page()).cards[0].status };
  // The other way in: its own fields, and nothing typed for the first way goes with it.
  choose(asked, "feed");
  out.feedForm = formOf(asked);
  choose(asked, "token");
  out.backForm = formOf(asked);
  type(asked, "Your school's Canvas address", "canvas.school.test");
  type(asked, "Access token", "made-up-token-7391");
  rec.answers.connect = { ok: true, found: "3 courses", listing: withItems(TOLD.token) };
  const before = rec.renders;
  out.accepted = { closes: (await asked.actions[1].run()) !== false, toasts: [...rec.toasts], drewAgain: rec.renders > before };
  out.calls = rec.calls;
  out.page = pageOf(connections.page());
  out.panel = panelOf(connections.duePanel(), connections);
  out.count = countOf(connections.dueCount());
  for (const fold of buttons(root([connections.duePanel()])).filter(has("due-events"))) fold.run();
  out.unfolded = panelOf(connections.duePanel(), connections);
  for (const fold of buttons(root([connections.duePanel()])).filter(has("due-events"))) fold.run();  // folded again, as it was
  // Changing it: what is not a secret is filled in, a secret never is.
  press(root(connections.page()), "Change");
  out.change = formOf(rec.dialogs[1]);
  // Everything the page holds or drew, searched for the secret that was typed.
  out.secretSeen = JSON.stringify([connections.told(), out.page, out.panel, out.change, rec.toasts]).includes("made-up-token-7391");
  return out;
}

async function reopened() {
  // A window opened with something connected: what was kept is shown at once, and the places are read again behind it.
  const { rec, connections } = open(withItems(TOLD.token));
  let finish = null;
  rec.answers.check = () => new Promise((done) => { finish = done; });
  connections.page();
  await settle();
  const out = { calls: copy(rec.calls), reading: { card: pageOf(connections.page()).cards[0].buttons, panel: panelOf(connections.duePanel(), connections) } };
  press(root(connections.page()), "Reading…");  // pressed while it reads: not asked twice
  press(root([connections.duePanel()]), "");
  await settle();
  out.askedOnce = rec.calls.filter((call) => call[0] === "check_connections").length;
  const failed = withItems(TOLD.token);
  failed.connections[0].state.error = failed.due.sources[0].error = "Your school's Canvas is having trouble right now.";
  finish(failed);
  await settle();
  out.failed = { card: pageOf(connections.page()).cards[0], panel: panelOf(connections.duePanel(), connections) };
  // Later rows unfold and fold; a row's Open goes to the app's side with its own link.
  const panel = root([connections.duePanel()]);
  press(panel, "and 2 more after that");
  out.unfolded = panelOf(connections.duePanel(), connections);
  press(root([connections.duePanel()]), "Show less");
  out.folded = panelOf(connections.duePanel(), connections).more;
  buttons(panel).filter((one) => words(one) === "Open").forEach((one) => one.run());
  out.opened = rec.calls.filter((call) => call[0] === "open_link");
  connections.dueCount().run();
  out.went = rec.went;
  // After midnight nothing new is read, and what was due last night is overdue the next time anything is drawn.
  clock = AFTER_MIDNIGHT;
  out.afterMidnight = { panel: panelOf(connections.duePanel(), connections), count: countOf(connections.dueCount()) };
  clock = NOW;
  // Read again by hand, and it comes back whole.
  rec.answers.check = withItems(TOLD.token, ITEMS.filter(Boolean).slice(0, 1));
  press(root(connections.page()), "Read again");
  await settle();
  out.readAgain = { panel: panelOf(connections.duePanel(), connections), count: countOf(connections.dueCount()) };
  // What the app's side says by itself, hours later, is drawn; anything that is no listing is passed over.
  const renders = rec.renders;
  connections.heard(withItems(TOLD.feed));
  connections.heard(null);
  connections.heard({ connections: "none" });
  out.heard = { page: pageOf(connections.page()).cards[0], panel: panelOf(connections.duePanel(), connections), drewAgain: rec.renders - renders };
  // Disconnecting asks first. A no changes nothing; a yes goes to the app's side.
  rec.yes = false;
  await press(root(connections.page()), "Disconnect");
  out.keptOnNo = rec.calls.filter((call) => call[0] === "disconnect").length;
  rec.yes = true;
  rec.answers.disconnect = copy(TOLD.before);
  await press(root(connections.page()), "Disconnect");
  out.disconnect = { asked: rec.confirms, calls: rec.calls.filter((call) => call[0] === "disconnect"), page: pageOf(connections.page()).cards[0], panel: panelOf(connections.duePanel(), connections), count: countOf(connections.dueCount()) };
  return out;
}

async function nothingDue() {
  // Nothing due at all, and a window that is not the app.
  const { connections } = open(withItems(TOLD.token, []));
  connections.page();
  await settle();
  const outside = open(TOLD.before, false);
  return { empty: panelOf(connections.duePanel(), connections), count: countOf(connections.dueCount()), outside: { page: pageOf(outside.connections.page()), panel: panelOf(outside.connections.duePanel(), outside.connections), count: countOf(outside.connections.dueCount()) } };
}

async function openFold(connections, label) {
  const fold = buttons(root([connections.duePanel()])).find((one) => words(one) === label);
  fold.run();
}

async function stepFive() {
  // What the engine put together, drawn: the week's summary, a class that repeats offered for hiding, a list pasted for a
  // course another place names, one thing both list shown once, one listed by both on different days shown twice, and a tick.
  const { rec, connections } = open(TOLD.calendar);
  connections.page();
  await settle();
  const out = { home: panelOf(connections.duePanel(), connections), course: panelOf(connections.duePanel({ name: "BIO 201", source: "canvas" }), connections) };
  await openFold(connections, out.home.groups.find((one) => one.fold).fold);
  out.unfolded = panelOf(connections.duePanel(), connections);
  // Hide the series: asked of the app's side, and the listing it hands back is drawn.
  rec.answers.series = { ok: true, listing: copy(TOLD.hidden) };
  await press(root([connections.duePanel()]), "Hide it from Home");
  await settle();
  out.hid = { calls: rec.calls.filter((call) => call[0] === "choose_series"), home: panelOf(connections.duePanel(), connections), course: panelOf(connections.duePanel({ name: "BIO 201", source: "canvas" }), connections) };
  rec.answers.series = { ok: true, listing: copy(TOLD.shown) };
  await press(root([connections.duePanel()]), "Show again");
  await settle();
  out.shownAgain = { call: rec.calls.filter((call) => call[0] === "choose_series").slice(-1)[0], home: panelOf(connections.duePanel(), connections) };
  // The paste sheet, from the place's own card.
  const page = root(connections.page());
  out.card = pageOf(connections.page()).cards.find((card) => card.buttons.some(([label]) => label.startsWith("Paste")));
  press(page, out.card.buttons.find(([label]) => label.startsWith("Paste"))[0]);
  const asked = rec.dialogs[rec.dialogs.length - 1];
  const all = root(asked.body);
  const picker = find(all, (one) => one.tag === "select")[0], named = find(all, (one) => one.tag === "input")[0], box = find(all, (one) => one.tag === "textarea")[0];
  out.sheet = { title: asked.title, quiet: quiet(all), options: picker.options, value: picker.value, namedHidden: named.hidden, actions: asked.actions.map((one) => one.label),
    fields: find(all, (one) => one.tag === "field").map((one) => one.label), placeholder: box.placeholder };
  // Nothing pasted yet: nothing asked.
  out.sheet.askedEmpty = rec.calls.filter((call) => call[0] === "paste_list").length;
  // An answer to an earlier paste that comes back after a later one's is passed over.
  let release;
  rec.answers.preview = () => new Promise((done) => { release = () => done({ ok: true, found: 9, items: [], matched: [], differ: [], left: [], unread: 0 }); });
  box.value = "x";
  const late = box.on.input();
  rec.answers.preview = copy(TOLD.preview);
  box.value = "x".repeat(TOLD.pastedChars);
  await box.on.input();
  release();
  await late;
  out.sheet.read = find(root(asked.body), has("paste-found"))[0].kids.map(words);
  // Another course: its name is asked for, and nothing goes to the app's side without one.
  picker.value = picker.options[picker.options.length - 1][0];
  await picker.on.change();
  out.sheet.another = { namedHidden: named.hidden, read: find(root(asked.body), has("paste-found"))[0].kids.map(words) };
  picker.value = "BIO 201";
  await picker.on.change();
  rec.answers.keep = { ok: false, why: "Paste the course's list first." };
  out.sheet.refused = { closes: (await asked.actions[1].run()) !== false, why: quiet(root(asked.body)).filter(([cls]) => cls.includes("bad")) };
  rec.answers.keep = { ...copy(TOLD.preview), listing: copy(TOLD.pasted) };
  out.sheet.kept = { closes: (await asked.actions[1].run()) !== false, toasts: rec.toasts.slice(-1) };
  out.sheet.calls = rec.calls.filter((call) => call[0] === "paste_list");
  out.pasted = { home: panelOf(connections.duePanel(), connections), card: pageOf(connections.page()).cards.find((card) => card.name === out.card.name),
    course: panelOf(connections.duePanel({ name: "BIO 201", source: "canvas" }), connections) };
  // A tick: asked of the app's side, and drawn from what it hands back.
  rec.answers.mark = { ok: true, listing: copy(TOLD.ticked) };
  const tickable = buttons(root([connections.duePanel()])).filter(has("due-tick"));
  out.ticks = tickable.length;
  await tickable[0].run();
  await settle();
  out.ticked = { calls: rec.calls.filter((call) => call[0] === "mark_done"), home: panelOf(connections.duePanel(), connections) };
  // Two rows of one name the places date differently: each says where it is from, and where else it is.
  {
    const two = open(TOLD.twins);
    two.connections.page();
    await settle();
    out.twins = panelOf(two.connections.duePanel(), two.connections).groups.flatMap((group) => group.rows).filter((one) => one.title === "Quiz 6");
  }
  // Removing a list asks first.
  rec.yes = false;
  await press(root(connections.page()), "Remove");
  out.removeOnNo = rec.calls.filter((call) => call[0] === "remove_list").length;
  rec.yes = true;
  rec.answers.remove = copy(TOLD.calendar);
  await press(root(connections.page()), "Remove");
  out.removed = { asked: rec.confirms.slice(-1)[0], calls: rec.calls.filter((call) => call[0] === "remove_list"), card: pageOf(connections.page()).cards.find((card) => card.name === out.card.name) };
  return out;
}

async function reviewed() {
  // What the review of step 5 found, played: each failed before it was put right.
  const out = {};
  // Paste again opens on that list's own course, a course no other place names included.
  {
    const { rec, connections } = open(TOLD.two);
    connections.page();
    await settle();
    const again = (course) => {
      const card = root(connections.page());
      const line = find(card, has("conn-list")).find((one) => words(one.kids[0]) === course);
      buttons(line).find((one) => words(one) === "Paste again").run();
      const all = root(rec.dialogs[rec.dialogs.length - 1].body);
      const picker = find(all, (one) => one.tag === "select")[0], named = find(all, (one) => one.tag === "input")[0];
      return { value: picker.value === picker.options[picker.options.length - 1][0] ? "Another course" : picker.value, named: named.value, namedHidden: named.hidden };
    };
    out.pasteAgain = { known: again("MATH 240"), another: again("CHEM 101") };
    // Another course, played to the end: the name typed is the course, and no other place's.
    const asked = rec.dialogs[rec.dialogs.length - 1];
    const all = root(asked.body);
    find(all, (one) => one.tag === "input")[0].value = "  CHEM 101 ";
    find(all, (one) => one.tag === "textarea")[0].value = "Stoich worksheet\tDec 22 at 5:00PM";
    rec.answers.keep = { ...copy(TOLD.preview), listing: copy(TOLD.two) };
    await asked.actions[1].run();
    out.pasteAgain.kept = rec.calls.filter((call) => call[0] === "paste_list").slice(-1)[0];
    // A course's own panel says only what its own places can and can't tell.
    out.chem = panelOf(connections.duePanel({ name: "CHEM 101", source: "gradescope" }), connections);
    out.bio = panelOf(connections.duePanel({ name: "BIO 201", source: "canvas" }), connections);
    // A pasted Gradescope row the paste called not handed in, ticked: still has its box, and pressing it takes the tick off.
    rec.answers.mark = { ok: true, listing: copy(TOLD.two) };
    const panel = root([connections.duePanel()]);
    const ticked = find(panel, has("due-row")).find((one) => words(find(one, has("due-title"))[0].kids[0]) === "Titration lab");
    const box = buttons(ticked).find(has("due-tick"));
    out.untick = { box: box ? box["@aria-pressed"] : null };
    if (box) { await box.run(); await settle(); }
    out.untick.call = rec.calls.filter((call) => call[0] === "mark_done").slice(-1)[0];
  }
  // A class that repeats, offered: what is said of its course's Space is true, and Keep it keeps it.
  for (const [name, spaces] of [["noSpace", []], ["space", [{ id: "s1", name: "BIO 201", course: { name: "BIO 201", source: "canvas" } }]]]) {
    const { rec, connections } = open(TOLD.calendar, true, spaces);
    connections.page();
    await settle();
    out[name] = panelOf(connections.duePanel(), connections).offers;
    if (name === "noSpace") {
      rec.answers.series = { ok: true, listing: copy(TOLD.calendar) };
      await press(root([connections.duePanel()]), "Keep it");
      out.keepIt = rec.calls.filter((call) => call[0] === "choose_series");
    }
  }
  // Only a pasted list, everything on it past and handed in: the empty line says so, not that nothing was read.
  {
    const { connections } = open(TOLD.pastedOnly);
    connections.page();
    await settle();
    out.pastedOnly = panelOf(connections.duePanel(), connections);
  }
  // What a paste was read as, with several already listed, some too long past to list, and more lines with no date than are named.
  {
    const { rec, connections } = open(TOLD.two);
    connections.page();
    await settle();
    press(root(connections.page()), "Paste a course's list");
    const asked = rec.dialogs[rec.dialogs.length - 1];
    const box = find(root(asked.body), (one) => one.tag === "textarea")[0];
    rec.answers.preview = { ok: true, found: 4, items: [], matched: [{ title: "Quiz 6", name: "Canvas" }, { title: "Quiz 7", name: "Canvas" }], differ: [],
      left: ["A", "B", "C", "D", "E"], unread: 7, old: 2, back: 14 };
    box.value = "x";
    await box.on.input();
    out.readOut = find(root(asked.body), has("paste-found"))[0].kids.map(words);
  }
  // The summary's sentences, one by one.
  {
    const { due } = open(TOLD.before);
    const one = [thing("Essay", at(12, 20, 17), "not_handed_in")];
    const whole = [thing("Essay", "2026-12-20", "")];
    const five = ["One", "Two", "Three", "Four", "Five"].map((title, n) => thing(title, at(12, 10 + n, 9), "missing"));
    const two = five.slice(0, 2);
    const passedToday = [thing("Morning task", at(12, 19, 9), ""), thing("Evening task", at(12, 19, 20), "")];
    const stale = [thing("Lab 2", at(12, 18, 17), "not_handed_in", { ticked: true, pasted: at(12, 10, 9) })];
    const events = [thing("Morning lecture", at(12, 19, 10), "", { kind: "event" }), thing("Afternoon lecture", at(12, 19, 15), "", { kind: "event" }), thing("Lab safety day", "2026-12-22", "", { kind: "event" })];
    out.summaries = { one: due.summary(one, NOW), whole: due.summary(whole, NOW), none: due.summary([], NOW), five: due.summary(five, NOW), two: due.summary(two, NOW),
      overdueOne: due.summary(five.slice(0, 1), NOW), passedToday: due.summary(passedToday, NOW), stale: due.summary(stale, NOW), events: due.summary(events, NOW) };
    out.staleGroups = { overdue: due.groups(stale, NOW).overdue.length, todo: due.groups(stale, NOW).todo };
    out.dated = { whole: due.dated({ due: "2026-12-22", day: true }), timed: due.dated({ due: at(12, 22, 17), day: false }) };
  }
  return out;
}

function quizzes() {
  // A quiz that is sat, apart from the exams: how it is counted, said and called (26 December 2026).
  const { due } = open(TOLD.before);
  const lectures = [20, 21, 22, 23].map((day) => thing(`Lecture 12/${day}`, at(12, day, 9), "", { sort: "quiz" }));
  const items = [...lectures, thing("Midterm 2", at(12, 25, 9), "", { sort: "exam" }), thing("Essay", at(12, 21, 17), "", { sort: "hand_in" })];
  const all = due.groups(items, NOW), week = due.summary(items, NOW);
  const called = (title, sort, more = {}) => due.tagOf({ title, sort, ...more });
  const part = (name, by = "syllabus", weight = "") => ({ part: { name, by, weight } });
  const syllabus = { place: "The Place", by: "syllabus", parts: [] }, site = { place: "The Place", by: "site", parts: [] };
  const by = (sort, how, words, more = {}) => due.countedAs({ sort, sort_by: { by: how, words }, ...more });
  return { head: week.head, text: week.text, counts: { toHand: all.toHand, exams: all.exams, quizzes: all.quizzes, others: all.others, todo: all.todo },
    onlyQuiz: due.summary(lectures.slice(0, 1), NOW).head, settled: due.summary([{ ...lectures[0], ticked: true }], NOW).head,
    words: [called("Lecture 12/20", "quiz"), called("Midterm 2", "exam"), called("Survey", "other"), called("Essay", "hand_in")],
    parts: [called("Lecture 12/20", "quiz", part("Lecture quizzes")), called("Quiz 6", "quiz", part("Quizzes")), called("Midterm 2", "exam", part("Midterms")), called("Midterm 2", "exam", part("Exams")), called("Essays", "hand_in", part("Essay 1"))],
    theirs: [called("Lecture 12/20", "quiz", { sorted: true }), called("Quiz 6", "quiz", { sorted: true }), called("Essay", "exam", { sorted: true }), called("Survey", "other", { sorted: true }), called("Essay", "hand_in", { sorted: true })],
    placed: [due.placed(part("Pretests", "syllabus", "5"), syllabus), due.placed(part("Homework", "site", "20"), site), due.placed(part("Pretests", "you", "5"), syllabus), due.placed(part("Pretests", "you"), syllabus), due.placed({ ungraded: true }, syllabus),
      due.placed({ unlisted: true }, syllabus), due.placed({ unlisted: true }, site), due.placed({}), due.placed({ sorted: true })],
    known: due.countedAs({ sort: "quiz", sort_by: { by: "part", words: "Lecture quizzes" }, ...part("Lecture quizzes") }),
    counted: [by("quiz", "part", "Lecture quizzes, 10% of the grade"), by("quiz", "says", "Quizzes are written in class."), by("exam", "part", "Quizzes, 45% of the grade"), by("hand_in", "part", "Pretests"),
      by("quiz", "part", "Quizzes", { sorted: true }), due.countedAs({ sort: "quiz" })],
    menus: [due.choices({ kind: "assignment" }), due.choices({ kind: "event" })] };
}

async function secondReview() {
  // What the second review of step 5 found, played: each failed before it was put right.
  const out = {};
  const sheetOf = (rec) => { const asked = rec.dialogs[rec.dialogs.length - 1]; const all = root(asked.body); return { asked, all, picker: find(all, (one) => one.tag === "select")[0], named: find(all, (one) => one.tag === "input")[0], box: find(all, (one) => one.tag === "textarea")[0] }; };
  // A new list opens on the first course with no list yet, and says whose list Add them would take the place of.
  {
    const { rec, connections } = open(TOLD.pasted);
    connections.page();
    await settle();
    press(root(connections.page()), "Paste a course's list");
    const { asked, picker, box } = sheetOf(rec);
    out.fresh = { value: picker.value };
    rec.answers.preview = copy(TOLD.replacing);
    box.value = "x";
    await box.on.input();
    out.fresh.read = find(root(asked.body), has("paste-found"))[0].kids.map(words);
  }
  // Pasted again under its own name, a list keeps the place it joined, though that place no longer names the course; under another, none.
  {
    const listing = copy(TOLD.two);
    listing.connections.find((one) => one.key === "gradescope").state.lists.find((one) => one.course === "CHEM 101").of = "canvas";
    const { rec, connections } = open(listing);
    connections.page();
    await settle();
    const line = find(root(connections.page()), has("conn-list")).find((one) => words(one.kids[0]) === "CHEM 101");
    buttons(line).find((one) => words(one) === "Paste again").run();
    const { asked, named, box } = sheetOf(rec);
    box.value = "Stoich worksheet\tDec 22 at 5:00PM";
    rec.answers.keep = { ...copy(TOLD.preview), listing: copy(TOLD.two) };
    await asked.actions[1].run();
    named.value = "CHEM 102";
    await asked.actions[1].run();
    out.keptOf = rec.calls.filter((call) => call[0] === "paste_list").map((call) => [call[2], call[4]]);
  }
  // A course's panel: a row both places list counts both; another place's trouble isn't its own; its own list's time, not the place's last.
  {
    const { connections } = open(TOLD.joined);
    connections.page();
    await settle();
    out.joined = panelOf(connections.duePanel({ name: "ENGL 110", source: "canvas" }), connections);
  }
  {
    const listing = copy(TOLD.two);
    listing.due.sources.find((one) => one.key === "canvas").error = "Your school's Canvas is having trouble right now.";
    const { connections } = open(listing);
    connections.page();
    await settle();
    out.troubled = { chem: panelOf(connections.duePanel({ name: "CHEM 101", source: "gradescope" }), connections).notes, math: panelOf(connections.duePanel({ name: "MATH 240", source: "canvas" }), connections).notes };
  }
  {
    const { connections } = open(TOLD.times);
    connections.page();
    await settle();
    out.times = { chem: panelOf(connections.duePanel({ name: "CHEM 101", source: "gradescope" }), connections).source, home: panelOf(connections.duePanel(), connections).source };
  }
  {
    const { connections } = open(TOLD.removed);
    connections.page();
    await settle();
    out.times.removed = panelOf(connections.duePanel(), connections).source;
  }
  // Once the place a list joined is disconnected, the paste sheet doesn't offer that place's course as its own.
  {
    const { rec, connections } = open(TOLD.gone);
    connections.page();
    await settle();
    press(root(connections.page()), "Paste a course's list");
    out.goneChoices = sheetOf(rec).picker.options.map((one) => one[1]);
  }
  // The empty line: a place that reads and was never read, beside a pasted list with nothing to come; and that place alone.
  {
    const listing = copy(TOLD.pastedOnly);
    listing.due.sources.unshift({ key: "canvas", name: "Canvas", way: "Calendar link", states: false, checked: "", error: "", pasted: false });
    const { connections } = open(listing);
    connections.page();
    await settle();
    out.neverRead = panelOf(connections.duePanel(), connections).empty;
    const alone = withItems(TOLD.feed, []);
    alone.due.sources[0].checked = "";
    const other = open(alone);
    other.connections.page();
    await settle();
    out.nothingRead = panelOf(other.connections.duePanel(), other.connections).empty;
  }
  // What a paste was read as, from the engine itself: one too long past, said with how far back is listed.
  {
    const { rec, connections } = open(TOLD.two);
    connections.page();
    await settle();
    press(root(connections.page()), "Paste a course's list");
    const { asked, box } = sheetOf(rec);
    rec.answers.preview = copy(TOLD.previewOld);
    box.value = "x";
    await box.on.input();
    out.oldRead = find(root(asked.body), has("paste-found"))[0].kids.map(words);
  }
  // The paste sheet offers each course once, however a list joined to it writes it.
  {
    const listing = copy(TOLD.pasted);
    for (const one of listing.due.items) if (one.source === "gradescope") one.course = "bio  201";
    const { rec, connections } = open(listing);
    connections.page();
    await settle();
    press(root(connections.page()), "Paste a course's list");
    out.choices = sheetOf(rec).picker.options.map((one) => one[1]);
  }
  // A course's Space from whichever place lists it, however each writes the course.
  {
    const { connections } = open(TOLD.pasted, true, [{ id: "s1", name: "Biology", course: { name: "bio  201", source: "gradescope" } }]);
    connections.page();
    await settle();
    out.spaced = panelOf(connections.duePanel(), connections).groups.flatMap((group) => group.rows).filter((one) => one.sub.startsWith("BIO 201")).map((one) => [one.title, one.buttons]);
  }
  return out;
}

(async () => {
  const out = { sums: sums(), nothingConnected: await nothingConnected(), connecting: await connecting(), reopened: await reopened(), quiet: await nothingDue(), stepFive: await stepFive(), reviewed: await reviewed(),
    secondReview: await secondReview(), quizzes: quizzes() };
  process.stdout.write(JSON.stringify(out));
})().catch((error) => { process.stderr.write(String(error && error.stack || error)); process.exit(1); });
