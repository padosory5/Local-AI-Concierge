"use strict";

// Plays the workspace's data scripts (store.js, starter.js and reading.js) with no page,
// through a task that waits for a yes, a result reviewed, sent back, rewritten and
// approved, and prints what came of each as JSON for tests/test_workspace_review.py.
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const WEB = path.join(__dirname, "..", "concierge", "ui", "workspace", "web");
const SOURCES = ["store.js", "starter.js", "reading.js"].map((name) => new vm.Script(fs.readFileSync(path.join(WEB, name), "utf8"), { filename: name }));
const INTRO = "Have you ever stopped to wonder whether or not standing desks are actually really worth all of the considerable hype?";

async function open() {
  const kept = { briefs: [], answers: [], stops: [] };
  const api = {
    load: async () => ({ text: "", kept: true }), save: async () => true, samples: async () => "C:/Noir/samples",
    runtime: async () => ({ connected: true, why: "", model: "the built-in model" }),
    start: async (brief) => { kept.briefs.push(brief); return { ok: true, way: "" }; },
    answer: (run, yes) => { kept.answers.push([run, yes]); }, stop: (run) => { kept.stops.push(run); }, pick: async () => "",
  };
  const window = { noir: {}, pywebview: { api }, addEventListener() {} };
  const context = vm.createContext({ window, crypto: globalThis.crypto, setTimeout, clearTimeout, console });
  for (const script of SOURCES) script.runInContext(context);
  await window.noir.store.start();
  const { store, starter, reading } = window.noir;
  const run = () => kept.briefs[kept.briefs.length - 1].run;
  const hear = (type, more = {}) => store.heard({ type, run: run(), ...more });
  return { store, starter, reading, kept, run, hear };
}

const ASK = { text: "Search the web for this?", detail: "The task's words go to a search engine.", yes: "Search", no: "Cancel" };

async function main() {
  const out = {};

  // A task that waits for the user's yes: what it is said to be at each moment.
  const a = await open();
  const scout = a.starter.taskOf("scout");
  const who = a.starter.agentOf("scout");
  const now = () => ({ shown: a.store.taskState(scout), kept: scout.status, agent: a.store.agentStatus(who), needs: a.store.attention().filter((one) => one.id === scout.id).map((one) => ({ kind: one.kind, why: one.why, yes: one.approval && one.approval.yes, no: one.approval && one.approval.no, run: Boolean(one.run) })) });
  const asking = { before: now() };
  await a.starter.run("scout");
  asking.handedOver = now();
  a.hear("Approval", ASK);
  asking.asked = now();
  a.store.approve(scout.id);  // nothing to approve: it has produced nothing
  asking.approvedTooSoon = now();
  a.store.answerRun(a.run(), false);
  asking.saidNo = now();
  a.hear("Stopped");
  asking.stopped = now();
  await a.starter.run("scout");
  a.hear("Approval", ASK);
  a.store.answerRun(a.run(), true);
  asking.saidYes = now();
  a.hear("Started", { way: "web", model: "the built-in model" });
  a.hear("Queued", { text: "Waiting for the model: another task is using it" });
  asking.queued = now();
  a.hear("Step", { text: "Searching the web" });
  asking.working = now();
  a.hear("Finished", { text: "1. One review.\n2. Another.", sources: [{ path: "https://example.org/desks", quote: "Desk Review" }], material: [], seconds: 9.4, model: "the built-in model" });
  asking.finished = now();
  out.asking = asking;
  out.answers = a.kept.answers.map(([, yes]) => yes);
  out.webSources = a.reading.of(scout.id).sources;
  out.stats = a.store.stats();

  // A result reviewed, sent back, written again and approved: every version is kept.
  const b = await open();
  const task = b.starter.taskOf("writer");
  const view = () => {
    const v = b.reading.of(task.id);
    return v && { status: task.status, shown: v.state, number: v.shown.number, text: v.shown.artifact.text, state: v.shown.artifact.state, can: v.can, going: Boolean(v.going),
      versions: v.versions.map((one) => ({ number: one.number, text: one.artifact.text, state: one.artifact.state, latest: one.latest, asked: one.asked, sentBack: one.sentBack })),
      compare: v.compare.map((one) => ({ key: one.key, label: one.label, text: one.text })), material: v.material, words: v.words, way: v.way, steps: v.run ? v.run.steps.map((s) => s.text) : null };
  };
  const review = { none: view() };
  await b.starter.run("writer");
  b.hear("Started", { way: "text", model: "the built-in model" });
  b.hear("Step", { text: "Read the note Sample introduction" });
  b.hear("Step", { text: "Writing the answer" });
  b.hear("Finished", { text: "Are standing desks worth the hype?", answer: "Are standing desks worth the hype?", sources: [], material: [{ name: "Sample introduction", kind: "note", text: INTRO }], seconds: 5.2, model: "the built-in model" });
  review.first = view();
  review.emptyNote = await b.store.sendBack(task.id, "   ");
  review.sent = await b.store.sendBack(task.id, "Keep the word wonder.");
  // Since R1 (milestone 2) a version keeps the model's own words as `answer`, and that is what goes back with the note.
  review.brief = { note: b.kept.briefs[1].note, before: b.kept.briefs[1].before, before_why: b.kept.briefs[1].before_why };
  review.rewriting = view();
  b.hear("Started", { way: "text", model: "the built-in model" });
  b.hear("Finished", { text: "Ever wonder if standing desks are worth the hype?", answer: "Ever wonder if standing desks are worth the hype?", sources: [], material: [{ name: "Sample introduction", kind: "note", text: INTRO }], seconds: 1.1, model: "the built-in model" });
  review.second = view();
  const first = b.store.artifactsOf(task.id)[1].id;
  const old = b.reading.of(task.id, first);
  review.readingTheFirst = { number: old.shown.number, text: old.shown.artifact.text, can: old.can, sentBack: old.shown.sentBack };
  b.store.approve(task.id);
  review.approved = view();
  review.outputs = b.store.artifactsIn(task.space).map((one) => one.text);
  out.review = review;

  // Sent back, and the rewrite stopped: the version that was there is to review again.
  const c = await open();
  const again = c.starter.taskOf("writer");
  await c.starter.run("writer");
  c.hear("Finished", { text: "First.", sources: [], material: [], seconds: 1, model: "m" });
  await c.store.sendBack(again.id, "Longer.");
  const during = { status: again.status, state: c.store.artifactsOf(again.id)[0].state };
  c.hear("Stopped");
  out.stoppedRewrite = { during, status: again.status, versions: c.store.artifactsOf(again.id).map((one) => [one.text, one.state]), can: c.reading.of(again.id).can };

  // Reading: paragraphs and lists, bold, and what changed between two texts.
  const r = a.reading;
  out.blocks = r.blocks("A first line.\n\n1. One\n2. Two\n\n- dot\n* star\n\n## Heading\nLast <b>line</b>.");
  out.inline = r.inline("plain **bold** <i>not html</i>");
  out.slanted = ["*Example*: 5 * 3 * 2 = 30", "2*x*3 and *p = *q", "$x^*$ and $y^*$", "(*see page 4*)", "a* b*", "a*b* c", "**bold** and *both ways*.", "`*p*`"].map((one) => r.inline(one).map((piece) => (piece.slanted ? `<${piece.text}>` : piece.text)).join(""));
  out.stars = r.inline("***both*** and a***b***c").map((piece) => [piece.text, Boolean(piece.bold)]);
  // Code and tables, as they are handed in; a line between bars that is no table; and what of a draft a small place shows.
  out.drawn = { blocks: r.blocks("So:\n```py\n# the root\nd = (x**2 + y**2)**0.5\n```\n| t | $/h |\n|---|---|\n| 1 | a \\| b |\n\n|x - 3| < 2 and so |x|\nDone.").map((one) => [one.type, one.text || one.rows]),
    inline: r.inline("Use `x**2` and **that**, not x**2 + y**2."), lead: r.lead("```py\n# a note\nx = 1\n```\nThat is all.\n\n## Sources\nNone") };
  const d = r.diff("the quick brown fox jumps", "the slow brown fox leaps high");
  out.diff = { before: d.before, after: d.after, kept: d.kept, gone: d.gone, added: d.added };
  out.diffTooLong = r.diff(Array(r.MAX_DIFF_WORDS + 2).join("word "), "word");
  out.diffEmpty = r.diff("", "word");
  // A result saved before sources could be opened, and one from a folder.
  const scoutArt = a.store.artifactsOf(scout.id)[0];
  scoutArt.sources = [{ path: "Studies: a.txt", quote: "Sat less." }, { path: "Studies: b.txt, page 2", quote: "Stood more.", open: "C:/Studies/b.txt", excerpt: "Stood more. A lot." }];
  out.fileSources = a.reading.of(scout.id).sources;

  // A report from the web: its addresses are pieces of their own, its headings keep their
  // level, the small places show only the answer, and each source says whether its page was read.
  const report = ["Only 1 of the 2 pages could be opened, so this rests on that one page.", "", "- The desks help a little. (example.org)", "", "## Sources, and what each says", "",
    "### Desk Review", "example.org · published 1 December 2026 · read from the page", "- The desk helped a little.", "https://example.org/desks?a=1&b=2", "",
    "### Desks compared", "desks.example · no date: the page was not opened · not opened (the site refused): only the search result's own words", "“Ten desks compared.”", "https://desks.example/compared"].join(String.fromCharCode(10));
  out.report = { blocks: r.blocks(report).map((block) => [block.type, block.level || 0, block.text || block.items]), lead: r.lead(report),
    plain: r.lead("No heading here." + String.fromCharCode(10) + "Second line."), onlyHeading: r.lead("## Sources") };
  out.addresses = { alone: r.inline("https://example.org/desks?a=1&b=2"), inWords: r.inline("See (https://example.org/a_(b)), and **this**: http://x.example/y."),
    none: r.inline("example.org is a site, not an address; nor is ftp://old.example") };
  scoutArt.sources = [{ path: "https://example.org/desks", quote: "Desk Review", site: "example.org", read: true, date: "2026-12-01", dated: "published", note: "published 1 December 2026 · read from the page", excerpt: "The desk helped a little." },
    { path: "https://desks.example/compared", quote: "Desks compared", site: "desks.example", read: false, date: "", dated: "", note: "no date: the page was not opened · not opened (the site refused): only the search result's own words", excerpt: "Ten desks compared." }];
  out.readSources = a.reading.of(scout.id).sources;

  process.stdout.write(JSON.stringify(out));
}

main().catch((error) => { console.error(error); process.exit(1); });
