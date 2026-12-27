"use strict";

// Plays the workspace's own page scripts with no page through step 4 of the school pilot: a Space
// for each course a connected place names, "Start on it" on a thing that is due, questions asked of
// a Space's documents, skills made and changed, and a Space tied to a course in Edit Space. The app's
// side is a stand-in that writes nothing and remembers everything it was asked. The play (a listing
// the engine's own practice Connections made, the skills as the app lists them, and the engine's real
// events for a documents answer and for a failure) is the JSON file named on the command line; what
// came of it is printed as JSON for tests/test_workspace_school.py. NOIR_WEB names another copy of the
// page's scripts to play.
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const WEB = process.env.NOIR_WEB || path.join(__dirname, "..", "concierge", "ui", "workspace", "web");
const read = (name) => new vm.Script(fs.readFileSync(path.join(WEB, name), "utf8"), { filename: name });
const DATA = ["store.js", "starter.js", "reading.js", "giving.js", "due.js"].map(read);
const PAGES = ["blocks.js", "review.js", "brief.js", "connections.js", "rules.js", "handing.js", "lectures.js", "sites.js", "writing.js", "courses.js", "asking.js", "skills.js", "forms.js"].map(read);
const PLAY = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const FOLDER = "C:\\Users\\me\\Documents\\BIO 201";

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
const buttons = (node) => find(node, (one) => one.tag === "button");
const labels = (node) => buttons(node).map((one) => `${words(one)}${one.disabled ? " (off)" : ""}${one.attrs["aria-pressed"] === "true" ? " (on)" : ""}`);
const said = (node, cls) => find(node, (one) => one.cls.split(" ").includes(cls)).map(words);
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
    choices: plain("choices"), confirm: async (asked) => { rec.confirms.push(asked.title); return rec.answer; }, menu: () => {},
    dialog: (spec) => { rec.dialogs.push(spec); return { close() {}, pane: {} }; }, draggable: (node) => node, droppable: (node) => node, sync() {}, wear: () => ({}),
  };
}

// ------------------------------------------------------------ the workspace, and the app's side

async function open({ practiceSkills = false, text = "", ownSkills = [] } = {}) {
  const kept = { text, briefs: [], picks: [], fetched: [], opened: [], links: [], saves: [], deletes: [], adds: [], connections: 0, fetchRefuse: "", startRefuse: "" };
  let skillsTold = { skills: PLAY.skills.concat(ownSkills), where: practiceSkills ? "" : "C:\\data\\skills" };
  const api = {
    load: async () => ({ text: kept.text, kept: true }), save: async (next) => { kept.text = next; return true; }, samples: async () => "C:/Noir/samples",
    runtime: async () => ({ connected: true, why: "", model: "the built-in model" }),
    start: async (brief) => { kept.briefs.push(brief); if (kept.hold) await kept.hold; return kept.startRefuse ? { ok: false, why: kept.startRefuse } : { ok: true, way: "" }; }, answer() {}, stop() {},
    pick: async () => kept.picks.shift() || "", pick_files: async () => [], describe: async () => [],
    fit: async (briefs) => briefs.map(() => ({ fit: "yes", way: "text", why: "", line: "It can do this.", needs: "" })),
    open_file: async (place) => { kept.opened.push(place); return true; }, open_link: async (place) => { kept.links.push(place); return true; },
    connections: async () => { kept.connections += 1; return PLAY.listing; }, check_connections: async () => PLAY.listing,
    material: async () => ({ ok: true, items: [] }),
    fetch_material: async (key, what) => {
      kept.fetched.push([key, what]);
      return kept.fetchRefuse ? { ok: false, why: kept.fetchRefuse } : { ok: true, kind: "file", name: "Lab report 3 instructions", path: `C:\\data\\fetched\\${key}\\Lab report 3 instructions.txt`, words: 40, minutes: 0, what: "Instructions", from: "Canvas" };
    },
    skills: async () => skillsTold,
    save_skill: async (told) => {
      kept.saves.push(told);
      const made = { id: told.id || "my-skill", name: told.name, about: told.about, ask: told.ask, reads: told.reads ? "all" : "", keeps: told.keeps ? "file" : "", gather: told.gather, shipped: false, starts: told.starts || "" };
      skillsTold = { ...skillsTold, skills: skillsTold.skills.filter((one) => one.id !== made.id).concat([made]) };
      return { ok: true, skill: made, listing: skillsTold };
    },
    delete_skill: async (id) => { kept.deletes.push(id); skillsTold = { ...skillsTold, skills: skillsTold.skills.filter((one) => one.id !== id) }; return { ok: true, listing: skillsTold }; },
    add_skill: async (place) => { kept.adds.push(place); const made = { id: "from-elsewhere", name: "From elsewhere", about: "", ask: "Words.", reads: "", keeps: "", gather: [], shipped: false, starts: "" };
      skillsTold = { ...skillsTold, skills: skillsTold.skills.concat([made]) }; return { ok: true, skill: made, said: "Only its SKILL.md was added. 1 thing beside it in its folder was left where it is: Noir reads a skill's words, and runs nothing.", listing: skillsTold }; },
  };
  const rec = { toasts: [], dialogs: [], confirms: [], answer: true };
  const layer = new Fake("div", "layer", []);
  const window = { noir: {}, pywebview: { api }, addEventListener() {} };
  const context = vm.createContext({ window, crypto: globalThis.crypto, setTimeout, clearTimeout, setInterval() {}, console, URL, navigator: {}, requestAnimationFrame() {}, document: { getElementById: () => layer, querySelector: () => null } });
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
  return { window, ...window.noir, kept, rec, layer, went, home: starter.home().id, press, action, agents: { writer: starter.agentOf("writer"), analyst: starter.agentOf("analyst"), scout: starter.agentOf("scout") } };
}

const runOf = (w, brief) => brief.run;
const hear = (w, events, brief) => { for (const event of events) w.store.heard({ ...event, run: runOf(w, brief) }); };
const item = (title) => PLAY.listing.due.items.find((one) => one.title === title);

// ------------------------------------------------------------ the plays

async function courseSpaces() {
  const w = await open();
  const out = { asked: w.kept.connections };
  out.listed = w.courses.list().map((one) => ({ name: one.name, from: one.from, space: Boolean(one.space) }));
  out.line = words(w.courses.line());
  out.lineButtons = labels(w.courses.line());
  out.crew = w.courses.crew().all.map((one) => one.name);
  out.spacesBefore = w.store.all("spaces").length;
  w.courses.sheet();
  const sheet = w.rec.dialogs[w.rec.dialogs.length - 1];
  out.title = sheet.title;
  out.body = sheet.body.map(words);
  const rows = find(sheet.body, (one) => one.cls.split(" ").includes("course-row"));
  out.rows = rows.map((one) => words(find(one, (kid) => kid.cls === "course-name")));
  // Untick one course, and choose a folder for another; the third is made with no folder.
  const ticks = find(sheet.body, (one) => one.tag === "input");
  ticks[2].checked = false;
  ticks[2].listeners.change();
  w.kept.picks.push(FOLDER);
  const bio = find(sheet.body, (one) => one.cls.split(" ").includes("course-row"))[0];
  await w.press(bio, "Choose a folder");
  out.folderShown = words(find(sheet.body, (one) => one.cls.split(" ").includes("course-row"))[0]);
  out.offRow = labels(find(sheet.body, (one) => one.cls.split(" ").includes("course-row"))[2]);
  await w.action(sheet, "Make the Spaces");
  out.toast = w.rec.toasts[w.rec.toasts.length - 1];
  const made = w.store.all("spaces").filter((one) => one.course);
  out.made = made.map((one) => ({ name: one.name, course: one.course, keeps: one.keeps || "", members: w.store.members(one.id).map((who) => who.name),
    resources: w.store.resourcesIn(one.id).map((res) => ({ name: res.name, kind: res.kind, where: res.where, may: w.store.allowed(res.id).map((who) => who.name) })),
    tasks: w.store.tasksIn(one.id).length }));
  out.missingAfter = w.courses.missing().map((one) => one.name);
  out.lineAfter = words(w.courses.line());
  // What is due, in a course's Space, and on Home with the way to the course's Space.
  const bioSpace = made.find((one) => one.name === "BIO 201");
  const panel = w.connections.duePanel(bioSpace.course);
  out.coursePanel = { head: words(find(panel, (one) => one.tag === "h2")), rows: said(panel, "due-title"), stands: said(panel, "due-status"), subs: said(panel, "due-sub"), buttons: labels(panel) };
  const homePanel = w.connections.duePanel();
  out.homeRows = find(homePanel, (one) => one.cls.split(" ").includes("due-row")).map((row) => ({ text: words(row), buttons: labels(row) }));
  const lab = find(homePanel, (one) => one.cls.split(" ").includes("due-row")).find((row) => words(row).startsWith("Lab report 3"));
  out.homeRow = labels(lab);
  await w.press(lab, "BIO 201");
  out.went = w.went.slice();
  out.noPanel = w.connections.duePanel({ source: "canvas", name: "No such course" }) === null;
  // Saved and opened again: the courses stand as made.
  await tick(360);
  const again = await open({ text: w.kept.text });
  out.reopened = again.store.all("spaces").filter((one) => one.course).map((one) => ({ name: one.name, course: one.course, keeps: one.keeps || "" }));
  // A course is one course whichever place lists it (the second review of step 5): a Space tied to it at another place, however
  // that place writes it, is its Space; where two places each have one, each finds its own.
  const elsewhere = again.store.createSpace({ name: "Elsewhere", course: { source: "another-place", name: "math  240" } });
  const found = (source, name) => (again.store.spaceFor(source, name) || {}).id || null;
  out.otherPlace = { canvas: found("canvas", "MATH 240") === elsewhere.id, own: found("another-place", "MATH 240") === elsewhere.id, other: found("canvas", "MATH 241") };
  const own = again.store.createSpace({ name: "Math", course: { source: "canvas", name: "MATH 240" } });
  out.otherPlace.both = { canvas: found("canvas", "MATH 240") === own.id, elsewhere: found("another-place", "MATH 240") === elsewhere.id };
  return out;
}

async function startOn() {
  const w = await open();
  w.courses.make({ source: "canvas", name: "BIO 201", from: "Canvas" }, FOLDER);
  const bio = w.store.all("spaces").find((one) => one.course);
  const out = {};
  w.courses.startOn(item("Lab report 3"));
  await tick(); await tick(); await tick();
  const box = () => find(w.layer, (one) => one.tag === "textarea" && one.cls.includes("brief-box"))[0];
  const where = () => find(w.layer, (one) => one.tag === "select")[0];
  out.space = where().value === bio.id;
  out.text = box().value;
  out.skill = labels(w.layer).filter((one) => one.endsWith("(on)"));
  out.fetched = w.kept.fetched.slice();
  out.materials = said(w.layer, "mrow-words");
  // Your own words: the skill's words go, what was written in stays.
  await w.press(w.layer, "Your own words");
  out.ownWords = box().value;
  await w.press(w.layer, "What an assignment asks");
  out.backToSkill = box().value === out.text;
  await tick(320);  // who can do it is asked a moment after the last change
  out.next = said(w.layer, "next");
  out.start = await w.press(w.layer, "Start now");
  const sent = w.kept.briefs[w.kept.briefs.length - 1];
  if (!sent) return out;
  out.sent = { agent: sent.agent.name, task: sent.task, resources: sent.resources.map((one) => ({ name: one.name, kind: one.kind, allowed: one.allowed })), reads: sent.reads || "", keys: Object.keys(sent).sort() };
  out.taskSkill = w.store.task(w.store.all("tasks").find((one) => one.brief === out.text).id).skill;
  // A thing with nothing more to fetch: its title and date only, said; nothing is asked of the place.
  const asked = w.kept.fetched.length;
  w.courses.startOn(item("Midterm review session"));
  await tick(); await tick(); await tick();
  out.noRef = { fetched: w.kept.fetched.length - asked, lines: said(w.layer, "part-quiet").filter((one) => one.includes("gave only")) };
  w.brief.close(true);
  w.courses.startOn(PLAY.pasted);
  await tick(); await tick(); await tick();
  out.pasted = { fetched: w.kept.fetched.length - asked, space: where().value === bio.id, lines: said(w.layer, "part-quiet").filter((one) => one.includes("are in")) };
  w.brief.close(true);
  w.connections.heard(PLAY.together);
  out.together = w.courses.list().map((one) => [one.source, one.name]);
  w.connections.heard(PLAY.listing);
  // A course with no Space opens in Home's Space; a refused fetch says why, and nothing is added.
  w.kept.fetchRefuse = "Canvas has no such assignment, quiz or discussion any more, or this token may not read it.";
  w.courses.startOn(item("Problem set 9"));
  await tick(); await tick(); await tick();
  out.homeSpace = where().value === w.home;
  out.refused = { lines: said(w.layer, "part-quiet").filter((one) => one.startsWith("Its instructions")), materials: said(w.layer, "mrow-words").length };
  w.brief.close(true);
  // With a skill of the user's own made for it, theirs is chosen over Noir's.
  const mine = await open({ ownSkills: [{ id: "my-steps", name: "My assignment steps", about: "", ask: "My own way of setting out an assignment.", reads: "", keeps: "", gather: [], shipped: false, starts: "due" }] });
  mine.courses.startOn(item("Lab report 3"));
  await tick(); await tick(); await tick();
  out.ownSkill = { on: labels(mine.layer).filter((one) => one.endsWith("(on)")), text: find(mine.layer, (one) => one.tag === "textarea" && one.cls.includes("brief-box"))[0].value };
  return out;
}

async function asking() {
  const w = await open();
  w.courses.make({ source: "canvas", name: "BIO 201", from: "Canvas" }, FOLDER);
  const bio = w.store.all("spaces").find((one) => one.course);
  // A second folder in the Space that nobody was given: no question is handed it.
  w.store.createResource({ space: bio.id, name: "Other papers", kind: "folder", where: "C:\\Users\\me\\Documents\\Other papers" });
  const out = {};
  out.askers = w.store.askers(bio.id).map((one) => ({ agent: one.agent.name, folders: one.folders.map((folder) => folder.name) }));
  let panel = w.asking.panel(bio);
  out.head = words(find(panel, (one) => one.tag === "h2"));
  const box = () => find(w.asking.panel(bio), (one) => one.tag === "input")[0];
  out.placeholder = box().placeholder;
  out.quiet = said(panel, "part-quiet");
  // An empty question asks nothing.
  await w.press(panel, "Ask");
  out.empty = { briefs: w.kept.briefs.length, tasks: w.store.all("tasks").length };
  out.emptySays = said(w.asking.panel(bio), "bad").concat(said(w.asking.panel(bio), "ask-why"));
  // What the counts of tasks say: a question is none of them. (How many agents are working changes while it is answered, as it should.)
  const counts = () => { const { working, ...rest } = w.store.stats(); return JSON.stringify(rest); };
  const before = { stats: counts(), attention: w.store.attention().length, tasks: w.store.tasksIn(bio.id).length };
  panel = w.asking.panel(bio);
  const input = find(panel, (one) => one.tag === "input")[0];
  input.value = "What does the lab report need?";
  input.listeners.input();
  await w.press(panel, "Ask");
  const sent = w.kept.briefs[w.kept.briefs.length - 1];
  out.sent = { agent: sent.agent.name, task: sent.task, resources: sent.resources.map((one) => ({ name: one.name, kind: one.kind, where: one.where, allowed: one.allowed })) };
  const question = w.store.questionsIn(bio.id)[0];
  out.question = { status: question.status, title: question.title, inTasks: w.store.tasksIn(bio.id).length, statsSame: counts() === before.stats, attention: w.store.attention().length - before.attention };
  out.working = labels(w.asking.panel(bio));
  hear(w, PLAY.answered, sent);
  // What the agent says of itself: a question is none of its tasks, its current one or its failure.
  const analyst = w.store.assignee(question.id);
  const agentSays = () => ({ tasks: w.store.tasksOf(analyst.id).map((one) => one.title), current: (w.store.currentTask(analyst.id, bio.id) || {}).title || "", status: w.store.agentStatus(analyst) });
  out.agentAnswered = agentSays();
  panel = w.asking.panel(bio);
  out.answered = { prose: said(panel, "prose"), sources: said(panel, "ask-source"), buttons: labels(panel), status: w.store.task(question.id).status, run: w.store.runsOf(question.id)[0].state,
    outputs: w.store.artifactsIn(bio.id).length, versions: w.store.artifactsOf(question.id).map((one) => one.state), inReview: Boolean(w.store.inReview(question.id)), stats: counts() === before.stats };
  await w.press(panel, "Open");
  out.opened = w.kept.opened.slice();
  // Asked again, and it fails: the failure is what stands, with the way to ask again.
  const again = await w.store.startTask(question.id);
  out.againStarted = again.ok;
  hear(w, PLAY.failed, w.kept.briefs[w.kept.briefs.length - 1]);
  panel = w.asking.panel(bio);
  out.failed = { bad: said(panel, "bad"), buttons: labels(panel) };
  out.agentFailed = agentSays();
  out.attentionFailed = w.store.attention().filter((one) => one.id === question.id).length;
  const asks = w.kept.briefs.length;
  await w.press(panel, "Ask again");
  out.askedAgain = w.kept.briefs.length - asks;
  hear(w, PLAY.answered, w.kept.briefs[w.kept.briefs.length - 1]);
  // Pressed twice while the first is on its way: asked once, and what is typed meanwhile stays.
  { let let_go; w.kept.hold = new Promise((done) => { let_go = done; }); const at = w.kept.briefs.length, first = box(); first.value = "Which room is it in?"; first.listeners.input();
    const drawn = w.asking.panel(bio), typed = find(drawn, (one) => one.tag === "input")[0]; typed.value = "Which room is it in?"; const ask = buttons(drawn).find((one) => words(one) === "Ask");
    const one_ = ask.run(), two = ask.run(); typed.value = "Which room is it in?"; const three = ask.run(); typed.value = "And when"; typed.listeners.input(); let_go(); w.kept.hold = null; await Promise.all([one_, two, three]);
    out.twice = { asked: w.kept.briefs.length - at, box: box().value }; box().listeners.input(); { const empty = box(); empty.value = ""; empty.listeners.input(); } hear(w, PLAY.answered, w.kept.briefs[w.kept.briefs.length - 1]); w.store.deleteTask(w.store.questionsIn(bio.id).find((one) => one.brief.startsWith("Which room")).id); }
  // A question the engine refuses to start is not left behind, and why is said under the box.
  w.kept.startRefuse = "The model isn't running.";
  const held = { questions: w.store.questionsIn(bio.id).length, tasks: w.store.all("tasks").length, ties: w.store.all("assignments").length, attached: w.store.all("attachments").length };
  const box2 = find(w.asking.panel(bio), (one) => one.tag === "input")[0];
  box2.value = "Is this refused?";
  box2.listeners.input();
  await w.press(w.asking.panel(bio), "Ask");
  out.refusedStart = { same: JSON.stringify(held) === JSON.stringify({ questions: w.store.questionsIn(bio.id).length, tasks: w.store.all("tasks").length, ties: w.store.all("assignments").length, attached: w.store.all("attachments").length }),
    says: words(w.asking.panel(bio)).includes("The model isn't running.") };
  w.kept.startRefuse = "";
  // A Space where its reader of documents was given no folder has no box, and asks nothing.
  const bare = w.store.createSpace({ name: "No folder yet" });
  w.store.addToSpace(analyst.id, bare.id);
  out.noFolder = { panel: w.asking.panel(w.store.space(bare.id)) === null, ask: (await w.store.ask(bare.id, "Anything?")).why, left: w.store.all("tasks").filter((one) => one.space === bare.id).length };
  // A Space where nobody may read documents has no Ask box; deleting a question takes its answer with it.
  const plain = w.store.createSpace({ name: "Only writing" });
  w.store.addToSpace(w.agents.writer.id, plain.id);
  out.noAsker = w.asking.panel(w.store.space(plain.id)) === null;
  out.refusedAsk = await w.store.ask(plain.id, "Anything?");
  out.refusedLeft = w.store.all("tasks").filter((one) => one.space === plain.id).length;
  const close = buttons(w.asking.panel(bio)).find((one) => one.title === "Delete this question and its answer");
  await close.run(); await tick(); await tick();
  out.deleted = { confirms: w.rec.confirms.slice(), questions: w.store.questionsIn(bio.id).length, artifacts: w.store.all("artifacts").filter((one) => one.task === question.id).length };
  return out;
}

async function skillsPage() {
  const w = await open();
  const out = {};
  w.skills.page();
  await tick(); await tick();
  let page = w.skills.page();
  out.buttons = labels(page);
  out.rows = said(page, "row-words");
  out.where = said(page, "part-quiet");
  // A copy of Noir's own, changed and saved: what the app's side is handed.
  const asks = find(page, (one) => one.cls.split(" ").includes("skill")).find((row) => words(row).startsWith("What an assignment asks"));
  await w.press(asks, "Copy");
  const copy = w.rec.dialogs[w.rec.dialogs.length - 1];
  out.copyTitle = copy.title;
  out.copyName = find(copy.body, (one) => one.tag === "input")[0].value;
  await w.action(copy, "Save");
  out.saved = w.kept.saves[w.kept.saves.length - 1];
  page = w.skills.page();
  out.after = said(page, "row-words");
  // Edit and Delete on the user's own; Noir's own only Copy.
  const mine = find(page, (one) => one.cls.split(" ").includes("skill")).find((row) => words(row).startsWith("What an assignment asks (my copy)"));
  out.mineButtons = labels(mine);
  await w.press(mine, "Delete");
  out.deleted = { asked: w.rec.confirms.slice(), sent: w.kept.deletes.slice(), rows: said(w.skills.page(), "row-words") };
  // A new one with a list to gather, then a skill file from elsewhere.
  await w.press(w.skills.page(), "New skill");
  const made = w.rec.dialogs[w.rec.dialogs.length - 1];
  const inputs = find(made.body, (one) => one.tag === "input" || one.tag === "textarea");
  inputs[0].value = "Weekly reading summary";
  inputs[2].value = "Sum up these readings.";
  const boxes = find(made.body, (one) => one.tag === "input" && one.cls === "" && one.kids.length === 0 && !one.placeholder);
  out.checkboxes = boxes.length;
  boxes[0].checked = true;
  boxes[0].listeners.change();
  await w.press(made.body, "A list to gather");
  const lists = find(made.body, (one) => one.cls === "gather-row");
  find(lists[0], (one) => one.tag === "input")[0].value = "To read next";
  find(lists[0], (one) => one.tag === "input")[1].value = "Every reading the text says is next.";
  await w.action(made, "Save");
  out.made = w.kept.saves[w.kept.saves.length - 1];
  w.kept.picks.push("C:\\Users\\me\\Downloads\\other-app-skill");
  await w.press(w.skills.page(), "Add a skill file");
  out.added = { sent: w.kept.adds.slice(), toast: w.rec.toasts[w.rec.toasts.length - 1] };
  // In the task form: what was asked, saved as a skill.
  w.brief.open({ space: w.home, text: "Make flash cards from this chapter." });
  await tick(); await tick();
  await w.press(w.layer, "Save as a skill");
  const fromTask = w.rec.dialogs[w.rec.dialogs.length - 1];
  out.fromTask = { title: fromTask.title, ask: find(fromTask.body, (one) => one.tag === "textarea")[1].value };
  w.brief.close(true);
  // A practice run: nothing can be made, and it says so.
  const practice = await open({ practiceSkills: true });
  practice.skills.page();
  await tick(); await tick();
  out.practice = { buttons: labels(practice.skills.page()), notices: said(practice.skills.page(), "notice") };
  return out;
}

async function pastedFirst() {
  // A course whose list was pasted before any place read it: its Space is tied to the pasted list, and stays its Space once the
  // calendar lists the course too (the second review of step 5, X1).
  const w = await open();
  const out = {};
  w.connections.heard({ ...PLAY.apart, due: { ...PLAY.apart.due, items: PLAY.apart.due.items.filter((one) => one.source === "gradescope") } });
  out.before = w.courses.list().map((one) => [one.source, one.name]);
  w.courses.make(w.courses.list()[0], "");
  const space = w.store.all("spaces").find((one) => one.course);
  out.tied = space.course;
  w.connections.heard(PLAY.apart);
  out.after = w.courses.list().map((one) => [one.source, one.name, one.space ? one.space.id === space.id : false]);
  out.missing = w.courses.missing().map((one) => one.name);
  out.rows = said(w.connections.duePanel(space.course), "due-title");
  w.forms.space(w.store.space(w.home));
  const form = w.rec.dialogs[w.rec.dialogs.length - 1];
  out.options = find(form.body, (one) => one.tag === "select")[0].options.map((one) => one[1]);
  w.forms.space(w.store.space(space.id));
  const own = w.rec.dialogs[w.rec.dialogs.length - 1];
  out.ownOptions = find(own.body, (one) => one.tag === "select")[0].options.map((one) => one[1]);
  // A list joined to the calendar's course, once the calendar lists nothing of that course: still the calendar's course.
  const other = await open();
  other.connections.heard({ ...PLAY.together, due: { ...PLAY.together.due, items: PLAY.together.due.items.filter((one) => one.source === "gradescope") } });
  out.joinedOnly = other.courses.list().map((one) => [one.source, one.from, one.name]);
  // And once that place is disconnected: the list's own course, and the sheet says so.
  const gone = await open();
  gone.connections.heard(PLAY.gone);
  out.gone = gone.courses.list().map((one) => [one.source, one.from, one.name]);
  gone.courses.sheet();
  out.goneSheet = gone.rec.dialogs[gone.rec.dialogs.length - 1].body.map(words)[0];
  // Two Spaces for one course, one tied to each place, as an earlier build could leave them.
  const two = await open();
  two.connections.heard(PLAY.together);
  const byCanvas = two.store.createSpace({ name: "Biology", course: { source: "canvas", name: "BIO 201" } });
  const byList = two.store.createSpace({ name: "Biology pasted", course: { source: "gradescope", name: "BIO 201" } });
  const named = (id) => (id === byCanvas.id ? "canvas" : id === byList.id ? "gradescope" : id);
  two.courses.startOn(PLAY.pasted);
  await tick(); await tick(); await tick();
  out.twoSpaces = { startOn: named(find(two.layer, (one) => one.tag === "select")[0].value) };
  two.brief.close(true);
  const more = buttons(two.connections.duePanel()).find((one) => / after that$/.test(words(one)));  // it is due after the next seven days
  if (more) { await more.run(); await tick(); }
  const row = find(two.connections.duePanel(), (one) => one.cls.split(" ").includes("due-row")).find((one) => words(one).startsWith("Problem set 5"));
  await two.press(row, "BIO 201");
  out.twoSpaces.row = named((two.went[two.went.length - 1] || "").replace("space/", ""));
  return out;
}

async function editSpace() {
  const w = await open();
  const out = {};
  const home = w.store.space(w.home);
  w.forms.space(home);
  const form = w.rec.dialogs[w.rec.dialogs.length - 1];
  const select = find(form.body, (one) => one.tag === "select")[0];
  out.options = select.options.map((one) => one[1]);
  select.value = select.options.find((one) => one[1].startsWith("MATH 240"))[0];
  await w.action(form, "Save");
  out.tied = w.store.space(w.home).course;
  out.spaceFor = w.store.spaceFor("canvas", "MATH 240") ? w.store.spaceFor("canvas", "MATH 240").id === w.home : false;
  out.missing = w.courses.missing().map((one) => one.name);
  w.forms.space(w.store.space(w.home));
  const again = w.rec.dialogs[w.rec.dialogs.length - 1];
  const second = find(again.body, (one) => one.tag === "select")[0];
  out.chosen = second.options.find((one) => one[0] === second.value)[1];
  second.value = "";
  await w.action(again, "Save");
  out.stillTied = "course" in w.store.space(w.home);
  // A course that has a Space is offered only to that Space.
  w.courses.make({ source: "canvas", name: "BIO 201", from: "Canvas" }, "");
  const bio = w.store.spaceFor("canvas", "BIO 201");
  const optionsOf = (one) => { w.forms.space(one); const form = w.rec.dialogs[w.rec.dialogs.length - 1]; return find(form.body, (each) => each.tag === "select")[0].options.map((each) => each[1]); };
  out.taken = { home: optionsOf(w.store.space(w.home)), own: optionsOf(bio) };
  return out;
}

async function main() {
  const out = {};
  for (const [name, play] of Object.entries({ courseSpaces, startOn, asking, skillsPage, editSpace, pastedFirst })) {
    try { out[name] = await play(); } catch (error) { out[name] = { error: String(error && error.stack || error) }; }
  }
  process.stdout.write(JSON.stringify(out));
}

main();
