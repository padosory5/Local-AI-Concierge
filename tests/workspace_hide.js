"use strict";

// Plays hiding a course and showing it again in the window, for tests/test_hiding.py: from the course's own page, with what Home and the
// list say before and after. The page and its stand-ins are workspace_found.js's: every page script the window loads, app.js included. What
// the app's side answers is what the real Connections answered to the same presses, kept in the play.
const { PLAY, copy, words, find, has, buttons, open } = require("./workspace_found.js");

const labels = (node) => buttons(node).map(words).filter(Boolean);
const said = (node, cls) => find(node, has(cls)).map(words);
const RULE = { state: "found", answer: "", means: "", reading: false, was: "", fresh: true, read: PLAY.now, lines: ["Ask first."], from: ["its syllabus"], also: [], unread: [], mark: "m", place: "Canvas", link: "", of: "canvas" };

async function start(listing) {
  const w = await open(listing), api = w.store.api();
  w.calls = [];
  Object.assign(api, {
    course_whole: async (sources, name, past) => copy(PLAY.sheets[`${name}|${past}`] || { ok: false, why: "" }),
    hide_course: async (name, past, on) => {
      w.calls.push([name, past, on]);
      if (w.refuse) return { ok: false, why: w.refuse, listing: copy(w.kept.listing) };
      w.kept.listing = copy(PLAY.hides[`${name}|${past}|${on}`]);
      return { ok: true, listing: copy(w.kept.listing) };
    },
    ai_rules: async () => ({ practice: false, courses: ["BIO 201", "ENGL 110"].map((course) => ({ ...RULE, course, key: w.store.courseKey(course) })), things: {} }),
  });
  w.noir.rules.heard(await api.ai_rules());
  return w;
}

const list = (w) => { const at = find(w.content(), has("cw-list"))[0]; return { term: said(at, "cw-term")[0] || "", courses: find(at, has("cw-course-head")).map((one) => said(one, "cw-course")[0]), hidden: said(at, "cw-hidden"), away: said(at, "cw-away"), quiet: find(at, (one) => one.tag === "p").map(words) }; };
const page = (w) => find(w.content(), has("cw-course-page")).length > 0;
async function about(w, course) {
  const head = find(w.content(), has("cw-course-head")).find((one) => said(one, "cw-course")[0] === course);
  await w.press("About", head);
}
function home(w) {
  const content = w.content();
  return { rows: said(content, "due-row"), stands: said(content, "stand-row"), say: [said(content, "h-say")[0], said(content, "h-week")[0] || ""], needs: said(find(content, has("needs"))[0], "row-words"), rules: find(content, has("air-line")).map((one) => words(find(one, (each) => each.tag === "b")[0])) };
}

async function main() {
  const out = { past: PLAY.past, pastName: PLAY.pastName };
  let w = await start(PLAY.whole);
  // Work about one of its things, and work about nothing of a course's: both wait on Home until the course is hidden.
  const lab = PLAY.whole.due.items.find((one) => one.title === "Lab report 3"), space = w.store.createSpace({ name: "Notes" });
  w.store.createTask({ title: "Draft: Lab report 3", space: space.id, about: { id: lab.id, title: lab.title, course: lab.course, day: "" } });
  w.store.createTask({ title: "Tidy my notes", space: space.id });
  await w.go("home"); w.noir.app.render(); await w.settle();
  out.homeBefore = home(w); out.spacesBefore = w.noir.courses.missing().map((one) => one.name);
  // ---- from the course's own page
  await w.go("coursework"); await about(w, "BIO 201");
  out.page = labels(find(w.content(), has("cw-course-page"))[0]);
  let said_ = null;
  const todo = find(w.content(), has("cw-course-says")).map(words)[0].match(/(\d+) to do/);
  const asks = (yes) => { w.answer = yes; };
  w.rec.confirm = (spec) => { said_ = spec; return w.answer; };
  asks(false); await w.press("Hide this course");
  out.ask = { ...said_, todo: Number(todo[1]) }; out.no = { calls: copy(w.calls), page: page(w) };
  asks(true); w.rec.toasts.length = 0; await w.press("Hide this course");
  out.done = { calls: copy(w.calls), toasts: w.rec.toasts.slice(), page: page(w), ...list(w) };
  await w.go("home"); w.noir.app.render(); await w.settle();
  out.home = home(w); out.spaces = w.noir.courses.missing().map((one) => one.name);
  // ---- the way back
  await w.go("coursework");
  const fold = () => find(w.content(), has("cw-hidden"))[0];
  fold().run({}); await w.settle();
  out.opened = { away: list(w).away };
  await w.press("Grades"); out.opened.filtered = list(w).hidden.length; await w.press("All");
  await w.press("Show again"); out.back = { calls: copy(w.calls), ...list(w) };

  // ---- an old quarter's
  w = await start(PLAY.hides["BIO 201||false"]);
  let asked = 0; w.rec.confirm = () => { asked += 1; return true; };
  await w.go("coursework"); w.noir.coursework.toTerm(PLAY.past); await w.settle();
  await about(w, "CHEM 142"); w.kept.listing = copy(PLAY.whole);
  const hides = { ...PLAY.hides }; PLAY.hides[`CHEM 142|${PLAY.past}|true`] = alone(hides[`CHEM 142|${PLAY.past}|true`]); PLAY.hides[`CHEM 142|${PLAY.past}|false`] = PLAY.whole;
  await w.press("Hide this course");
  out.old = { asked, calls: copy(w.calls), ...list(w), is: [w.noir.connections.isAway("CHEM 142"), w.noir.connections.isAway("CHEM 142", PLAY.past)] };
  find(w.content(), has("cw-term"))[0].run({}); w.rec.menus.slice(-1)[0][0].run(); await w.settle(); out.old.now = { hidden: list(w).hidden };
  w.noir.coursework.toTerm(PLAY.past); await w.settle(); fold().run({}); await w.settle();
  if (!list(w).away.length) { fold().run({}); await w.settle(); }
  await w.press("Show again"); out.old.back = { calls: copy(w.calls), ...list(w) };

  // ---- all of them; a no; one known by its dates alone; and one thing to do
  w = await start(PLAY.all); await w.go("coursework"); { const { courses, quiet, hidden } = list(w); out.all = { courses, quiet, hidden }; }
  w = await start(PLAY.whole); w.refuse = "That course isn't listed any more."; await w.go("coursework"); await about(w, "ENGL 110"); w.rec.toasts.length = 0; await w.press("Hide this course"); out.refused = { toasts: w.rec.toasts.slice(), page: page(w) };
  w = await start(PLAY.whole); delete PLAY.sheets["ENGL 110|"]; await w.go("coursework"); await about(w, "ENGL 110"); await w.settle(); out.unread = labels(find(w.content(), has("cw-acts"))[0]);
  { const single = copy(PLAY.whole); let left = 1; single.due.items = single.due.items.filter((one) => one.course !== "ENGL 110" || (one.sort === "hand_in" && one.state === "not_handed_in" && left-- > 0)); single.due.rest = single.due.rest.filter((one) => one.course !== "ENGL 110"); single.due.undated = single.due.undated.filter((one) => one.course !== "ENGL 110");
    w = await start(single); w.rec.confirm = (spec) => { out.one = spec.text; return false; }; await w.go("coursework"); await about(w, "ENGL 110"); await w.press("Hide this course"); }
  process.stdout.write(JSON.stringify(out));
}

// With this quarter's course hidden in the kept answer too, the old quarter's own is what is looked at here.
function alone(listing) {
  const made = copy(listing);
  made.due.away = made.due.away.filter((one) => one.past);
  return made;
}

main().catch((error) => { process.stderr.write(String(error && error.stack || error)); process.exit(1); });
