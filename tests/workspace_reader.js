"use strict";

// Plays the workspace's own page scripts with no page through what a thing asks as its site shows it: its questions,
// each with the box Noir's answer goes in; the instructions with their table, formula and files; hidden words shown
// apart; "These aren't separate questions"; a draft whose parts land under their questions; and a course whole. The
// app's side is a stand-in that writes nothing and remembers everything it was asked. The play (a listing and readings
// the engine's own practice Connections made, and the engine's real events for a draft) is the JSON file named on the
// command line; what came of it is printed as JSON for tests/test_workspace_reader.py. NOIR_WEB names another copy of
// the page's scripts to play.
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const WEB = process.env.NOIR_WEB || path.join(__dirname, "..", "concierge", "ui", "workspace", "web");
const read = (name) => new vm.Script(fs.readFileSync(path.join(WEB, name), "utf8"), { filename: name });
const DATA = ["store.js", "starter.js", "reading.js", "giving.js", "due.js"].map(read);
const PAGES = ["blocks.js", "review.js", "brief.js", "connections.js", "courses.js", "asking.js", "skills.js", "forms.js", "coursework.js", "ops.js"].map(read);
const PLAY = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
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

async function open({ variant = {}, sheets = PLAY.sheets, old = false, listing = PLAY.listing } = {}) {
  const kept = { text: "", briefs: [], asked: [], split: [], again: [], fetched: [], sheets: [], opened: [], connects: [], readNow: [], shown: 0, variant: { ...variant } };
  const api = {
    load: async () => ({ text: kept.text, kept: true }), save: async (next) => { kept.text = next; return true; }, samples: async () => "C:/Noir/samples",
    runtime: async () => ({ connected: true, why: "", model: "the built-in model" }),
    start: async (brief) => { kept.briefs.push(copy(brief)); return { ok: true, way: "text" }; }, answer() {}, stop() {},
    pick: async () => "", pick_files: async () => [], describe: async () => [], fit: async (briefs) => briefs.map(() => ({ fit: "yes", way: "text", why: "", line: "", needs: "" })),
    open_file: async (file) => { kept.opened.push(file); return true; }, open_link: async (link) => { kept.opened.push(link); return true; },
    connections: async () => listing, check_connections: async () => listing, material: async () => ({ ok: true, items: [] }), skills: async () => ({ skills: [], where: "" }),
    connect: async (key, way, values) => { kept.connects.push([key, way, copy(values)]); return { ok: true, found: "", listing: PLAY.cards.waiting }; },
    read_place_now: async (key) => { kept.readNow.push(key); return listing; }, show_helper: async () => { kept.shown += 1; return true; }, disconnect: async () => listing,
    fetch_material: async (key, ref) => { kept.fetched.push([key, ref]); return PLAY.fetched[ref] || { ok: false, why: "Canvas didn't hand it over." }; },
    keep_where: async (asked) => ({ ok: true, path: `${asked.folder}\\${asked.name}.md` }), keep_result: async () => ({ ok: false, why: "not in this play" }),
  };
  if (!old) Object.assign(api, {
    // What a thing asks: the reading the engine's own practice Connections gave for it, or the variant this play set for it.
    thing_asks: async (told) => {
      kept.asked.push(copy(told));
      const id = told.ids[0];
      if (kept.variant[id]) return copy(PLAY.variants[kept.variant[id]]);
      if (PLAY.asks[id]) return copy(PLAY.asks[id]);
      return told.added && told.added.length ? copy(PLAY.added) : { ok: false, why: "Noir hasn't read what this one asks." };
    },
    split_thing: async (ids, whole) => { kept.split.push([ids, whole]); for (const id of ids) { if (whole) kept.variant[id] = "whole"; else delete kept.variant[id]; } return { ok: true }; },
    course_whole: async (sources, name) => { kept.sheets.push([sources, name]); return sheets[name] ? copy(sheets[name]) : { ok: false, why: "Noir hasn't read that course." }; },
    fetch_file_again: async (id, course, file) => { kept.again.push([id, course, file]); return { ok: true }; },
  });
  const rec = { toasts: [], dialogs: [], confirms: [], answer: true };
  const layer = new Fake("div", "layer", []);
  const window = { noir: {}, pywebview: { api }, addEventListener() {} };
  const context = vm.createContext({ window, crypto: globalThis.crypto, setTimeout, clearTimeout, setInterval() {}, console, URL, navigator: {}, requestAnimationFrame() {}, Date,
    document: { getElementById: () => layer, querySelector: () => null } });
  for (const script of DATA) script.runInContext(context);
  window.noir.kit = kit(rec);
  // The form's choice of a way in, and a dialog whose own button can be found: this play drives both.
  window.noir.kit.choices = (options, value, { onChange } = {}) => { const node = new Fake("choices", "", []); Object.assign(node, { options, value, pick: onChange }); return node; };
  window.noir.kit.dialog = (spec) => { rec.dialogs.push(spec); return { close() {}, pane: { querySelector: () => null } }; };
  const went = [];
  let route = "";
  window.noir.app = { render() {}, go: (to) => { went.push(to); route = to; }, select() {}, selected: () => null, route: () => route, review() {} };
  window.noir.pages = { runs() {} };
  window.noir.models = { cards: () => [], ensure() {}, options: () => [], on: () => [], whyNot: () => "" };
  for (const script of PAGES) script.runInContext(context);
  await window.noir.store.start();
  const { store, starter } = window.noir;
  starter.skipAll();
  window.noir.connections.duePanel();  // the first draw asks the app's side what is connected, once
  await tick(); await tick();
  for (const course of window.noir.courses.missing()) window.noir.courses.make(course, "");
  const press = async (node, label, nth = 0) => {
    const one = buttons(node).filter((button) => words(button) === label)[nth];
    if (!one) throw new Error(`no button "${label}" among ${JSON.stringify(labels(node))}`);
    if (one.disabled) return "off";
    await one.run();
    await tick(); await tick();
    return "pressed";
  };
  return { window, ...window.noir, kept, rec, went, press, writer: starter.agentOf("writer") };
}

const thing = (title) => PLAY.listing.due.items.find((one) => one.title === title);
// The page is drawn twice: the first draw asks the app's side what the open thing asks, the second shows the answer.
const page = async (w) => { w.coursework.page(); await tick(); await tick(); const drawn = w.coursework.page(); return { all: drawn, detail: find(drawn, has("cw-detail"))[0] || null }; };
const tabs = (detail) => find(detail, has("cw-tab")).map((one) => `${words(one)}${has("on")(one) ? " (on)" : ""}`);
const turnTo = async (w, label) => { const { detail } = await page(w); const tab = find(detail, has("cw-tab")).find((one) => words(one) === label); if (tab && !has("on")(tab)) { tab.run(); await tick(); } return page(w); };
const kinds = (node) => [...new Set(find(node, (one) => /^site-|^cw-q/.test(one.cls)).flatMap((one) => one.cls.split(" ")))].sort();

function rows(detail) {
  // Each question as it is drawn: its number, its words, and the box under it.
  const main = find(detail, has("cw-main"))[0];
  return find(main, has("cw-qa")).map((row) => {
    const box = find(row, has("cw-part"))[0];
    return { n: said(row, "cw-qn")[0] || "", asks: said(row, "cw-qb")[0] || "", table: find(row, (one) => one.tag === "table").length, sub: find(row, (one) => one.tag === "sup" || one.tag === "sub").length,
      math: said(row, "site-math"), none: box ? has("none")(box) : null, name: box ? said(box, "cw-part-name")[0] || "" : "", answer: box ? said(box, "prose")[0] || words(box) : "", sure: box ? said(box, "cw-sure")[0] || "" : "",
      cite: box ? said(box, "cw-cite") : [], look: box ? has("look")(box) : false, buttons: box ? labels(box) : [] };
  });
}

function asksTab(detail) {
  const main = find(detail, has("cw-main"))[0];
  return { facts: said(main, "site-facts")[0] || "", site: said(main, "site")[0] || "", numbers: said(main, "cw-qn"), inner: said(main, "site-n"), tables: find(main, (one) => one.tag === "table").length, read: said(main, "site-read")[0] || "",
    hidden: said(main, "site-hidden"), hid: said(main, "site-hid"), cant: said(main, "site-cant"), files: find(main, has("cw-file")).map((row) => ({ says: words(row), buttons: labels(row) })), buttons: labels(main),
    quiet: find(main, (one) => one.tag === "p" && has("part-quiet")(one)).map(words), links: find(main, has("address")).map(words) };
}

const hear = (w, task, events) => { const run = w.store.runOf(task.id); for (const event of events) w.store.heard({ ...copy(event), run: run.id }); };

async function play() {
  const out = {};
  // ---- one assignment whose page numbers its questions
  let w = await open();
  const set9 = thing("Problem set 9");
  w.coursework.open(set9.id);
  let { detail } = await page(w);
  out.first = { tabs: tabs(detail), rows: rows(detail), asked: copy(w.kept.asked), main: labels(find(detail, has("cw-main"))[0]), title: said(detail, "cw-top")[0] || words(find(detail, (one) => one.tag === "h2")[0]) };
  ({ detail } = await turnTo(w, "What it asks"));
  out.asks = { tabs: tabs(detail), ...asksTab(detail), kinds: kinds(detail) };

  // "These aren't separate questions": the user's word, kept by the app's side, and taken back.
  await w.press(detail, "These aren't separate questions");
  ({ detail } = await page(w));
  out.whole = { tabs: tabs(detail), split: copy(w.kept.split), buttons: asksTab(detail).buttons, numbers: asksTab(detail).numbers, inner: asksTab(detail).inner };
  await w.press(detail, "Split it by its own numbering");
  ({ detail } = await turnTo(w, "Questions"));
  out.wholeBack = { tabs: tabs(detail), split: copy(w.kept.split), rows: rows(detail).length };

  // ---- Noir's answers: pressed, asked about first, the instructions brought from the place, and the Writer told the question numbers
  out.before = { offered: labels(find(detail, has("cw-main"))[0]), quiet: find(find(detail, has("cw-main"))[0], (one) => one.tag === "p" && has("part-quiet")(one)).map(words) };
  w.store.updateAgent(w.writer.id, { model: KEY, on: ON });
  ({ detail } = await turnTo(w, "Questions"));
  w.rec.answer = false;
  await w.press(detail, "Answer them");
  out.refused = { confirms: w.rec.confirms.length, briefs: w.kept.briefs.length, fetched: copy(w.kept.fetched), tasks: w.store.all("tasks").filter((one) => one.draft).length,
    brought: w.store.all("resources").filter((one) => one.about && one.about.id === set9.id).length };
  ({ detail } = await turnTo(w, "Questions"));
  w.rec.answer = true;
  await w.press(detail, "Answer them");
  await tick(); await tick();
  const task = w.store.all("tasks").find((one) => one.draft);
  const brought = w.store.all("resources").filter((one) => one.about && one.about.id === set9.id);
  out.pressed = { confirm: w.rec.confirms.slice(-1)[0], fetched: copy(w.kept.fetched), brief: w.kept.briefs.slice(-1)[0], brought: brought.map((one) => ({ name: one.name, kind: one.kind, from: one.from, words: String(one.where).slice(0, 60) })),
    task: task ? { draft: task.draft, about: task.about && task.about.id } : null };
  ({ detail } = await page(w));
  out.writing = { tabs: tabs(detail), rows: rows(detail).map((row) => [row.n, row.none]) };
  hear(w, task, PLAY.events);
  ({ detail } = await turnTo(w, "Questions"));
  const main = find(detail, has("cw-main"))[0];
  out.answered = { tabs: tabs(detail), rows: rows(detail), loose: find(main, has("cw-sheet")).flatMap((sheet) => sheet.kids.filter((kid) => kid instanceof Fake && has("cw-part")(kid)).map((kid) => said(kid, "cw-part-name")[0])), buttons: labels(main) };

  // ---- a draft whose Writer named its parts its own way, with one part that is no question's
  w = await open();
  w.store.updateAgent(w.writer.id, { model: KEY, on: ON });
  w.coursework.open(set9.id);
  ({ detail } = await turnTo(w, "Questions"));
  await w.press(detail, "Answer them");
  await tick(); await tick();
  hear(w, w.store.all("tasks").find((one) => one.draft), PLAY.odd);
  ({ detail } = await turnTo(w, "Questions"));
  const oddMain = find(detail, has("cw-main"))[0];
  out.odd = { rows: rows(detail).map((row) => [row.n, row.none, row.answer]), loose: find(oddMain, has("cw-sheet")).flatMap((sheet) => sheet.kids.filter((kid) => kid instanceof Fake && has("cw-part")(kid)).map((kid) => [said(kid, "cw-part-name")[0], said(kid, "prose")[0]])) };

  // ---- the questions are in a file the page links to: on its way, read, and one that couldn't be fetched
  const lab = thing("Lab report 3");
  for (const [name, variant] of [["read", null], ["waiting", "waiting"], ["failed", "failed"]]) {
    w = await open({ variant: variant ? { [lab.id]: variant } : {} });
    w.coursework.open(lab.id);
    ({ detail } = await turnTo(w, "What it asks"));
    out[`file ${name}`] = { tabs: tabs(detail), ...asksTab(detail) };
    if (name === "failed") { await w.press(detail, "Try again"); out[`file ${name}`].again = copy(w.kept.again); out[`file ${name}`].toasts = w.rec.toasts.slice(); }
    if (name === "read") { ({ detail } = await turnTo(w, "Questions")); out[`file ${name}`].rows = rows(detail).map((row) => [row.n, row.asks]); }
  }

  // ---- words a page hides, a quiz, and a thing its place has only a name and date for
  w = await open({ variant: { [set9.id]: "hidden" } });
  w.coursework.open(set9.id);
  ({ detail } = await turnTo(w, "What it asks"));
  out.hidden = asksTab(detail);
  const quiz = thing("Quiz 6");
  w = await open();
  w.coursework.open(quiz.id);
  ({ detail } = await page(w));
  out.quiz = { tabs: tabs(detail), ...asksTab(detail) };

  // ---- a course whole, and a course Noir hasn't read
  w = await open();
  w.coursework.open(set9.id);
  let all = (await page(w)).all;
  await w.press(all, "About this course", 0);
  all = (await page(w)).all;  // the first draw asks the app's side for the course, the second shows it
  const sheet = find(all, has("cw-course-page"))[0];
  out.course = sheet ? { asked: copy(w.kept.sheets), title: words(find(sheet, (one) => one.tag === "h2")[0]), grade: said(sheet, "cw-scored")[0] || "", heads: find(sheet, has("cw-head")).map(words), work: find(sheet, has("cw-work")).map(words),
    need: find(sheet, (one) => has("cw-work")(one) && has("need")(one)).map(words), weights: find(sheet, (one) => one.tag === "table").length, modules: said(sheet, "cw-module"), buttons: labels(sheet), on: find(all, (one) => has("cw-about")(one) && has("on")(one)).length } : null;
  if (sheet) {
    const row = find(sheet, has("cw-work")).find((one) => words(one).includes("Lab report 3"));
    await row.run(); await tick();
    const after = await page(w);
    out.course.opens = words(find(after.detail, (one) => one.tag === "h2")[0]);
    out.course.gone = find(after.all, has("cw-course-page")).length;
  }
  w = await open({ sheets: {} });
  w.coursework.open(set9.id);
  all = (await page(w)).all;
  await w.press(all, "About this course", 0);
  all = (await page(w)).all;
  out.noSheet = { page: find(all, has("cw-course-page")).length, says: find(all, (one) => one.tag === "p" && has("part-quiet")(one)).map(words), buttons: labels(find(all, has("cw-detail"))[0]), went: w.went.slice() };

  // ---- connecting through the browser: the form, what the way says first, and the card until the helper has read
  w = await open({ listing: PLAY.fresh });
  let cards = w.connections.page();
  await w.press(cards, "Connect Canvas");
  const form = w.rec.dialogs[0];
  const picker = find(form.body, (one) => one.tag === "choices")[0];
  out.form = { title: form.title, ways: picker.options.map((one) => one[0]), first: picker.value };
  picker.pick("browser");
  out.form.fields = find(form.body, (one) => one.tag === "input").length;
  out.form.says = find(form.body, has("fact")).map(words);
  out.form.ran = (await form.actions[1].run()) === undefined ? "closes" : "stays";  // "Continue": nothing is connected here, the form closes and the way's own sheet opens
  await tick();
  const agree = w.rec.dialogs[1];
  const box = agree ? find(agree.body, (one) => one.tag === "input")[0] : null;
  out.consent = agree ? { title: agree.title, told: find(agree.body, has("fact")).map(words), warning: said(agree.body, "conn-weigh")[0] || "", go: agree.actions[1].label, connectsBefore: w.kept.connects.length } : null;
  if (agree) {
    out.consent.unticked = await agree.actions[1].run();
    out.consent.said = find(agree.body, (one) => one.tag === "p" && has("bad")(one)).map((one) => one.textContent || words(one));
    out.consent.connectsUnticked = w.kept.connects.length;
    box.checked = true;
    out.consent.ticked = await agree.actions[1].run();
    out.consent.connects = copy(w.kept.connects);
    out.consent.toasts = w.rec.toasts.slice();
  }
  out.cards = {};
  for (const [name, told] of Object.entries(PLAY.cards)) {
    w = await open({ listing: told });
    cards = w.connections.page();
    const card = find(cards, has("conn")).find((one) => words(one).startsWith("Canvas"));
    out.cards[name] = { status: said(card, "status")[0], facts: find(card, has("fact")).map(words), steps: find(card, (one) => one.tag === "li").map(words), lead: find(find(card, has("conn-steps")), (one) => one.tag === "p").map(words),
      buttons: labels(card), quiet: find(card, (one) => one.tag === "p" && has("part-quiet")(one)).map(words) };
    if (name === "waiting") {
      await w.press(card, "Read now"); await w.press(card, "Show it");
      out.cards[name].pressed = { readNow: copy(w.kept.readNow), shown: w.kept.shown, toasts: w.rec.toasts.slice() };
    }
  }

  // ---- an app's side that can't say what a thing asks: the page is as it was
  w = await open({ old: true });
  w.coursework.open(set9.id);
  ({ detail } = await page(w));
  out.old = { tabs: tabs(detail), rows: rows(detail).length };
  return out;
}

play().then((out) => process.stdout.write(JSON.stringify(out)), (error) => { process.stderr.write(String(error && error.stack || error)); process.exit(1); });
