"use strict";

// Plays the workspace's own page scripts with no page through a task started from a skill and
// a result kept as a file (the school pilot, step 3): the Brief's skills and where a result is
// kept, what the engine is then handed, and the review page's Approve and save. The app's side
// is a stand-in that writes nothing and remembers everything it was asked. The play (the
// skills as the app lists them, and the engine's real events for a text noted part by part)
// is the JSON file named on the command line; what came of it is printed as JSON for
// tests/test_workspace_keep.py. NOIR_WEB names another copy of the page's scripts to play.
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const WEB = process.env.NOIR_WEB || path.join(__dirname, "..", "concierge", "ui", "workspace", "web");
const read = (name) => new vm.Script(fs.readFileSync(path.join(WEB, name), "utf8"), { filename: name });
const DATA = ["store.js", "starter.js", "reading.js", "giving.js"].map(read);
const PAGES = ["blocks.js", "review.js", "brief.js"].map(read);
const PLAY = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const FOLDER = "C:\\Users\\me\\Documents\\Course notes";
const LECTURE = "C:\\Users\\me\\Downloads\\Lecture 9 transcript.txt";

// ------------------------------------------------------------ a page made of plain objects

class Fake {
  constructor(tag, cls, kids) {
    Object.assign(this, { tag, cls: cls || "", kids, dataset: {}, style: {}, attrs: {}, title: "", disabled: false, hidden: false, listeners: {}, value: "", scrollHeight: 40 });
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

function kit(toasts, asks) {
  const el = (tag, cls = "", ...kids) => new Fake(tag, cls, flat(kids));
  const plain = (tag) => () => new Fake(tag, "", []);
  const box = (tag) => (value = "") => { const node = new Fake(tag, "", []); node.value = value; return node; };
  return {
    el, button: (cls, label, run, title = "") => { const node = new Fake("button", cls, flat([label])); node.run = run; node.title = title; return node; },
    icon: plain("icon"), glyph: plain("glyph"), avatar: plain("avatar"), resourceIcon: plain("icon"), since: plain("since"), status: (kind, key) => new Fake("span", `status ${key}`, [key]),
    seconds: (n) => `${n} s`, time: () => "a time", day: () => "a day", ago: () => "a while ago", count: (n, one, many) => `${n} ${n === 1 ? one : many}`,
    toast: (text) => toasts.push(text), input: box("input"), textarea: box("textarea"), select: (options, value) => { const node = new Fake("select", "", []); node.value = value; return node; },
    field: plain("field"), choices: plain("choices"), confirm: async (asked) => { asks.titles.push(asked.title); return asks.answer; }, menu: () => {}, dialog: () => ({ close() {}, pane: {} }), draggable: (node) => node, droppable: (node) => node, sync() {}, wear: () => ({}),
  };
}

// ------------------------------------------------------------ the workspace, and the app's side

async function open({ text = "", bare = false, picks = [] } = {}) {
  const kept = { text, briefs: [], picks: picks.slice(), wheres: [], keeps: [], opened: [], refuse: "", gone: "" };
  const api = {
    load: async () => ({ text: kept.text, kept: true }), save: async (next) => { kept.text = next; return true; }, samples: async () => "C:/Noir/samples",
    runtime: async () => ({ connected: true, why: "", model: "the built-in model" }),
    start: async (brief) => { kept.briefs.push(brief); return { ok: true, way: "" }; }, answer() {}, stop() {},
    pick: async () => kept.picks.shift() || "",
    fit: async (briefs) => briefs.map(() => ({ fit: "yes", way: "text", why: "", line: "It can do this.", needs: "" })),
    open_file: async (place) => { kept.opened.push(place); return true; },
  };
  if (!bare) Object.assign(api, {
    skills: async () => ({ skills: PLAY.skills, where: "C:\\data\\skills" }),
    // A stand-in for the app's side: it writes nothing, and says what it was asked.
    keep_where: async (told) => { kept.wheres.push(told); return kept.gone ? { ok: false, why: kept.gone } : { ok: true, path: `${told.folder}\\${told.name}.md`, folder: told.folder }; },
    keep_result: async (told) => {
      kept.keeps.push(told);
      return kept.refuse ? { ok: false, why: kept.refuse } : { ok: true, path: `${told.folder}\\${told.name}.md`, folder: told.folder, also: told.beside.map((one) => `${told.folder}\\${one.name}`), left: [] };
    },
  });
  const toasts = [];
  const layer = new Fake("div", "layer", []);
  const window = { noir: {}, pywebview: { api }, addEventListener() {} };
  const context = vm.createContext({ window, crypto: globalThis.crypto, setTimeout, clearTimeout, setInterval() {}, console, URL, navigator: {}, requestAnimationFrame() {}, document: { getElementById: () => layer } });
  for (const script of DATA) script.runInContext(context);
  const asks = { titles: [], answer: true };
  window.noir.kit = kit(toasts, asks);
  const went = [];
  window.noir.app = { render() {}, go: (to) => went.push(to), select() {}, selected: () => null, route: () => "", review() {} };
  window.noir.pages = { runs() {} };
  window.noir.forms = { addAgents() {} };
  for (const script of PAGES) script.runInContext(context);
  await window.noir.store.start();
  const { store, starter, giving, review, brief } = window.noir;
  starter.skipAll();
  const home = starter.home().id;
  const writer = starter.agentOf("writer");
  const hear = (events) => { for (const event of events) store.heard({ ...event, run: kept.briefs[kept.briefs.length - 1].run }); };
  const saved = async () => { await tick(360); return kept.text; };
  // The review page as it is drawn now, after what it asked the app's side has been answered.
  const page = async (task, version = "") => { review.page(task, version); await tick(); await tick(); return review.page(task, version); };
  const press = async (node, label, nth = 0) => {
    const one = buttons(node).filter((button) => words(button) === label)[nth];
    if (!one) throw new Error(`no button "${label}" among ${JSON.stringify(labels(node))}`);
    if (one.disabled) return "off";
    await one.run();
    await tick(); await tick();
    return "pressed";
  };
  return { store, starter, giving, review, brief, kept, toasts, asks, layer, went, home, writer, hear, saved, page, press };
}

const SKILL = PLAY.skills[0];
const file = () => ({ source: "computer", kind: "file", name: "Lecture 9 transcript.txt", where: LECTURE });

async function made(w, { keep = true, folder = FOLDER, skill = SKILL, materials = [file()] } = {}) {
  // A task started from the skill and run to the engine's real end for a text noted part by part.
  const given = await w.giving.give({ space: w.home, text: skill ? skill.ask : "Tighten this paragraph.", agent: w.writer.id, materials, start: true, skill: w.giving.fromSkill(skill, keep), folder: keep ? folder : "" });
  w.hear(PLAY.events);
  return given.task;
}

const version = (w, task) => w.store.artifactsOf(task.id)[0];
const stands = (w, task) => ({ task: w.store.task(task.id).status, version: version(w, task).state, kept: version(w, task).kept ? { path: version(w, task).kept.path, also: version(w, task).kept.also } : null });

async function main() {
  const out = {};

  // ---- What is kept and sent, with no page.
  {
    const w = await open();
    const task = await made(w);
    const plain = await w.giving.give({ space: w.home, text: "Tighten this paragraph.", agent: "", materials: [], start: false });
    const one = version(w, task);
    out.data = {
      skill: w.store.task(task.id).skill, sent: { reads: w.kept.briefs[0].reads, gather: w.kept.briefs[0].gather, title: w.kept.briefs[0].task.title, keys: Object.keys(w.kept.briefs[0]).sort() },
      plainTask: Object.keys(plain.task).sort(), spaceKeeps: w.store.space(w.home).keeps, status: w.store.task(task.id).status,
      parts: one.parts, answer: one.answer.slice(0, 40), name: w.giving.keptName(w.store.task(task.id)), beside: w.giving.beside(w.store.task(task.id)),
      fileText: w.giving.fileText(w.store.task(task.id), one), toldText: one.text,
    };
    // A second task from the same skill, with pasted text and no file, and one that keeps no file.
    const pasted = await w.giving.give({ space: w.home, text: SKILL.ask, agent: "", materials: [w.giving.pasted("Line one.\nLine two.", [], w.home)], start: false, skill: w.giving.fromSkill(SKILL, true), folder: FOLDER });
    const none = await w.giving.give({ space: w.home, text: SKILL.ask, agent: "", materials: [], start: false, skill: w.giving.fromSkill(SKILL, false), folder: "" });
    out.data.pasted = { name: w.giving.keptName(pasted.task), beside: w.giving.beside(pasted.task) };
    out.data.none = none.task.skill;
    // Kept, and the folder made a resource of the Space once, with nobody given it.
    w.store.keptAs(one.id, { path: `${FOLDER}\\x.md`, also: [`${FOLDER}\\Lecture 9 transcript.txt`] });
    const first = w.giving.keptIn(w.home, FOLDER);
    const again = w.giving.keptIn(w.home, `${FOLDER}\\`);
    out.data.keptIn = { first: first && { name: first.name, kind: first.kind, where: first.where }, again, may: first ? w.store.allowed(first.id).map((agent) => agent.name) : null };
    // Saved, and opened again.
    const later = await open({ text: await w.saved() });
    const same = later.store.artifactsOf(task.id)[0];
    out.data.reopened = { skill: later.store.task(task.id).skill, parts: same.parts, kept: same.kept && { path: same.kept.path, also: same.kept.also }, spaceKeeps: later.store.space(later.home).keeps };
    // A task with no skill is handed to the engine exactly as it was.
    const bare = await open();
    await bare.giving.give({ space: bare.home, text: "Tighten this paragraph.", agent: bare.writer.id, materials: [], start: true });
    out.data.bareSent = Object.keys(bare.kept.briefs[0]).sort();
  }

  // ---- The Brief: a skill to start from, and where the result is kept.
  {
    const w = await open({ picks: [FOLDER] });
    w.brief.open({ space: w.home });
    await tick(20);
    const pane = () => w.layer.kids[0];
    const box = () => find(pane(), (one) => one.tag === "textarea")[0];
    const type = (text) => { box().value = text; box().listeners.input(); };
    const b = out.brief = {};
    b.offered = labels(find(pane(), (one) => one.cls === "skill-row")[0]);
    b.keepBefore = said(pane(), "keep");
    await w.press(pane(), SKILL.name);
    b.chosen = { box: box().value, about: said(pane(), "part-quiet").filter((text) => text.includes(SKILL.about)), on: labels(find(pane(), (one) => one.cls === "skill-row")[0]), keep: said(pane(), "keep"), keepButtons: labels(find(pane(), (one) => one.cls.includes("keep"))[0]) };
    await w.press(pane(), "Don’t keep a file");
    b.notKept = { keep: said(pane(), "keep"), keepButtons: labels(find(pane(), (one) => one.cls.includes("keep"))[0]) };
    await w.press(pane(), "Keep it as a file");
    await w.press(pane(), "Choose a folder");
    b.folder = { keep: said(pane(), "keep"), keepButtons: labels(find(pane(), (one) => one.cls.includes("keep"))[0]), spaceKeepsYet: w.store.space(w.home).keeps || "" };
    // Back to their own words: the skill's untouched words go again, and so does the row.
    await w.press(pane(), "Your own words");
    b.own = { box: box().value, keep: said(pane(), "keep") };
    // Their own words stay when a skill is chosen after they were written.
    type("Notes on lecture 9, but only the parts about pumps.");
    await w.press(pane(), SKILL.name);
    b.ownKept = { box: box().value, keep: said(pane(), "keep").length };
    await tick(320);  // who can do it is asked a moment after the last change
    await w.press(pane(), "Save for later");
    const task = w.store.tasksIn(w.home).find((one) => one.skill);
    b.saved = { brief: task.brief, skill: task.skill, spaceKeeps: w.store.space(w.home).keeps, started: w.kept.briefs.length, closed: w.layer.kids.length === 0 };
    // Saved with "Don't keep a file": the task is one that keeps none, and the Space is given no folder.
    const f = await open({ picks: [FOLDER] });
    f.brief.open({ space: f.home });
    await tick(20);
    await f.press(f.layer.kids[0], SKILL.name);
    await f.press(f.layer.kids[0], "Choose a folder");
    await f.press(f.layer.kids[0], "Don’t keep a file");
    await tick(320);
    await f.press(f.layer.kids[0], "Save for later");
    b.savedNoFile = { keeps: f.store.tasksIn(f.home).find((one) => one.skill).skill.keeps, spaceKeeps: f.store.space(f.home).keeps || "" };
    // Cancelled, nothing is made and the Space is as it was.
    const c = await open({ picks: [FOLDER] });
    c.brief.open({ space: c.home });
    await tick(20);
    await c.press(c.layer.kids[0], SKILL.name);
    await c.press(c.layer.kids[0], "Choose a folder");
    const tasksBefore = c.store.tasksIn(c.home).length;
    await c.press(c.layer.kids[0], "Cancel");
    b.cancelled = { tasks: c.store.tasksIn(c.home).length - tasksBefore, spaceKeeps: c.store.space(c.home).keeps || "", closed: c.layer.kids.length === 0 };
    // A Space that already has its folder says so at once; and with no skills to offer the Brief is as it was.
    const d = await open();
    d.store.updateSpace(d.home, { keeps: FOLDER });
    d.brief.open({ space: d.home });
    await tick(20);
    await d.press(d.layer.kids[0], SKILL.name);
    b.spaceHas = said(d.layer.kids[0], "keep");
    const e = await open({ bare: true });
    e.brief.open({ space: e.home });
    await tick(20);
    b.bare = { row: find(e.layer.kids[0], (one) => one.cls === "skill-row").length, keep: said(e.layer.kids[0], "keep").length };
  }

  // ---- The review page: Approve and save, on the person's own press.
  {
    const r = out.review = {};
    // No folder chosen yet: it is said, the save is off, and plain approval is there.
    const w = await open({ picks: [FOLDER] });
    const task = await made(w, { folder: "" });
    let drawn = await w.page(task.id);
    r.noFolder = { buttons: labels(drawn), line: said(drawn, "review-keep"), off: buttons(drawn).find((one) => words(one) === "Approve and save").title, asked: w.kept.wheres.length, wrote: w.kept.keeps.length };
    r.pressedOff = await w.press(drawn, "Approve and save");
    await w.press(drawn, "Choose a folder");
    drawn = await w.page(task.id);
    r.chosen = { buttons: labels(drawn), line: said(drawn, "review-keep"), spaceKeeps: w.store.space(w.home).keeps, where: w.kept.wheres, wrote: w.kept.keeps.length, stands: stands(w, task) };
    // The page drawn again asks nothing more of the app's side.
    await w.page(task.id);
    r.askedOnce = w.kept.wheres.length;
    await w.press(drawn, "Approve and save");
    drawn = await w.page(task.id);
    const sentToKeep = w.kept.keeps[0];
    r.saved = { asked: w.kept.keeps.length, folder: sentToKeep.folder, name: sentToKeep.name, text: sentToKeep.text, beside: sentToKeep.beside, stands: stands(w, task), toast: w.toasts[w.toasts.length - 1],
      buttons: labels(drawn), line: said(drawn, "review-keep"), resources: w.store.resourcesIn(w.home).filter((one) => one.kind === "folder" && one.where === FOLDER).map((one) => one.name) };
    await w.press(drawn, "Open it");
    r.opened = w.kept.opened;
    // Ask about it: the kept folder is nobody's to read yet, so giving it is asked first; a no gives nothing.
    const analyst = w.starter.agentOf("analyst");
    const reads = () => w.store.access(w.home, analyst.id).filter((one) => one.where === FOLDER).length;
    w.asks.answer = false;
    await w.press(drawn, "Ask about it");
    r.askAbout = { no: { asked: w.asks.titles.slice(), reads: reads(), went: w.went.slice() } };
    w.asks.answer = true;
    await w.press(drawn, "Ask about it");
    r.askAbout.yes = { asked: w.asks.titles.length, reads: reads(), went: w.went.slice(-1) };

    // The app's side will not write it: nothing is approved, and its sentence is what is said.
    const x = await open();
    const refused = await made(x);
    x.kept.refuse = "It couldn't be written in C:\\Users\\me\\Documents\\Course notes. Check that the folder can be written to, or choose another.";
    drawn = await x.page(refused.id);
    await x.press(drawn, "Approve and save");
    r.refused = { stands: stands(x, refused), toast: x.toasts[x.toasts.length - 1], buttons: labels(await x.page(refused.id)) };
    // The folder is gone: the save is off and the reason is the app's side's.
    const g = await open();
    const gone = await made(g);
    g.kept.gone = "C:\\Users\\me\\Documents\\Course notes isn't there any more. Choose another folder.";
    drawn = await g.page(gone.id);
    r.gone = { buttons: labels(drawn), line: said(drawn, "review-keep"), pressed: await g.press(drawn, "Approve and save"), wrote: g.kept.keeps.length, stands: stands(g, gone) };

    // Approved without a file: nothing is written, and it can still be kept as one afterwards.
    const y = await open();
    const later = await made(y);
    drawn = await y.page(later.id);
    await y.press(drawn, "Approve without saving");
    drawn = await y.page(later.id);
    r.without = { stands: stands(y, later), wrote: y.kept.keeps.length, buttons: labels(drawn), line: said(drawn, "review-keep") };
    await y.press(drawn, "Only the result");
    drawn = await y.page(later.id);
    r.aloneLine = said(drawn, "review-keep");
    await y.press(drawn, "Save as a file");
    r.savedLater = { stands: stands(y, later), beside: y.kept.keeps[0].beside, toast: y.toasts[y.toasts.length - 1], buttons: labels(await y.page(later.id)) };

    // Send back, of a version that was noted part by part, says what will be read again.
    const s = await open();
    const back = await made(s);
    drawn = await s.page(back.id);
    await s.press(drawn, "Send back");
    drawn = await s.page(back.id);
    r.sendBack = said(drawn, "review-note");
    // Sent back and written again: the earlier version, read again by its id, is offered no file. The decision is on the new one.
    const first = version(s, back).id;
    const box = find(drawn, (one) => one.tag === "input")[0];
    box.value = "Shorter, please.";
    box.listeners.input();
    await s.press(drawn, "Send back", 1);
    s.hear(PLAY.events);
    r.earlier = { buttons: labels(await s.page(back.id, first)), line: said(await s.page(back.id, first), "review-keep"), sent: Object.keys(s.kept.briefs[1]).sort(), note: s.kept.briefs[1].note };

    // A task that keeps no file, one with no skill, and a window whose side can't keep: the page is as it always was.
    const n = await open();
    const notKept = await made(n, { keep: false });
    drawn = await n.page(notKept.id);
    r.notKept = { buttons: labels(drawn), line: said(drawn, "review-keep"), asked: n.kept.wheres.length };
    const p = await open();
    const plain = await made(p, { skill: null, materials: [] });
    drawn = await p.page(plain.id);
    r.plain = { buttons: labels(drawn), line: said(drawn, "review-keep"), asked: p.kept.wheres.length };
    await p.press(drawn, "Approve");
    r.plainApproved = stands(p, plain);
    const q = await open({ bare: true });
    const bare = await made(q);
    drawn = await q.page(bare.id);
    r.bare = { buttons: labels(drawn), line: said(drawn, "review-keep") };
  }

  process.stdout.write(JSON.stringify(out));
}

main().catch((error) => { console.error(error); process.exit(1); });
