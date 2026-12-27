"use strict";

// Plays a break between two terms and an assignment put away in the window, for tests/test_break_and_ignore.py: Home and the Assignments
// page while nothing is now, the way back to the term that is over, and Ignore on a row of Home and on the open thing. The page and its
// stand-ins are workspace_found.js's: every page script the window loads, app.js included, on listings the real Connections made.
const { PLAY, copy, words, find, has, buttons, open } = require("./workspace_found.js");

const labels = (node) => buttons(node).map(words).filter(Boolean);
const said = (node, cls) => find(node, has(cls)).map(words);

function home(w) {
  const content = w.content(), panel = find(content, has("due"))[0];
  return { say: said(content, "h-say")[0], week: said(content, "h-week")[0] || "", rows: find(panel, has("due-row")).map((row) => said(row, "due-title")[0]), badge: said(panel, "badge")[0] || "", empty: said(panel, "empty")[0] || "",
    hidden: said(panel, "due-hidden"), offers: said(panel, "due-offer").length, needs: said(content, "need").length, news: said(content, "news-what"), side: said(content, "home-stand")[0] || "", stands: said(content, "stand-row"), buttons: labels(panel), sideButtons: labels(find(content, has("home-side"))[0]) };
}

function work(w) {
  const content = w.content(), list = find(content, has("cw-list"))[0], detail = find(content, has("cw-detail"))[0];
  return { term: said(list, "cw-term")[0] || "", heads: said(list, "cw-term-head"), courses: said(list, "cw-course"), says: said(list, "cw-course-says"), groups: said(list, "cw-group"), rows: said(list, "cw-title"), quiet: find(list, (one) => one.tag === "p").map(words),
    open: words(find(detail, (one) => one.tag === "h2")[0] || ""), detail: find(detail, (one) => one.tag === "p").map(words), acts: labels(find(detail, has("cw-acts"))[0] || detail), on: find(detail, (one) => one.tag === "button" && has("on")(one)).map(words) };
}

async function main() {
  const out = {};
  // ---- a break: what comes next has one thing due before long
  let w = await open(PLAY.rest);
  out.rest = { home: home(w), count: words(w.noir.connections.dueCount()), spaces: w.noir.courses.list().map((one) => one.name) };
  await w.press("See your Autumn 2026 grades");
  out.rest.back = { route: w.noir.app.route(), ...work(w) };
  find(w.content(), has("cw-term"))[0].run({ stopPropagation() {}, target: null });
  const menu = w.rec.menus.slice(-1)[0];
  out.rest.menu = menu.map((one) => [one.label, one.hint || "", Boolean(one.on)]);
  menu[0].run(); await w.settle();
  out.rest.ahead = work(w);
  await w.go("home"); await w.press("1 thing is still due in the next 7 days"); out.rest.soon = { route: w.noir.app.route(), ...work(w) };
  // A grade posted in the break is said when it comes, once, and leads to its thing under the term that is over.
  { const next = copy(PLAY.rest), lab = next.due.rest.find((one) => one.title === "Lab report 2"); lab.posted = PLAY.now; await w.go("home"); w.rec.toasts.length = 0; w.noir.connections.heard(copy(next)); await w.settle(); w.noir.connections.heard(next); await w.settle();
    out.rest.grade = { toasts: w.rec.toasts.slice(), home: home(w).news }; find(w.content(), has("news-row"))[0].run({}); await w.settle(); out.rest.grade.opened = work(w); }
  { const x = await open(PLAY.rest), old = PLAY.rest.due.rest.find((one) => one.title === "Lab report 3"), at = x.store.createSpace({ name: "BIO 201" });
    x.store.createTask({ title: "Draft: Lab report 3", space: at.id, about: { id: old.id, title: old.title, course: old.course, day: "" } }); x.store.createTask({ title: "Tidy my notes", space: at.id });
    await x.go("home"); out.restTasks = said(find(x.content(), has("needs"))[0], "row-words"); }
  // A class that repeats, one hidden and one with nothing left, and a website's news: said while a term goes on, and not in a break.
  { const crowd = (listing) => Object.assign(copy(listing), { due: { ...copy(listing.due), repeats: [{ source: "canvas", name: "Canvas", course: "MATH 240", title: "Lecture", count: 5 }],
      hidden: [{ source: "canvas", name: "Canvas", course: "BIO 201", title: "Lecture", count: 3 }, { source: "canvas", name: "Canvas", course: "CHEM 142", title: "Lab", count: 0 }] } });
    for (const [name, listing] of [["crowded", crowd(PLAY.rest)], ["crowdedGoing", crowd(PLAY.now_on)]]) { if (name === "crowded") listing.due.terms = listing.due.terms.filter((term) => !term.past); const x = await open(listing); x.noir.sites.news = () => [x.noir.kit.el("div", "news-what", "A website's news")]; await x.go("home"); x.noir.app.render(); out[name] = home(x); } }
  // One of the term's own things was open when it ended: the page is not taken back to that term by it.
  { const x = await open(PLAY.before); const open_then = PLAY.before.due.items.find((one) => one.title === "Lab report 3"); x.noir.coursework.open(open_then.id); await x.go("coursework"); const was = work(x).open; await x.go("home"); x.noir.connections.heard(copy(PLAY.rest)); await x.settle(); await x.go("coursework"); out.rest.left = { was, ...work(x) }; }
  // With nothing told of what comes next, and nothing listed at all.
  w = await open(PLAY.bare); out.bare = { home: home(w) }; await w.go("coursework"); out.bare.work = work(w); await w.press("Look back at Autumn 2026"); out.bare.back = work(w);
  w = await open(PLAY.dated); out.dated = home(w).week;
  // What waits about a thing of the term that is over, or one put away, is no longer Home's to say; a question an agent asks is.
  w = await open(PLAY.now_on);
  const essay = PLAY.now_on.due.items.find((one) => one.title === "Essay draft");
  const space = w.store.createSpace({ name: "ENGL 110" });
  const task = w.store.createTask({ title: "Draft: Essay draft", space: space.id, about: { id: essay.id, title: essay.title, course: essay.course, day: "" } });
  const plain = w.store.createTask({ title: "Tidy my notes", space: space.id });
  await w.go("home"); out.tasks = { ids: [Boolean(task), Boolean(plain)], before: said(find(w.content(), has("needs"))[0], "row-words") };
  await w.noir.connections.ignore(essay, true); await w.settle(); out.tasks.after = said(find(w.content(), has("needs"))[0], "row-words");
  w.store.attention = () => [{ kind: "asking", type: "task", id: task.id, space: space.id, title: task.title, why: "Search the web?", run: "r", approval: { yes: "Search", no: "Don't" }, agent: "" }]; w.noir.app.render(); out.tasks.asked = said(find(w.content(), has("needs"))[0], "row-words");

  // ---- Ignore, from Home and from the thing itself
  w = await open(PLAY.now_on);
  out.home = home(w);
  const row = find(w.content(), has("due-row")).find((one) => said(one, "due-title")[0].startsWith("Lab report 3"));
  await w.press("Ignore", row); out.away = { home: home(w), toasts: w.rec.toasts.slice() };
  await w.go("coursework"); out.away.work = work(w);
  const fold = find(w.content(), has("cw-group")).find((one) => words(one).startsWith("Ignored")); fold.run({}); await w.settle();
  const line = find(w.content(), has("cw-row")).find((one) => words(one).startsWith("Lab report 3")); out.away.row = words(line); line.run({}); await w.settle(); out.away.open = work(w);
  await w.press("To hand in"); out.away.toHand = work(w).rows; await w.press("All");
  w.noir.coursework.open(PLAY.lab); await w.settle(); w.noir.app.render(); await w.press("Ignored"); out.taken = work(w);
  await w.go("home"); out.takenHome = home(w);
  w.kept.no = "It is not listed any more."; const other = find(w.content(), has("due-row"))[0]; await w.press("Ignore", other); out.no = w.rec.toasts.slice(-1)[0];
  const due = w.noir.due, thing = PLAY.now_on.due.items.find((one) => one.id === PLAY.lab), can = w.noir.connections.ignorable;
  out.can = { owed: can(thing), graded: can({ ...thing, graded: true }), handed: can({ ...thing, state: "handed_in" }), past: can({ ...thing, past: "2026-fall" }), event: can({ ...thing, sort: "event" }), away: can({ ...thing, state: "handed_in", ignored: true }) };
  out.fresh = [due.isNew({ ...thing, state: "", first: PLAY.now }, Date.parse(PLAY.now)), due.isNew({ ...thing, state: "", first: PLAY.now, ignored: true }, Date.parse(PLAY.now))];
  { const at = Date.parse(PLAY.now), owed = { ...thing, state: "missing" }, soon = { ...thing, state: "", due: new Date(at + 86400000).toISOString() };
    const between = { over: { key: "2026-fall", name: "Autumn 2026" }, next: { key: "2027-winter", name: "Winter 2027", begins: "2026-01-04T08:00:00Z" } };
    const x = await open(PLAY.now_on); x.noir.sites.alone = () => true; const said_ = () => x.noir.connections.week().text.includes("your courses' own websites"); const first = said_(); x.noir.connections.told().due.items.forEach((one) => { one.ignored = true; });
    out.sums = { counted: [due.groups([owed, { ...owed, ignored: true }], at).overdue.length, due.groups([owed], at).todo], began: due.lull(between, [], at).text, websites: [first, said_()],
      soon: due.lull(between, [soon, { ...soon, state: "handed_in" }, { ...soon, ignored: true }, { ...soon, sort: "event" }, { ...soon, due: new Date(at - 3600000).toISOString() }, { ...soon, due: new Date(at + 20 * 86400000).toISOString() }], at).soon }; }
  { const plain = copy(PLAY.now_on); plain.due.parts = []; plain.due.standing = []; const keep = plain.due.items.filter((one) => one.course === "BIO 201" && one.sort === "hand_in" && !one.graded && one.state !== "handed_in").slice(0, 2); for (const one of keep) ["part", "unlisted", "ungraded"].forEach((name) => delete one[name]);
    keep[0].ignored = true; if (keep.length < 2) keep.push({ ...copy(keep[0]), id: "canvas:other", title: "Another", ignored: false }); Object.assign(plain.due, { items: keep, undated: [], rest: [] }); const x = await open(plain); await x.go("coursework"); out.noParts = work(x).groups; }
  // Put away, and handed in after all: it stands with the rest of what is done.
  { const late = copy(PLAY.now_on), one = late.due.items.find((item) => item.id === PLAY.lab); one.ignored = true; one.state = "handed_in"; const x = await open(late); await x.go("coursework"); out.after = work(x).groups; }
  process.stdout.write(JSON.stringify(out));
}

main().catch((error) => { process.stderr.write(String(error && error.stack || error)); process.exit(1); });
