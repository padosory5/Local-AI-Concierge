"use strict";

// Plays the workspace's own page scripts with no page through a first draft of an assignment: who may write one and
// what the press says first, what the engine is handed, the draft shown part by part on the Assignments page, a part
// rewritten by the user, the draft sent back with a change, checked, kept, and the ways a draft ends without one. The
// app's side is a stand-in that writes nothing and remembers everything it was asked. The play (a listing the engine's
// own practice Connections made, and the engine's real events for each run of a draft) is the JSON file named on the
// command line; what came of it is printed as JSON for tests/test_workspace_drafts.py. NOIR_WEB names another copy of
// the page's scripts to play.
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const WEB = process.env.NOIR_WEB || path.join(__dirname, "..", "concierge", "ui", "workspace", "web");
const read = (name) => new vm.Script(fs.readFileSync(path.join(WEB, name), "utf8"), { filename: name });
const DATA = ["store.js", "starter.js", "reading.js", "giving.js", "due.js"].map(read);
const PAGES = ["blocks.js", "review.js", "brief.js", "connections.js", "rules.js", "handing.js", "lectures.js", "sites.js", "writing.js", "courses.js", "asking.js", "skills.js", "forms.js", "coursework.js", "ops.js"].map(read);
const PLAY = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const FOLDER = "C:\\Users\\me\\Documents\\ENGL 110";
const LECTURES = "C:\\data\\fetched\\panopto\\ENGL 110";
const KEY = "claude_code:made-up";
const ON = { name: "Made-up Sonnet", plan: "your Claude plan", company: "Anthropic" };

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
const labels = (node) => buttons(node).filter((one) => words(one)).map((one) => `${words(one)}${one.disabled ? " (off)" : ""}`);
const said = (node, cls) => find(node, has(cls)).map(words);
const tick = (ms = 0) => new Promise((done) => setTimeout(done, ms));
const copy = (value) => JSON.parse(JSON.stringify(value));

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
    choices: plain("choices"), confirm: async (asked) => { rec.confirms.push(asked); return rec.answer; }, menu: () => {},
    dialog: (spec) => { rec.dialogs.push(spec); return { close() {}, pane: {} }; }, draggable: (node) => node, droppable: (node) => node, sync() {}, wear: () => ({}),
  };
}

// ------------------------------------------------------------ the workspace, and the app's side

async function open(listing, { text = "" } = {}) {
  const kept = { text, listing, briefs: [], startRefuse: "", kept: [], where: [] };
  const api = {
    load: async () => ({ text: kept.text, kept: true }), save: async (next) => { kept.text = next; return true; }, samples: async () => "C:/Noir/samples",
    runtime: async () => ({ connected: true, why: "", model: "the built-in model" }),
    start: async (brief) => { kept.briefs.push(copy(brief)); return kept.startRefuse ? { ok: false, why: kept.startRefuse } : { ok: true, way: "text" }; }, answer() {}, stop() {},
    pick: async () => "", pick_files: async () => [], describe: async () => [], fit: async (briefs) => briefs.map(() => ({ fit: "yes", way: "text", why: "", line: "", needs: "" })),
    open_file: async () => true, open_link: async () => true, connections: async () => kept.listing, check_connections: async () => kept.listing,
    material: async () => ({ ok: true, items: [] }), skills: async () => ({ skills: [], where: "" }),
    keep_where: async (asked) => { kept.where.push(asked); return { ok: true, path: `${asked.folder}\\${asked.name}.md` }; },
    keep_result: async (asked) => { kept.kept.push(asked); return { ok: true, path: `${asked.folder}\\${asked.name}.md`, folder: asked.folder, also: [], left: [] }; },
  };
  const rec = { toasts: [], dialogs: [], confirms: [], answer: true };
  const layer = new Fake("div", "layer", []);
  const window = { noir: {}, pywebview: { api }, addEventListener() {} };
  const context = vm.createContext({ window, crypto: globalThis.crypto, setTimeout, clearTimeout, setInterval() {}, console, URL, navigator: {}, requestAnimationFrame() {}, Date,
    document: { getElementById: () => layer, querySelector: () => null } });
  for (const script of DATA) script.runInContext(context);
  window.noir.kit = kit(rec);
  const went = [];
  const reviews = [];
  let route = "";
  window.noir.app = { render() {}, go: (to) => { went.push(to); route = to; }, select() {}, selected: () => null, route: () => route, review: (id) => reviews.push(id) };
  window.noir.pages = { runs() {} };
  window.noir.models = { cards: () => [], ensure() {}, options: () => [], on: () => [], whyNot: () => "" };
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
  const agents = { writer: starter.agentOf("writer"), analyst: starter.agentOf("analyst") };
  return { window, ...window.noir, kept, rec, went, reviews, press, agents };
}

const thing = (title) => PLAY.listing.due.items.find((one) => one.title === title);
// The Assignments list folds (25 December 2026): a course is a line that opens, and its things stand in groups of which only
// "To do" is open. These plays read the list as a user who opened everything would have it: each fold is pressed, by its own
// button. What is folded at first is read apart, with `folded`.
const unfold = (w) => { for (let n = 0; n < 500; n += 1) { const shut = find(w.coursework.page(), (one) => has("cw-fold")(one) && one.attrs["aria-expanded"] === "false")[0]; if (!shut) return; shut.run(); } };
const page = (w) => { unfold(w); const drawn = w.coursework.page(); return { all: drawn, detail: find(drawn, has("cw-detail"))[0] || null }; };
const choose = async (w, title) => { unfold(w); const row = find(w.coursework.page(), has("cw-row")).find((one) => words(find(one, has("cw-title"))[0]) === title); if (!row) throw new Error(`no row ${title}`); await row.run(); await tick(); };
const heads = (detail) => find(detail, has("cw-head")).map((one) => words(one));
const quiet = (node) => find(node, (one) => one.tag === "p" && has("part-quiet")(one)).map((one) => one.kids.filter((kid) => !(kid instanceof Fake && kid.tag === "button")).map(words).join(""));

function shown(w) {
  // The open thing's draft, as it is drawn: what is under its own tab, "The draft", which is pressed if another is open.
  let detail = page(w).detail;
  const tab = find(detail, has("cw-tab")).find((one) => words(one) === "The draft");
  if (!tab) return null;
  if (!has("on")(tab)) { tab.run(); detail = page(w).detail; }
  const mine = find(detail, has("cw-main"))[0].kids;
  return {
    nodes: mine,
    ver: said(mine, "cw-ver").map((one) => one.replace("Every version, and keeping it as a file", ""))[0] || "",
    note: said(mine, "cw-note")[0] || "",
    parts: find(mine, has("cw-part")).map((row) => ({ name: said(row, "cw-part-name")[0], tag: said(row, "cw-sure")[0], look: has("look")(row), text: said(row, "prose")[0] || "",
      cite: said(row, "cw-cite"), need: said(row, "cw-need"), flags: said(row, "cw-flag"), box: find(row, (one) => one.tag === "textarea").length })),
    loose: find(mine, has("cw-loose")).flatMap((one) => said(one, "cw-flag")),
    quiet: quiet(mine), bad: find(mine, (one) => one.tag === "p" && has("bad")(one)).map(words), buttons: labels(mine),
    trail: find(mine, (one) => has("trail")(one) || has("live")(one)).length, approval: said(mine, "approval"),
    place: find(mine, (one) => one.tag === "input").map((one) => one.placeholder),
  };
}

// One version in review at most, and exactly one for a task in review: R1's rule, which a rewritten part must keep.
function rules(w) {
  const wrong = [];
  for (const task of w.store.all("tasks")) {
    const waiting = w.store.all("artifacts").filter((one) => one.task === task.id && one.state === "review");
    if (waiting.length > 1) wrong.push(`${task.title}: ${waiting.length} versions in review`);
    if (task.status === "review" && waiting.length !== 1) wrong.push(`${task.title}: in review with ${waiting.length} versions in review`);
  }
  return wrong;
}

// Workflow, as it says a task's runs: each column in hand with where it stands and what its review step says, and each finished card's standing.
function workflow(w, task) {
  // Workflow lists every job and draws the one that is open: each of this task's runs is opened in turn, and read.
  const hand = [], over = [];
  const yours = (node) => has("node")(node) && has("you")(node);
  const mine = new Set(w.store.all("executions").filter((one) => one.task === task.id).map((one) => one.id));
  for (const id of w.ops.jobs().filter((one) => mine.has(one))) {
    w.ops.show(id);
    const col = find(find(w.ops.page(), has("job-open"))[0], has("col"))[0];
    if (!col) continue;
    if (has("over")(col)) over.push(said(col, "outc-foot")[0] || "");
    else hand.push({ state: said(col, "col-state")[0], review: find(col, yours).map((node) => [said(node, "node-line")[0] || "", labels(node)])[0] || null });
  }
  return { hand, over, listed: find(w.ops.page(), has("job")).map((row) => said(row, "job-what")[0]).filter((name) => name === task.title).length };
}

const hear = (w, task, events) => { const run = w.store.runOf(task.id); for (const event of events) w.store.heard({ ...copy(event), run: run.id }); };
const versions = (w, task) => w.store.artifactsOf(task.id).slice().reverse().map((one) => ({ state: one.state, by: one.by, edited: Boolean(one.edited), from: one.from ? w.store.artifactsOf(task.id).slice().reverse().findIndex((each) => each.id === one.from) + 1 : 0,
  parts: one.draft ? one.draft.parts.map((part) => [part.part, part.by, part.answer]) : null, flags: one.draft ? one.draft.flags.map((flag) => [flag.part, flag.kind]) : null, text: one.text, answer: one.answer, draft: one.draft ? copy(one.draft) : null }));

// What Noir has made of a thing, as its row on Home says it: the words of its "noir" tag, and whether it is marked as ready.
function homeRow(w, title) {
  const row = find(w.connections.duePanel(), has("due-row")).find((one) => words(find(one, has("due-title"))[0].kids[0]) === title);
  return row ? find(row, has("noir")).map((tag) => [tag.cls, words(tag)]) : null;
}

// ------------------------------------------------------------ the play

async function play() {
  const w = await open(PLAY.listing);
  const out = { wrong: [] };
  const check = (at) => out.wrong.push(...rules(w).map((line) => `${at}: ${line}`));
  const { store } = w;
  w.courses.make({ source: "canvas", name: "ENGL 110", from: "Canvas" }, FOLDER);
  const space = store.all("spaces").find((one) => one.course);
  const essay = thing("Essay draft");
  const writer = w.agents.writer;

  // Nothing added yet: a draft is written from what the assignment asks, so there is nothing to press.
  await choose(w, "Essay draft");
  // The second pass at the look (22 December 2026): each course with where the user stands in it as its place tells it, the way to
  // the course's own Space, and the open thing's two tabs, "What it asks" first while there is no draft.
  const tabs = () => find(page(w).detail, has("cw-tab")).map((one) => `${words(one)}${has("on")(one) ? " (on)" : ""}`);
  out.look = { courses: find(page(w).all, has("cw-course-row")).map((row) => [said(row, "cw-course")[0], said(row, "cw-grade")[0] || ""]), tabs: tabs(), about: labels(page(w).all).filter((one) => one === "About").length };
  await w.press(page(w).all, "About");
  out.look.went = w.went.slice(-1)[0] === `space/${space.id}`;
  w.went.length = 0;
  out.look.home = homeRow(w, "Essay draft");
  out.bare = { heads: heads(page(w).detail), quiet: shown(w).quiet, buttons: shown(w).buttons };
  out.look.pressed = tabs();  // the draft's tab, pressed: it stays open for this thing
  await w.press(page(w).detail, "What it asks");
  out.look.back = [tabs(), heads(page(w).detail)];
  // The store refuses it too, whoever asks: with only a folder there is nothing that says what is asked.
  out.bare.store = await store.draft(space.id, essay);
  out.bare.tasks = store.all("tasks").filter((one) => one.draft).length;

  // Its instructions, pasted; and a folder of lectures a place handed over, which only the reader of documents may read so far.
  const asks = store.createResource({ space: space.id, name: "Essay draft · instructions", kind: "note", where: PLAY.asks, about: essay });
  const lectures = store.createResource({ space: space.id, name: "Lectures · Panopto", kind: "folder", where: LECTURES, from: { key: "panopto", course: "ENGL 110" } });
  out.local = { quiet: shown(w).quiet, buttons: shown(w).buttons };
  await w.press(shown(w).nodes, "Open Agents");
  out.local.went = w.went.slice();

  // The Writer set to a plan's model, as its form sets it.
  store.updateAgent(writer.id, { model: KEY, on: ON });
  out.ready = { quiet: shown(w).quiet, buttons: shown(w).buttons };
  out.before = { may: store.access(space.id, writer.id).map((one) => one.name), tasks: store.all("tasks").filter((one) => one.draft).length };

  // The press asks first, and says what is given and where it goes. A no starts nothing and gives nothing.
  w.rec.answer = false;
  await w.press(shown(w).nodes, "Draft it");
  out.asked = { title: w.rec.confirms[0].title, text: w.rec.confirms[0].text, yes: w.rec.confirms[0].yes, briefs: w.kept.briefs.length,
    may: store.access(space.id, writer.id).map((one) => one.name), tasks: store.all("tasks").filter((one) => one.draft).length };

  // A yes the engine refuses: no task is left behind, and what it would have read is not left given.
  w.rec.answer = true;
  w.kept.startRefuse = "Sign in to Claude Code first.";
  await w.press(shown(w).nodes, "Draft it");
  out.refused = { bad: shown(w).bad, tasks: store.all("tasks").filter((one) => one.draft).length, may: store.access(space.id, writer.id).map((one) => one.name), buttons: shown(w).buttons };
  w.kept.startRefuse = "";
  w.kept.briefs.length = 0;

  // A yes: the engine is handed the draft.
  await w.press(shown(w).nodes, "Draft it");
  const task = store.all("tasks").find((one) => one.draft);
  out.started = { brief: w.kept.briefs[0], task: { title: task.title, draft: task.draft, about: task.about, status: task.status, question: Boolean(task.question), brief: task.brief },
    may: store.access(space.id, writer.id).map((one) => one.name).sort(), who: store.assignee(task.id).name, since: store.dayOfThing(thing("Reading response")), until: store.dayOfThing(essay) };
  check("started");

  // While it runs: the engine's own steps here, and each step in Workflow with who did it.
  const first = PLAY.first;
  hear(w, task, first.slice(0, -1));
  out.running = { buttons: shown(w).buttons, trail: shown(w).trail, parts: shown(w).parts.length };
  const column = w.ops.page();
  out.workflow = find(column, has("node")).map((node) => ({ label: said(node, "node-label")[0], by: said(node, "node-by")[0] || "" }));
  // Workflow is a list of jobs with one open: the job just started is the open one, and each step says at its left whose it is.
  const whose = (node) => { const who = find(node, has("node-who"))[0]; return !who ? "" : has("code")(who) ? "code" : has("you")(who) ? "you" : find(who, (one) => one.tag === "avatar").length ? "face" : "?"; };
  out.jobs = { rows: find(column, has("job")).map((row) => [row.cls, said(row, "job-what")[0], said(row, "job-sub")[0].replace(/\d\d:\d\d/, "HH:MM")]), open: find(column, has("job-open")).length,
    title: said(find(column, has("job-open"))[0], "col-task")[0], crumb: said(column, "col-crumb")[0].replace(/\d\d:\d\d/, "HH:MM"), whose: find(column, has("node")).map(whose), cols: find(column, has("col")).length };
  out.jobs.home = homeRow(w, "Essay draft");
  out.jobs.listRow = find(page(w).all, has("cw-row")).filter((row) => said(row, "cw-title")[0] === "Essay draft").map((row) => said(row, "cw-made"))[0];
  out.workflowKids = find(column, has("kid")).map(words).length;
  hear(w, task, first.slice(-1));
  check("finished");

  // The draft, part by part.
  out.jobs.ready = { home: homeRow(w, "Essay draft"), tabs: find(page(w).detail, has("cw-tab")).map((one) => `${words(one)}${has("on")(one) ? " (on)" : ""}`),
    whose: find(w.ops.page(), has("node")).map(whose), row: find(w.ops.page(), has("job")).map((row) => [row.cls, said(row, "job-sub")[0].replace(/\d\d:\d\d/, "HH:MM")])[0] };
  out.drafted = { ...shown(w), nodes: undefined, status: task.status, versions: versions(w, task),
    blocks: find(page(w).detail, (one) => one.cls.split(" ").includes("block") && one.cls.split(" ").includes("task")).length };
  out.needs = store.attention ? store.attention().length : null;

  // A part rewritten: Noir's version is kept as it wrote it, and the user's waits in its place.
  await w.press(shown(w).nodes, "Rewrite this part", 1);
  const editing = shown(w);
  out.editing = { boxes: editing.parts.map((part) => part.box), buttons: editing.buttons, value: find(editing.nodes, (one) => one.tag === "textarea")[0].value };
  const box = find(shown(w).nodes, (one) => one.tag === "textarea")[0];
  box.value = PLAY.mine;
  box.listeners.input();
  out.keptTyping = find(shown(w).nodes, (one) => one.tag === "textarea")[0].value;  // a redraw keeps what is typed
  await w.press(shown(w).nodes, "Keep my words");
  check("edited");
  out.edited = { ...shown(w), nodes: undefined, status: task.status, versions: versions(w, task), workflow: workflow(w, task) };
  await w.press(w.ops.page(), "Review");
  out.edited.reviews = w.reviews.slice();
  w.reviews.length = 0;
  // A second change is made to the user's own version: no version more.
  await w.press(shown(w).nodes, "Rewrite this part", 0);
  const again = find(shown(w).nodes, (one) => one.tag === "textarea")[0];
  again.value = `${again.value} Checked by me.`;
  again.listeners.input();
  await w.press(shown(w).nodes, "Keep my words");
  check("edited again");
  out.editedAgain = { versions: versions(w, task).map((one) => [one.state, one.by, one.edited]), tags: shown(w).parts.map((part) => part.tag), ver: shown(w).ver };
  // Cancelled, a rewrite changes nothing; an empty part is refused; a version that no longer waits can't be changed.
  await w.press(shown(w).nodes, "Rewrite this part", 2);
  const dropped = find(shown(w).nodes, (one) => one.tag === "textarea")[0];
  dropped.value = "Typed, and then thought better of.";
  dropped.listeners.input();
  await w.press(shown(w).nodes, "Cancel");
  const waiting = store.inReview(task.id);
  out.guards = { afterCancel: versions(w, task).length, cancelled: waiting.draft.parts[2].answer, empty: store.editPart(waiting.id, 2, "  "), earlier: store.editPart(store.artifactsOf(task.id).slice().reverse()[0].id, 0, "Mine now."),
    same: store.editPart(waiting.id, 2, waiting.draft.parts[2].answer).ok, versions: versions(w, task).length };

  // Sent back with what to change: the engine gets the draft as it stands, part by part, with whose each part is.
  w.kept.briefs.length = 0;
  const empty = shown(w);
  const change = find(empty.nodes, (one) => one.tag === "input")[0];
  await w.press(empty.nodes, "Send");
  out.emptyNote = { briefs: w.kept.briefs.length, focused: change.focused || 0, bad: shown(w).bad };
  const note = find(shown(w).nodes, (one) => one.tag === "input")[0];
  note.value = "Make part 3 shorter.";
  note.listeners.input();
  await w.press(shown(w).nodes, "Send");
  out.sentBack = { brief: w.kept.briefs[0], running: shown(w).buttons, states: versions(w, task).map((one) => one.state) };
  check("sent back");
  // While it is written again nothing can be changed.
  out.whileRunning = store.editPart(waiting.id, 0, "Changed while it runs.");
  hear(w, task, PLAY.again);
  check("written again");
  out.rewritten = { ...shown(w), nodes: undefined, status: task.status, versions: versions(w, task), workflow: workflow(w, task) };

  // Checked by the user: it is theirs to use, and nothing more is offered to change.
  await w.press(shown(w).nodes, "Every version, and keeping it as a file");
  out.reviews = w.reviews.slice();
  const review = w.review.page(task.id);
  await tick(); await tick();
  out.review = { buttons: labels(w.review.page(task.id)), keep: said(w.review.page(task.id), "review-keep"), name: w.giving.keptName(task), where: w.kept.where.slice() };
  await w.press(shown(w).nodes, "I've checked it");
  check("checked");
  out.checked = { status: task.status, states: versions(w, task).map((one) => one.state), buttons: shown(w).buttons, quiet: shown(w).quiet, parts: shown(w).parts.length, workflow: workflow(w, task) };
  out.jobs.checked = homeRow(w, "Essay draft");
  void review;

  // Saved and opened again: the draft is as it stood.
  await tick(360);  // the workspace is saved a moment after the last change
  const reopened = await open(PLAY.listing, { text: w.kept.text });
  const kept = reopened.store.all("tasks").find((one) => one.draft);
  out.reopened = { versions: versions(reopened, kept).map((one) => [one.state, one.by, one.parts]), status: kept.status, same: JSON.stringify(versions(reopened, kept)) === JSON.stringify(versions(w, task)) };
  // In a window where no tab of this thing was ever pressed, its draft is the tab that is open, and another thing's is not.
  const tabsOf = (v) => find(page(v).detail, has("cw-tab")).map((one) => `${words(one)}${has("on")(one) ? " (on)" : ""}`);
  await choose(reopened, "Essay draft");
  out.reopened.tabs = tabsOf(reopened);
  await choose(reopened, "Reading response");
  out.reopened.other = tabsOf(reopened);
  // Workflow in that window: two jobs in hand, and the one that starts while the page is up is the one that opens.
  const opened = (v) => said(find(v.ops.page(), has("job-open"))[0], "col-task")[0] || said(find(v.ops.page(), has("job-open"))[0], "outc-title")[0] || "";
  const firstTask = reopened.starter.taskOf("analyst"), secondTask = reopened.starter.taskOf("scout");
  await reopened.store.startTask(firstTask.id);
  out.reopened.flow = [opened(reopened)];
  await reopened.store.startTask(secondTask.id);
  out.reopened.flow.push(opened(reopened), [firstTask.title, secondTask.title]);
  reopened.ops.show(reopened.store.runOf(firstTask.id).id);  // and one asked for by its run is shown, whatever started since
  out.reopened.flow.push(opened(reopened));

  // A draft that stopped before it was whole is kept, never one to check off, and the way on is to draft it again.
  w.courses.make({ source: "canvas", name: "MATH 240", from: "Canvas" }, "");
  const math = store.all("spaces").find((one) => one.course && one.course.name === "MATH 240");
  const set = thing("Problem set 9");
  store.createResource({ space: math.id, name: "Problem set 9 · instructions", kind: "note", where: PLAY.asks, about: set });
  await choose(w, "Problem set 9");
  await w.press(shown(w).nodes, "Draft it");
  const second = store.all("tasks").find((one) => one.draft && one.space === math.id);
  hear(w, second, PLAY.incomplete);
  check("incomplete");
  out.incomplete = { status: second.status, bad: shown(w).bad, buttons: shown(w).buttons, parts: shown(w).parts.length, states: versions(w, second).map((one) => one.state) };
  w.kept.briefs.length = 0;
  await w.press(shown(w).nodes, "Draft it again");
  out.again = { briefs: w.kept.briefs.length, tasks: store.all("tasks").filter((one) => one.draft && one.space === math.id).length, confirms: w.rec.confirms.length, before: "before" in (w.kept.briefs[0].draft || {}) };
  hear(w, second, PLAY.failed);
  check("failed");
  out.failed = { status: second.status, bad: shown(w).bad, buttons: shown(w).buttons };

  // Cancelled while it waits, a draft is gone from the page, and the thing can be drafted afresh as a task of its own.
  w.courses.make({ source: "canvas", name: "BIO 201", from: "Canvas" }, "");
  const bio = store.all("spaces").find((one) => one.course && one.course.name === "BIO 201");
  const lab = thing("Lab report 3");
  store.createResource({ space: bio.id, name: "Lab report 3 · instructions", kind: "note", where: PLAY.asks, about: lab });
  await choose(w, "Lab report 3");
  await w.press(shown(w).nodes, "Draft it");
  const dropped3 = store.all("tasks").find((one) => one.draft && one.space === bio.id);
  hear(w, dropped3, PLAY.first);
  store.cancelTask(dropped3.id);
  out.cancelled = { status: dropped3.status, buttons: shown(w).buttons, parts: shown(w).parts.length, bad: shown(w).bad };
  await w.press(shown(w).nodes, "Draft it");
  const inBio = store.all("tasks").filter((one) => one.draft && one.space === bio.id);
  const third = inBio.find((one) => one.id !== dropped3.id);
  Object.assign(out.cancelled, { tasks: inBio.length, newest: third ? third.status : "none" });
  check("cancelled");

  // The user's own version, checked as it is: Workflow says the draft was approved, under the run that wrote it.
  hear(w, third, PLAY.first);
  await w.press(shown(w).nodes, "Rewrite this part", 0);
  const mineToo = find(shown(w).nodes, (one) => one.tag === "textarea")[0];
  mineToo.value = "Peak-day demand is 22,500 m³, by my own working.";
  mineToo.listeners.input();
  await w.press(shown(w).nodes, "Keep my words");
  await w.press(shown(w).nodes, "I've checked it");
  check("own version checked");
  out.own = { states: versions(w, third).map((one) => [one.state, one.by]), status: third.status, workflow: workflow(w, third) };

  // Who a draft goes to: an agent on a plan before one on this computer, whichever joined the Space first.
  const extra = store.createSpace({ name: "Extra" });
  const local = store.createAgent({ name: "Local hand", capabilities: ["text"] });
  store.addToSpace(local.id, extra.id);
  store.addToSpace(writer.id, extra.id);
  out.who = { first: store.drafters(extra.id).map((one) => one.name), goes: store.drafterFor(extra.id).name, named: store.drafterFor(extra.id, local.id).name };

  // An exam has no draft: Noir takes none.
  store.createResource({ space: bio.id, name: "Quiz 6 · what it covers", kind: "note", where: "Chapters 4 and 5.", about: thing("Quiz 6") });
  await choose(w, "Quiz 6");
  out.exam = { heads: heads(page(w).detail), draft: shown(w) };
  void lectures; void asks;
  return out;
}

async function main() {
  let out;
  try { out = await play(); } catch (error) { out = { error: String(error && error.stack || error) }; }
  process.stdout.write(JSON.stringify(out));
}

main();
