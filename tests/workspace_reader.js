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
const PAGES = ["blocks.js", "review.js", "brief.js", "connections.js", "rules.js", "handing.js", "lectures.js", "sites.js", "writing.js", "courses.js", "asking.js", "skills.js", "forms.js", "coursework.js", "ops.js"].map(read);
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
    choices: plain("choices"), confirm: async (asked) => { rec.confirms.push(asked); return rec.answer; }, menu: (anchor, items) => { rec.menus.push(items.filter(Boolean)); },
    dialog: (spec) => { rec.dialogs.push(spec); return { close() {}, pane: {} }; }, draggable: (node) => node, droppable: (node) => node, sync() {}, wear: () => ({}),
  };
}

// ------------------------------------------------------------ the workspace, and the app's side

async function open({ variant = {}, sheets = PLAY.sheets, old = false, listing = PLAY.listing, asks = PLAY.asks, pictures = {} } = {}) {
  const kept = { parted: [], sorted: [], leafed: [], drawn: [], agreed: [], material: [], text: "", briefs: [], asked: [], split: [], again: [], fetched: [], sheets: [], opened: [], shares: [], sharesOf: [], placed: [], next: null, connects: [], readNow: [], signIns: [], stops: [], gone: [], shown: 0, variant: { ...variant } };
  const api = {
    load: async () => ({ text: kept.text, kept: true }), save: async (next) => { kept.text = next; return true; }, samples: async () => "C:/Noir/samples",
    runtime: async () => ({ connected: true, why: "", model: "the built-in model" }),
    start: async (brief) => { kept.briefs.push(copy(brief)); return { ok: true, way: "text" }; }, answer() {}, stop() {},
    pick: async () => "", pick_files: async () => [], describe: async () => [], fit: async (briefs) => briefs.map(() => ({ fit: "yes", way: "text", why: "", line: "", needs: "" })),
    open_file: async (file) => { kept.opened.push(file); return true; }, open_link: async (link) => { kept.opened.push(link); return true; },
    connections: async () => listing, check_connections: async () => listing, material: async () => ({ ok: true, items: [] }), skills: async () => ({ skills: [], where: "" }),
    // A way whose sign-in is in a window of the app's own answers that it waits, as the app's side does; the helper's way that it is set up.
    connect: async (key, way, values) => {
      kept.connects.push([key, way, copy(values)]);
      if (way === "own" && kept.variant.atOnce) return { ok: true, found: "", listing: PLAY.own.read };  // a practice run's made-up browser is signed in at once
      return way === "own" ? { ok: true, waiting: true, window: true, listing: PLAY.own.waiting } : { ok: true, found: "", listing: PLAY.cards.waiting };
    },
    sign_in_place: async (key) => { kept.signIns.push(key); return { ok: true, waiting: true, window: true, listing: PLAY.own.again }; },
    stop_connecting: async (key) => { kept.stops.push(key); return PLAY.fresh; },
    read_place_now: async (key) => { kept.readNow.push(key); return listing; }, show_helper: async () => { kept.shown += 1; return true; }, disconnect: async (key) => { kept.gone.push(key); return listing; },
    fetch_material: async (key, ref) => { kept.fetched.push([key, ref]); return PLAY.fetched[ref] || { ok: false, why: "Canvas didn't hand it over." }; },
    keep_where: async (asked) => ({ ok: true, path: `${asked.folder}\\${asked.name}.md` }), keep_result: async () => ({ ok: false, why: "not in this play" }),
  };
  if (!old) Object.assign(api, {
    // What a thing asks: the reading the engine's own practice Connections gave for it, or the variant this play set for it.
    thing_asks: async (told) => {
      kept.asked.push(copy(told));
      const id = told.ids[0];
      if (kept.variant[id]) return copy(PLAY.variants[kept.variant[id]]);
      if (asks[id]) return copy(asks[id]);
      return told.added && told.added.length ? copy(PLAY.added) : { ok: false, why: "Noir hasn't read what this one asks." };
    },
    // The questions of a PDF as pictures, its files for a task, and the yes to what a place can now also bring in (24 December 2026).
    thing_pictures: async (told) => { kept.drawn.push(copy(told)); return { ok: true, pics: Object.fromEntries(told.which.map((name) => [name, pictures[name] || []])) }; },
    thing_material: async (ids) => { kept.material.push(copy(ids)); return copy(PLAY.papers.material); },
    agree_place: async (key) => { kept.agreed.push(key); listing = PLAY.papers.listing; return { ok: true, listing }; },
    split_thing: async (ids, whole) => { kept.split.push([ids, whole]); for (const id of ids) { if (whole) kept.variant[id] = "whole"; else delete kept.variant[id]; } return { ok: true }; },
    course_whole: async (sources, name, past) => { kept.sheets.push([sources, name, ...(past ? [past] : [])]); return sheets[name] ? copy(sheets[name]) : { ok: false, why: "Noir hasn't read that course." }; },
    // The user's own word on a course's grade: what the real Connections answered is handed back, and the course is then as it read it.
    set_shares: async (source, name, parts, term) => { kept.shares.push([source, name, copy(parts)]); kept.sharesOf.push([source, term]); const next = kept.next || {}; if (next.sheet) sheets = { ...sheets, [name]: next.sheet }; return next.refuse || { ok: true, listing: next.listing || listing }; },
    // What the user says a thing is, and the syllabus's pages (26 December 2026): the listing the real Connections made of it is handed back.
    part_thing: async (ids, part) => { kept.parted.push([copy(ids), part]); const next = kept.next || {}; if (next.refuse) return next.refuse; if (next.listing) listing = next.listing; return { ok: true, listing }; },
    sort_thing: async (ids, sort) => { kept.sorted.push([copy(ids), sort]); return { ok: true, listing }; },
    course_pictures: async (source, name, which, past) => { kept.leafed.push([source, name, copy(which), ...(past ? [past] : [])]); return { ok: true, pics: Object.fromEntries(which.map((one) => [one, pictures[one] || []])) }; },
    place_score: async (source, name, id, part) => { kept.placed.push([source, name, id, part]); const next = kept.next || {}; if (next.sheet) sheets = { ...sheets, [name]: next.sheet }; return next.refuse || { ok: true, listing: next.listing || listing }; },
    fetch_file_again: async (id, course, file) => { kept.again.push([id, course, file]); return { ok: true }; },
  });
  const rec = { toasts: [], dialogs: [], confirms: [], menus: [], answer: true };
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
// The Assignments list folds (25 December 2026): a course is a line that opens, and its things stand in groups of which only
// "To do" is open. These plays read the list as a user who opened everything would have it: each fold is pressed, by its own
// button. What is folded at first is read apart, with `folded`.
const unfold = (w) => { for (let n = 0; n < 500; n += 1) { const shut = find(w.coursework.page(), (one) => has("cw-fold")(one) && one.attrs["aria-expanded"] === "false")[0]; if (!shut) return; shut.run(); } };
const page = async (w, folded = false) => { w.coursework.page(); await tick(); await tick(); if (!folded) unfold(w); const drawn = w.coursework.page(); return { all: drawn, detail: find(drawn, has("cw-detail"))[0] || null }; };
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
    quiet: find(main, (one) => one.tag === "p" && has("part-quiet")(one) && !has("cw-placed")(one)).map(words), links: find(main, has("address")).map(words) };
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
  out.before = { offered: labels(find(detail, has("cw-main"))[0]), quiet: find(find(detail, has("cw-main"))[0], (one) => one.tag === "p" && has("part-quiet")(one) && !has("cw-placed")(one)).map(words) };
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

  w = await open({ variant: { [set9.id]: "struck" } });
  w.coursework.open(set9.id);
  ({ detail } = await turnTo(w, "What it asks"));
  out.struck = { site: said(detail, "site"), out: find(detail, (one) => one.tag === "s").map(words) };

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
  await w.press(all, "About", 0);
  all = (await page(w)).all;  // the first draw asks the app's side for the course, the second shows it
  const sheet = find(all, has("cw-course-page"))[0];
  out.course = sheet ? { asked: copy(w.kept.sheets), title: words(find(sheet, (one) => one.tag === "h2")[0]), grade: said(sheet, "cw-scored")[0] || "", heads: find(sheet, has("cw-head")).map(words), work: find(sheet, has("cw-work")).map(words),
    need: find(sheet, (one) => has("cw-work")(one) && has("need")(one)).map(words), weights: find(sheet, (one) => one.tag === "table").length, parts: find(sheet, has("cw-gpart-head")).map(words), modules: said(sheet, "cw-module"), buttons: labels(sheet), on: find(all, (one) => has("cw-about")(one) && has("on")(one)).length } : null;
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
  await w.press(all, "About", 0);
  all = (await page(w)).all;
  out.noSheet = { page: find(all, has("cw-course-page")).length, says: find(all, (one) => one.tag === "p" && has("part-quiet")(one) && !has("cw-placed")(one)).map(words), buttons: labels(find(all, has("cw-detail"))[0]), went: w.went.slice() };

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
  // ---- terms (23 December 2026): this term's courses by default, a past term's by its name; a course's older work; whose a grade is
  {
    const listOf = (all) => {
      const list = find(all, has("cw-list"))[0];
      return { term: said(list, "cw-term")[0] || "", courses: said(list, "cw-course"), grades: said(list, "cw-grade"), by: said(list, "cw-grade-by"), tips: find(list, has("cw-grade")).map((one) => one.title),
        rows: find(list, has("cw-row")).map((row) => ({ title: said(row, "cw-title")[0], tag: said(row, "sort")[0] || "", need: has("need")(row), fresh: find(row, has("cw-new")).length > 0, score: said(row, "cw-score")[0] || "" })),
        heads: said(list, "cw-term-head"), says: said(list, "cw-course-says"), groups: find(list, has("cw-group")).map(words),
        quiet: find(list, (one) => one.tag === "p" && has("part-quiet")(one) && !has("cw-placed")(one)).map(words), chips: find(list, has("cw-chip")).map((one) => `${words(one)}${has("on")(one) ? " (on)" : ""}`) };
    };
    const choose = async (w, label) => {
      const { all } = await page(w);
      find(all, has("cw-term"))[0].run();
      const menu = w.rec.menus[w.rec.menus.length - 1];
      const picked = menu.find((item) => item.label === label);
      picked.run();
      return menu.map((item) => `${item.label}${item.hint ? ` · ${item.hint}` : ""}${item.on ? " (on)" : ""}`);
    };
    const filterTo = async (w, label) => { const { all } = await page(w); find(all, has("cw-chip")).find((one) => words(one) === label).run(); return listOf((await page(w)).all); };
    const side = (w) => { const node = w.connections.homeSide(); return { stands: find(node, has("stand-row")).filter((row) => !has("score")(row)).map((row) => ({ says: words(row), tip: row.title })), fine: said(node, "side-fine"), buttons: labels(node) }; };
    const termed = PLAY.terms;
    const w = await open({ listing: termed.practice, sheets: termed.sheets });
    // As the list first stands, before anything is pressed: each course a line, open only where something is to do, and under
    // an open course only "To do" open. A coming term's courses stand after this term's, under that term's own name.
    const foldsOf = (all) => { const list = find(all, has("cw-list"))[0]; let term = ""; return list.kids.flatMap((one, at) => {
      if (!(one instanceof Fake)) return [];
      if (has("cw-term-head")(one)) { term = words(one); return []; }
      if (!has("cw-course-head")(one)) return [];
      const body = list.kids[at + 1] instanceof Fake && has("cw-course-body")(list.kids[at + 1]) ? list.kids[at + 1] : null;
      return [{ course: said(one, "cw-course")[0], under: term, open: find(one, has("cw-course-fold"))[0].attrs["aria-expanded"] === "true", plain: !("aria-expanded" in find(one, has("cw-course-fold"))[0].attrs), says: said(one, "cw-course-says")[0] || "", need: find(one, (node) => has("cw-course-says")(node) && has("need")(node)).length > 0,
        groups: body ? find(body, has("cw-group")).map((node) => `${said(node, "cw-group-name")[0]} ${said(node, "cw-group-n")[0]}${node.attrs["aria-expanded"] === "true" ? " (open)" : ""}`) : [], rows: body ? said(body, "cw-title") : [] }]; }); };
    const first = { folds: foldsOf((await page(w, true)).all), open: said((await page(w, true)).detail, "cw-top-what")[0] || "" };
    // A course's line is pressed: it shuts, and stays shut when the page is drawn again; pressed again, it opens. A group likewise.
    { const press = async (cls, name) => { const { all } = await page(w, true); const one = find(all, has(cls)).find((node) => words(node).startsWith(name)); one.run(); return foldsOf((await page(w, true)).all); };
      first.shut = (await press("cw-course-fold", "BIO 201")).find((one) => one.course === "BIO 201");
      first.again = (await press("cw-course-fold", "BIO 201")).find((one) => one.course === "BIO 201");
      first.done = (await press("cw-group", "Exams")).find((one) => one.course === "BIO 201");
      // A filter is on: what it finds is shown without another press, in every course that has some.
      find((await page(w, true)).all, has("cw-chip")).find((one) => words(one) === "Grades").run();
      first.grades = foldsOf((await page(w, true)).all);
      // A course put away under a filter is not thereby put away under the next: each filter is its own view.
      { const { all } = await page(w, true); find(all, has("cw-course-fold")).find((node) => words(node).startsWith("MATH 240")).run(); }
      first.putAway = foldsOf((await page(w, true)).all).find((one) => one.course === "MATH 240").open;
      find((await page(w, true)).all, has("cw-chip")).find((one) => words(one) === "All").run();
      first.apart = foldsOf((await page(w, true)).all).find((one) => one.course === "MATH 240").open;
      // A thing chosen from elsewhere (a row on Home, a line of what is new) opens its course and its group around it.
      w.coursework.open(termed.practice.due.items.find((item) => item.title === "Reading response").id);
      first.chosen = foldsOf((await page(w, true)).all).find((one) => one.course === "ENGL 110");
      w.coursework.open(""); }
    // A course with nothing left to do, among others: shut at first, its line saying so. A thing of it chosen from elsewhere opens it.
    { const calm = copy(termed.practice); Object.assign(calm.due.items.find((item) => item.title === "Essay draft"), { state: "handed_in" });
      const win = await open({ listing: calm, sheets: termed.sheets });
      first.calm = foldsOf((await page(win, true)).all).find((one) => one.course === "ENGL 110");
      win.coursework.open(calm.due.items.find((item) => item.title === "Essay draft").id);
      first.calmChosen = foldsOf((await page(win, true)).all).find((one) => one.course === "ENGL 110"); }
    // The same course under a filter that finds something in it: open, since that is what was asked to be seen.
    { const calm = copy(termed.practice); for (const item of calm.due.items) if (item.course === "BIO 201" && !item.graded) Object.assign(item, { state: "handed_in" });
      const win = await open({ listing: calm, sheets: termed.sheets });
      first.quiet = foldsOf((await page(win, true)).all).find((one) => one.course === "BIO 201");
      find((await page(win, true)).all, has("cw-chip")).find((one) => words(one) === "Grades").run();
      first.quietGrades = foldsOf((await page(win, true)).all).find((one) => one.course === "BIO 201"); }
    // What a thing is to the user: a zero for work never handed in is graded, so it is done with; an exam whose day passed was sat.
    { const odd = copy(termed.practice); const day = 86400000, stamp = (ms) => new Date(ms).toISOString().replace(/\.\d+Z$/, "Z");
      Object.assign(odd.due.items.find((item) => item.title === "Pre-lab questions 4"), { graded: true, score: "0 / 10", state: "missing" });
      Object.assign(odd.due.items.find((item) => item.title === "Quiz 6"), { due: stamp(Date.now() - day), day: false, state: "" });  // sat in a room: nothing is owed for it
      const win = await open({ listing: odd, sheets: termed.sheets });
      first.sorted = foldsOf((await page(win)).all).find((one) => one.course === "BIO 201"); }
    // A finished course's work that was never handed in, though it is the only thing overdue: not the thing open at first, and not in the colour of what needs the user today.
    { const done = copy(termed.practice); const day = 86400000, stamp = (ms) => new Date(ms).toISOString().replace(/\.\d+Z$/, "Z");
      Object.assign(done.due.standing.find((one) => one.course === "ENGL 110"), { final: true });
      Object.assign(done.due.items.find((item) => item.title === "Essay draft"), { due: stamp(Date.now() - 3 * day), day: false, state: "missing" });
      Object.assign(done.due.items.find((item) => item.title === "Lab report 3"), { state: "handed_in" });
      const win = await open({ listing: done, sheets: termed.sheets });
      const opened = said((await page(win, true)).detail, "cw-top-what")[0] || "";
      const row = listOf((await page(win)).all).rows.find((one) => one.title === "Essay draft");
      first.finished = { opened, row }; }
    // A course whose final grade is in: what was never handed in for it is said, and is not "to do".
    { const done = copy(termed.practice); Object.assign(done.due.standing.find((one) => one.course === "ENGL 110"), { final: true });
      const win = await open({ listing: done, sheets: termed.sheets });
      first.over = foldsOf((await page(win, true)).all).find((one) => one.course === "ENGL 110");
      find((await page(win, true)).all, has("cw-course-fold")).find((node) => words(node).startsWith("ENGL 110")).run();
      first.overOpened = foldsOf((await page(win, true)).all).find((one) => one.course === "ENGL 110"); }
    out.terms = { now: listOf((await page(w)).all), home: side(w), first };
    out.terms.menu = await choose(w, termed.before);
    out.terms.pastFirst = foldsOf((await page(w, true)).all);  // the one course of a term that is over: open, though nothing of it is to do
    out.terms.past = listOf((await page(w)).all);
    out.terms.pastOpen = said((await page(w)).detail, "cw-top-what")[0] || "";
    { const drawn = (await page(w)).detail; out.terms.pastDetail = { quiet: find(drawn, (one) => one.tag === "p" && has("part-quiet")(one) && !has("cw-placed")(one)).map(words), buttons: labels(drawn) }; }
    // One of that term never handed in: kept to look back at like the rest, with nothing offered to do about it.
    w.coursework.open(termed.practice.due.rest.find((item) => item.past && item.state === "not_handed_in").id);
    { const { all, detail: drawn } = await page(w); out.terms.pastOwed = { title: said(drawn, "cw-top-what")[0] || "", quiet: find(drawn, (one) => one.tag === "p" && has("part-quiet")(one) && !has("cw-placed")(one)).map(words), buttons: labels(drawn),
      row: listOf(all).rows.find((row) => row.title === "Extra credit reflection") }; }
    out.terms.pastHand = await filterTo(w, "To hand in");
    out.terms.pastHandDetail = find((await page(w)).detail, (one) => one.tag === "p").map(words);
    out.terms.pastGrades = await filterTo(w, "Grades");
    out.terms.menuBack = await choose(w, termed.now);
    out.terms.back = listOf((await page(w)).all).courses;
    // A past term chosen while To hand in is on: nothing of it is to hand in, so the whole of it is shown.
    await filterTo(w, "To hand in");
    await choose(w, termed.before);
    out.terms.fromHand = listOf((await page(w)).all);
    // The place that told of that term is gone while it is chosen: the page is back on the term that is now.
    w.connections.heard(copy(termed.feed));
    out.terms.gone = listOf((await page(w)).all);
    w.connections.heard(copy(termed.practice));
    await choose(w, termed.now);
    // A thing of a past term asked for from elsewhere: its term's list is the one it is on.
    w.coursework.open(termed.practice.due.rest.find((item) => item.past).id);
    out.terms.asked = listOf((await page(w)).all).term;
    // The course of the term that is over, opened: its name, its final grade, and that its work is not read.
    w.coursework.open("");
    out.terms.menuAgain = await choose(w, termed.before);
    { const { all } = await page(w); const about = find(all, has("cw-about"))[0]; about.run(); const drawn = (await page(w)).detail; out.terms.pastCourse = { asked: copy(w.kept.sheets[w.kept.sheets.length - 1]), says: said(drawn, "cw-top-what")[0] || "", quiet: find(drawn, (one) => one.tag === "p" && has("part-quiet")(one) && !has("cw-placed")(one)).map(words), heads: find(drawn, has("cw-head")).map(words), buttons: labels(drawn) }; }
    // A course's older work: on the page, said as it stands, and never as what needs the user now.
    const real = await open({ listing: termed.real, sheets: termed.sheets });
    out.terms.whole = listOf((await page(real)).all);
    out.terms.realHome = side(real);
    out.terms.wholeHand = (await filterTo(real, "To hand in")).rows.map((row) => row.title);
    out.terms.wholeExams = (await filterTo(real, "Exams")).rows.map((row) => row.title);
    await filterTo(real, "All");
    // The term before, where only the course site told of it: its course with the final grade, and none of this term's older work under it.
    out.terms.realMenu = await choose(real, termed.before);
    out.terms.realPast = listOf((await page(real)).all);
    const order = (all) => find(all, has("cw-list"))[0].kids.filter((one) => one instanceof Fake).map((one) => ["cw-term", "cw-filters", "cw-course-head"].find((cls) => has(cls)(one)) || "").filter(Boolean);
    out.terms.realOrder = order((await page(real)).all);
    out.terms.realPastDetail = find((await page(real)).detail, (one) => one.tag === "p").map(words);
    await choose(real, termed.now);
    out.terms.order = order((await page(real)).all);
    await filterTo(real, "Exams");
    await choose(real, termed.before);
    out.terms.realPastExams = listOf((await page(real)).all);
    await choose(real, termed.now);
    out.terms.realAfter = listOf((await page(real)).all);
    await choose(real, termed.now);
    // Work of this term from longer ago that was never handed in: listed, still to hand in, and not said as what needs the user now.
    { const made = copy(termed.real); const like = made.due.items.find((item) => item.sort === "hand_in" && item.state === "not_handed_in");
      made.due.rest.push({ ...copy(like), id: "canvas:assignment:999", ref: "", title: "Old worksheet", due: made.due.rest[0].due, day: made.due.rest[0].day, state: "missing", rest: true });
      const old = await open({ listing: made, sheets: termed.sheets });
      const opened = said((await page(old, true)).detail, "cw-top-what")[0] || "";  // the thing open at first: the first that is to do, not the oldest thing owed
      const row = listOf((await page(old)).all).rows.find((one) => one.title === "Old worksheet");
      out.terms.oldOwed = { row, opened, groups: listOf((await page(old)).all).groups, hand: (await filterTo(old, "To hand in")).rows.map((one) => one.title) }; }
    // The course that shows no total: Noir's sum, said as Noir's, and the syllabus's own shares.
    { const { all } = await page(real); const heads = find(all, has("cw-about")); const at = said(find(all, has("cw-list"))[0], "cw-course").indexOf("MATH 240"); heads[at].run(); const drawn = (await page(real)).detail;
      out.terms.sum = { scored: said(drawn, "cw-scored"), schemes: said(drawn, "cw-schemes"), quiet: find(drawn, (one) => one.tag === "p" && has("part-quiet")(one) && !has("cw-placed")(one)).map(words), parts: find(drawn, has("cw-gpart-head")).map(words), tables: find(drawn, has("cw-weights")).map(words) }; }
    // A place connected only by a way that gives dates: the fuller way is offered where a grade would be, and its sheet opens.
    const linked = await open({ listing: termed.feed });
    out.terms.offer = side(linked);
    const before = linked.rec.dialogs.length;
    await linked.press(linked.connections.homeSide(), out.terms.offer.buttons[out.terms.offer.buttons.length - 1]);
    out.terms.offered = { dialogs: linked.rec.dialogs.length - before, title: (linked.rec.dialogs[linked.rec.dialogs.length - 1] || {}).title || "", connects: linked.kept.connects.length };
    // A place read by a way that hands over what a thing asks already is offered nothing.
    out.terms.token = side(await open({ listing: termed.token })).buttons;
    // And a place that is not connected at all is not offered here: this is the way to more of what is connected.
    out.terms.other = side(await open({ listing: termed.gradescope })).buttons;
    // A place already read through the browser is never offered that way again, whatever that way is said to hand over.
    { const odd = copy(termed.real); odd.connections.find((one) => one.key === "canvas").state.gives = false; out.terms.already = side(await open({ listing: odd })).buttons; }
  }
  out.cards = {};
  for (const [name, told] of Object.entries(PLAY.cards)) {
    w = await open({ listing: told });
    cards = w.connections.page();
    const card = find(cards, has("conn")).find((one) => words(one).startsWith("Canvas"));
    out.cards[name] = { status: said(card, "status")[0], facts: find(card, has("fact")).map(words), steps: find(card, (one) => one.tag === "li").map(words), lead: find(find(card, has("conn-steps")), (one) => one.tag === "p").map(words),
      buttons: labels(card), quiet: find(card, (one) => one.tag === "p" && has("part-quiet")(one) && !has("cw-placed")(one)).map(words) };
    if (name === "waiting") {
      await w.press(card, "Read now"); await w.press(card, "Show it");
      out.cards[name].pressed = { readNow: copy(w.kept.readNow), shown: w.kept.shown, toasts: w.rec.toasts.slice() };
    }
  }

  // ---- a browser of the app's own, signed in to once (23 December 2026): its sheet, its card as it stands, and Home when it needs the user
  out.own = { cards: {} };
  {
    const cardOf = (all) => find(all, has("conn")).find((one) => words(one).startsWith("Canvas"));
    const read = (card) => ({ status: said(card, "status")[0], facts: find(card, has("fact")).map(words), buttons: labels(card), notice: said(card, "notice"), quiet: find(card, (one) => one.tag === "p" && has("part-quiet")(one) && !has("cw-placed")(one)).map(words) });
    for (const [name, told] of Object.entries(PLAY.own)) {
      w = await open({ listing: told });
      out.own.cards[name] = read(cardOf(w.connections.page()));
    }
    // The form opens on this way, the place's first: it asks nothing there, and Continue opens what the way says of itself.
    const sheet = async (listing, variant = {}) => {
      const mine = await open({ listing, variant });
      await mine.press(mine.connections.page(), listing === PLAY.fresh ? "Connect Canvas" : "Change");
      const form = mine.rec.dialogs[0];
      const picker = find(form.body, (one) => one.tag === "choices")[0];
      picker.pick("own");
      const typed = find(form.body, (one) => one.tag === "input").length;
      await form.actions[1].run();
      await tick();
      const asks = mine.rec.dialogs[1];
      const box = find(asks.body, (one) => one.tag === "input" && one.type === "checkbox")[0];
      const address = find(asks.body, (one) => one.tag === "input" && one.type !== "checkbox")[0];
      return { mine, asks, box, address, typed, boxes: find(asks.body, (one) => one.tag === "input" && one.type !== "checkbox").map((one) => one.value), first: picker.options[0][0], fields: find(asks.body, has("field")).map((one) => words(find(one, has("field-label"))[0])) };
    };
    const fresh = await sheet(PLAY.fresh);
    out.own.sheet = { first: fresh.first, typedInTheForm: fresh.typed, title: fresh.asks.title, go: fresh.asks.actions[1].label, fields: fresh.fields, address: fresh.address.value, told: find(fresh.asks.body, has("fact")).map(words),
      warning: said(fresh.asks.body, "conn-weigh")[0] || "" };
    out.own.sheet.unticked = await fresh.asks.actions[1].run();
    out.own.sheet.connectsUnticked = fresh.mine.kept.connects.length;
    fresh.address.value = "canvas.school.test";
    fresh.box.checked = true;
    await fresh.asks.actions[1].run();
    out.own.sheet.connects = copy(fresh.mine.kept.connects);
    out.own.sheet.toasts = fresh.mine.rec.toasts.slice();
    out.own.sheet.after = read(cardOf(fresh.mine.connections.page()));
    // Connected already by a link: the address is filled in from its host, which is all the page is told of it.
    out.own.linked = (await sheet(PLAY.linked)).address.value;
    // Only an address is ever filled in from it: a way that asked for a secret beside the address would get that box empty.
    const secret = copy(PLAY.linked);
    secret.connections.find((one) => one.key === "canvas").ways.find((way) => way.own).settings.push({ slot: "pin", label: "A made-up secret", kind: "secret", where: "", placeholder: "", usual: "", before: "", copy: [] });
    out.own.secret = (await sheet(secret)).boxes;
    // A browser signed in at once (a practice run's): connected, said in a word, with nothing about the user's own browser.
    const quick = await sheet(PLAY.fresh, { atOnce: true });
    quick.address.value = "canvas.practice.example";
    quick.box.checked = true;
    await quick.asks.actions[1].run();
    out.own.atOnce = { toasts: quick.mine.rec.toasts.slice(), card: read(cardOf(quick.mine.connections.page())) };
    // Waiting: the window can be brought forward, or given up on.
    w = await open({ listing: PLAY.own.waiting });
    await w.press(cardOf(w.connections.page()), "Show the sign-in window");
    await w.press(cardOf(w.connections.page()), "Stop waiting");
    out.own.waits = { signIns: copy(w.kept.signIns), stops: copy(w.kept.stops), toasts: w.rec.toasts.slice() };
    // Signed out: Sign in again, on its card and where what is due is listed; and Read now, Disconnect.
    w = await open({ listing: PLAY.own.out });
    await w.press(cardOf(w.connections.page()), "Sign in again");
    out.own.again = { signIns: copy(w.kept.signIns), toasts: w.rec.toasts.slice(), card: read(cardOf(w.connections.page())) };
    w = await open({ listing: PLAY.own.out });
    const panel = w.connections.duePanel();
    out.own.home = { bad: find(panel, (one) => one.tag === "p" && has("bad")(one)).map(words), buttons: labels(panel).filter((label) => /Sign in|Check now/.test(label)) };
    await w.press(panel, "Sign in again");
    out.own.home.signIns = copy(w.kept.signIns);
    w = await open({ listing: PLAY.own.read });
    await w.press(cardOf(w.connections.page()), "Read now");
    await w.press(cardOf(w.connections.page()), "Disconnect");
    out.own.pressed = { readNow: copy(w.kept.readNow), confirm: w.rec.confirms.slice(-1)[0], gone: copy(w.kept.gone), toasts: w.rec.toasts.slice() };
    // Where the place is connected by this way, nothing fuller is offered to it.
    out.own.offers = w.connections.offers().length;
    // What it read is asked of the app's side again when it has read again, and only then: a thing's questions, and a course whole.
    w = await open({ listing: PLAY.own.read });
    w.coursework.open(PLAY.own.read.due.items[0].id);
    await page(w);
    const counted = () => [w.kept.asked.length, w.kept.sheets.length];
    const first = counted();
    await page(w);
    const same = counted();
    const readAgain = (mark) => { const next = copy(PLAY.own.read); next.connections.find((one) => one.key === "canvas").state.own.mark = mark; w.connections.heard(next); };
    readAgain("a second reading");
    await page(w);
    const second = counted();
    { const { all } = await page(w); find(all, has("cw-about"))[0].run(); await page(w); }
    const sheetFirst = counted();
    await page(w);
    const sheetSame = counted();
    readAgain("a third reading");
    await page(w);
    out.own.mark = { first, same, second, sheetFirst, sheetSame, sheetAgain: counted() };
  }

  // ---- an app's side that can't say what a thing asks: the page is as it was
  w = await open({ old: true });
  w.coursework.open(set9.id);
  ({ detail } = await page(w));
  out.old = { tabs: tabs(detail), rows: rows(detail).length };

  // ---- a course's grade with every place's scores in it (24 December 2026)
  {
    const g = PLAY.grades;
    const lines = (node) => find(node, (one) => one.tag === "p" && has("part-quiet")(one) && !has("cw-placed")(one)).map(words);
    const side = (win) => { const node = win.connections.homeSide(); return { stands: find(node, has("stand-row")).filter((row) => !has("score")(row)).map((row) => ({ says: words(row), tip: row.title, tag: row.tag, need: find(row, has("need")).length })), fine: said(node, "side-fine") }; };
    const gradeOf = (drawn) => ({ scored: said(drawn, "cw-scored"), top: lines(find(drawn, has("cw-top"))[0]), quiet: lines(find(drawn, has("cw-main"))[0]), heads: said(drawn, "cw-head"), parts: said(drawn, "cw-gpart-head"),
      schemes: said(drawn, "cw-schemes"),
      rows: find(drawn, has("cw-score-row")).map((one) => ({ says: words(one), outside: has("outside")(one), ...(has("dropped")(one) ? { dropped: true } : {}), moves: find(one, (node) => node.tag === "select").map((node) => node.options.map((option) => option[1])), buttons: labels(one) })),
      uses: find(drawn, has("cw-file")).filter((one) => find(one, has("block-meta")).length && !labels(one).includes("Open")).map((one) => ({ says: words(one), buttons: labels(one), need: find(one, has("need")).length })),
      handed: said(drawn, "cw-handed"), acts: labels(find(drawn, has("cw-main"))[0]).filter((label) => /shares/.test(label)) });
    let w = await open({ listing: g.listing, sheets: g.sheets });
    out.grades = { home: side(w) };
    // The line of a grade Noir worked out opens the course's own page, where how it is made up is shown.
    const line = find(w.connections.homeSide(), has("stand-row")).find((one) => words(one).startsWith("MATH 240"));
    await line.run(); await tick();
    out.grades.went = copy(w.went);
    let drawn = (await page(w)).detail;
    out.grades.course = gradeOf(drawn);
    out.grades.asked = copy(w.kept.sheets);
    // The score the other place holds, moved to another part: the app's side is told, and the page is drawn from what it then says.
    const pick = find(drawn, (one) => one.tag === "select")[0];
    pick.value = "Final";
    w.kept.next = g.placed;
    await pick.listeners.change(); await tick(); await tick();
    drawn = (await page(w)).detail;
    const mathLine = (win) => side(win).stands.find((one) => one.says.startsWith("MATH 240"));
    out.grades.moved = { call: copy(w.kept.placed), course: gradeOf(drawn), home: mathLine(w) };
    await w.press(drawn, "By its name again");
    out.grades.back = copy(w.kept.placed[w.kept.placed.length - 1]);
    // "Set the shares": the parts in use to start from, a total that says when they don't come to a hundred, and Save hands them over.
    w = await open({ listing: g.listing, sheets: g.sheets });
    w.coursework.about(g.listing.due.standing.find((one) => one.course === "MATH 240"));
    drawn = (await page(w)).detail;
    await w.press(drawn, "Set the shares");
    const sheet = w.rec.dialogs[w.rec.dialogs.length - 1];
    const boxes = () => find(sheet.body, (one) => one.tag === "input").map((one) => one.value);
    const total = () => find(sheet.body, has("cw-share-total"))[0].textContent;
    out.grades.sheet = { title: sheet.title, says: words(sheet.body[0]), boxes: boxes(), total: total(), actions: sheet.actions.map((one) => one.label) };
    const inputs = find(sheet.body, (one) => one.tag === "input");
    inputs[1].value = "50"; inputs[1].listeners.input();
    out.grades.sheet.off = total();
    // A part taken out, one added, and the shares typed again.
    await find(sheet.body, has("icon-btn"))[1].run();
    await w.press(sheet.body, "Add a part");
    const again = find(sheet.body, (one) => one.tag === "input");
    again[2].value = "Exams"; again[2].listeners.input(); again[3].value = "50%"; again[3].listeners.input();
    again[4].value = ""; again[5].value = "";
    out.grades.sheet.after = { boxes: boxes(), total: total() };
    w.kept.next = g.shared;
    out.grades.sheet.saved = await sheet.actions.find((one) => one.label === "Save").run();
    await tick(); await tick();
    drawn = (await page(w)).detail;
    out.grades.shared = { call: copy(w.kept.shares), course: gradeOf(drawn), home: mathLine(w) };
    await w.press(drawn, "Change the shares");
    const second = w.rec.dialogs[w.rec.dialogs.length - 1];
    out.grades.shared.actions = second.actions.map((one) => one.label);
    w.kept.next = { listing: g.listing, sheet: g.sheets["MATH 240"] };
    await second.actions[0].run(); await tick();
    out.grades.shared.takenBack = copy(w.kept.shares[w.kept.shares.length - 1]);
    out.grades.shared.of = copy(w.kept.sharesOf);
    // What was read of a course is asked for again once what is listed changed, whoever changed it; and not for a listing that says the same.
    { await page(w); await tick(); const was = w.kept.sheets.length; w.connections.heard(copy(w.connections.told())); await page(w); const same = w.kept.sheets.length - was;
      const moved = copy(w.connections.told()); moved.due.standing[0].score = "12.3"; w.connections.heard(moved); await page(w); out.grades.anew = [same, w.kept.sheets.length - was]; }
    // Opened from another place's own line, with nothing there on where the user stands: their word goes to the place that read the course.
    { const lone = copy(g.sheets["MATH 240"]); lone.standing = null; const win = await open({ listing: g.listing, sheets: { ...g.sheets, "MATH 240": lone } });
      win.coursework.about({ source: "gradescope", course: "MATH 240", past: "2025-fall" }); await page(win); const pastAsked = win.kept.sheets.slice(-1)[0][2];
      win.coursework.about({ source: "gradescope", course: "MATH 240" }); await page(win); await tick(); const mover = find((await page(win)).detail, (one) => one.tag === "select")[0]; mover.value = "Final"; win.kept.next = { refuse: { ok: false, why: "not now" } }; await mover.listeners.change(); win.kept.next = null; await win.press((await page(win)).detail, "Set the shares");
      const sheet_ = win.rec.dialogs[win.rec.dialogs.length - 1], cells = find(sheet_.body, (one) => one.tag === "input"); cells[1].value = "37,5"; cells[1].listeners.input();
      out.grades.lone = { total: find(sheet_.body, has("cw-share-total"))[0].textContent }; await sheet_.actions.find((one) => one.label === "Save").run(); out.grades.lone.of = copy(win.kept.sharesOf); out.grades.lone.placed = win.kept.placed[0][0]; out.grades.lone.past = pastAsked; out.grades.lone.first = win.kept.shares[0][2][0]; }
    // Shares the app's side refuses: said, and the sheet stays open (its button's run answers false).
    w.kept.next = { refuse: { ok: false, why: "Each part needs a name and a share, no name twice, and the shares must come to 100.", listing: g.listing } };
    await w.press((await page(w)).detail, "Set the shares");
    const third = w.rec.dialogs[w.rec.dialogs.length - 1];
    out.grades.refused = { kept: await third.actions.find((one) => one.label === "Save").run(), toast: w.rec.toasts[w.rec.toasts.length - 1] };
    // A course whose shares nobody knows: no number is made up. Home says what the site's total leaves out, and the course's page asks for the shares.
    const blind = copy(g.listing);
    const stand = blind.due.standing.find((one) => one.course === "BIO 201");
    Object.assign(stand, { score: "91.4", grade: "A-", leaves_out: 1, outside_from: ["Gradescope"], needs_shares: true });
    const page1 = copy(g.sheets["BIO 201"]);
    Object.assign(page1, { standing: copy(stand), grade: { ...page1.grade, by: "", from: "", parts: [], choices: [], unplaced: page1.grade.held, held: [], outside: 1, outside_from: ["Gradescope"], estimate: "", would: "", syllabus: [] } });
    w = await open({ listing: blind, sheets: { ...g.sheets, "BIO 201": page1 } });
    out.grades.blind = { home: side(w) };
    w.coursework.about(stand);
    out.grades.blind.course = gradeOf((await page(w)).detail);
    // A score the site holds, where the other place shows another: that is said beside it, and there is nowhere to move it to (it is where the site keeps it).
    const two = copy(g.sheets["BIO 201"]);
    Object.assign(two.grade.parts[0].rows[0], { other: { source: "gradescope", name: "Gradescope", score: "17 / 20" } });
    w = await open({ listing: g.listing, sheets: { ...g.sheets, "BIO 201": two } });
    w.coursework.about(g.listing.due.standing.find((one) => one.course === "BIO 201"));
    out.grades.differs = gradeOf((await page(w)).detail).rows.find((row) => row.says.startsWith("Lab report 2"));
    // A course whose gradebook the site keeps itself: the other place's score of a part the site holds is not added, and nothing
    // is asked about it. One line says so, and opens on a press to the score with the way to count it in.
    w = await open({ listing: g.listing, sheets: g.sheets });
    w.coursework.about(g.listing.due.standing.find((one) => one.course === "BIO 201"));
    drawn = (await page(w)).detail;
    out.grades.held = { before: gradeOf(drawn), home: side(w).stands.find((one) => one.says.startsWith("BIO 201")) };
    await w.press(drawn, "Show them");
    out.grades.held.shown = gradeOf((await page(w)).detail).rows;
    await w.press((await page(w)).detail, "Hide them");
    out.grades.held.hidden = gradeOf((await page(w)).detail).rows;
    // A course whose work was never read at its site, with scores at another place: said as not checked, and nothing to press.
    const unread = copy(g.listing);
    Object.assign(unread.due.standing.find((one) => one.course === "ENGL 110"), { unchecked: 2, outside_from: ["Gradescope"] });
    out.grades.unchecked = side(await open({ listing: unread, sheets: g.sheets })).stands.find((one) => one.says.startsWith("ENGL 110"));
    // An estimate beside a total the site shows: what that total leaves out is said, with the site's own number.
    { const beside = copy(g.listing); Object.assign(beside.due.standing.find((one) => one.course === "MATH 240"), { site_score: "95.0", site_grade: "A" });
      out.grades.beside = side(await open({ listing: beside, sheets: g.sheets })).stands.find((one) => one.says.startsWith("MATH 240")); }
    // A syllabus that lists two ways and doesn't say which one counts: its first is the one used, and that is said.
    { const unsaid = copy(g.listing); const line = unsaid.due.standing.find((one) => one.course === "MATH 240"); delete line.best; line.scheme = "Grading scheme 1";
      const sheet = copy(g.sheets["MATH 240"]); sheet.grade.rule = ""; sheet.grade.schemes = sheet.grade.schemes.map((one) => ({ ...one, used: one.name === "Grading scheme 1" })); sheet.standing = copy(line);
      const win = await open({ listing: unsaid, sheets: { ...g.sheets, "MATH 240": sheet } });
      win.coursework.about(line);
      out.grades.unsaid = { home: side(win).stands.find((one) => one.says.startsWith("MATH 240")).tip, course: gradeOf((await page(win)).detail).schemes }; }
    // A course Noir worked nothing out for is as it was: its line is no button.
    out.grades.plain = side(w).stands.find((one) => one.says.startsWith("ENGL 110"));
  }
  // ---- a PDF its instructor attached at another place: each question as it looks on the page (24 December 2026)
  {
    const p = PLAY.papers;
    const set10 = p.listing.due.items.find((one) => one.title === "Problem set 10");
    const pics = (node) => find(node, (one) => one.tag === "img").map((one) => [one.src.slice(0, 22), one.width, one.alt.slice(0, 40)]);
    const shownAs = (detail) => find(find(detail, has("cw-main"))[0], has("cw-qa")).map((row) => ({ n: said(row, "cw-qn"), pics: pics(row), words: said(row, "site-words"), wait: find(row, has("wait")).length, paper: has("paper")(row), answer: said(find(row, has("cw-part"))[0], "prose")[0] || "" }));
    const papers = {};
    w = await open({ listing: p.listing, asks: p.asks, pictures: p.pictures });
    w.coursework.open(set10.id);
    w.coursework.page(); await tick();
    papers.first = shownAs(find(w.coursework.page(), has("cw-detail"))[0]);  // the first draw with its questions: nothing is drawn yet
    await tick(); await tick();
    ({ detail } = await page(w));
    papers.rows = shownAs(detail);
    papers.asked = copy(w.kept.drawn);
    const before = find(detail, (one) => one.tag === "img")[0];
    ({ detail } = await page(w));
    papers.same = find(detail, (one) => one.tag === "img")[0] === before && w.kept.drawn.length;  // drawn again, a picture is the same one and nothing is asked again
    ({ detail } = await turnTo(w, "What it asks"));
    papers.tab = { ...asksTab(detail), paper: find(detail, (one) => has("site")(one) && has("paper")(one)).length, pics: pics(find(detail, has("cw-main"))[0]).length };

    // No picture came: its words stand in its place.
    w = await open({ listing: p.listing, asks: p.asks });
    w.coursework.open(set10.id);
    w.coursework.page(); await tick(); w.coursework.page(); await tick(); await tick();
    ({ detail } = await page(w));
    papers.instead = shownAs(detail);

    // A paper no questions were found in: every page, on the user's press.
    w = await open({ listing: p.listing, asks: { [set10.id]: p.beside }, pictures: p.pictures });
    w.coursework.open(set10.id);
    ({ detail } = await turnTo(w, "What it asks"));
    papers.beside = { files: asksTab(detail).files, pics: pics(detail).length };
    await w.press(detail, "Show its pages");
    w.coursework.page(); await tick(); await tick();
    ({ detail } = await page(w));
    papers.opened = { files: asksTab(detail).files, pics: pics(detail).length };

    // Answered: the yes says the pages go as pictures, the PDF is brought as the file it is, and each answer lands under its question.
    w = await open({ listing: p.listing, asks: p.asks, pictures: p.pictures });
    w.store.updateAgent(w.writer.id, { model: KEY, on: ON });
    w.coursework.open(set10.id);
    ({ detail } = await turnTo(w, "Questions"));
    await w.press(detail, "Answer them");
    await tick(); await tick();
    const job = w.store.all("tasks").find((one) => one.draft);
    papers.pressed = { confirm: w.rec.confirms.slice(-1)[0].text, material: copy(w.kept.material), brief: w.kept.briefs.slice(-1)[0], draft: job.draft,
      brought: w.store.all("resources").filter((one) => one.about && one.about.id === set10.id).map((one) => [one.name, one.kind, one.where, one.from.key]) };
    hear(w, job, p.events);
    ({ detail } = await turnTo(w, "Questions"));
    papers.listed = said((await page(w)).all, "cw-made");
    { const back = (await turnTo(w, "What it asks")).detail; papers.kept = asksTab(back).files.map((one) => one.says); ({ detail } = await turnTo(w, "Questions")); }
    papers.answered = shownAs(detail).map((row) => [row.pics.length, row.answer.slice(0, 24)]);

    // A try that failed, and the next one: what was brought for the first is what the second has.
    w = await open({ listing: p.listing, asks: p.asks, pictures: p.pictures });
    w.store.updateAgent(w.writer.id, { model: KEY, on: ON });
    w.coursework.open(set10.id);
    await w.press((await turnTo(w, "Questions")).detail, "Answer them");
    await tick(); await tick();
    hear(w, w.store.all("tasks").find((one) => one.draft), [p.events[0], { type: "Failed", text: "It didn't answer.", cause: "plan", stage: "draft" }]);
    await w.press((await turnTo(w, "Questions")).detail, "Draft it again");
    await tick(); await tick();
    papers.again = [w.kept.briefs.length, w.store.all("resources").filter((one) => one.about && one.about.id === set10.id).length];

    // A yes given before PDFs were brought in: offered on Home, on the card, and where the lack shows; pressed once, and gone.
    w = await open({ listing: p.grew, asks: p.without });
    const offered = (node) => find(node, has("cw-offer")).map((one) => [words(one).slice(0, 60), ...labels(one)]);
    w.coursework.open(set10.id);
    ({ detail } = await turnTo(w, "What it asks"));
    const both = p.listing.due.items.find((one) => (one.merged || []).length);
    papers.grew = { home: offered(w.connections.duePanel()), card: offered(w.connections.page()), thing: offered(detail) };
    w.coursework.open(both.id);
    ({ detail } = await turnTo(w, "What it asks"));
    papers.grew.merged = offered(detail);
    w.coursework.open(p.listing.due.items.find((one) => one.title === "Reading response").id);
    ({ detail } = await turnTo(w, "What it asks"));
    papers.grew.elsewhere = offered(detail);
    await w.press(w.connections.duePanel(), p.grew.connections.find((one) => one.state.grew).state.grew.go);
    await tick();
    const none = copy(p.listing);
    none.connections.find((one) => one.state.papers).state.papers = 0;
    papers.agreed = { toasts: w.rec.toasts.slice(), none: (w.connections.heard(none), find(w.connections.page(), has("fact")).map(words).filter((one) => one.startsWith("PDFs"))), ...(w.connections.heard(p.listing), {}), asked: copy(w.kept.agreed), home: offered(w.connections.duePanel()), card: offered(w.connections.page()), says: find(w.connections.page(), has("fact")).map(words).filter((one) => one.includes("PDF")) };

    // Its PDF couldn't be fetched: that is what is said, and not that there is nothing.
    w = await open({ listing: p.listing, asks: { [set10.id]: p.late } });
    w.coursework.open(set10.id);
    ({ detail } = await turnTo(w, "What it asks"));
    papers.late = asksTab(detail).quiet;
    out.papers = papers;
  }

  // ---- what its syllabus says of how a thing is taken, where its name leaves it in doubt (26 December 2026)
  w = await open({ listing: PLAY.taken });
  out.taken = {};
  for (const item of [...PLAY.taken.due.items, ...PLAY.taken.due.undated]) {
    w.coursework.open(item.id);
    ({ detail } = await page(w));
    const sorter = find(detail, has("cw-sort"))[0];
    out.taken[`${item.source} ${item.title}`] = { tabs: tabs(detail), says: said(detail, "cw-counted")[0] || "", quoted: find(find(detail, has("cw-counted")), (one) => one.tag === "q").map(words), sort: words(sorter), title: sorter.title, placed: said(detail, "cw-placed")[0] || "", drafted: w.coursework.canDraft(item, w.connections.told()) };
  }
  for (const label of ["To hand in", "Exams", "All"]) {
    ({ all } = await page(w));
    await w.press(all, label);
    ({ all } = await page(w));
    out[`taken ${label}`] = find(all, has("cw-title")).map(words);
  }

  // ---- what each thing is called, by its course's syllabus, and a syllabus that is a PDF (26 December 2026)
  {
    const L = PLAY.labels, made = {};
    const all = [...L.first.due.items, ...L.first.due.undated, ...L.first.due.rest];
    const idOf = (title) => all.find((one) => one.title === title).id;
    // The list with every group open: each group's name, count and share, and each row under it with the label it wears.
    const listed = async (win) => { const drawn = (await page(win)).all; let group = null; const got = [];
      for (const one of find(drawn, (node) => has("cw-group")(node) || has("cw-row")(node))) {
        if (has("cw-group")(one)) { group = { name: said(one, "cw-group-name")[0], count: said(one, "cw-group-n")[0], share: said(one, "cw-group-share")[0] || "", rows: [] }; got.push(group); }
        else group.rows.push([said(one, "cw-title")[0], find(one, (node) => has("due-tag")(node) && has("sort")(node)).map(words)[0] || ""]); }
      return got; };
    const head = async (win, title) => { win.coursework.open(idOf(title)); const { detail: at } = await page(win); const sorter = find(at, has("cw-sort"))[0];
      return { button: sorter ? words(sorter) : null, asks: sorter ? has("ask")(sorter) : null, title: sorter ? sorter.title : "", placed: said(at, "cw-placed")[0] || "", sorter }; };
    const opened = async (win, title) => { const at = await head(win, title); at.sorter.run(); const menu = win.rec.menus[win.rec.menus.length - 1]; return { menu, says: menu.map((one) => [one.label, one.hint || "", Boolean(one.on)]) }; };
    const pick = async (menu, label) => { await menu.find((one) => one.label === label).run(); await tick(); await tick(); };

    w = await open({ listing: L.first, sheets: L.sheets, pictures: L.pictures });
    made.list = await listed(w);
    made.home = find(w.connections.duePanel(), has("due-row")).map((row) => [words(find(row, has("due-title"))[0].kids[0]), find(row, (node) => has("due-tag")(node) && has("sort")(node)).map(words)[0] || ""]);
    { const { sorter: one, ...told } = await head(w, "Light board"); made.told = told; }
    { const { sorter: one, ...told } = await head(w, "Tongue twisters"); made.untold = told; }
    { const { sorter: one, ...told } = await head(w, "River walk test"); made.nolist = told; }
    // The menu of one the syllabus lists, and of one it doesn't; what Noir does with it is one press further in.
    made.menuTold = (await opened(w, "Light board")).says;
    { const { menu, says } = await opened(w, "Tongue twisters"); made.menu = says;
      await pick(menu, "How it is done"); made.how = w.rec.menus[w.rec.menus.length - 1].map((one) => one.label); }
    { const { says } = await opened(w, "River walk test"); made.menuNone = says.map((one) => one[0]); }
    // Put in a part: the app's side is told, and the user is asked once about the others its site keeps with it.
    { const { menu } = await opened(w, "Tongue twisters"); w.kept.next = { listing: L.one };
      await pick(menu, "Rehearsal journals");
      const asked = w.rec.dialogs[w.rec.dialogs.length - 1];
      made.put = { calls: copy(w.kept.parted), title: asked.title, says: words(asked.body[0]), actions: asked.actions.map((one) => one.label) };
      w.kept.next = { listing: L.every };
      await asked.actions[1].run(); await tick(); await tick();
      made.put.rest = copy(w.kept.parted[1]);
      made.after = await listed(w);
      const { sorter: one, ...told } = await head(w, "Tongue twisters"); made.theirs = told;
      made.menuTheirs = (await opened(w, "Tongue twisters")).says.map((each) => [each[0], each[2]]); }
    // Taken back; one with nothing kept beside it asks nothing more; one refused says why and asks nothing more.
    { const { menu } = await opened(w, "Tongue twisters"); w.kept.next = { listing: L.first }; const dialogs = w.rec.dialogs.length; await pick(menu, "Go by the syllabus again"); made.back = { call: copy(w.kept.parted[2]), dialogs: w.rec.dialogs.length - dialogs }; }
    { const win = await open({ listing: L.first, sheets: L.sheets }); const { menu } = await opened(win, "Light board"); await pick(menu, "Showcase"); made.alone = { calls: copy(win.kept.parted), dialogs: win.rec.dialogs.length };
      win.kept.next = { refuse: { ok: false, why: "That is not one of the parts.", listing: L.first } }; const { menu: again } = await opened(win, "Tongue twisters"); await pick(again, "Showcase");
      made.refused = { toast: win.rec.toasts.slice(-1), dialogs: win.rec.dialogs.length }; }
    { const win = await open({ listing: L.none, sheets: L.sheets }); const { sorter: one, ...told } = await head(win, "Tongue twisters"); made.ungraded = told; made.menuUngraded = (await opened(win, "Tongue twisters")).says.filter((each) => each[2]).map((each) => each[0]); made.listUngraded = (await listed(win)).map((each) => `${each.name} ${each.count}`);
      win.kept.next = { listing: L.none }; const { menu } = await opened(win, "Breathing"); await pick(menu, "Not part of the grade"); const asked = win.rec.dialogs[win.rec.dialogs.length - 1]; made.noneOfThem = { call: copy(win.kept.parted[0]), says: words(asked.body[0]), actions: asked.actions.map((each) => each.label) }; }
    { const win = await open({ listing: L.site, sheets: {} }); made.siteRows = (await listed(win)).flatMap((each) => each.rows); made.site = (await listed(win)).map((each) => `${each.name} ${each.count} ${each.share}`.trim()); }

    // Things the app's side says are listed nowhere, with no list beside them (a term that is over is drawn without one): still drawn.
    { const odd = copy(L.first); odd.due.parts = []; for (const item of [...odd.due.items, ...odd.due.undated, ...odd.due.rest]) { delete item.part; item.unlisted = true; }
      made.bare = (await listed(await open({ listing: odd, sheets: L.sheets }))).map((each) => each.name); }

    // The course's page: its syllabus as it looks, the first page and the rest on a press.
    const course = async (win, name) => { win.coursework.about({ source: "canvas", course: name }); await page(win); await tick(); return (await page(win)).detail; };
    const leaves = (at) => find(at, has("cw-syllabus")).map((one) => ({ file: words(find(one, has("cw-file"))[0]), pics: find(one, (node) => node.tag === "img").length, words: said(one, "site").join(" ").slice(0, 80), buttons: labels(one) }));
    w = await open({ listing: L.first, sheets: L.sheets, pictures: L.pictures });
    let at = await course(w, "CHEM 238");
    made.syllabus = { heads: said(at, "cw-head"), files: leaves(at), typed: find(at, (one) => has("site")(one) && !has("paper")(one)).length, asked: copy(w.kept.leafed), parts: said(at, "cw-gpart-name"), quiet: find(at, (one) => one.tag === "p" && has("part-quiet")(one)).map(words) };
    await w.press(find(at, has("cw-syllabus"))[0], "Open"); await w.press(find(at, has("cw-syllabus"))[0], "Open in Canvas");
    made.syllabus.opened = copy(w.kept.opened);
    await w.press(find(at, has("cw-syllabus"))[0], "Show all 2 pages");
    await page(w); await tick(); at = (await page(w)).detail;
    made.syllabus.all = leaves(at); made.syllabus.askedAll = copy(w.kept.leafed.slice(-1));
    await w.press(find(at, has("cw-syllabus"))[0], "Show less of it");
    made.syllabus.less = leaves((await page(w)).detail).map((one) => one.pics);
    // A course looked back at, of a term that is over: its own syllabus's pages are asked for by that term too.
    { const before = copy(L.first), key = "2025-fall"; before.due.terms = [...before.due.terms, { key, name: "Autumn 2025", current: false, past: true, count: 1 }]; before.due.standing.push({ source: "canvas", name: "Canvas", course: "CHEM 238", score: "88", grade: "B+", past: key, term: "Autumn 2025", final: true });
      before.due.rest = [...before.due.rest, { ...before.due.items[0], id: "canvas:old", title: "Old lab", course: "CHEM 238", past: key, rest: true, term: "Autumn 2025", part: { name: "Lab notebooks", by: "syllabus", weight: "15" } }, { ...before.due.items[0], id: "canvas:older", title: "Older lab", course: "CHEM 238", past: key, rest: true, term: "Autumn 2025", part: { name: "Labs", by: "site", weight: "" } }];
      const win = await open({ listing: before, sheets: L.sheets, pictures: L.pictures }); const placed = [];
      for (const id of ["canvas:old", "canvas:older"]) { win.coursework.open(id); placed.push(said((await page(win)).detail, "cw-placed")[0] || ""); }
      const { all } = await page(win); await find(all, has("cw-about"))[0].run(); await page(win); await tick(); await page(win); await tick(); made.lookedBack = { placed, asked: copy(win.kept.sheets.slice(-1)), leafed: copy(win.kept.leafed.slice(-1)) }; }
    made.typed = { files: leaves(await course(w, "THEA 130")), sites: said((await page(w)).detail, "site").length };
    made.noSyllabus = { files: leaves(await course(w, "GEOG 312")), quiet: find((await page(w)).detail, (one) => one.tag === "p" && has("part-quiet")(one)).map(words).filter((one) => /syllabus/.test(one)) };
    made.stands = {};
    for (const [name, sheet] of Object.entries(L.stands)) { const win = await open({ listing: L.first, sheets: { ...L.sheets, "CHEM 238": sheet } }); const shown = await course(win, "CHEM 238"); made.stands[name] = leaves(shown);
      if (name === "both" || name === "nothing") made[name] = { typed: find(shown, (one) => has("site")(one) && !has("paper")(one)).map(words), quiet: find(shown, (one) => one.tag === "p" && has("part-quiet")(one)).map(words).filter((one) => /no syllabus/.test(one)) }; }
    // An app's side that can't draw a page yet: its name, and the way to open it.
    { const win = await open({ listing: L.first, sheets: L.sheets }); delete win.window.pywebview.api.course_pictures; made.undrawn = leaves(await course(win, "CHEM 238")); }
    out.labels = made;
  }

  return out;
}

play().then((out) => process.stdout.write(JSON.stringify(out)), (error) => { process.stderr.write(String(error && error.stack || error)); process.exit(1); });
