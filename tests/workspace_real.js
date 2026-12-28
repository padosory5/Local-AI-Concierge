"use strict";

// Plays in the window what one real quarter showed (tests/test_real_courses.py): where a question about an assignment is answered from,
// what is said of how it is handed in, work its course calls optional, a thing with nothing at its place to draft from, and one piece of
// work two places date on two days. The page and its stand-ins are workspace_found.js's.
const { PLAY, copy, words, find, has, buttons, open } = require("./workspace_found.js");

const said = (node, cls) => find(node, has(cls)).map(words);
const labels = (node) => buttons(node).map(words).filter(Boolean);

async function main() {
  const out = {};
  // ---- a question about an assignment, with the course's lectures there to answer from too
  const start = async (asks, folder = true) => {
    const w = await open(PLAY.listing), item = w.noir.connections.told().due.items.find((one) => one.id === PLAY.lab), api = w.store.api();
    w.kept.fetched = 0;
    Object.assign(api, { thing_asks: async () => copy(asks), course_lectures: async () => ({ ok: true, places: [] }),
      fetch_material: async () => { w.kept.fetched += 1; return { ok: true, kind: "note", name: "Lab report 3 - instructions", text: "Hand in one PDF.", what: "Instructions", from: "Canvas", words: 4, minutes: 0 }; }, thing_material: async () => { w.kept.fetched += 1; return { ok: true, things: [{ key: "canvas", name: "Lab report 3 - instructions", text: "Hand in one PDF." }] }; } });
    w.noir.courses.make({ source: item.source, name: item.course }, "");
    const space = w.store.spaceFor(item.source, item.course), reader = w.store.members(space.id).find((one) => one.capabilities.includes("documents"));
    if (folder) { const kept = w.store.createResource({ space: space.id, name: "Lectures", kind: "folder", where: "C:/Lectures" }); w.store.grant(kept.id, reader.id); }
    w.noir.coursework.open(item.id); await w.go("coursework"); w.noir.app.render(); await w.settle();
    const box = () => find(w.content(), (one) => one.tag === "input" && /^Ask about/.test(one.placeholder))[0];
    const line = () => find(find(w.content(), has("cw-ask"))[0] || w.content(), (one) => one.tag === "p" && has("part-quiet")(one)).map(words).filter((one) => one.startsWith("Answers come from") || one.startsWith("There is nothing here"));
    const type = (text) => { box().value = text; box().listeners.input({}); return line()[0]; };
    const ask = async (text) => { type(text); await w.press("Ask"); const brief = w.kept.briefs.slice(-1)[0]; return { given: (brief.material || brief.resources || []).map((one) => one.kind), agent: brief.agent.name, fetched: w.kept.fetched }; };
    return { w, item, space, box, line, type, ask, chips: () => find(w.content(), has("cw-from")).flatMap((one) => labels(one)) };
  };
  let at = await start(PLAY.asks);
  out.first = { chips: at.chips(), line: at.line()[0], facts: said(at.w.content(), "site-facts") };
  out.typed = { taught: at.type("What is osmosis?"), work: at.type("What do I have to submit, and where?") };
  out.work = await at.ask("What do I have to submit, and where?");
  at.w.store.all("executions").forEach((run) => { run.ended = Date.now(); run.state = "done"; });
  out.taught = await at.ask("What is osmosis?");
  // The user's own choice stands over both, and what they added themselves comes first as it always did.
  at = await start(PLAY.asks); await at.w.press(at.chips()[1]); out.chosen = [at.type("What do I have to submit?")]; await at.w.press(at.chips()[0]); out.chosen.push(at.type("What is osmosis?"));
  at = await start(PLAY.asks); at.w.store.createResource({ space: at.space.id, name: "My notes", kind: "note", where: "Say what it asks.", about: at.w.store.aboutThing(at.item) }); at.w.noir.app.render(); await at.w.settle(); out.own = [at.line()[0], at.type("What is osmosis?")];
  // With no folder to read there is only the one way; and where its place says nothing of it, only the lectures.
  at = await start(PLAY.asks, false); out.alone = { chips: at.chips(), line: at.line()[0] };
  at = await start({ ...copy(PLAY.asks), intro: [], questions: [], after: [], papers: [], how: ["a file", "at another site"], points: "1" }); await at.w.press("What it asks").catch(() => {}); out.silent = { chips: at.chips(), line: at.type("What do I have to submit?"), facts: said(at.w.content(), "site-facts") };
  out.words = PLAY.questions.map((one) => at.w.noir.reading.ofTheWork(one));

  // ---- what a list says of the rest
  const w = await open(PLAY.marked);
  const row = (name) => find(w.content(), has("due-row")).find((one) => said(one, "due-title")[0].startsWith(name));
  const due = w.noir.due, now = Date.parse(PLAY.now), item = (name) => PLAY.marked.due.items.find((one) => one.title === name);
  out.home = { say: said(w.content(), "h-say")[0], optional: words(row("Essay draft")), bare: labels(row("Problem set 9")), whole: labels(row("Lab report 3")), twin: words(row("Lab report 3")) };
  out.counts = [due.groups([item("Essay draft")], now).todo, due.groups([{ ...item("Essay draft"), optional: false }], now).todo];
  const missed = { ...item("Lab report 3"), optional: true }; out.missed = [due.groups([missed], now).overdue.length, due.groups([{ ...missed, optional: false }], now).overdue.length, due.tag(missed, now).words, due.tag({ ...missed, state: "handed_in" }, now).words];
  // Lectures of a course that is over: no Space is spoken of, since none can be made for it.
  const x = await open(PLAY.followed); x.store.api().course_lectures = async () => ({ ok: true, places: [] });
  const told = x.noir.connections.told(), Node = Object.getPrototypeOf(x.content()).constructor;
  out.lectures = [false, true].map((past) => { const page = new Node("div", "", [x.noir.lectures.section({ name: PLAY.course, of: "canvas" }, told, Date.parse(PLAY.now), null, past)].flat(9).filter(Boolean)); return [words(page).includes("from Panopto."), words(page).includes("has no Space yet")]; });
  // Course files go with a draft from the day the last thing of its own kind was due: the last lab, and not yesterday's reading quiz.
  { const thing = (id, day, part, more = {}) => ({ id, title: id, course: "PHYS 151", sort: "hand_in", source: "canvas", due: day, day: true, ...(part ? { part: { name: part } } : {}), ...more });
    const all = [thing("Lab 1", "2026-11-05", "Labs"), thing("RQ 9", "2026-11-17", "Reading quizzes"), thing("Midterm 2", "2026-11-18", "Labs", { sort: "exam" }), thing("Lab of another", "2026-11-18", "Labs", { course: "BIO 201" })], told = (items) => ({ connections: [], due: { items, undated: [], rest: [], terms: [], standing: [], parts: [] } });
    const lab = thing("Lab 2", "2026-11-19", "Labs"), since = x.noir.coursework.sinceOf;
    out.since = [since(lab, told([...all, lab])), since(thing("Lab 2", "2026-11-19"), told([...all, lab])), since(thing("Essay", "2026-11-19", "Essays"), told(all))]; }
  console.log(JSON.stringify(out));
}

main().catch((trouble) => { console.error(trouble.stack || String(trouble)); process.exit(1); });
