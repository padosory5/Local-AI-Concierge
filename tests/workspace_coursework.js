"use strict";

// Plays the workspace's own page scripts with no page through the Assignments page: what the connected places list,
// course by course, with what sort each thing is; Home's line for grades just posted; what was added for one thing and
// the questions asked about it; and a course's lectures kept up with at a place that hands them over. The app's side is a
// stand-in that writes nothing and remembers everything it was asked. The play (listings the engine's own Connections
// made at each point of a term, and the engine's real events for an answer and for a failure) is the JSON file named on
// the command line; what came of it is printed as JSON for tests/test_workspace_coursework.py. NOIR_WEB names another
// copy of the page's scripts to play.
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const WEB = process.env.NOIR_WEB || path.join(__dirname, "..", "concierge", "ui", "workspace", "web");
const read = (name) => new vm.Script(fs.readFileSync(path.join(WEB, name), "utf8"), { filename: name });
const DATA = ["store.js", "starter.js", "reading.js", "giving.js", "due.js"].map(read);
const PAGES = ["blocks.js", "review.js", "brief.js", "connections.js", "rules.js", "handing.js", "lectures.js", "sites.js", "writing.js", "courses.js", "asking.js", "skills.js", "forms.js", "coursework.js"].map(read);
const PLAY = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const FOLDER = "C:\\Users\\me\\Documents\\BIO 201";
const DAY = 24 * 3600 * 1000;
// The same moment with no course's lectures kept up with: a Space made then has only what the play puts in it.
const GRADED = JSON.parse(JSON.stringify(PLAY.graded));
GRADED.connections.forEach((one) => { if (one.state.follows) one.state.follows = []; });

// The engine's own moment, and a minute after it: what a page says of times is worked out from this clock alone.
let clock = Date.parse(PLAY.gradedAt) + 60000;
class Clock extends Date {
  constructor(...args) { if (args.length) super(...args); else super(clock); }
  static now() { return clock; }
}

// ------------------------------------------------------------ a page made of plain objects

class Fake {
  constructor(tag, cls, kids) {
    Object.assign(this, { tag, cls: cls || "", kids, dataset: {}, style: {}, attrs: {}, title: "", disabled: false, hidden: false, listeners: {}, value: "", scrollHeight: 40, checked: false, placeholder: "" });
    this.classList = { add: (name) => { this.cls += ` ${name}`; }, remove() {}, toggle() {}, contains: (name) => this.cls.split(" ").includes(name) };
  }
  get children() { return this.kids; }
  setAttribute(key, value) { this.attrs[key] = value; }
  addEventListener(type, run) { this.listeners[type] = run; }
  append(...more) { for (const kid of flat(more)) { if (kid instanceof Fake) kid.parent = this; this.kids.push(kid); } }
  replaceChildren(...more) { this.kids = flat(more); }
  remove() { if (this.parent) this.parent.kids = this.parent.kids.filter((kid) => kid !== this); }
  querySelectorAll(tag) { return find(this, (one) => one.tag === tag && one !== this); }
  focus() { this.focused = (this.focused || 0) + 1; }
  setSelectionRange() {}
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
const labels = (node) => buttons(node).filter((one) => words(one)).map((one) => `${words(one)}${one.disabled ? " (off)" : ""}${one.attrs["aria-pressed"] === "true" ? " (on)" : ""}`);
const said = (node, cls) => find(node, has(cls)).map(words);
const tick = (ms = 0) => new Promise((done) => setTimeout(done, ms));

function kit(rec) {
  const el = (tag, cls = "", ...kids) => new Fake(tag, cls, flat(kids));
  const plain = (tag) => () => new Fake(tag, "", []);
  const box = (tag) => (value = "", placeholder = "") => { const node = new Fake(tag, "", []); node.value = value; node.placeholder = placeholder; return node; };
  return {
    el, button: (cls, label, run, title = "") => { const node = new Fake("button", cls, flat([label])); node.run = run; node.title = title; return node; },
    icon: plain("icon"), glyph: plain("glyph"), avatar: plain("avatar"), resourceIcon: plain("icon"), since: plain("since"), status: (kind, key) => new Fake("span", `status ${key}`, [key]),
    seconds: (n) => `${n} s`, time: () => "a time", day: () => "a day", ago: () => "a while ago", count: (n, one, many) => `${n} ${n === 1 ? one : many}`,
    toast: (text) => rec.toasts.push(text), input: box("input"), textarea: box("textarea"),
    select: (options, value) => { const node = new Fake("select", "", []); node.options = options; node.value = value; return node; },
    field: (label, control, hint) => new Fake("label", "field", flat([new Fake("span", "field-label", [label]), control, hint ? new Fake("span", "field-hint", [hint]) : null])),
    choices: plain("choices"), confirm: async (asked) => { rec.confirms.push(asked.title); return rec.answer; }, menu: (anchor, items) => { rec.menus.push(items.filter(Boolean)); },
    dialog: (spec) => { rec.dialogs.push(spec); return { close() {}, pane: {} }; }, draggable: (node) => node, droppable: (node) => node, sync() {}, wear: () => ({}),
  };
}

// ------------------------------------------------------------ the workspace, and the app's side

async function open(listing, { text = "" } = {}) {
  const kept = { text, listing, briefs: [], files: [], described: {}, fetched: [], opened: [], links: [], connections: 0, checks: 0, marks: [], sorts: [], sortAnswer: null, groupsAsked: [], groups: PLAY.groups,
    follows: [], followAnswer: null, unfollows: [], unfollowAnswer: null, gathers: [], gatherAnswer: null, fetchAnswer: null, startRefuse: "" };
  const api = {
    load: async () => ({ text: kept.text, kept: true }), save: async (next) => { kept.text = next; return true; }, samples: async () => "C:/Noir/samples",
    runtime: async () => ({ connected: true, why: "", model: "the built-in model" }),
    start: async (brief) => { kept.briefs.push(brief); return kept.startRefuse ? { ok: false, why: kept.startRefuse } : { ok: true, way: "" }; }, answer() {}, stop() {},
    pick: async () => "", pick_files: async () => kept.files.shift() || [], describe: async (places) => places.map((place) => kept.described[place] || { kind: "file", name: place.split("\\").pop(), path: place }),
    fit: async (briefs) => briefs.map(() => ({ fit: "yes", way: "text", why: "", line: "It can do this.", needs: "" })),
    open_file: async (place) => { kept.opened.push(place); return true; }, open_link: async (place) => { kept.links.push(place); return true; },
    connections: async () => { kept.connections += 1; return kept.listing; }, check_connections: async () => { kept.checks += 1; return kept.listing; },
    mark_done: async (id, on) => { kept.marks.push([id, on]); return { ok: true, listing: kept.listing }; },
    sort_thing: async (id, sort) => { kept.sorts.push([id, sort]); return kept.sortAnswer || { ok: true, listing: kept.listing }; },
    place_groups: async (key) => { kept.groupsAsked.push(key); return kept.groups; },
    follow_course: async (key, course, picks) => { kept.follows.push([key, course, picks]); return kept.followAnswer; },
    unfollow_course: async (key, course) => { kept.unfollows.push([key, course]); return kept.unfollowAnswer; },
    gather_course: async (key, course) => { kept.gathers.push([key, course]); return kept.gatherAnswer; }, course_lectures: async () => PLAY.lectures, course_whole: async () => ({ ok: false }),
    material: async () => ({ ok: true, items: [] }),
    fetch_material: async (key, what) => { kept.fetched.push([key, what]); return kept.fetchAnswer; },
    skills: async () => ({ skills: PLAY.skills, where: "C:\\data\\skills" }),
  };
  const rec = { toasts: [], dialogs: [], confirms: [], menus: [], answer: true };
  const layer = new Fake("div", "layer", []);
  const window = { noir: {}, pywebview: { api }, addEventListener() {} };
  const context = vm.createContext({ window, crypto: globalThis.crypto, setTimeout, clearTimeout, setInterval() {}, console, URL, navigator: {}, requestAnimationFrame() {}, Date: Clock,
    document: { getElementById: () => layer, querySelector: () => null } });
  for (const script of DATA) script.runInContext(context);
  window.noir.kit = kit(rec);
  const went = [];
  let route = "";
  window.noir.app = { render() {}, go: (to) => { went.push(to); route = to; }, select() {}, selected: () => null, route: () => route, review() {} };
  window.noir.pages = { runs() {} };
  window.noir.models = { cards: () => [], ensure() {}, options: () => [], on: () => [] };
  for (const script of PAGES) script.runInContext(context);
  await window.noir.store.start();
  const { store, starter } = window.noir;
  starter.skipAll();
  window.noir.connections.duePanel();  // the first draw asks the app's side what is connected, once
  await tick(); await tick();
  const press = async (node, label, nth = 0) => {
    const one = buttons(node).filter((button) => words(button) === label)[nth];
    if (!one) throw new Error(`no button "${label}" among ${JSON.stringify(labels(node))}`);
    if (one.disabled) return "off";
    await one.run();
    await tick(); await tick();
    return "pressed";
  };
  const action = async (spec, label) => { const one = spec.actions.find((each) => each.label === label); if (!one) throw new Error(`no action ${label}`); const back = await one.run(); await tick(); await tick(); return back; };
  const hear = (next) => { kept.listing = next; window.noir.connections.heard(next); };
  const agents = { writer: starter.agentOf("writer"), analyst: starter.agentOf("analyst"), scout: starter.agentOf("scout") };
  return { window, ...window.noir, kept, rec, layer, went, home: starter.home().id, press, action, hear, agents };
}

const thing = (listing, title, course = "") => [...listing.due.items, ...listing.due.undated].find((one) => one.title === title && (!course || one.course === course));
// The Assignments list folds (25 December 2026): a course is a line that opens, and its things stand in groups of which only
// "To do" is open. These plays read the list as a user who opened everything would have it: each fold is pressed, by its own
// button. What is folded at first is read apart, with `folded`.
const unfold = (w) => { for (let n = 0; n < 500; n += 1) { const shut = find(w.coursework.page(), (one) => has("cw-fold")(one) && one.attrs["aria-expanded"] === "false")[0]; if (!shut) return; shut.run(); } };
const page = (w, folded = false) => { if (!folded) unfold(w); const drawn = w.coursework.page(); return { all: drawn, list: find(drawn, has("cw-list"))[0] || null, detail: find(drawn, has("cw-detail"))[0] || null }; };
// A row: its name, what sort of thing it is, the one thing at its right (when it is, or its score), the group it stands in,
// whether it wears the colour of what needs the user, whether its grade is news, and whether it is the one open.
const rowsOf = (list) => { let group = ""; return find(list, (one) => has("cw-group")(one) || has("cw-row")(one)).flatMap((one) => {
  if (has("cw-group")(one)) { group = said(one, "cw-group-name")[0]; return []; }
  return [{ title: words(find(one, has("cw-title"))[0]), tag: said(one, "sort")[0] || "", at: said(one, "cw-when")[0] || "", score: said(one, "cw-score")[0] || "", group,
    need: has("need")(one), fresh: find(one, has("cw-new")).length > 0, on: one.attrs["aria-pressed"] === "true" }]; }); };
// The list as it first stands: each course with whether it is open, its one line, and the groups under it with their counts and whether each is open.
const foldsOf = (list) => find(list, has("cw-course-head")).map((head) => { const body = list.kids[list.kids.indexOf(head) + 1]; const groups = body && has("cw-course-body")(body) ? find(body, has("cw-group")) : [];
  return { course: said(head, "cw-course")[0], open: find(head, has("cw-course-fold"))[0].attrs["aria-expanded"] === "true", says: said(head, "cw-course-says")[0] || "", need: find(head, (one) => has("cw-course-says")(one) && has("need")(one)).length > 0,
    groups: groups.map((one) => `${said(one, "cw-group-name")[0]} ${said(one, "cw-group-n")[0]}${one.attrs["aria-expanded"] === "true" ? " (open)" : ""}`), rows: body && has("cw-course-body")(body) ? said(body, "cw-title") : [] }; });
const choose = async (w, title) => { const row = find(page(w).list, has("cw-row")).find((one) => words(find(one, has("cw-title"))[0]) === title); if (!row) throw new Error(`no row ${title}`); await row.run(); await tick(); };
const headOf = (detail) => ({ title: words(find(detail, (one) => one.tag === "h2")[0]), sub: said(find(detail, has("cw-top"))[0], "due-sub")[0], sort: words(find(detail, has("cw-sort"))[0]), acts: labels(find(detail, has("cw-acts"))[0]) });
const heads = (detail) => find(detail, has("cw-head")).map((one) => words(one));
const quiet = (detail) => find(detail, (one) => one.tag === "p" && has("part-quiet")(one) && !has("cw-placed")(one)).map((one) => one.kids.filter((kid) => !(kid instanceof Fake && kid.tag === "button")).map(words).join(""));
// The week in code's words: Home's own headline says its first line and the sentence under it the rest (connections.week).
const weekOf = (w) => { const said = w.connections.week(); return said ? [said.head, said.text] : null; };
// A Home row's tags in the order a row is read: New, where it stands, what sort of thing it is, the places that list it, Noir's word.
function tagsOf(row) {
  const named = find(row, has("due-title"))[0].kids.slice(1);
  const stands = (find(row, has("due-status"))[0] || { kids: [] }).kids;
  const place = (one) => Boolean(one.attrs["data-place"]), noir = has("noir");
  return [...named.filter(has("new")), ...stands.filter((one) => !place(one) && !noir(one)), ...named.filter((one) => !has("new")(one)), ...stands.filter(place), ...stands.filter(noir)];
}
const nameOf = (row) => words(find(row, has("due-title"))[0].kids[0]);
// Home's side: what is new since yesterday, where the user stands in each course, and the latest scores.
function sideOf(w) {
  const side = w.connections.homeSide();
  if (!side) return null;
  const score = (one) => has("stand-row")(one) && has("score")(one);
  return { labels: said(side, "side-label"), news: find(side, has("news-row")).map((row) => [said(row, "news-what")[0], said(row, "news-sub")[0]]),
    stands: find(side, (one) => has("stand-row")(one) && !has("score")(one)).map(words), scores: find(side, score).map((row) => [said(row, "stand-course")[0], said(row, "stand-score")[0]]), fine: said(side, "side-fine") };
}
const bioSpace = (w, folder = FOLDER) => { w.courses.make({ source: "canvas", name: "BIO 201", from: "Canvas" }, folder); return w.store.all("spaces").find((one) => one.course); };

// ------------------------------------------------------------ the plays

async function home() {
  // Home: exams apart from work to hand in, and the grades a place says were posted, said once as they come.
  const w = await open(PLAY.first);
  const out = { first: weekOf(w), sideFirst: sideOf(w), toastsFirst: w.rec.toasts.slice() };
  out.firstRows = find(w.connections.duePanel(), has("due-row")).map((row) => [nameOf(row), tagsOf(row).map(words)]);
  w.hear(PLAY.graded);
  out.toasts = w.rec.toasts.slice();
  const panel = w.connections.duePanel();
  out.graded = weekOf(w);
  out.badge = said(panel, "badge")[0];
  out.side = sideOf(w);
  out.rows = find(panel, has("due-row")).map((row) => [nameOf(row), tagsOf(row).map((tag) => [tag.cls, words(tag)])]);
  out.drawn = { tiles: find(panel, has("due-tile")).length, line: find(panel, has("due-grades")).length, summary: find(panel, has("due-summary")).length };
  w.hear(PLAY.graded);  // told again: nothing is said twice
  out.toastsAgain = w.rec.toasts.length;
  // A line of what is new leads to the thing itself, open on the Assignments page.
  const first = find(w.connections.homeSide(), has("news-row"))[0];
  await first.run();
  await tick();
  out.went = w.went.slice();
  out.opened = { title: headOf(page(w).detail).title, on: rowsOf(page(w).list).filter((one) => one.on).map((one) => one.title), tip: first.title };
  out.chips = labels(find(page(w).list, has("cw-filters"))[0]);
  out.all = labels(panel).filter((one) => one.startsWith("All assignments"));
  // A day on, they are yesterday's; a day more, no news.
  clock += DAY;
  out.yesterday = sideOf(w).news;
  clock += DAY;
  out.later = { news: sideOf(w).news, labels: sideOf(w).labels };
  clock -= 2 * DAY;
  // A window opened on grades already posted says them on Home and in no toast: they were there before it opened.
  const late = await open(PLAY.graded);
  out.openedOn = { news: sideOf(late).news.length, toasts: late.rec.toasts.slice() };
  late.hear(PLAY.graded);
  out.openedOn.again = late.rec.toasts.length;
  // One grade, of one course.
  const one = await open(PLAY.onlyBefore);
  one.hear(PLAY.onlyBio);
  out.only = { news: sideOf(one).news, scores: sideOf(one).scores, toasts: one.rec.toasts.slice() };
  // The words, where the days differ, and where there are more than are named.
  const { due } = w;
  const made = (title, days, course = "BIO 201") => ({ id: title, title, course, graded: true, posted: new Date(clock - days * DAY).toISOString() });
  out.mixed = due.gradeNews([made("Quiz 5", 0), made("Essay 1", 1, "ENGL 110")], [], clock).text;
  out.single = due.gradeNews([made("Quiz 5", 0)], [], clock).text;
  out.many = due.gradeNews([made("A", 0), made("B", 0), made("C", 0), made("D", 0), made("E", 0)], [], clock).text;
  out.none = [due.gradeNews([made("Old", 2)], [], clock), due.gradeNews([{ ...made("No stamp", 0), posted: "" }], [], clock), due.gradeNews([{ ...made("Not graded", 0), graded: false }], [], clock)];
  out.sortWord = ["hand_in", "exam", "other", "event", ""].map((sort) => due.tagOf({ sort, title: "A thing" }));
  return out;
}

async function listed() {
  // The page: every course's things, what sort each is, and the user's own word for one.
  const w = await open(PLAY.graded);
  const out = {};
  // As it first stands, with nothing pressed: each course a line, and under it only what is to do.
  out.folded = { courses: foldsOf(page(w, true).list), open: headOf(page(w, true).detail).title, rows: find(page(w, true).list, has("cw-row")).length };
  let at = page(w);
  out.head = words(find(at.all, (one) => one.tag === "h1")[0]);
  out.source = said(at.all, "due-source")[0];
  out.chips = labels(find(at.list, has("cw-filters"))[0]);
  out.courses = said(at.list, "cw-course");
  out.rows = rowsOf(at.list);
  out.open = headOf(at.detail);
  out.noSpace = { quiet: quiet(at.detail), buttons: labels(at.detail).slice(-1) };
  for (const [label, key] of [["To hand in", "hand"], ["Exams", "exams"], ["Grades", "grades"], ["All", "all"]]) {
    await w.press(page(w).list, label);
    out[key] = rowsOf(page(w).list).map((one) => one.title);
  }
  out.chipsAfter = labels(find(page(w).list, has("cw-filters"))[0]);
  // One chosen: where it stands, and what can be done from there.
  await choose(w, "Pre-lab questions 4");
  at = page(w);
  out.chosen = { head: headOf(at.detail), on: rowsOf(at.list).filter((one) => one.on).map((one) => one.title) };
  await w.press(at.detail, "Mark done");
  out.marked = w.kept.marks.slice();
  await w.press(find(at.detail, has("cw-top"))[0], "Choose what it is");
  out.menu = w.rec.menus[w.rec.menus.length - 1].map((one) => [one.label, Boolean(one.on)]);
  w.kept.sortAnswer = PLAY.sorted;
  await w.rec.menus[w.rec.menus.length - 1].find((one) => one.label === "Exam").run();
  await tick(); await tick();
  out.sortAsked = w.kept.sorts.slice();
  at = page(w);
  out.sorted = { head: headOf(at.detail), row: rowsOf(at.list).find((one) => one.title === "Pre-lab questions 4"), title: find(at.detail, has("cw-sort"))[0].title };
  await w.press(find(at.detail, has("cw-top"))[0], "Exam");
  out.menuSorted = w.rec.menus[w.rec.menus.length - 1].map((one) => [one.label, Boolean(one.on)]);
  w.kept.sortAnswer = PLAY.refusedSort;
  await w.rec.menus[w.rec.menus.length - 1].find((one) => one.label === "Let Noir tell again").run();
  await tick(); await tick();
  out.sortAskedAgain = w.kept.sorts.slice(-1);
  out.refused = w.rec.toasts.slice(-1);
  // An exam on the calendar, a graded exam with no date, and a thing its place can open.
  await choose(w, "Midterm 2");
  at = page(w);
  out.event = headOf(at.detail);
  await w.press(find(at.detail, has("cw-top"))[0], "Choose what it is");
  out.eventMenu = w.rec.menus[w.rec.menus.length - 1].map((one) => one.label);
  await choose(w, "Midterm 1");
  at = page(w);
  out.exam = headOf(at.detail);
  out.placed = said(at.detail, "cw-placed");
  await w.press(at.detail, "Open in Gradescope");
  out.links = w.kept.links.slice();
  out.examTitle = buttons(at.detail).find((one) => words(one) === "Open in Gradescope").title;
  // A thing with no date that was never handed in: nothing to start on by a date, and no Done to tick (the app's side lists it apart from what is due).
  await choose(w, "Reading for week 9");
  out.loose = headOf(page(w).detail);
  // Nor one whose place says nothing of where it stands: with a date such a thing can be ticked, with none it can't.
  out.tickable = [w.connections.tickable({ id: "x:nodate", title: "Roll call", due: "", state: "", sort: "other" }), w.connections.tickable({ id: "x", title: "Roll call", due: new Date(clock + DAY).toISOString(), state: "", sort: "other" })];
  // The order within a course, on things made for it: overdue, then coming (soonest first), then passed (newest first), then no date.
  const made = (id, days, state) => ({ id, title: id, due: new Date(clock + days * DAY).toISOString(), day: false, state, sort: "hand_in", kind: "assignment" });
  out.order = w.coursework.ordered([made("old", -6, "handed_in"), made("recent", -2, "handed_in"), made("late", -1, "not_handed_in"), made("soon", 1, "not_handed_in"), made("far", 5, "not_handed_in"),
    { id: "none", title: "none", due: "", state: "", sort: "other" }], clock).map((one) => one.id);
  // Where a graded thing stands: only "handed in" gives way to the grade. One that is missing, or not handed in, still says so.
  out.stands = ["missing", "not_handed_in", "handed_in"].map((state) => w.coursework.standing({ ...made(state, -2, state), graded: true, posted: "" }, clock).split(" · ").slice(1));
  // What is handed in and graded is settled: nothing to start on, though it is still to come by its date.
  await choose(w, "Field notes");
  out.settled = headOf(page(w).detail).acts;
  // A thing chosen while one place listed it stays the one open when another lists it too and the row becomes that place's.
  await choose(w, "Problem set 10");
  const both = JSON.parse(JSON.stringify(PLAY.graded));
  const moved = thing(both, "Problem set 10");
  Object.assign(moved, { merged: [moved.id], id: "canvas:the-same-thing" });
  w.hear(both);
  out.followed = { head: headOf(page(w).detail).title, on: rowsOf(page(w).list).filter((one) => one.on).map((one) => one.title) };
  w.hear(PLAY.graded);
  at = page(w);
  // Read again from here; and with nothing connected, the way to Connections.
  const before = w.kept.checks;
  await buttons(find(at.all, has("cw-source"))[0])[0].run(); await tick(); await tick();
  out.checks = w.kept.checks - before;
  const bare = await open(PLAY.nothing);
  const empty = bare.coursework.page();
  out.nothing = { words: said(empty, "empty"), buttons: labels(empty) };
  await bare.press(empty, "Open Connections");
  out.nothing.went = bare.went.slice();
  // A thing whose place names no course, and one hidden from Home: the first says so, the second is still listed here.
  const lone = await open({ ...PLAY.graded, due: { ...PLAY.graded.due, items: PLAY.graded.due.items.map((one) => (one.title === "Essay draft" ? { ...one, course: "" } : one.title === "Problem set 10" ? { ...one, course: "Zoology" } : one)) } });
  await choose(lone, "Essay draft");
  out.noCourse = { courses: said(page(lone).list, "cw-course"), quiet: quiet(page(lone).detail), heads: heads(page(lone).detail) };
  out.things = w.coursework.things({ due: { items: [{ id: "a", kind: "event", sort: "event" }, { id: "b", sort: "exam", kind: "event" }, { id: "c", sort: "hand_in", hidden: true }, { id: "d", sort: "other" }], undated: [{ id: "e", sort: "exam" }] } }).map((one) => one.id);
  return out;
}

async function material() {
  // What was added for one thing: pasted words, a file, or what its own place hands over. Kept in the course's Space.
  const w = await open(GRADED);
  const space = bioSpace(w, "");
  const out = {};
  const lab = thing(GRADED, "Lab report 3");
  await choose(w, "Lab report 3");
  let at = page(w);
  out.heads = heads(at.detail);
  out.empty = { quiet: quiet(at.detail), buttons: labels(at.detail), box: find(at.detail, (one) => one.tag === "input")[0].disabled, placeholder: find(at.detail, (one) => one.tag === "input")[0].placeholder };
  await w.press(at.detail, "Paste them");
  const sheet = w.rec.dialogs[w.rec.dialogs.length - 1];
  const box = find(sheet.body, (one) => one.tag === "textarea")[0];
  out.sheet = { title: sheet.title, placeholder: box.placeholder, quiet: sheet.body.slice(1).map(words), actions: sheet.actions.map((one) => one.label) };
  out.emptyPaste = { back: await w.action(sheet, "Add them"), resources: w.store.resourcesIn(space.id).length };
  box.value = "  Write up the enzyme assay: methods, a results table, a one page discussion. Hand in a PDF.  ";
  await w.action(sheet, "Add them");
  const note = w.store.resourcesIn(space.id)[0];
  out.note = { name: note.name, kind: note.kind, where: note.where, about: note.about, may: w.store.allowed(note.id).map((one) => one.name) };
  at = page(w);
  out.withNote = { files: find(at.detail, has("cw-file")).map(words), quiet: quiet(at.detail), box: find(at.detail, (one) => one.tag === "input")[0].disabled, placeholder: find(at.detail, (one) => one.tag === "input")[0].placeholder };
  // The same thing under its other place's id (one row for both), and a thing of that name in another course.
  out.same = { merged: w.store.materialOf(space.id, { id: "x", title: "something else", course: "BIO 201", merged: [lab.id] }).length, name: w.store.materialOf(space.id, { id: lab.merged[0], title: "lab  REPORT 3", course: "bio201" }).length,
    elsewhere: w.store.materialOf(space.id, { id: "x", title: "Lab report 3", course: "MATH 240" }).length, another: w.store.materialOf(space.id, thing(GRADED, "Field notes")).length,
    otherName: w.store.materialOf(space.id, { id: "x", title: "Lab report 30", course: "BIO 201" }).length };
  // A file from this computer; one that can't be read is said and not added.
  w.kept.files.push(["C:\\Users\\me\\Downloads\\lab3.pdf", "C:\\Users\\me\\Downloads\\photo.png"]);
  w.kept.described["C:\\Users\\me\\Downloads\\photo.png"] = { kind: "", name: "photo.png", path: "", why: "photo.png is a picture: a task can't read one yet." };
  await w.press(at.detail, "Attach a file");
  out.attached = { files: find(page(w).detail, has("cw-file")).map(words), toast: w.rec.toasts.slice(-1), about: w.store.resourcesIn(space.id).map((one) => [one.kind, one.about.title]) };
  await w.press(find(page(w).detail, has("cw-file"))[1], "Open");
  out.opened = w.kept.opened.slice();
  // What was added for it in another Space is that Space's; and a task started on it is no question about it.
  const apart = w.store.createSpace({ name: "Another Space" });
  const lab3 = thing(GRADED, "Lab report 3");
  w.store.quietly(() => { w.store.createResource({ space: apart.id, name: "Elsewhere", kind: "note", about: lab3 }); w.store.createTask({ space: space.id, title: "Work on it", about: lab3 }); });
  // Only an agent that works on text is handed pasted words: one that only reads folders answers from folders, or not at all.
  const r = await open(GRADED);
  const lone = r.store.createSpace({ name: "Biology", course: { source: "canvas", name: "BIO 201" } });
  r.store.addToSpace(r.agents.analyst.id, lone.id);
  r.store.createResource({ space: lone.id, name: "Lab report 3 · instructions", kind: "note", where: "Write up the enzyme assay.", about: thing(GRADED, "Lab report 3") });
  out.readerAlone = [r.store.answerers(lone.id, thing(GRADED, "Lab report 3")).map((one) => one.from)];
  const shelf = r.store.createResource({ space: lone.id, name: "Notes", kind: "folder", where: FOLDER });
  r.store.grant(shelf.id, r.agents.analyst.id);
  out.readerAlone.push(r.store.answerers(lone.id, thing(GRADED, "Lab report 3")).map((one) => [one.from, one.agent.name]));
  out.apart = { files: find(page(w).detail, has("cw-file")).length, here: w.store.materialOf(space.id, lab3).length, there: w.store.materialOf(apart.id, lab3).length,
    questions: w.store.questionsAbout(lab3).length, works: w.store.worksOn(lab3).length, asked: find(page(w).detail, has("ask-item")).length };
  // Taken off: asked first.
  w.rec.answer = false;
  await buttons(find(page(w).detail, has("cw-file"))[0]).slice(-1)[0].run(); await tick();
  out.kept = { asked: w.rec.confirms.slice(-1), left: w.store.resourcesIn(space.id).length };
  w.rec.answer = true;
  await buttons(find(page(w).detail, has("cw-file"))[0]).slice(-1)[0].run(); await tick();
  out.takenOff = w.store.resourcesIn(space.id).map((one) => one.name);
  // An exam has what it covers, not instructions.
  await choose(w, "Quiz 5");
  at = page(w);
  out.exam = { heads: heads(at.detail), quiet: quiet(at.detail)[0] };
  await w.press(at.detail, "Paste them");
  const covers = w.rec.dialogs[w.rec.dialogs.length - 1];
  out.exam.sheet = [covers.title, find(covers.body, (one) => one.tag === "textarea")[0].placeholder];
  find(covers.body, (one) => one.tag === "textarea")[0].value = "Chapters 4 to 6.";
  await w.action(covers, "Add them");
  out.exam.note = w.store.resourcesIn(space.id).map((one) => one.name).slice(-1);
  // Started on from here, the task is kept with the thing.
  await choose(w, "Pre-lab questions 4");
  await w.press(page(w).detail, "Start on it");
  await tick(); await tick(); await tick();
  await w.press(w.layer, "Save for later");
  const works = w.store.worksOn(thing(GRADED, "Pre-lab questions 4"));
  out.started = { tasks: works.map((one) => [one.about.title, Boolean(one.question)]), drawn: find(page(w).detail, (one) => has("block")(one) || has("task")(one)).length > 0,
    elsewhere: w.store.worksOn(thing(GRADED, "Field notes")).length };
  // Where the thing's own place can hand its instructions over, that is offered; a refusal says why, and nothing is added.
  const t = await open(PLAY.token);
  const bio = bioSpace(t, "");
  const first = PLAY.token.due.items.find((one) => one.ref && one.course === "BIO 201");
  await choose(t, first.title);
  at = page(t);
  out.gives = { quiet: quiet(at.detail)[0], buttons: labels(at.detail).filter((one) => one.startsWith("Get them")) };
  t.kept.fetchAnswer = { ok: false, why: "Canvas has no such assignment any more." };
  await t.press(at.detail, "Get them from Canvas");
  out.gives.refused = { asked: t.kept.fetched.slice(), toast: t.rec.toasts.slice(-1), resources: t.store.resourcesIn(bio.id).length };
  t.kept.fetchAnswer = { ok: true, kind: "file", name: "Instructions", path: "C:\\data\\fetched\\canvas\\Instructions.txt", words: 40, minutes: 0, what: "Instructions" };
  await t.press(page(t).detail, "Get them from Canvas");
  out.gives.fetched = t.store.resourcesIn(bio.id).map((one) => [one.kind, one.where, one.about.id === first.id]);
  return out;
}

async function questions() {
  // Questions about one thing: asked of an agent of the course's Space, from what it may read there and what was added.
  const w = await open(GRADED);
  const space = bioSpace(w, "");
  const out = {};
  const lab = thing(GRADED, "Lab report 3");
  await choose(w, "Lab report 3");
  // With nothing to answer from, nothing is asked.
  out.nothing = { ask: await w.press(page(w).detail, "Ask"), store: await w.store.ask(space.id, "What does it ask for?", "", lab), briefs: w.kept.briefs.length };
  w.store.createResource({ space: space.id, name: "Lab report 3 · instructions", kind: "note", where: "Write up the enzyme assay.", about: lab });
  let at = page(w);
  out.from = quiet(at.detail).slice(-2)[0];
  const box = () => find(page(w).detail, (one) => one.tag === "input")[0];
  // An empty question asks nothing; a typed one is kept through a redraw.
  await w.press(at.detail, "Ask");
  out.empty = { briefs: w.kept.briefs.length, tasks: w.store.all("tasks").filter((one) => one.question).length };
  const typed = box();
  typed.value = "What does it ask me to hand in?";
  typed.listeners.input();
  out.typed = box().value;
  const before = { tasks: w.store.tasksIn(space.id).length, attention: w.store.attention().length };
  await w.press(find(page(w).detail, has("ask-line"))[0], "Ask");
  const sent = w.kept.briefs[w.kept.briefs.length - 1];
  const asked = w.store.questionsAbout(lab)[0];
  out.sent = { agent: sent.agent.name, task: sent.task, resources: sent.resources.map((one) => ({ name: one.name, kind: one.kind, allowed: one.allowed })) };
  out.task = { question: asked.question, about: asked.about, space: asked.space === space.id, brief: asked.brief };
  out.cleared = box().value;
  out.may = w.store.access(space.id, w.agents.writer.id).map((one) => one.name);
  for (const event of PLAY.texted) w.store.heard({ ...event, run: sent.run });
  at = page(w);
  out.answer = find(at.detail, has("ask-item")).map((one) => ({ q: words(find(one, has("ask-q"))[0]), text: words(one).includes(PLAY.textedSays), buttons: labels(one) }));
  out.count = said(at.detail, "badge");
  out.after = { tasks: w.store.tasksIn(space.id).length === before.tasks, attention: w.store.attention().length === before.attention, status: w.store.task(asked.id).status };
  out.elsewhere = { other: w.store.questionsAbout(thing(GRADED, "Field notes")).length, twin: w.store.questionsAbout({ id: lab.merged[0], title: "Lab Report 3", course: "BIO 201" }).length };
  // A question about it kept in another Space (asked there before the course was this Space's) is that Space's: it is not drawn here.
  const before2 = find(page(w).detail, has("ask-item")).length;
  const away = w.store.createSpace({ name: "Elsewhere" });
  w.store.quietly(() => w.store.createTask({ space: away.id, title: "Asked elsewhere", brief: "Asked elsewhere", question: true, about: lab }));
  out.elsewhere.space = [before2, find(page(w).detail, has("ask-item")).length, w.store.questionsAbout(lab).length];
  // With a folder the Space's reader may read, that agent answers, from the folder and what was added.
  const f = await open(GRADED);
  const read = bioSpace(f, FOLDER);
  f.store.createResource({ space: read.id, name: "Lab report 3 · instructions", kind: "note", where: "Write up the enzyme assay.", about: lab });
  await choose(f, "Lab report 3");
  // Both ways are there: what was added is asked first, and the other is one press away.
  const fromOf = (w2) => ({ chips: labels(find(page(w2).detail, has("cw-from"))[0] || []), line: quiet(find(page(w2).detail, has("cw-ask"))[0]).find((each) => each.startsWith("Answers come")) || quiet(find(page(w2).detail, has("cw-ask"))[0])[0] });  // the line under the question box, in the part beside what is open
  out.both = fromOf(f);
  const first = find(page(f).detail, (one) => one.tag === "input")[0];
  first.value = "What does it ask for?";
  first.listeners.input();
  await f.press(find(page(f).detail, has("ask-line"))[0], "Ask");
  const own = f.kept.briefs[f.kept.briefs.length - 1];
  out.both.sent = { agent: own.agent.name, resources: own.resources.map((one) => ({ name: one.name, kind: one.kind, allowed: one.allowed })) };
  for (const event of PLAY.texted) f.store.heard({ ...event, run: own.run });
  await f.press(find(page(f).detail, has("cw-from"))[0], "BIO 201");
  out.reader = { from: fromOf(f).line, chips: fromOf(f).chips };
  const second = find(page(f).detail, (one) => one.tag === "input")[0];
  second.value = "When does the lease end?";
  second.listeners.input();
  await second.listeners.keydown({ key: "Enter", isComposing: false, preventDefault() {} });
  await tick(); await tick();
  const handed = f.kept.briefs[f.kept.briefs.length - 1];
  out.reader.sent = { agent: handed.agent.name, resources: handed.resources.map((one) => ({ name: one.name, kind: one.kind, allowed: one.allowed })) };
  for (const event of PLAY.answered) f.store.heard({ ...event, run: handed.run });
  const item = find(page(f).detail, has("ask-item"))[0];
  out.reader.answer = { sources: find(item, has("ask-source")).length, buttons: labels(item) };
  out.reader.may = { analyst: f.store.access(read.id, f.agents.analyst.id).map((one) => one.name), writer: f.store.access(read.id, f.agents.writer.id).map((one) => one.name) };
  // With nothing added for a thing, only the folders are there to answer from, and no choice is drawn.
  await choose(f, "Field notes");
  out.foldersOnly = fromOf(f);
  await choose(f, "Lab report 3");
  // One that failed says why, and can be asked again; one the engine refuses is not left behind.
  second.value = "And what is the deposit?";
  const again = find(page(f).detail, (one) => one.tag === "input")[0];
  again.value = "And what is the deposit?";
  again.listeners.input();
  await f.press(find(page(f).detail, has("ask-line"))[0], "Ask");
  const failing = f.kept.briefs[f.kept.briefs.length - 1];
  for (const event of PLAY.failed) f.store.heard({ ...event, run: failing.run });
  const failedItem = find(page(f).detail, has("ask-item"))[0];
  out.failed = { bad: said(failedItem, "bad"), buttons: labels(failedItem) };
  f.kept.startRefuse = "Ollama isn't running.";
  const refusedBox = find(page(f).detail, (one) => one.tag === "input")[0];
  refusedBox.value = "A third question";
  refusedBox.listeners.input();
  await f.press(find(page(f).detail, has("ask-line"))[0], "Ask");
  out.refused = { why: said(page(f).detail, "bad").slice(-1), kept: f.store.questionsAbout(lab).length, typed: find(page(f).detail, (one) => one.tag === "input")[0].value,
    way: labels(find(page(f).detail, has("cw-from"))[0]) };
  // An agent that runs on a plan: said before anything is asked.
  f.store.updateAgent(f.agents.analyst.id, { model: "codex:gpt-5.6-luna", on: { name: "GPT-5.6-Luna", plan: "your ChatGPT plan", company: "OpenAI" } });
  out.plan = fromOf(f).line;
  f.kept.startRefuse = "";
  // The same sentence of the same file is shown once under an answer, however many passages of that file it used.
  await f.store.ask(read.id, "The same sentence twice?", "", lab, "folders");
  const twice = f.kept.briefs[f.kept.briefs.length - 1];
  for (const event of PLAY.answered) {
    f.store.heard(event.type === "Finished" ? { ...event, run: twice.run, sources: [event.sources[0], { ...event.sources[0] }, { ...event.sources[0], quote: "Another sentence of it." }] } : { ...event, run: twice.run });
  }
  out.once = { told: f.store.artifactsOf(f.store.questionsAbout(lab)[0].id)[0].sources.length, rows: find(find(page(f).detail, has("ask-item"))[0], has("ask-source")).length };
  // More than are shown fold away.
  for (let n = 0; n < 6; n += 1) {  // each is answered before the next: one agent, one run at a time
    await f.store.ask(read.id, `Question ${n}`, "", lab, "folders");
    for (const event of PLAY.answered) f.store.heard({ ...event, run: f.kept.briefs[f.kept.briefs.length - 1].run });
  }
  out.folded = { asked: f.store.questionsAbout(lab).length, shown: find(page(f).detail, has("ask-item")).length, more: labels(page(f).detail).filter((one) => one.startsWith("and ")),
    newest: words(find(find(page(f).detail, has("ask-item"))[0], has("ask-q"))[0]) };
  await f.press(page(f).detail, out.folded.more[0]);
  out.unfolded = { shown: find(page(f).detail, has("ask-item")).length, less: labels(page(f).detail).filter((one) => one === "Show less") };
  return out;
}

async function lectures() {
  // A course's lectures at a place that hands them over: read only after the user's yes, for the folders they tick.
  const w = await open(PLAY.first);
  const space = bioSpace(w, FOLDER);
  const out = {};
  await choose(w, "Lab report 3");
  let at = page(w);
  const part = () => find(page(w).detail, (one) => has("cw-lectures")(one) || has("lec-top")(one));
  out.heads = heads(at.detail);
  out.before = { line: part().map(words), asked: w.kept.groupsAsked.length };
  await w.press(part()[0], "Read them from Panopto");
  const sheet = w.rec.dialogs[w.rec.dialogs.length - 1];
  const ticks = () => find(sheet.body, (one) => one.tag === "input");
  out.sheet = { asked: w.kept.groupsAsked.slice(), title: sheet.title, body: sheet.body.map(words), rows: find(sheet.body, has("course-row")).map(words), ticked: ticks().map((one) => one.checked), actions: sheet.actions.map((one) => one.label) };
  // Nothing ticked: nothing is asked for.
  ticks()[0].checked = false; ticks()[0].listeners.change();
  out.unticked = { back: await w.action(sheet, "Read them"), toast: w.rec.toasts.slice(-1), follows: w.kept.follows.length };
  // A refusal says why, and nothing is made.
  ticks()[0].checked = true; ticks()[0].listeners.change();
  w.kept.followAnswer = PLAY.refusedFollow;
  out.refused = { back: await w.action(sheet, "Read them"), toast: w.rec.toasts.slice(-1), resources: w.store.resourcesIn(space.id).map((one) => one.name) };
  w.kept.followAnswer = PLAY.followed;
  await w.action(sheet, "Read them");
  out.followed = { asked: w.kept.follows.slice(-1)[0], toast: w.rec.toasts.slice(-1),
    resources: w.store.resourcesIn(space.id).map((one) => ({ name: one.name, kind: one.kind, where: one.where === PLAY.followed.folder || one.where, from: one.from || null, may: w.store.allowed(one.id).map((who) => who.name) })) };
  out.waiting = part().map((one) => ({ text: words(find(one, (kid) => kid.tag === "span")[0]), buttons: labels(one) }));
  w.hear(PLAY.gathered);
  out.gathered = part().map((one) => ({ text: words(find(one, (kid) => kid.tag === "span")[0]), buttons: labels(one) }));
  // The lectures themselves, and what can be done about them, are on the course's own page.
  await w.press(part()[0], "See the lectures");
  page(w);  // the first draw asks the app's side for them
  await tick();
  w.kept.gatherAnswer = PLAY.gathered;
  out.onPage = { heads: heads(page(w).detail).slice(0, 1), says: words(find(part()[0], (kid) => kid.tag === "p")[0]), buttons: labels(part()[0]), rows: find(page(w).detail, has("lec")).length };
  await find(part()[0], (one) => one.title === "Look for new lectures now")[0].run();
  out.looked = w.kept.gathers.slice();
  // A question about the thing now goes with the lectures' folder too.
  const lab = thing(PLAY.first, "Lab report 3");
  await w.store.ask(space.id, "What did the lecture say about enzymes?", "", lab);
  out.asked = w.kept.briefs.slice(-1)[0].resources.map((one) => [one.name, one.kind, one.allowed]);
  // Followed again (the sheet opened anew): the folder is not a second resource.
  await tick();
  w.kept.unfollowAnswer = PLAY.unfollowed;
  w.rec.answer = false;
  await w.press(part()[0], "Stop reading them");
  out.stopAsked = { confirm: w.rec.confirms.slice(-1), unfollows: w.kept.unfollows.length };
  w.rec.answer = true;
  await w.press(part()[0], "Stop reading them");
  w.hear(PLAY.unfollowed.listing);
  out.stopped = { asked: w.kept.unfollows.slice(), line: part().map(words), resources: w.store.resourcesIn(space.id).map((one) => one.name) };
  await w.press(part()[0], "Read them from Panopto");
  await w.action(w.rec.dialogs[w.rec.dialogs.length - 1], "Read them");
  out.again = { resources: w.store.resourcesIn(space.id).map((one) => one.name), may: w.store.access(space.id, w.agents.analyst.id).map((one) => one.name) };
  // A place that doesn't answer, and one that lists nothing to choose from.
  w.hear(PLAY.unfollowed.listing);
  w.kept.groups = { ok: false, why: "Panopto needs your sign-in again." };
  await w.press(part()[0], "Read them from Panopto");
  w.kept.groups = { ok: true, groups: [] };
  await w.press(part()[0], "Read them from Panopto");
  out.noGroups = w.rec.toasts.slice(-2);
  // Only a folder named like the course is ticked to begin with: another course's is there to tick, and is not.
  w.kept.groups = { ok: true, groups: [{ id: "g1", name: "BIO 201 Fall 2026", count: 3 }, { id: "g2", name: "CHEM 110 lectures", count: 1 }, { id: "g3", name: "bio201 (last year)", count: 0 }] };
  await w.press(part()[0], "Read them from Panopto");
  const several = w.rec.dialogs[w.rec.dialogs.length - 1];
  out.several = { ticked: find(several.body, (one) => one.tag === "input").map((one) => one.checked), rows: find(several.body, has("course-row")).map(words) };
  // With trouble at the place, and only the lectures watched: both are said.
  const troubled = JSON.parse(JSON.stringify(PLAY.gathered));
  const there = troubled.connections.find((one) => one.key === "panopto").state.follows[0];
  Object.assign(there, { error: "Panopto needs your sign-in again.", partly: true, left: 2, busy: true });
  w.hear(troubled);
  await choose(w, "Lab report 3");
  out.troubled = part().map((one) => words(find(one, (kid) => kid.tag === "span")[0]));
  // Nobody in the Space reads folders: the sheet says so, and the folder is given to nobody.
  const n = await open(PLAY.first);
  const bare = n.store.createSpace({ name: "Biology", course: { source: "canvas", name: "BIO 201" } });
  n.store.addToSpace ? n.store.addToSpace(n.agents.writer.id, bare.id) : n.store.addMember(bare.id, n.agents.writer.id);
  await choose(n, "Lab report 3");
  await n.press(find(page(n).detail, has("lec-top"))[0], "Read them from Panopto");
  const alone = n.rec.dialogs[n.rec.dialogs.length - 1];
  n.kept.followAnswer = PLAY.followed;
  await n.action(alone, "Read them");
  out.nobody = { who: alone.body.map(words).slice(-1), may: n.store.resourcesIn(bare.id).map((one) => n.store.allowed(one.id).length) };
  // With no place connected that hands lectures over, there is no such part.
  const none = await open(PLAY.onlyBio);
  none.courses.make({ source: "gradescope", name: "BIO 201", from: "Gradescope" }, "");
  await choose(none, "Pre-lab questions 4");
  out.noPlace = { heads: heads(page(none).detail), lectures: find(page(none).detail, has("cw-lectures")).length };
  return out;
}

async function reviewed() {
  // What an independent review of the page found (21 December 2026), each as it should be.
  const out = {};
  const copy = (value) => JSON.parse(JSON.stringify(value));
  const pressed = (node) => buttons(node).filter((one) => one.attrs["aria-pressed"] === "true").map(words);
  // Each finding is played by itself: one that goes wrong says so under its own name, and the rest are still played.
  const part = async (name, run) => { try { await run(); } catch (error) { out[name] = { error: String(error && error.stack || error) }; } };
  await part("gradeLink", async () => {
  // A grade on a row both places list: the row is the course site's, the grade the other place's. It is opened where it was posted.
  const one = await open(PLAY.onlyBefore);
  one.hear(PLAY.onlyBio);
  const told = copy(PLAY.onlyBio);
  const exam = thing(told, "Midterm 1");
  const there = exam.link;
  Object.assign(exam, { id: "canvas:feed:event-assignment-7", source: "canvas", link: "https://canvas.school.test/calendar?event_id=7", merged: [exam.id], also: ["Gradescope"], graded_at: "gradescope",
    links: [{ source: "gradescope", link: there }] });
  one.hear(told);
  // Home's line of what is new opens the thing on the Assignments page, and the way to the grade there is the place that told of it.
  const news = find(one.connections.homeSide(), has("news-row"));
  out.gradeLink = { news: news.map((each) => said(each, "news-what")[0]) };
  await news[0].run();
  await tick();
  out.gradeLink.went = one.went.slice(-1);
  out.gradeLink.title = headOf(page(one).detail).title;
  out.gradeLink.acts = headOf(page(one).detail).acts;
  out.gradeLink.tips = buttons(find(page(one).detail, has("cw-acts"))[0]).map((each) => (each.title || "").includes("Look at the grade there"));
  await one.press(find(page(one).detail, has("cw-acts"))[0], "Open in Gradescope");
  out.gradeLink.opened = one.kept.links.slice();
  // The same grade under another id (the row became the course site's; then its course was renamed) is not said again.
  const renamed = copy(told);
  Object.assign(thing(renamed, "Midterm 1"), { id: "canvas:feed:event-assignment-8", merged: [] });
  one.hear(renamed);
  out.toasts = one.rec.toasts.length;
  });
  await part("rowOpen", async () => {
  // On Home too: a row of both places whose own place gave no link opens at the other.
  const h = await open(PLAY.first);
  const row = find(h.connections.duePanel(), has("due-row")).find((each) => words(find(each, has("due-title"))[0].kids[0]) === "Lab report 3");
  out.rowOpen = { buttons: labels(row), tip: buttons(row).filter((each) => words(each) === "Open").map((each) => each.title) };
  await h.press(row, "Open");
  out.rowOpen.opened = h.kept.links.slice();
  });
  await part("filters", async () => {
  // Home's way to every assignment opens on all of them, whatever was last looked for there.
  const w = await open(PLAY.first);
  w.hear(PLAY.graded);
  bioSpace(w);
  await w.press(find(page(w).list, has("cw-filters"))[0], "Grades");
  out.filters = [pressed(find(page(w).list, has("cw-filters"))[0])];
  await w.press(w.connections.duePanel(), "All assignments, and your questions about each");
  out.filters.push(pressed(find(page(w).list, has("cw-filters"))[0]), w.went.slice(-1));
  // And a thing opened from Home (a row, a line of what is new) is shown whatever was last looked for: it would not be on the list otherwise.
  await w.press(find(page(w).list, has("cw-filters"))[0], "Exams");
  const lab = find(w.connections.duePanel(), has("due-row")).find((each) => nameOf(each) === "Lab report 3");
  await lab.listeners.click({ target: { closest: () => null } });
  await tick();
  out.filters.push(pressed(find(page(w).list, has("cw-filters"))[0]), [headOf(page(w).detail).title, ...w.went.slice(-1)]);
  });
  await part("other", async () => {
  // A thing that is neither work to hand in nor an exam is not counted as work to hand in; it is still to do, and still listed.
  const w = await open(PLAY.first);
  const items = copy(PLAY.first.due.items);
  const before = w.due.groups(items, clock);
  const coming = items.find((item) => item.title === "Pre-lab questions 4");
  coming.sort = "other";
  const after = w.due.groups(items, clock);
  const said = w.due.summary(items, clock, [], {}, []);
  out.other = { before: [before.toHand, before.todo], after: [after.toHand, after.others, after.todo], named: said.text.includes("Pre-lab questions 4"),
    heads: [w.due.summary(copy(PLAY.first.due.items), clock, [], {}, []).head, said.head] };
  });
  const lab = thing(PLAY.graded, "Lab report 3");
  await part("who", async () => {
  // Who answers is who would be asked: with the first agent that works on text busy, the line names the next, and the question goes to it.
  const q = await open(PLAY.graded);
  const space = bioSpace(q, "");
  q.store.createResource({ space: space.id, name: "Lab report 3 · instructions", kind: "note", where: "Write up the enzyme assay.", about: lab });
  const editor = q.store.createAgent({ name: "Editor", role: "Edits what it is given", capabilities: ["text"] });
  q.store.addToSpace(editor.id, space.id);
  await choose(q, "Lab report 3");
  const lineOf = () => quiet(page(q).detail).slice(-2)[0];
  const ask = async (text) => {
    const box = find(page(q).detail, (each) => each.tag === "input")[0];
    box.value = text;
    box.listeners.input();
    await q.press(find(page(q).detail, has("ask-line"))[0], "Ask");
    return q.kept.briefs.slice(-1)[0].agent.name;
  };
  out.who = [lineOf()];
  out.who.push(await ask("What does it ask for?"), lineOf(), await ask("And by when?"));
  });
  const r = await open(PLAY.graded);
  const rs = bioSpace(r, "");
  await part("refusedGrant", async () => {
  // A question the engine refuses gives nobody anything to read.
  r.store.createResource({ space: rs.id, name: "Lab report 3 · instructions", kind: "note", where: "Write up the enzyme assay.", about: lab });
  r.kept.startRefuse = "Ollama isn't running.";
  const refused = await r.store.ask(rs.id, "What does it ask for?", "", lab, "added");
  out.refusedGrant = { ok: refused.ok, may: r.store.access(rs.id, r.agents.writer.id).map((each) => each.name), tasks: r.store.questionsAbout(lab).length };
  r.kept.startRefuse = "";
  const taken = await r.store.ask(rs.id, "What does it ask for?", "", lab, "added");
  out.refusedGrant.then = [taken.ok, r.store.access(rs.id, r.agents.writer.id).map((each) => each.name)];
  });
  await part("namesakes", async () => {
  // Things of one name in one course on different days are different things: what was added for one is not the other's.
  const quiz = { id: "gradescope:bio201:weekly quiz:2026-12-21", title: "Weekly quiz", course: "BIO 201", due: "2026-12-21T23:30:00Z", day: false, source: "gradescope" };
  const next = { ...quiz, id: "gradescope:bio201:weekly quiz:2026-12-28", due: "2026-12-28T23:30:00Z" };
  r.store.createResource({ space: rs.id, name: "Weekly quiz · what it covers", kind: "note", where: "Chapter 3.", about: quiz });
  r.store.quietly(() => r.store.createTask({ space: rs.id, title: "Which chapter?", brief: "Which chapter?", question: true, about: quiz }));
  const of = (one2) => [r.store.materialOf(rs.id, one2).length, r.store.questionsAbout(one2).length];
  out.namesakes = { its: of(quiz), nextWeeks: of(next), otherId: of({ ...quiz, id: "canvas:feed:event-assignment-3" }), moved: of({ ...quiz, due: "2026-12-23T23:30:00Z" }),
    noDate: of({ id: "gradescope:bio201:weekly quiz:nodate", title: "Weekly quiz", course: "BIO 201", due: "" }) };
  // The other place writes the name with other punctuation: still the same thing. Not where a number would change.
  r.store.createResource({ space: rs.id, name: "Instructions", kind: "note", where: "x", about: { id: "canvas:feed:1", title: "Lab Report #3 (final)", course: "BIO 201" } });
  r.store.createResource({ space: rs.id, name: "Instructions", kind: "note", where: "x", about: { id: "canvas:feed:2", title: "HW 1.2", course: "BIO 201" } });
  out.punctuation = [r.store.materialOf(rs.id, { id: "gradescope:1", title: "lab report 3 - final", course: "BIO 201" }).length, r.store.materialOf(rs.id, { id: "gradescope:2", title: "HW 12", course: "BIO 201" }).length,
    r.store.materialOf(rs.id, { id: "gradescope:3", title: "HW 1-2", course: "BIO 201" }).length];
  });
  await part("ticks", async () => {
  // Folders ticked to begin with: only one named for the course, as whole words. A wrong tick fetches another course's lectures.
  const ticksFor = async (course, names) => {
    const t = await open(PLAY.first);
    t.courses.make({ source: "canvas", name: course, from: "Canvas" }, "");
    const made = t.store.all("spaces").find((each) => each.course);
    t.kept.groups = { ok: true, groups: names.map((name, at) => ({ id: `g${at}`, name, count: 1 })) };
    const item = { ...copy(thing(PLAY.first, "Lab report 3")), course };
    t.hear({ ...copy(PLAY.first), due: { ...copy(PLAY.first.due), items: [item], undated: [] } });
    await choose(t, "Lab report 3");
    await t.press(find(page(t).detail, has("lec-top"))[0], "Read them from Panopto");
    const sheet = t.rec.dialogs[t.rec.dialogs.length - 1];
    return [made.name, find(sheet.body, (each) => each.tag === "input").map((each) => each.checked)];
  };
  out.ticks = [await ticksFor("BIO 201", ["BIO", "BIO 201L Lab section", "Bio 2", "BIO 201 Fall 2026", "bio201 (last year)", "Fall 2026 - BIO 201: Lectures", "BIO 2010"]),
    await ticksFor("BIO 20", ["BIO 201 Fall 2026", "BIO 205 Genetics", "BIO 20 - Intro"])];
  });
  return out;
}

async function main() {
  const out = {};
  for (const [name, play] of Object.entries({ home, listed, material, questions, lectures, reviewed })) {
    try { out[name] = await play(); } catch (error) { out[name] = { error: String(error && error.stack || error) }; }
  }
  process.stdout.write(JSON.stringify(out));
}

main();
