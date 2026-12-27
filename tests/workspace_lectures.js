"use strict";

// Plays the workspace's own page scripts with no page through a course's lectures: the course's own page, notes of one
// lecture, Home's news of a new one, the place's card and its form, and the folder that joins the course's Space. The app's
// side is a stand-in that writes nothing and remembers everything it was asked. The play (listings a real Connections made
// at each point, and the real engine's events for notes made in parts) is the JSON file named on the command line; what
// came of it is printed as JSON for tests/test_workspace_lectures.py. NOIR_WEB names another copy of the page's scripts to play.
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const WEB = process.env.NOIR_WEB || path.join(__dirname, "..", "concierge", "ui", "workspace", "web");
const read = (name) => new vm.Script(fs.readFileSync(path.join(WEB, name), "utf8"), { filename: name });
const DATA = ["store.js", "starter.js", "reading.js", "giving.js", "due.js"].map(read);
const PAGES = ["blocks.js", "review.js", "brief.js", "connections.js", "rules.js", "handing.js", "lectures.js", "sites.js", "writing.js", "courses.js", "asking.js", "skills.js", "forms.js", "coursework.js", "ops.js", "pages.js"].map(read);
const PLAY = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const COURSE = "BIO 201";

let clock = Date.parse(PLAY.now);
class Clock extends Date {
  constructor(...args) { if (args.length) super(...args); else super(clock); }
  static now() { return clock; }
}

class Fake {
  constructor(tag, cls, kids) {
    Object.assign(this, { tag, cls: cls || "", kids, dataset: {}, style: {}, attrs: {}, title: "", disabled: false, hidden: false, listeners: {}, value: "", scrollHeight: 40, checked: false, placeholder: "" });
    this.classList = { add: (name) => { this.cls += ` ${name}`; }, remove() {}, toggle() {}, contains: (name) => this.cls.split(" ").includes(name) };
  }
  get children() { return this.kids; }
  setAttribute(key, value) { this.attrs[key] = value; }
  addEventListener(type, run) { this.listeners[type] = run; }
  append(...more) { for (const kid of flat(more)) this.kids.push(kid); }
  replaceChildren(...more) { this.kids = flat(more); }
  querySelectorAll(tag) { return find(this, (one) => one.tag === tag && one !== this); }
  querySelector() { return null; }
  focus() {}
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
    choices: (options, value, { onChange } = {}) => { const node = new Fake("choices", "", []); Object.assign(node, { options, value, pick: onChange }); return node; },
    confirm: async (asked) => { rec.confirms.push(copy({ title: asked.title, text: asked.text, yes: asked.yes })); return rec.answer; }, menu() {},
    dialog: (spec) => { rec.dialogs.push(spec); return { close() {}, pane: { querySelector: () => null } }; }, draggable: (node) => node, droppable: (node) => node, sync() {}, wear: () => ({}),
  };
}

async function open(listing, { lectures = PLAY.lectures, text = "", spaces = [COURSE], skills = PLAY.skills } = {}) {
  const kept = { text, briefs: [], finds: [], groups: [], follows: [], unfollows: [], gathers: [], listed: 0, handed: [], startRefuse: "", handRefuse: "", groupsGive: PLAY.groups, connects: [], signIns: [], lectures, skills };
  const api = {
    load: async () => ({ text: kept.text, kept: true }), save: async (next) => { kept.text = next; return true; }, samples: async () => "C:/Noir/samples",
    runtime: async () => ({ connected: true, why: "", model: "the built-in model" }),
    start: async (brief) => { kept.briefs.push(copy(brief)); return kept.startRefuse ? { ok: false, why: kept.startRefuse } : { ok: true, way: "text" }; }, answer() {}, stop() {},
    fit: async (briefs) => briefs.map(() => ({ fit: "yes", way: "text", why: "", line: "", needs: "" })), describe: async () => [],
    connections: async () => listing, check_connections: async () => listing, material: async () => ({ ok: true, items: [] }), skills: async () => ({ skills: kept.skills, where: "" }),
    connect: async (key, way, values) => { kept.connects.push([key, way, copy(values)]); return { ok: true, listing }; }, sign_in_place: async (key) => { kept.signIns.push(key); return { ok: true, waiting: true, listing }; },
    course_whole: async (sources, name) => (name === COURSE ? copy(PLAY.sheet) : { ok: false, why: "" }),
    place_groups: async (key, course) => { kept.groups.push([key, course]); return copy(kept.groupsGive); },
    follow_course: async (key, course, picks) => { kept.follows.push([key, course, copy(picks)]); return { ok: true, folder: PLAY.folders[course] || "", listing }; },
    unfollow_course: async (key, course) => { kept.unfollows.push([key, course]); return { ok: true, listing }; },
    gather_course: async (key, course) => { kept.gathers.push([key, course]); return listing; },
    find_lectures: async (key, on) => { kept.finds.push([key, on]); return { ok: true, listing: on ? PLAY.found : PLAY.stopped }; },
    course_lectures: async (course) => { kept.listed += 1; return copy(kept.lectures[course] || { ok: true, places: [] }); },
    lecture_material: async (key, course, ident) => { kept.handed.push([key, course, ident]); return kept.handRefuse ? { ok: false, why: kept.handRefuse } : copy(PLAY.material); },
  };
  const rec = { toasts: [], dialogs: [], confirms: [], answer: true };
  const layer = new Fake("div", "layer", []);
  const window = { noir: {}, pywebview: { api }, addEventListener() {} };
  const context = vm.createContext({ window, crypto: globalThis.crypto, setTimeout, clearTimeout, setInterval() {}, console, URL, navigator: {}, requestAnimationFrame() {}, Date: Clock,
    document: { getElementById: () => layer, querySelector: () => null } });
  for (const script of DATA) script.runInContext(context);
  window.noir.kit = kit(rec);
  const went = [];
  let route = "";
  window.noir.app = { render() {}, go: (to) => { went.push(to); route = to; }, select() {}, selected: () => null, route: () => route, review: (task, version) => { went.push(["review", task, version]); } };
  window.noir.guide = { card: () => null };
  window.noir.models = { cards: () => [], ensure() {}, options: () => [], on: () => [], whyNot: () => "" };
  for (const script of PAGES) script.runInContext(context);
  await window.noir.store.start();
  const { store, starter } = window.noir;
  if (!text) starter.skipAll();
  // A Space for each course this play says has one, made before the app's side says what is connected.
  if (!text) for (const name of spaces) { const space = store.createSpace({ name, course: { source: "canvas", name } }); store.quietly(() => { for (const who of ["writer", "analyst"]) store.addMember ? store.addMember(space.id, starter.agentOf(who).id) : store.addToSpace(starter.agentOf(who).id, space.id); }); }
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
  const w = { window, ...window.noir, kept, rec, went, press, agents: { writer: starter.agentOf("writer"), analyst: starter.agentOf("analyst") } };
  w.hear = async (next) => { listing = next; window.noir.connections.heard(next); await tick(); };
  w.spaceOf = (name = COURSE) => store.all("spaces").find((one) => one.course && one.course.name === name);
  w.course = async (name = COURSE) => { w.coursework.toCourse({ name }); w.coursework.page(); await tick(); await tick(); w.coursework.page(); await tick(); return find(w.coursework.page(), has("cw-detail"))[0]; };
  w.action = async (label) => { const spec = rec.dialogs[rec.dialogs.length - 1]; const back = await spec.actions.find((one) => one.label === label).run(); await tick(); await tick(); return back; };
  return w;
}

const headsOf = (detail) => said(detail, "cw-head");
const rowsOf = (detail) => find(detail, has("lec")).map((row) => [said(row, "lec-when")[0], said(row, "lec-what")[0], said(row, "lec-long")[0], words(find(row, has("lec-do"))[0])]);
const topOf = (detail) => find(detail, has("lec-top")).map((one) => [words(find(one, (kid) => kid.tag === "p")[0]), labels(one)]);
const inSpace = (w, name = COURSE) => { const space = w.spaceOf(name); return space ? w.store.resourcesIn(space.id).map((one) => [one.name, one.kind, one.where, w.store.allowed(one.id).map((who) => who.name)]) : null; };

// ------------------------------------------------------------ the plays

async function coursePage() {
  // A course whose folder was found: every lecture with its day, how long it is and what can be done, and what else can be pressed.
  const w = await open(PLAY.found);
  const detail = await w.course();
  const out = { went: w.went.slice(-1), on: find(w.coursework.page(), (one) => has("cw-row")(one) && has("on")(one)).length, heads: headsOf(detail).slice(0, 2), top: topOf(detail), rows: rowsOf(detail), more: said(detail, "lec-more"), listed: w.kept.listed, why: find(detail, (one) => has("lec-says")(one) && words(one) === "No captions yet").map((one) => one.title) };
  find(detail, has("lec-more"))[0].run();
  const all = await w.course();
  out.unfolded = { rows: rowsOf(all).length, open: find(all, has("lec-more"))[0].attrs["aria-expanded"] };
  find(all, has("lec-more"))[0].run();
  out.foldedAgain = rowsOf(await w.course()).length;
  // Drawn again with nothing changed, nothing is asked again; once the app's side has looked again, it is.
  const before = w.kept.listed;
  await w.course();
  out.askedAgain = w.kept.listed - before;
  w.kept.lectures = PLAY.lecturesNews;
  await w.hear(PLAY.news);
  const next = await w.course();
  out.news = { asked: w.kept.listed - before, rows: rowsOf(next).slice(0, 2), top: topOf(next)[0][0] };
  // Look now, and stop, which is asked about first.
  await find(next, (one) => one.title === "Look for new lectures now")[0].run();
  out.looked = w.kept.gathers;
  w.rec.answer = false;
  await w.press(next, "Stop reading them");
  const asked = w.rec.confirms.length;
  w.rec.answer = true;
  await w.press(next, "Stop reading them");
  out.stop = { first: asked, confirm: w.rec.confirms[0].title, unfollows: w.kept.unfollows };
  // While they are fetched, one with no words yet says so; a course of a term that is over offers nothing to do.
  const busy = copy(PLAY.news);
  busy.connections.find((one) => one.key === "panopto").state.follows.forEach((one) => { one.busy = true; });
  w.kept.lectures = PLAY.lecturesWaiting;
  await w.hear(busy);
  const during = await w.course();
  out.busy = { rows: rowsOf(during).slice(0, 2), top: topOf(during)[0][0], off: find(during, (one) => one.title === "Look for new lectures now")[0].disabled };
  return out;
}

async function unfound() {
  // Courses with no folder of their own yet, and one that several fit: said, with the way to choose.
  const w = await open(PLAY.found, { spaces: [COURSE, "MATH 240"] });
  const out = { none: topOf(await w.course("ENGL 110")), several: topOf(await w.course("MATH 240")), heads: headsOf(await w.course("ENGL 110")) };
  // Choosing: the place is asked only now, for this course; none of the ones it could not tell apart is ticked.
  w.kept.groupsGive = PLAY.groupsMath;
  await w.press(await w.course("MATH 240"), "Choose");
  const sheet = w.rec.dialogs[w.rec.dialogs.length - 1];
  const ticks = find(sheet.body, (one) => one.tag === "input");
  out.sheet = { asked: w.kept.groups, title: sheet.title, rows: said(sheet.body, "course-row"), ticked: ticks.map((one) => one.checked), who: said(sheet.body, "part-quiet").slice(-1) };
  ticks[1].checked = true; ticks[1].listeners.change();
  await w.action("Read them");
  out.chosen = { follows: w.kept.follows, space: inSpace(w, "MATH 240") };
  // A course with one folder named for it is ticked by itself; with no Space, the sheet says where they would go.
  await w.press(await w.course("ENGL 110"), "Choose a folder");
  const other = w.rec.dialogs[w.rec.dialogs.length - 1];
  out.noSpace = { ticked: find(other.body, (one) => one.tag === "input").map((one) => one.checked), who: said(other.body, "part-quiet").slice(-1) };
  await w.action("Read them");  // nothing ticked
  out.nothing = { toast: w.rec.toasts.slice(-1), follows: w.kept.follows.length };
  // Chosen for a course with no Space, they go in as its Space is made, for its reader of documents alone.
  const chosenFirst = copy(PLAY.found);
  const kept_ = chosenFirst.connections.find((one) => one.key === "panopto").state;
  kept_.follows.push({ ...kept_.follows[0], course: "ENGL 110", auto: false, folder: "C:\\data\\ENGL 110", fresh: [] });
  await w.hear(chosenFirst);
  w.courses.make({ source: "canvas", name: "ENGL 110", from: "Canvas" }, "");
  out.later = inSpace(w, "ENGL 110");
  // Looking for the folders is under way.
  const finding = copy(PLAY.signedIn);
  finding.connections.find((one) => one.key === "panopto").state.finding = true;
  await w.hear(finding);
  out.finding = said(await w.course("ENGL 110"), "part-quiet").filter((one) => one.startsWith("Looking"));
  // The user ended the finding: the one yes is there again, and one course alone can be chosen.
  await w.hear(PLAY.stopped);
  const over = await w.course("ENGL 110");
  out.stopped = { offer: find(over, has("cw-offer")).map((one) => [said(one, "part-quiet")[0], labels(one)]).slice(0, 1) };
  await w.press(over, PLAY.find);
  out.again = { finds: w.kept.finds, toast: w.rec.toasts.slice(-1) };
  // The assignment's own tab says one line of them, and leads to the course's page.
  await w.hear(PLAY.found);
  w.coursework.show("all");
  const thing = PLAY.found.due.items.find((one) => one.course === COURSE);
  w.coursework.open(thing.id);
  w.coursework.page(); await tick();
  const tab = find(find(w.coursework.page(), has("cw-detail"))[0], has("cw-tab")).find((one) => words(one) === "What it asks");
  if (tab && !has("on")(tab)) { tab.run(); await tick(); }
  const detail = find(w.coursework.page(), has("cw-detail"))[0];
  out.line = find(detail, has("cw-lectures")).map((one) => [words(one.kids[0]), labels(one)]);
  await w.press(detail, "See the lectures");
  out.toPage = { went: w.went.slice(-1), heads: headsOf(await w.course()).slice(0, 1) };
  return out;
}

async function folder() {
  // The folder found by itself joins the course's Space once, for its reader of documents alone; taken out, it stays out.
  const w = await open(PLAY.signedIn);
  const out = { before: inSpace(w) };
  await w.hear(PLAY.found);
  out.found = inSpace(w);
  await w.hear(PLAY.found);
  out.again = inSpace(w).length;
  out.others = w.store.all("spaces").filter((one) => w.store.resourcesIn(one.id).some((each) => each.from && each.from.key)).length;
  const held = w.store.resourcesIn(w.spaceOf().id).find((one) => one.from);
  w.store.deleteResource(held.id);
  await w.hear(PLAY.news);
  out.takenOut = inSpace(w);
  await tick(500);
  const reopened = await open(PLAY.found, { text: w.kept.text });
  await reopened.hear(PLAY.found);
  out.reopened = { space: inSpace(reopened), fed: reopened.spaceOf().fed };
  // Found before the course had a Space: it goes in as the Space is made.
  const late = await open(PLAY.found, { spaces: [] });
  out.late = { before: late.spaceOf() || null };
  late.courses.make({ source: "canvas", name: COURSE, from: "Canvas" }, "");
  out.late.after = inSpace(late);
  // Nobody there reads documents: it is given to nobody, and the page says what a Space is for where there is none.
  const none = await open(PLAY.found, { spaces: [] });
  out.noSpace = topOf(await none.course());
  return out;
}

async function notes() {
  // Notes of one lecture, on the press only: a task like any other, from the skill for lectures, given that lecture alone.
  const w = await open(PLAY.found);
  const space = w.spaceOf();
  const out = { briefsBefore: w.kept.briefs.length };
  const off = w.window.noir.rules.off;
  w.window.noir.rules.off = () => true;  // a course they said allows no AI at all
  out.noAI = buttons(await w.course()).filter((one) => words(one) === "Make notes").length;
  w.window.noir.rules.off = off;
  let detail = await w.course();
  const make = buttons(detail).filter((one) => words(one) === "Make notes");
  await Promise.all([make[0].run(), make[0].run()]);  // pressed twice in one breath: one start
  await tick(); await tick();
  const brief = w.kept.briefs[0];
  const task = w.store.all("tasks").find((one) => one.lecture);
  out.started = { briefs: w.kept.briefs.length, handed: w.kept.handed.slice(), task: { title: task.title, space: task.space === space.id, lecture: task.lecture, skill: task.skill, status: task.status }, who: w.store.assignee(task.id).name,
    brief: { task: brief.task.title, reads: brief.reads, gather: brief.gather, resources: brief.resources.map((one) => [one.name, one.kind, one.where, one.allowed]) }, toast: w.rec.toasts.slice(-1), confirms: w.rec.confirms.length,
    may: w.store.access(space.id, w.agents.writer.id).map((one) => one.name), analyst: w.store.access(space.id, w.agents.analyst.id).map((one) => one.name) };
  detail = await w.course();
  out.making = rowsOf(detail)[1];
  await w.press(detail, "Making notes\u2026");
  out.toWorkflow = w.went.slice(-1);
  for (const event of PLAY.noted) w.store.heard({ ...event, run: brief.run });
  detail = await w.course();
  out.ready = { row: rowsOf(detail)[1], lilac: find(detail, has("ready")).length, status: w.store.find("task", task.id).status };
  await w.press(detail, "Read the notes");
  out.review = w.went.slice(-1)[0].slice(0, 2).concat(w.went.slice(-1)[0][2] === w.store.artifactsOf(task.id)[0].id);
  w.store.approve(task.id);
  detail = await w.course();
  out.approved = { row: rowsOf(detail)[1], lilac: find(detail, has("ready")).length };
  // The next lecture's notes that ran out of room, and one whose try failed: each said as it is.
  await w.press(detail, "Make notes");
  const second = w.kept.briefs[1];
  for (const event of PLAY.cut) w.store.heard({ ...event, run: second.run });
  out.cut = rowsOf(await w.course())[2];
  await w.press(await w.course(), "Make notes");
  for (const event of PLAY.failed) w.store.heard({ ...event, run: w.kept.briefs[2].run });
  const tasks = w.store.all("tasks").length;
  out.failed = rowsOf(await w.course())[3];
  await w.press(await w.course(), "Make notes");  // the same task again, not another
  out.triedAgain = { tasks: w.store.all("tasks").length - tasks, briefs: w.kept.briefs.length, files: w.store.resourcesIn(space.id).filter((one) => one.from && one.from.lecture).length };
  // Refused by the engine, or by the place: nothing is left behind, and why is said.
  for (const event of PLAY.failed) w.store.heard({ ...event, run: w.kept.briefs[3].run });
  const r = await open(PLAY.found);
  const held = { tasks: r.store.all("tasks").length, resources: r.store.resourcesIn(r.spaceOf().id).length };
  r.kept.startRefuse = "Ollama isn't running.";
  await r.press(await r.course(), "Make notes");
  r.kept.startRefuse = ""; r.kept.handRefuse = "That file is gone.";
  await r.press(await r.course(), "Make notes");
  out.refused = { toasts: r.rec.toasts.slice(-2), left: [r.store.all("tasks").length - held.tasks, r.store.resourcesIn(r.spaceOf().id).length - held.resources], may: r.store.access(r.spaceOf().id, r.agents.writer.id).length };
  // And nobody is left allowed to read something that is not there.
  await tick(500);
  const saved = JSON.parse(r.kept.text), ids = new Set(saved.resources.map((one) => one.id));
  out.refused.loose = saved.memberships.flatMap((one) => one.resources).filter((id) => !ids.has(id)).length;
  // An agent on a plan: asked first, by the company's name. A no starts nothing.
  r.kept.handRefuse = "";
  r.store.updateAgent(r.agents.writer.id, { model: "claude:sonnet", on: { name: "Sonnet", plan: "your Claude plan", company: "Anthropic" } });
  r.rec.answer = false;
  await r.press(await r.course(), "Make notes");
  out.plan = { asked: r.rec.confirms.slice(-1)[0], briefs: r.kept.briefs.length, handed: r.kept.handed.length };
  r.rec.answer = true;
  await r.press(await r.course(), "Make notes");
  out.plan.after = r.kept.briefs.length;
  // With no Space for the course one is made, and said; with nobody who writes, or no such skill, that is said.
  const s = await open(PLAY.found, { spaces: [] });
  await s.press(await s.course(), "Make notes");
  out.noSpace = { space: Boolean(s.spaceOf()), toast: s.rec.toasts.slice(-1), started: s.kept.briefs.length };
  const n = await open(PLAY.found, { skills: [] });
  await n.press(await n.course(), "Make notes");
  out.noSkill = { toast: n.rec.toasts.slice(-1), handed: n.kept.handed.length };
  // A lecture short enough for one call: its notes are no rewrite of it either, so no "Before and after" is offered.
  const c = await open(PLAY.found);
  await c.press(await c.course(), "Make notes");
  for (const event of PLAY.short) c.store.heard({ ...event, run: c.kept.briefs[0].run });
  const tabs = labels(c.review.page(c.store.all("tasks").find((one) => one.lecture).id));
  out.short = { compared: tabs.includes("Before and after"), approve: tabs.some((one) => one.startsWith("Approve")) };
  // Sent back, a rewrite that ran out of room leaves the version it was made from waiting: that one is what is opened.
  const b = await open(PLAY.found);
  await b.press(await b.course(), "Make notes");
  for (const event of PLAY.noted) b.store.heard({ ...event, run: b.kept.briefs[0].run });
  const mine = b.store.all("tasks").find((one) => one.lecture);
  const first = b.store.inReview(mine.id).id;
  await b.store.sendBack(mine.id, "Shorter.");
  for (const event of PLAY.cut) b.store.heard({ ...event, run: b.kept.briefs[1].run });
  const row = rowsOf(await b.course())[1];
  await b.press(await b.course(), "Read the notes");
  out.sentBack = { says: row[3], waits: b.went.slice(-1)[0][2] === first };
  // Two who write in the course's Space: the free one is given the second lecture while the first is at work.
  const two = await open(PLAY.found);
  const second_ = two.store.createAgent({ name: "Second writer", role: "Writes", instructions: "", capabilities: ["text"], execution: "review", model: "local" });
  two.store.quietly(() => two.store.addToSpace(second_.id, two.spaceOf().id));
  await two.press(await two.course(), "Make notes");
  await two.press(await two.course(), "Make notes");
  out.free = two.kept.briefs.map((one) => one.agent.name);
  // The user's own skill for lectures comes before the app's.
  const own = await open(PLAY.found, { skills: [...PLAY.skills, { ...PLAY.skills.find((one) => one.starts === "lecture"), id: "mine", name: "My way", ask: "My own words.", shipped: false }] });
  await own.press(await own.course(), "Make notes");
  out.own = own.store.all("tasks").find((one) => one.lecture).skill.name;
  return out;
}

async function home() {
  // Home: a lecture put up since yesterday is one line of what is new, and a sign-in that is over needs the user.
  const w = await open(PLAY.found);
  const news = () => { const side = w.connections.homeSide(); return side ? find(side, has("news-row")).filter((row) => said(row, "news-what")[0].endsWith("was recorded")).map((row) => [said(row, "news-what")[0], said(row, "news-sub")[0]]) : null; };
  const out = { before: news() };
  clock = Date.parse(PLAY.newsAt) + 60000;
  await w.hear(PLAY.news);
  out.news = news();
  const row = find(w.connections.homeSide(), has("news-row")).find((one) => said(one, "news-what")[0].endsWith("was recorded"));
  row.run();
  out.leads = { went: w.went.slice(-1), heads: headsOf(await w.course()).slice(0, 1) };
  // Many at once are four and a count.
  const many = copy(PLAY.news);
  const mine = many.connections.find((one) => one.key === "panopto").state.follows.find((one) => one.course === COURSE);
  mine.fresh = [...Array(6).keys()].map((n) => ({ ...mine.fresh[0], id: `n${n}`, name: `Lecture ${n}` }));
  await w.hear(many);
  out.many = { rows: news().length, fine: said(w.connections.homeSide(), "side-fine").filter((one) => one.includes("more new")) };
  clock = Date.parse(PLAY.newsAt) + 2 * 24 * 3600 * 1000;
  await w.hear(PLAY.news);
  out.old = news();
  clock = Date.parse(PLAY.now);
  // Signed out: what needs the user counts it, and Home and the card have the one thing to press.
  const quiet = w.connections.wants();
  await w.hear(PLAY.signedOut);
  const panel = w.connections.duePanel();
  out.out = { wants: [quiet, w.connections.wants()], line: said(panel, "bad"), say: said(w.pages.render("home"), "h-say")[0] || "" };
  await w.press(panel, "Sign in again");
  out.signIns = w.kept.signIns;
  out.inCourse = said(w.connections.duePanel({ source: "canvas", name: COURSE }), "bad").length;
  return out;
}

async function card() {
  // The place's own card, and its form.
  const w = await open(PLAY.found);
  const cardOf = () => find(w.connections.page(), has("conn")).find((one) => words(one).includes("Panopto"));
  const lines = (node) => find(node, has("conn-list")).map((one) => [said(one, "fact-label")[0], said(one, "fact-value")[0], labels(one)]);
  const out = { found: { lines: lines(cardOf()), buttons: labels(cardOf()), need: said(cardOf(), "need").length } };
  await w.press(cardOf(), "See them");
  out.see = w.went.slice(-1);
  await w.press(cardOf(), "Look now");
  out.look = w.kept.gathers;
  w.rec.answer = false;
  await w.press(cardOf(), "Stop reading lectures");
  out.no = { confirm: w.rec.confirms.slice(-1)[0], finds: w.kept.finds.length };
  w.rec.answer = true;
  await w.press(cardOf(), "Stop reading lectures");
  out.stopped = { finds: w.kept.finds, lines: lines(cardOf()), buttons: labels(cardOf()), offer: said(find(cardOf(), has("cw-offer"))[0], "part-quiet") };
  await w.hear(PLAY.signedOut);
  out.out = labels(cardOf());
  // The form: its own title, the address its courses' links tell, the steps numbered, and what pressing it also does.
  const f = await open(PLAY.linked);
  const off = find(f.connections.page(), has("conn")).find((one) => words(one).includes("Panopto"));
  await f.press(off, "Connect Panopto");
  const spec = f.rec.dialogs[f.rec.dialogs.length - 1];
  const fields = find(spec.body, (one) => one.tag === "label" && has("field")(one));
  out.form = { title: spec.title, fields: fields.map((one) => [said(one, "field-label")[0], find(one, (kid) => kid.tag === "input")[0].value, said(one, "field-hint")[0]]), make: said(spec.body, "conn-make").map((one) => one.slice(0, 3)), finds: said(spec.body, "conn-finds") };
  return out;
}

async function main() {
  const out = {};
  for (const [name, play] of Object.entries({ coursePage, unfound, folder, notes, home, card })) {
    clock = Date.parse(PLAY.now);
    try { out[name] = await play(); } catch (error) { out[name] = { error: String(error && error.stack || error) }; }
  }
  process.stdout.write(JSON.stringify(out));
}

main();
