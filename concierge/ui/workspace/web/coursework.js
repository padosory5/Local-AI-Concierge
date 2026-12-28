// The Assignments page. Everything the connected places list, course by course: work to hand in, exams,
// and whatever else a course site lists, dated or not, each course with where the user stands in it where a
// place tells that. One of them is open at the right, laid out as the Ink still has it: its name large, two
// tabs under it (what it asks, with the course's lectures where a place hands those over; and its draft),
// and beside them the questions asked about it with their answers.
//
// Nothing here reads a date, decides what sort of thing something is, or knows a place or a course by
// name. What is listed is the app's side's listing (concierge/connections); what each thing is called is the
// part of the grade it is under on its course's own syllabus, which that side tells and the user can put right here. A question is a task like any other, answered by
// an agent of the course's Space from what that agent may read there, with the sentence it rests on.
window.noir = window.noir || {};
window.noir.coursework = (() => {
  const store = window.noir.store;
  const due = window.noir.due;
  const reading = window.noir.reading;
  const { el, button, icon, toast, dialog, menu, confirm, input, select } = window.noir.kit;
  const app = () => window.noir.app;
  const api = () => store.api();
  const places = () => window.noir.connections;
  const writing = () => window.noir.writing;
  const rules = () => window.noir.rules;  // what each course lets them use AI for
  const courses = () => window.noir.courses;
  const asking = () => window.noir.asking;
  const handing = () => window.noir.handing;  // handing a checked draft in, up to the press that is the user's
  const lectures = () => window.noir.lectures;  // a course's lectures, where a connected place hands them over
  const blocks = () => window.noir.blocks;
  const sites = () => window.noir.sites;  // the websites courses keep outside their course site

  const FILTERS = [["all", "All"], ["hand_in", "To hand in"], ["exam", "Exams"], ["grades", "Grades"]];
  const SHOWN = 6;  // the newest questions shown under one thing; the rest fold away
  let filter = "all";
  let sought = "";  // a thing asked for from elsewhere, until the page has been drawn with it: it may be of a term that is over
  let quarter = "";  // the term whose courses are listed: "" for the one that is now, else a past term's key
  let chosen = "";  // the thing open at the right, by its id
  let narrowed = false;  // a filter was just chosen: what it doesn't hold is no longer the thing open
  let picked = false;  // whether the user chose it (a press on its row, or a way in from elsewhere), so its course opens for it
  const folds = {};  // each course's fold where the user chose: true folded, false open
  let awayOpen = false;  // whether the courses the user hid are shown, at the end of the list
  const groupsOpen = {};  // each of a course's groups the user opened or closed, by "course:group"
  const typed = {};  // what is half written in each thing's box, so a redraw never empties it
  const sending = {};  // the things a question is on its way about
  const why = {};  // why the last question about a thing was not started
  const open = {};  // whether each thing's list shows every question
  const wayOf = {};  // which way each thing's next question is answered, where the user chose: from what was added, or from the folders
  const tabOn = {};  // which of a thing's tabs is open, where the user chose: "asks" or "draft"
  let busy = "";  // the thing whose instructions are being fetched or chosen
  const asked = {};  // what the app's side says each thing asks, by the thing's id: { key, told }. `told` is null while it is read, false when there is nothing
  const sheets = {};  // what the app's side read of each course, by its name: { mark, told }
  let course = null;  // the course whose page is open at the right, in place of a thing: { sources, of, name }
  let turned = 0;  // counted up when the user says how a thing is split, so what it asks is read again
  const shownHeld = {};  // whether a course's page lists the other place's scores that are not added, by the course's name

  const cap = (words) => (words ? words[0].toUpperCase() + words.slice(1) : "");
  const names = (all) => (all.length < 3 ? all.join(" and ") : `${all.slice(0, -1).join(", ")} and ${all[all.length - 1]}`);
  const count = (n, one, many) => `${n} ${n === 1 ? one : many}`;

  // ------------------------------------------------------------ what a thing asks, as its site shows it
  //
  // The app's side reads a page into blocks (concierge/connections/markup.py) and splits them into the page's own
  // questions (questions.py). Here they are only drawn: a paragraph, a heading, a list item behind the number the site
  // shows, a table, and inside each its runs (bold, a subscript, a formula, a link). Every piece is set as text: the
  // site's own HTML never reaches this window. What a page hides from the eye is not drawn where it stood; it is
  // shown apart, said to be hidden.

  const NUMBER = "\\d{1,2}(?:[.\\-–]\\d{1,3}){0,2}[a-z]?";
  const NAMED = new RegExp(`^\\s*(question|problem|exercise|task|prompt|part|q)\\s*\\.?\\s*#?\\s*(${NUMBER}|[IVX]{1,5}|[A-Z])\\b`, "i");
  const LEADS = new RegExp(`^\\(?(${NUMBER})\\)?[.):]?(?:\\s|$)`, "i");
  // Further on in a name, a number is its question's only where it is said to be one: "Reply to 2 classmates" is no question 2.
  const HOLDS = new RegExp(`(?:^\\s*#\\s*|\\b(?:question|problem|exercise|task|prompt|part|q|answer|number|no)\\b\\.?\\s*(?:to\\s+)?#?\\s*)(${NUMBER})\\b`, "i");
  const KIND = /^\s*(question|problem|exercise|task|prompt|part|q)(?![a-z])\s*\.?\s*#?\s*/i;
  const plain = (text) => String(text || "").replace(/–/g, "-").toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();

  function labelOf(part, labels = []) {
    // The label a drafted part answers to, as the app's side works it out (questions.label_of): "Question 2" and "2." are "2",
    // and one of the paper's own `labels` said whole is that one ("Problem 1-1" beside "Exercise 1-1").
    const text = String(part || "").split(/\s+/).filter(Boolean).join(" ").replace(/–/g, "-");
    const known = labels.find((label) => plain(text) === plain(label) || (!/^[a-z]{2,}/i.test(label) && plain(text) === plain(`Question ${label}`)));
    if (known) return known;
    const named = NAMED.exec(text);
    const value = named ? named[2] : ((LEADS.exec(text) || HOLDS.exec(text) || [])[1] || "");
    if (!value) return text.toUpperCase().slice(0, 24);
    return /^[a-z]+$/i.test(value) ? value.toUpperCase() : /^\d+$/.test(value) ? String(Number(value)) : value.toLowerCase();
  }

  function isUnder(part, label) {
    // Whether a drafted part is a piece of one question, "1a" and "1 (b)" of "1" (questions.is_under).
    let [text, name] = [part, label].map((one) => String(one || "").split(/\s+/).filter(Boolean).join(" ").replace(/–/g, "-").toLowerCase());
    const [said, kind] = [KIND.exec(text), KIND.exec(name)];
    if (said && kind && said[1] !== kind[1]) return false;
    [text, name] = [text.replace(KIND, ""), name.replace(KIND, "")];
    return Boolean(name) && new RegExp(`^${name.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}(?:(?:[a-z]|[ivx]{2,4})|[.\\s]*\\((?:[a-z]|[ivx]{2,4})\\)|\\.(?:[a-z]|[ivx]{2,4})|[,.\\s]+part\\s+\\(?(?:[a-z]|[ivx]{2,4})\\)?)(?![a-z0-9])`).test(text);
  }

  // The parts that answer one question, taken out of those still left: the one of its own label, and its pieces, in the order they were written.
  function takeFor(label, left, labels) {
    const own = left.findIndex(({ part }) => labelOf(part.part, labels) === label);
    const hits = left.filter(({ part }, at) => at === own || (isUnder(part.part, label) && (labelOf(part.part, labels) === label || !labels.includes(labelOf(part.part, labels)))));
    for (const one of hits) left.splice(left.indexOf(one), 1);
    return hits;
  }

  function formula(written, block = false) {
    // A formula as its site wrote it, drawn by the maths library shipped beside the page (nothing is fetched). The library takes
    // the formula's own notation and is told to trust nothing in it; one it can't draw, or a page with no library, shows the
    // notation as written.
    const node = el("span", "site-math", written);
    const maths = globalThis.katex;
    if (!maths) return node;
    try { maths.render(written, node, { displayMode: block, throwOnError: true, trust: false, strict: "ignore", maxSize: 20, maxExpand: 200 }); node.className = "site-math drawn"; } catch (error) { node.textContent = written; }
    return node;
  }

  function piece(run) {
    if (run.t === "\n") return el("br", "");
    if (run.math) return formula(run.t);
    if (run.img) return el("span", "site-img", `[picture: ${run.t}]`);
    let node = run.code ? el("code", "", run.t) : run.t;
    if (run.sub) node = el("sub", "", node);
    if (run.sup) node = el("sup", "", node);
    if (run.b) node = el("b", "", node);
    if (run.i) node = el("i", "", node);
    if (run.u) node = el("u", "", node);
    if (run.s) node = el("s", "", node);  // crossed out where it stands: shown so, and read by nobody as if it stood
    return run.href ? button("address", node, () => api().open_link(run.href), "Open in your browser") : node;
  }

  const pieces = (runs) => (runs || []).filter((run) => !run.hidden).map(piece);

  // ------------------------------------------------------------ a PDF's own look
  //
  // A piece of a PDF comes as one block that names its picture ("0/q2"): the question cut out of the page it stands on, as
  // the app's side drew it, formulas, circuits, tables and all. The pictures are asked for once, all that are being drawn
  // together, and kept while this thing is looked at. Its words go with it, for reading aloud, and stand in its place
  // where there is no picture.

  let paperOf = null;  // what is being drawn: {key, ask: how its pieces are asked for}, or nothing where it has no paper
  const drawn = {};    // by that key: `got`, each piece by its name (its node; null while it is asked for; false where there is none), and `want`
  const pagesOpen = {};  // the papers whose every page the user asked to see, by the thing and the paper

  function piecesOf(at) {
    if (!drawn[at.key]) {
      for (const key of Object.keys(drawn).slice(0, -5)) delete drawn[key];
      drawn[at.key] = { got: {}, want: [] };
    }
    return drawn[at.key];
  }

  async function fetchPieces(at, held) {
    const which = held.want.splice(0);
    let pics = {};
    try { pics = ((await at.ask(which)) || {}).pics || {}; } catch (error) { /* drawn as words */ }
    for (const name of which) held.got[name] = (pics[name] || []).length ? pics[name] : false;
    app().render();
  }

  function paperPiece(block) {
    const words = (block.runs || []).map((run) => run.t).join("\n");
    const instead = () => (words ? el("div", "site-words", ...words.split(/\n+/).map((line) => el("p", "site-p", line))) : el("p", "part-quiet", "This page of the PDF can't be shown here. Open the file to see it."));
    if (!paperOf) return instead();
    const held = piecesOf(paperOf);
    if (!(block.pic in held.got)) {
      held.got[block.pic] = null;
      held.want.push(block.pic);
      const at = paperOf;
      if (held.want.length === 1) Promise.resolve().then(() => fetchPieces(at, held));
    }
    const got = held.got[block.pic];
    if (got === false) return instead();
    if (got === null) return el("div", "site-paper wait", el("p", "part-quiet", "Drawing it…"));
    if (Array.isArray(got)) {
      // Built once and used again at every redraw, so a picture never blinks.
      held.got[block.pic] = el("div", "site-paper", ...got.map((one, nth) => {
        const node = el("img", "");
        Object.assign(node, { src: one.src, alt: nth ? "The rest of it, on the PDF's next page" : words || "A page of the PDF", width: Math.round(one.width * 1.3), draggable: false });
        return node;
      }));
    }
    return held.got[block.pic];
  }

  function siteBlock(block) {
    if (block.kind === "paper") return paperPiece(block);
    if (block.kind === "table") return el("table", "site-table", ...(block.rows || []).map((row) => el("tr", "", ...row.map((cell) => el("td", "", ...pieces(cell))))));
    const depth = Math.min(4, Math.max(0, Number(block.level) || 0));
    if (block.kind === "li") return el("div", `site-li d${depth}`, el("span", "site-n", block.n ? `${block.n}.` : "•"), el("span", "site-words", ...pieces(block.runs)));
    if (block.kind === "h") return el("div", `site-h d${depth}`, ...pieces(block.runs));
    if (block.kind === "pre") return el("pre", "site-pre", ...pieces(block.runs));
    return el(block.kind === "quote" ? "blockquote" : "p", `site-p d${depth}`, ...pieces(block.runs));
  }

  const site = (all) => (all || []).map(siteBlock);
  // One question as its site shows it: its own number, then its words. A question cut out of a PDF has its number in the picture.
  const onPaper = (one) => (one.blocks || []).some((block) => block.kind === "paper");
  const questionRow = (one) => el("div", "cw-q", one.label && !onPaper(one) ? el("span", "cw-qn", /^\d/.test(one.label) || one.label.length === 1 ? `${one.label}.` : one.label) : null, el("div", "cw-qb", ...site(one.blocks)));

  function addedFor(space, item) {
    // What the user added for a thing, for the app's side to read for its questions: a note's words, a file by its place.
    return space ? store.materialOf(space.id, item).filter((one) => one.kind !== "folder").map((one) => (one.kind === "note" ? { name: one.name, text: one.where } : { name: one.name, path: one.where })) : [];
  }

  function asksOf(item, space, told) {
    // What this thing asks, question by question: from its place where that read it whole, else from what was added for
    // it here. Asked of the app's side, which reads what is on this computer and asks no place anything. What was shown
    // stays until the new answer is in, so the page never blinks.
    if (!store.inApp() || !api().thing_asks) return null;
    const ids = [item.id, ...(item.merged || [])];
    const added = addedFor(space, item);
    const read = [...(told.connections || []).map((one) => [one.state.checked, one.state.helper ? one.state.helper.mark : one.state.own ? one.state.own.mark : ""]), ...((told.sites || {}).sites || []).map((one) => [one.key, one.state, one.pages, one.checked])];
    const key = JSON.stringify([ids, added.map((one) => [one.name, (one.text || one.path || "").length]), read, turned]);
    const kept = asked[item.id];
    if (kept && kept.key === key) return kept.told;
    asked[item.id] = { key, told: kept ? kept.told : null };
    Promise.resolve(api().thing_asks({ ids, added })).then((got) => {
      if (!asked[item.id] || asked[item.id].key !== key) return;
      asked[item.id].told = got && got.ok ? got : false;
      app().render();
      handing().read(item);
    }).catch(() => {});
    return asked[item.id].told;
  }

  const readOf = (item) => (asked[item.id] && asked[item.id].told) || null;  // what was read of a thing, where it was asked for already

  async function splitAs(item, whole) {
    await api().split_thing([item.id, ...(item.merged || [])], whole);
    turned += 1;
    app().render();
  }

  async function again(item, read, file) {
    const done = await api().fetch_file_again(read.id, file.course, file.file);
    toast(done && done.ok ? "Asked for it again. It shows here once it is fetched." : (done && done.why) || "That couldn't be asked.");
    turned += 1;
    app().render();
  }

  function fileRow(item, read, file) {
    // A file the instructions link to, and how it stands: read, on its way through the browser, or why it couldn't be.
    const says = { read: `read, ${count(file.words || 0, "word", "words")}`, waiting: "being fetched", unreadable: "fetched, but it has no words Noir can read (a scan, or pictures)",
      pictured: `a scan of ${count(file.pages || 0, "page", "pages")}: shown here, and it has no words Noir's own code can read`,
      failed: `couldn't be fetched: ${file.why || "the site didn't hand it over"}` }[file.state] || "";
    // Every page of a PDF, as it looks, on the user's press; its questions are shown by themselves already where it has them.
    const key = `${item.id} ${file.pic || ""}`;
    const all = file.pic && !(read.from === file.name && read.found) && body(read).every((block) => block.pic !== file.pic);
    const row = el("div", "cw-file", icon("file", 14), el("span", "cw-file-name", file.name), el("span", `block-meta${file.state === "failed" ? " bad" : ""}`, [file.from ? `on ${file.from}` : "", says].filter(Boolean).join(", ")),
      all ? button("btn small", pagesOpen[key] ? "Hide its pages" : "Show its pages", () => { pagesOpen[key] = !pagesOpen[key]; app().render(); }) : null,
      file.path && store.inApp() ? button("btn small", "Open", () => api().open_file(file.path), "Open the fetched file in its own program") : null,
      file.state === "failed" ? button("btn small", "Try again", () => again(item, read, file), "Have Noir fetch it once more") : null,
      file.href ? button("btn small", `Open in ${read.place}`, () => api().open_link(file.href), "Open it where it is, in your browser") : null);
    return all && pagesOpen[key] ? el("div", "cw-pages", row, el("div", "site paper", paperPiece({ kind: "paper", pic: file.pic, runs: [] }), file.more ? el("p", "part-quiet", `and ${count(file.more, "more page", "more pages")}, not shown here`) : null)) : row;
  }

  // Everything that was read of what a thing asks, in the order it stands.
  const body = (read) => [...(read.intro || []), ...(read.questions || []).flatMap((one) => one.blocks || []), ...(read.after || [])];

  function asksPart(item, read) {
    // What its place read of it, as the site shows it: what it is worth and how it is handed in, what Noir can't read of
    // it, the instructions with the page's own numbering, and the files they link to.
    if (!read || !read.place) return [];
    const at = read.how.filter((one) => /^(?:at|on) /.test(one)), as = read.how.filter((one) => !at.includes(one));
    const facts = [read.points ? `${read.points} ${read.points === "1" ? "point" : "points"}` : "", read.how.length ? `handed in ${[as.length ? `as ${names(as)}` : "", ...at].filter(Boolean).join(", or ")}` : read.nothing_owed ? "nothing to hand in" : "",
      read.group && read.group.name && !item.part ? `${read.group.name}${read.group.weight ? `, ${read.group.weight}% of the grade${read.group.by === "syllabus" ? " by the syllabus" : ""}` : ""}` : "", read.worth, read.attempts ? count(read.attempts, "attempt", "attempts") : ""].filter(Boolean);
    const hidden = read.hidden.length ? el("div", "site-hidden", el("b", "", "What it asks holds words it shows to nobody."),
      el("p", "", "Words hidden like this are often put there for an AI to trip over. Noir leaves them out of what it drafts from, and shows them to you:"),
      ...read.hidden.map((line) => el("p", "site-hid", `“${line}”`))) : null;
    const shown = [...site(read.intro), ...read.questions.flatMap((one) => (one.label ? [questionRow(one)] : site(one.blocks))), ...site(read.after)];
    const paper = body(read).some((block) => block.kind === "paper");
    const turn = read.found || read.whole ? button("btn-link", read.whole ? "Split it by its own numbering" : "These aren't separate questions", () => splitAs(item, !read.whole),
      read.whole ? "Go by the page's numbering again" : "Show it as one thing, with one answer") : null;
    return [facts.length ? el("p", "site-facts", facts.join(" · ")) : null, hidden, ...read.cant.map((line) => el("p", "part-quiet site-cant", line)),
      shown.length ? el("div", `site${paper ? " paper" : ""}`, ...shown) : read.late ? null : el("p", "part-quiet", `${read.place} has no instructions for this one: only its name and date.`),
      read.late ? el("p", "part-quiet bad", read.late) : null,
      read.brings ? sites().from(item, read) : read.from_place ? el("p", "part-quiet", `${read.found ? "The questions are" : "This is"} from ${read.from}, which your instructor attached on ${read.from_place}.`)
        : read.from && read.from !== "page" ? el("p", "part-quiet", `The questions are from ${read.from}, which its instructions link to.`) : null,
      sites().beside(read),
      ...read.files.map((file) => fileRow(item, read, file)),
      read.late && !shown.length ? null : el("p", "part-quiet site-read", `As ${read.place} shows it${read.read ? `, read ${due.at(read.read, Date.now())}` : ""}.`, turn ? " " : null, turn)];
  }

  function things(told) {
    // What a course site lists that is no class meeting, of one term: the one that is now, or a past one the user chose.
    // Of the term that is now: what is on the list of what is due, what has no date, and the rest of each course's work
    // (`rest`: what was due longer ago than that list goes back). Until 23 December 2026 only the first two were here, so
    // a course showed two weeks of its work; and the things of terms long over stood among them.
    const rest = told.due.rest || [];
    if (quarter) return rest.filter((item) => item.past === quarter);
    return [...(told.due.items || []).filter((item) => !due.isEvent(item) && !item.hidden), ...(told.due.undated || []), ...rest.filter((item) => !item.past)];
  }

  // What the user put away, while there is still something to say of it: once it is handed in or graded, it stands with the rest.
  const putAway = (item) => Boolean(item.ignored) && !item.graded && !due.settled(item);
  // "To hand in" is what is still to hand in: with a whole term's work listed, work handed in weeks ago is not that.
  const shows = (item) => filter === "all" || (filter === "grades" ? Boolean(item.graded) : !putAway(item) && (filter === "hand_in" ? item.sort === "hand_in" && !due.settled(item) && !item.graded && !item.past : item.sort === filter));

  // ------------------------------------------------------------ a course's things, by what they are to the user
  //
  // The user, 24 December 2026, with three courses of eighty to a hundred and twenty rows each: "the assignments on the
  // side tab is too long make it so that it can be folded", and "its kind of confusing to see right now". What makes a
  // long list easy to read, as it is built here: things are grouped by what they are to the user (to do, done) and not
  // run together by date; only what needs doing is open, and the rest is one line with a count that opens on a press;
  // a row is one line with one thing at its right (when it is due, or its score); what a group's name already says is
  // not said again on each of its rows; and the colour of what needs the user is only on what is overdue.

  //
  // What is done stood under "Done" until 26 December 2026. The user: "if Noir understand that this assignment is one of
  // these assignments on syllabus it organizes into that listed categoray on the syllabus". So what needs doing, or was never
  // handed in, still comes first, and everything else stands under the part of the grade it is, in the syllabus's own order.
  // A course with no such list keeps the two plain groups.

  // "Unsaid" is work whose date passed at a place that can't tell whether it was handed in, and that nobody ticked: it stood under
  // "Done" (review, 26 December 2026), which nobody had said of it.
  const FIRST = [["todo", "To do"], ["late", "Not handed in"], ["unsaid", "Date passed, not ticked"]];
  const PLAIN = [["done", "Done"], ["loose", "No date"]];
  const AWAY = ["ignored", "Ignored"];  // last of all, and folded: what the user said to leave alone (27 December 2026)
  const UNLISTED = "Not on the syllabus";
  const listOf = (told, name) => (told.due.parts || []).find((one) => store.courseKey(one.course) === store.courseKey(name)) || null;  // the parts of a course's grade
  function groupsFor(items, list) {
    // Each group a course's things may stand under: [its key, its name, its share of the grade].
    if (!list && !items.some((item) => item.part || item.unlisted || item.ungraded)) return [...FIRST, ...PLAIN, AWAY];
    const parts = list ? list.parts : [];
    const own = [...new Set(items.filter((item) => item.part && !parts.some((one) => one.label === item.part.name)).map((item) => item.part.name))];  // one the user chose earlier that the list no longer has
    return [...FIRST, ...parts.map((one) => [`part:${one.label}`, one.label, one.weight]), ...own.map((name) => [`part:${name}`, name]),
      ["unlisted", list && list.by === "site" ? "In no part" : UNLISTED], ["ungraded", "Not part of the grade"], ...(list ? [] : PLAIN), AWAY];
  }
  const overOf = (stand) => Boolean(stand && (stand.final || stand.past));  // a course whose final grade is in has nothing left to do

  function groupOf(item, now, over) {
    const part = item.part ? `part:${item.part.name}` : item.unlisted ? "unlisted" : item.ungraded ? "ungraded" : "";
    if (putAway(item)) return "ignored";
    if (item.graded || due.settled(item)) return part || "done";
    if (!item.due) return part || "loose";
    if (due.passed(item, now) && !due.owed(item)) return !item.past && item.sort === "hand_in" && !item.state ? "unsaid" : part || "done";  // its day passed with nothing owed: an exam that was sat
    // Still owed. It is to do while its course runs and it is on the list of what is due; older than that, or of a course that is over, it is only said.
    return over || item.rest || item.past ? "late" : "todo";
  }

  function ordered(items, now) {
    // What is overdue first, since that is what was forgotten; then what is still to come, the soonest at the top; then
    // what has passed, the newest first; then what has no date.
    const late = items.filter((item) => overdue(item, now));
    const ahead = items.filter((item) => item.due && !due.passed(item, now));
    const behind = items.filter((item) => item.due && due.passed(item, now) && !overdue(item, now)).reverse();
    return [...late, ...ahead, ...behind, ...items.filter((item) => !item.due)];
  }

  // When it is, in a few words: "Due today at 23:59", "On Thursday at 14:00" for an exam, "Was due Thu 23:59", "No date".
  const whenLine = (item, now) => (!item.due ? "No date" : due.passed(item, now) ? cap(due.when(item, now)) : due.isSat(item) ? cap(due.phrase(item, now)) : `Due ${due.phrase(item, now)}`);
  // Overdue is what the list of what is due calls so: a thing that left that list weeks ago (`rest`) is said as it stands, and not as what needs the user now.
  const overdue = (item, now) => !item.rest && Boolean(item.due) && due.owed(item) && due.passed(item, now);
  const freshGrade = (item, now) => (!item.past || item.past === ((places().gap() || { over: {} }).over.key)) && due.grades([item], [], now).length > 0;  // nothing of a term that is over is news, but the last grades of one that has just ended

  function stood(item, now) {
    // Where it stands, apart from when it is: the place's own word for it, and a grade once one is posted.
    // A grade says more than "handed in" does, and an exam is never handed in: with a grade posted, that is what is said.
    const mark = item.due ? due.tag(item, now) : item.state && item.state !== "not_handed_in" ? due.tag({ ...item, due: new Date(now).toISOString() }, now) : null;
    const graded = item.graded ? `Grade posted${freshGrade(item, now) ? ` ${due.seen(item.posted, now)}` : ""}` : "";
    // Only "handed in" gives way to it: a grade on work that is missing still says missing.
    return [mark && !(item.graded && mark.key === "ok") ? mark.words : "", graded].filter(Boolean).join(" · ");
  }

  // Where it stands, as the open thing's head says it: when it is, then the rest.
  const standing = (item, now) => [whenLine(item, now), stood(item, now)].filter(Boolean).join(" · ");

  function shortWhen(item, now) {
    // When it is, short, for the list: "Today 23:59", "Thu 09:00"; for what has passed its date, which no coming weekday can be taken for.
    if (!item.due) return "";
    if (due.passed(item, now)) return due.dated(item).split(",")[0];
    const said = due.when(item, now);
    return /^\d/.test(said) ? `Today ${said}` : cap(said);
  }

  function show(which) {
    // Asked for from elsewhere: the list opens on that filter.
    if (FILTERS.some(([key]) => key === which)) { filter = which; narrowed = true; }
  }

  function openThing(id) {
    // Asked for from elsewhere (a row on Home, a line of what is new): that thing is the one open, whatever the filter was.
    chosen = sought = String(id || "");
    picked = true;
    filter = "all";
    quarter = "";
    course = null;
  }

  // ------------------------------------------------------------ which term

  const pastTerms = (told) => (told.due.terms || []).filter((term) => term.past);
  // The term whose courses are listed unless another is chosen: the one that is now; between two terms the one to come.
  const nowTerm = (told) => (told.due.terms || []).find((term) => term.current) || (places().gap() ? places().gap().next : null);

  function toTerm(key) {
    // Asked for from Home between two terms: the courses of the one that is over.
    quarter = key;
    chosen = "";
    course = null;
    filter = "all";
    app().go("coursework");
    app().render();
  }

  function termChoice(told) {
    // Only where a place lists courses of a term that is over: this term's by default, the others by name.
    const past = pastTerms(told);
    if (!past.length) return null;
    const current = nowTerm(told), between = places().gap();
    const on = quarter ? past.find((term) => term.key === quarter) : current;
    const here = between ? "Between terms" : "This term";
    const node = button("cw-term", [el("span", "", on ? on.name : here), icon("down", 12)], () => menu(node, [
      { label: current ? current.name : here, hint: !between ? "now" : current ? "coming up" : "", on: !quarter, run: () => { quarter = ""; chosen = ""; course = null; app().render(); } },
      { label: "-" },
      ...past.map((term) => ({ label: term.name, on: quarter === term.key, run: () => { quarter = term.key; chosen = ""; course = null; filter = filter === "hand_in" ? "all" : filter; app().render(); } })),
    ]), "Choose which term's courses are listed");
    return node;
  }

  // ------------------------------------------------------------ the list

  // What Noir has made of a thing, in one word: the row is one line, and a longer one cut the number off its name ("Problem set...").
  const SHORTLY = { "Being drafted": "Drafting", "Draft ready": "Draft", "Draft checked": "Checked" };

  function listRow(item, now, group, unlisted = "") {
    // One line: its name, what Noir has made of it, and one thing at the right: its score once a place shows one, else when it
    // is. Of what is to do, the part of the grade it is under stands small beneath: beside the name, it cut the name short. What
    // its group already says (a part of the grade, "Not handed in") is not said again; the whole of where it stands is in its
    // tooltip and at the head of the thing open.
    const made = places().noirWord(item);
    const late = group === "todo" && overdue(item, now);
    const fresh = freshGrade(item, now);
    // A day more than a week off is its date alone: with the hour beside it, a name was cut to "Introducti…" to make room.
    const when = shortWhen(item, now).split(",")[0];
    const right = item.graded && item.score ? el("span", "cw-score", item.score)
      : el("span", `cw-when${late ? " need" : ""}`, ["todo", "late", "unsaid", "loose", "ignored"].includes(group) ? when : item.graded ? "Graded" : stood(item, now) || when);
    // One its syllabus doesn't list says so there, so it is seen which ones wait for the user to say what they are.
    const tag = ["todo", "late", "unsaid", "done", "loose", "ignored"].includes(group) ? due.tagOf(item) || (item.unlisted ? unlisted : "") : "";
    const node = button(`cw-row${item.id === chosen && !course ? " on" : ""}${late ? " need" : ""}`, [
      el("span", "cw-name", el("span", "cw-title", item.title),
        made ? el("span", `cw-made${made === "Draft ready" ? " ready" : ""}`, SHORTLY[made] || made) : null, fresh ? el("span", "cw-new", "New") : null, right),
      tag ? el("span", `due-tag sort${item.unlisted ? " none" : ""}`, tag) : null,
    ], () => { chosen = item.id; picked = true; course = null; app().render(); }, standing(item, now));
    node.setAttribute("aria-pressed", String(item.id === chosen && !course));
    return node;
  }

  const fold = (cls, open, inside, run, hint) => {
    // A line that opens and shuts what is under it, saying which it is to a screen reader as to the eye.
    const node = button(`cw-fold ${cls}`, [icon(open ? "down" : "right", 12), ...inside], run, hint);
    node.setAttribute("aria-expanded", String(open));
    return node;
  };

  function courseBlock(group, told, now) {
    // One course: its name and where the user stands in it, one line on what there is to do, and under it, when open,
    // its things by what they are to the user. To do is open; the rest are a line each with a count.
    // What was folded is kept for each filter by itself: a filter is another view of the list, and a course put away under
    // one is not thereby put away under the next.
    const key = `${quarter}|${filter}|${store.courseKey(group.name)}`;
    const stand = group.stand || (told.due.standing || []).find((one) => store.courseKey(one.course) === store.courseKey(group.name) && (one.past || "") === quarter) || null;
    const over = overOf(stand) || Boolean(quarter);
    // In a term that is over every course is finished and nearly every number a final one: said once on the course's own line, in
    // words, and not as a tag beside each number as well.
    const last = Boolean(quarter && stand) && places().standWord(stand) === "final";
    const kinds = groupsFor(group.items, quarter ? null : listOf(told, group.name));
    const by = new Map(kinds.map(([name]) => [name, []]));
    for (const item of ordered(group.items, now)) by.get(groupOf(item, now, over)).push(item);
    // The course's one line is about the course, whatever filter is on: under "Grades" it said "Nothing to do" of a course
    // with three things to do, since only its graded things were being looked at.
    const every = group.all && group.all.length ? group.all : group.items;
    const todo = ordered(every, now).filter((item) => groupOf(item, now, over) === "todo"), late = todo.filter((item) => overdue(item, now)), next = todo.find((item) => !overdue(item, now));
    const news = every.filter((item) => freshGrade(item, now)).length;
    // Weeks after its date a thing left the list of what is due, and a course that still lacked it said "Nothing to do".
    const among = (name) => (over ? 0 : every.filter((item) => groupOf(item, now, over) === name).length), lacks = among("late"), unsaid = among("unsaid");
    const holds = picked && !course && group.items.some((item) => item.id === chosen);
    // Open where there is something to do, or the thing the user chose is in it, or it is the only course listed; under a
    // filter, wherever the filter found something, since that is what was asked to be seen. Else as the user left it.
    const open = group.items.length > 0 && (key in folds ? !folds[key] : filter !== "all" || Boolean(todo.length || holds || group.only));
    // One short line: what there is to do, or that there is nothing; and a grade just posted, which is news.
    const says = [late.length ? count(late.length, "overdue", "overdue") : "", todo.length ? `${todo.length} to do` : last ? "Final grade" : over ? "Finished" : every.length && !lacks && !unsaid ? "Nothing to do" : "",
      lacks ? `${lacks} not handed in` : "", !todo.length && !lacks && unsaid ? `${unsaid} not ticked` : "",
      !late.length && !news && next ? `next ${shortWhen(next, now).split(",")[0].replace(/^Today /, "today ")}` : "", news ? count(news, "new grade", "new grades") : ""].filter(Boolean).join(" \u00b7 ");
    // A course with nothing under it here (its grade alone, or nothing the filter finds) is its name, not a line that opens onto nothing.
    const name = group.items.length
      ? fold("cw-course-fold", open, [el("span", "cw-course", group.name)], () => { folds[key] = open; app().render(); }, open ? "Fold this course away" : "Show this course's work")
      : el("div", "cw-fold cw-course-fold none", el("span", "cw-course", group.name));
    const head = courseHead(group, told, stand, name, says, late.length > 0, last);
    if (!open) return [head];
    const rows = [];
    for (const [name, label, share] of kinds) {
      const items = by.get(name);
      if (!items.length) continue;
      const at = `${key}:${name}`;
      // A filter narrows the list to a kind of thing, so what it finds is shown; else only what is to do, and the group that holds the thing the user chose.
      const shown = at in groupsOpen ? groupsOpen[at] : name === "todo" || filter !== "all" || (holds && items.some((item) => item.id === chosen));
      rows.push(fold(`cw-group${name === "todo" ? " todo" : ""}`, shown, [el("span", "cw-group-name", label), el("span", "cw-group-n", String(items.length)), share ? el("span", "cw-group-share", `${share}%`) : null], () => { groupsOpen[at] = !shown; app().render(); },
        `${shown ? "Fold away" : "Show"} ${name.startsWith("part:") ? `what is under ${label}${share ? `, ${share}% of the grade` : ""}` : `what is ${label[0].toLowerCase()}${label.slice(1)}`}`));
      if (shown) rows.push(...items.map((item) => listRow(item, now, name, kinds.some((one) => one[0] === "unlisted" && one[1] === UNLISTED) ? UNLISTED : "")));
    }
    return [head, el("div", "cw-course-body", ...rows)];
  }

  function courseHead(group, told, stand, toggle, says, need, last) {
    // The course, with where the user stands in it where a place tells that, and the way to the course's own Space.
    const space = group.items[0] && group.items[0].course ? store.spaceFor(places().courseOf(group.items[0]), group.items[0].course) : null;
    const grade = stand ? el("span", "cw-grade", [stand.score ? `${stand.score}%` : "", stand.grade].filter(Boolean).join(" "), places().standWord(stand) && !last ? el("span", "cw-grade-by", places().standWord(stand)) : null) : null;
    if (grade) grade.title = places().standTitle(stand);
    // "About this course" opens what Noir read of it (its syllabus, how the grade is made up, all its work), where the app's
    // side can say; else the course's own Space, as before.
    const sources = [...new Set([...group.items.flatMap((item) => [item.source, ...(item.links || []).map((one) => one.source)]), ...(stand ? [stand.source] : [])])];
    const first = group.items[0] || (stand ? { source: stand.source, course: stand.course } : null);
    const whole = store.inApp() && api().course_whole && first && first.course;
    const about = whole ? button(`btn-link cw-about${course && store.courseKey(course.name) === store.courseKey(group.name) ? " on" : ""}`, "About",
      () => { course = { sources, of: places().courseOf(first), name: first.course, past: quarter }; app().render(); }, "About this course: its syllabus, how the grade is made up, and all its work")
      : space ? button("btn-link cw-about", "About", () => app().go(`space/${space.id}`), `About this course. ${space.name}: its agents, its folders, and what is due in it`) : null;
    return el("div", "cw-course-head", el("div", "cw-course-row", toggle, grade), el("div", "cw-course-line", el("span", `cw-course-says${need ? " need" : ""}`, says), about));
  }

  function list(all, now, told) {
    const by = new Map(), every = new Map();
    for (const item of all) {
      const key = store.courseKey(item.course) || "";
      if (!every.has(key)) every.set(key, []);
      every.get(key).push(item);
    }
    for (const item of all.filter(shows)) {
      const key = store.courseKey(item.course) || "";
      if (!by.has(key)) by.set(key, { name: item.course || "No course", items: [], all: every.get(key), coming: item.coming || "" });
      by.get(key).items.push(item);
    }
    // A course a place tells the user's grade in and lists nothing of (one of a term that is over, read by its name and grade alone).
    if (filter === "all" || filter === "grades") {
      for (const line of told.due.standing || []) {
        const key = store.courseKey(line.course);
        if ((line.past || "") === quarter && key && !by.has(key)) by.set(key, { name: line.course, items: [], all: every.get(key) || [], stand: line, coming: line.coming || "" });
      }
    }
    // The courses by name; what its place names no course for comes last.
    const groups = [...by.entries()].sort(([a, one], [b, other]) => Number(!a) - Number(!b) || one.name.localeCompare(other.name)).map(([, group]) => group);
    if (groups.length === 1) groups[0].only = true;
    // A course of a term that has yet to begin stands under that term's own name, after this term's: the user's winter
    // course stood among autumn's ("Idk why its in Autumn 2026").
    const ahead = quarter ? [] : (told.due.terms || []).filter((term) => term.coming && groups.some((group) => group.coming === term.key)).reverse();
    const mine = groups.filter((group) => !ahead.some((term) => term.key === group.coming));
    const blocks = [
      ...mine.flatMap((group) => courseBlock(group, told, now)),
      ...ahead.flatMap((term) => [el("div", "cw-term-head", term.name, el("span", "cw-term-note", "coming up")), ...groups.filter((group) => group.coming === term.key).flatMap((group) => courseBlock(group, told, now))]),
    ];
    // Of a term long over a course site's courses are here by their grade alone: with no work listed there is nothing to filter.
    const chips = quarter && !all.length ? null : el("div", "cw-filters", ...FILTERS.map(([key, label]) => {
      const node = button(`cw-chip${filter === key ? " on" : ""}`, label, () => { filter = key; narrowed = true; app().render(); });
      node.setAttribute("aria-pressed", String(filter === key));
      return node;
    }));
    // The courses the user hid stand at the end, folded into one line, each with its way back. Only in the whole list: a filter is for things.
    const away = filter === "all" ? (told.due.away || []).filter((one) => (one.past || "") === quarter) : [];
    const hidden = away.length ? [fold("cw-group cw-hidden", awayOpen, [el("span", "cw-group-name", "Hidden"), el("span", "cw-group-n", String(away.length))], () => { awayOpen = !awayOpen; app().render(); }, awayOpen ? "Fold them away" : "Show the courses you hid"),
      ...(awayOpen ? away.map((one) => el("div", "cw-away", el("span", "cw-course", one.course), button("btn-link cw-about", "Show again", () => places().hideCourse(one.course, one.past, false), "List this course again, here and on Home"))) : [])] : [];
    const between = quarter ? null : places().gap();
    const empty = away.length && !all.length ? "You hid every course listed here." : between && !all.length ? `${between.over.name} is over.` : quarter && !all.length ? "Nothing of that term is listed here." : { all: "Nothing is listed yet.", hand_in: "Nothing is left to hand in.", exam: "No exam is listed.", grades: "No grade has been posted on what is listed." }[filter];
    // The chooser is the list's first line, whichever term is chosen: at the end of the filters' row it fell to a line of its own at
    // the right, and moved when the filters went.
    return el("div", "cw-list", termChoice(told), chips, ...blocks, groups.length ? null : el("p", "part-quiet", empty), ...hidden);
  }

  // ------------------------------------------------------------ one thing, open

  function sortMenu(item, anchor) {
    // The user's own word for what it is. Noir's is its syllabus's or its name's: an exam called "Assessment 2" may be one it can't tell.
    menu(anchor, [...due.choices(item).map((sort) => ({ label: due.SORTS[sort], on: item.sort === sort, run: () => places().sortAs(item, sort) })),
      item.sorted ? { label: "-" } : null, item.sorted ? { label: "Let Noir tell again", run: () => places().sortAs(item, "") } : null]);
  }

  function partMenu(item, anchor, told) {
    // Which part of its course's grade it is, from the course's own list. What Noir does with it (draft it, or leave it to be sat)
    // goes by that, and can be said apart from it, one press further in.
    const list = item.past ? null : listOf(told, item.course);
    if (!list) return sortMenu(item, anchor);
    const chose = Boolean(item.part && item.part.by === "you") || Boolean(item.ungraded);
    menu(anchor, [...list.parts.map((one) => ({ label: one.label, hint: one.weight ? `${one.weight}%` : "", on: Boolean(item.part && item.part.name === one.label), run: () => putIn(item, one, told) })),
      { label: "-" }, { label: "Not part of the grade", on: Boolean(item.ungraded), run: () => putIn(item, { name: "-", label: "Not part of the grade" }, told) },
      { label: "How it is done", hint: due.SORTS[item.sort] || "Other", run: () => sortMenu(item, anchor) },
      chose ? { label: "-" } : null, chose ? { label: list.by === "site" ? "Let Noir tell again" : "Go by the syllabus again", run: () => places().partAs([item], "") } : null]);
  }

  async function putIn(item, part, told) {
    // A course often keeps many things its syllabus never lists in one place (ten sheets of practice problems): having said what
    // one of them is, the user is asked once about the rest, and not made to open each.
    const alike = item.unlisted && item.group ? [...told.due.items, ...(told.due.undated || []), ...(told.due.rest || [])]
      .filter((one) => one.id !== item.id && one.unlisted && one.group === item.group && one.source === item.source && store.courseKey(one.course) === store.courseKey(item.course)) : [];
    if (!(await places().partAs([item], part.name)) || !alike.length) return;
    dialog({ title: `The other ${alike.length === 1 ? "one" : alike.length} too?`,
      body: [el("p", "dialog-text", `${places().placeName(item.source)} keeps ${count(alike.length, "more thing", "more things")} with this one, under “${item.group}”, and the syllabus doesn't list ${alike.length === 1 ? "it" : "them"} either.`)],
      actions: [{ label: "Just this one" }, { label: part.name === "-" ? "None of them is graded" : `Put them all under ${part.label}`, kind: "primary", run: () => { places().partAs(alike, part.name); } }] });
  }

  function countedAs(item) {
    // What of the syllabus told what sort of thing this is, where its name left it in doubt: said, so a line read wrongly is seen.
    const told = due.countedAs(item);
    return told ? el("p", "part-quiet cw-counted", told.says, told.words ? el("q", "", told.words) : null) : null;
  }

  function instructions(item, space, place, read) {
    // What its place read of it, as the site shows it; then what was added for this thing, and the ways to add it: only
    // words and files the user chose, or what its own place hands over.
    const shown = asksPart(item, read);
    // A file brought here from its place for a draft is on the list above already, as that place's: it is not said twice, or called the user's.
    const above = new Set(read && read.place ? read.files.map((file) => file.path).filter(Boolean) : []);
    const held = store.materialOf(space.id, item).filter((one) => !(one.from && above.has(one.where)));
    const rows = held.map((one) => el("div", "cw-file", icon(one.kind === "note" ? "note" : one.kind === "folder" ? "folder" : "file", 14),
      el("span", "cw-file-name", one.name), el("span", "block-meta", one.kind === "note" ? count(String(one.where || "").split(/\s+/).filter(Boolean).length, "word", "words") : one.from ? `from ${places().placeName(one.from.key)}` : "a file you added"),
      one.kind === "file" && store.inApp() ? button("btn small", "Open", () => api().open_file(one.where), "Open the file in its own program") : null,
      button("icon-btn", icon("close", 14), () => remove(one), "Take it off this assignment")));
    const inApp = store.inApp();
    const gives = place && place.state && place.state.gives && item.ref;
    const adding = busy === item.id;
    const add = el("div", "cw-add",
      inApp && api().pick_files ? button("btn small", "Attach a file", () => attach(item, space), "A file on this computer: the assignment as a PDF, a page you saved") : null,
      button("btn small", "Paste them", () => paste(item, space), "Paste the instructions as words"),
      gives && !shown.length ? button("btn small", `Get them from ${place.name}`, () => fetchThem(item, space, place), "Read this one thing's instructions from there, now") : null);
    for (const node of add.querySelectorAll("button")) node.disabled = adding;
    // The tasks started on it ("Start on it"), each as it stands, with its result when there is one.
    // What a place this thing is at can now also bring, and waits for the user's yes to: said here too, where its lack shows. Any place
    // of its row: the course site may have its name and a sentence, and the other place the PDF with its questions.
    const at = new Set([item.source, ...(item.merged || []).map((id) => id.split(":")[0])]);
    const grew = read && read.found ? [] : ((places().told() || {}).connections || []).filter((one) => at.has(one.key)).map((one) => places().grown(one, false)).filter(Boolean);
    // Nothing was read of it, and a connected place has a way in that reads every assignment whole: that way is offered here, where its lack shows.
    const more = !shown.length && !held.length ? places().offers().map((each) => el("div", "cw-offer", el("p", "part-quiet", each.way.own ? places().offerSays(each) : `Noir can bring an assignment's own questions in by itself where ${each.one.name} is read ${each.way.label.toLowerCase()}.`),
      button("btn small", places().offerWords(each), () => places().begin(each), "What it reads and how is said first; nothing is set up until you agree"))) : [];
    const works = store.worksOn(item).filter((task) => task.space === space.id && !task.draft);  // its draft is shown whole, under this
    return [...shown, shown.length && held.length ? el("div", "cw-head cw-yours", "Kept with it in this Space") : null, ...rows,
      held.length || shown.length ? null : el("p", "part-quiet", item.ref && gives ? `Nothing added yet. ${place.name} can hand over its instructions, or add them yourself.` : asks(item).none),
      add, ...grew, ...more,
      ...works.slice(0, 2).map((task) => blocks().task(task, { mode: "compact" }))];
  }

  async function attach(item, space) {
    busy = item.id; app().render();
    try {
      const picked = await api().pick_files();
      const told = picked && picked.length ? await api().describe(picked) : [];
      const good = told.filter((one) => one.kind === "file");
      for (const one of told.filter((each) => each.kind !== "file")) toast(one.why || `${one.name} can't be read.`);
      if (good.length) store.quietly(() => { for (const one of good) store.createResource({ space: space.id, name: one.name, kind: "file", where: one.path, about: item }); });
    } finally { busy = ""; app().render(); }
  }

  // What is added for a thing, in words that fit it: an assignment has instructions, an exam has what it covers.
  const asks = (item) => (due.isSat(item)
    ? { head: "What it covers", title: `What ${item.title} covers`, paste: "Paste what it covers here: a study guide, a list of topics", name: "what it covers",
      none: "Nothing added yet. Noir knows only its name and date. Add what it covers (a study guide, a list of topics), and questions about it are answered from that." }
    : { head: "What it asks", title: `Instructions for ${item.title}`, paste: "Paste the assignment's instructions here", name: "instructions",
      none: "Nothing added yet. Noir knows only its name and date. Add its instructions, and questions about it are answered from them." });

  function paste(item, space) {
    const box = el("textarea", "input");
    Object.assign(box, { rows: 10, placeholder: asks(item).paste });
    dialog({ title: asks(item).title, wide: true,
      body: [box, el("p", "part-quiet", "Kept in this Space, with this assignment. Nothing is sent anywhere by adding it.")],
      actions: [{ label: "Cancel" }, { label: "Add them", kind: "primary", run() {
        const words = box.value.trim();
        if (!words) { box.focus(); return false; }
        store.createResource({ space: space.id, name: `${item.title} · ${asks(item).name}`.slice(0, 80), kind: "note", where: words, about: item });
      } }] });
  }

  async function fetchThem(item, space, place) {
    busy = item.id; app().render();
    try {
      const got = await api().fetch_material(place.key, item.ref);
      if (!got || !got.ok) return toast((got && got.why) || `${place.name} didn't hand it over.`);
      const one = window.noir.giving.fromPlace(got);
      store.createResource({ space: space.id, name: one.name, kind: one.kind, where: one.where, about: item });
    } finally { busy = ""; app().render(); }
  }

  // Whether what its place read of a thing can be brought into the Space by itself, for a question or a draft.
  const papersOf = (read) => (read && read.place && api().thing_material ? read.papers || [] : []);
  // `brings`: what it asks is on its course's own website, and goes with it from there.
  const bringable = (item, place, read) => Boolean(read && read.place && ((place && place.state && place.state.gives && item.ref) || papersOf(read).length || read.brings));

  async function bringPapers(item, space) {
    // Its words from its place, and its PDFs as the files they are, wherever each is from. Why they couldn't be, or nothing.
    const got = await api().thing_material([item.id, ...(item.merged || [])]);
    if (!got || !got.ok) return (got && got.why) || "What it asks couldn't be brought here.";
    const fresh = got.things.map((one) => ({ name: one.name, kind: one.path ? "file" : "note", where: one.path || one.text, key: one.key }));
    const held = store.materialOf(space.id, item).filter((each) => each.kind !== "folder" && each.from);
    const same = (one, other) => one.where === other.where && one.kind === other.kind;
    store.quietly(() => {
      for (const old of held.filter((each) => !fresh.some((one) => same(one, each)))) store.deleteResource(old.id);
      for (const one of fresh.filter((each) => !held.some((other) => same(each, other)))) {
        store.createResource({ space: space.id, name: one.name, kind: one.kind, where: one.where, about: item, from: { key: one.key, course: item.course } });
      }
    });
    return "";
  }

  async function bring(item, space, place, read) {
    if (papersOf(read).length || read.brings) return bringPapers(item, space);
    // What its place read of a thing, brought into the Space as the instructions a question is answered from and a draft
    // is written from. Brought again at each draft, so a file the helper fetched since is in it; the one before is taken off.
    // Why it couldn't be, or nothing.
    const got = await api().fetch_material(place.key, item.ref);
    if (!got || !got.ok) return (got && got.why) || `${place.name} didn't hand it over.`;
    const one = giving().fromPlace(got);
    const held = store.materialOf(space.id, item).filter((each) => each.kind !== "folder" && each.from && each.from.key === place.key);
    if (held.some((each) => each.where === one.where && each.kind === one.kind)) return "";
    store.quietly(() => {
      for (const old of held) store.deleteResource(old.id);
      store.createResource({ space: space.id, name: one.name, kind: one.kind, where: one.where, about: item, from: { key: place.key, course: item.course } });
    });
    return "";
  }

  async function remove(one) {
    if (!(await confirm({ title: `Take ${one.name} off?`, text: "It goes from this Space. A file on your computer is not touched.", yes: "Take it off", danger: true }))) return;
    store.deleteResource(one.id);
  }

  function questions(item, space, place, read) {
    // The questions asked about this thing, newest first, each with its answer and what the answer rests on; and the box to ask one.
    const every = store.answerers(space.id, item);
    // Nothing added here yet, and its place read what it asks: that is brought into the Space when the first question is asked.
    const helper = store.members(space.id).find((one) => one.capabilities.includes("text"));
    const brings = !every.some((one) => one.from === "added") && Boolean(helper) && bringable(item, place, read) && (!every.length || Boolean(body(read).length || papersOf(read).length));
    // Two ways to be answered, where there are both: from what was added for this thing (or what its place shows of it), or from the
    // folders an agent reads here; each is answered by the agent that reads that well. The user may say which a question is for. Until
    // they do, what they added themselves comes first; what the place shows of it, only for a question about the work itself.
    const ways = [...new Set([...(brings ? ["added"] : []), ...every.map((one) => one.from)])];
    const theirs = every.some((one) => one.from === "added" && (one.material || []).some((each) => !each.from));
    const wayFor = (words) => (ways.includes(wayOf[item.id]) ? wayOf[item.id] : theirs || ways.length < 2 ? ways[0] || "" : reading.ofTheWork(words) ? "added" : "folders");
    const way = wayFor(typed[item.id] || "");
    const fetchesFor = (one) => brings && one === "added";
    const who = every.filter((one) => one.from === way);
    const fetches = fetchesFor(way);
    const asked = store.questionsAbout(item).filter((task) => task.space === space.id);
    const label = (one) => (one === "added" ? cap(asks(item).name) : names([...new Set(every.filter((each) => each.from === one).flatMap((each) => each.folders.map((folder) => folder.name)))]));
    const buttons = ways.length < 2 ? [] : ways.map((one) => {
      const node = button(`cw-chip${one === way ? " on" : ""}`, label(one), () => { wayOf[item.id] = one; app().render(); },
        one !== "added" ? "From the folders an agent may read in this Space" : brings ? "From what it asks, as its place shows it, by an agent that works on text" : "From what you added for this, by an agent that works on text");
      node.setAttribute("aria-pressed", String(one === way));
      return node;
    });
    const chips = buttons.length ? el("div", "cw-from", el("span", "block-meta", "Answer from"), ...buttons) : null;
    const told = el("p", "part-quiet");
    const says = (one) => {
      // Where an answer would come from, said as the question is typed.
      const mine = every.filter((each) => each.from === one);
      told.replaceChildren(off ? rules().OFF(item.course) : [fetchesFor(one) ? `Answers come from what ${read.at_host || read.place} shows for it, which is kept in this Space when you first ask. ${ran(helper)}` : mine.length ? from(store.answererFor(space.id, item, one) || mine[0]) : store.NOTHING_TO_ANSWER_FROM,
        rules().verdict(item, read || undefined).state === "no" ? " Asking is fine in this course." : ""].join(""));
      buttons.forEach((chip, at) => { chip.className = `cw-chip${ways[at] === one ? " on" : ""}`; chip.setAttribute("aria-pressed", String(ways[at] === one)); });
    };
    const off = rules().off(item.course);
    const box = el("input", "input");
    Object.assign(box, { type: "text", value: typed[item.id] || "", placeholder: !off && (who.length || fetches) ? `Ask about ${item.title}` : "" });
    box.disabled = off || (!who.length && !fetches);
    box.addEventListener("input", () => { typed[item.id] = box.value; if (!off) says(wayFor(box.value)); });
    const send = async () => {
      // One press asks once, and the box is the user's again from the press on: what was typed while it was on its way was wiped.
      const words = box.value.trim();
      if (!words) return box.focus();
      if (sending[item.id]) return;
      sending[item.id] = true;
      why[item.id] = "";
      typed[item.id] = box.value = "";
      try {
        const by = wayFor(words);
        const trouble = fetchesFor(by) ? await bring(item, space, place, read) : "";
        const done = trouble ? { ok: false, why: trouble } : await store.ask(space.id, words, "", item, by);
        if (!done.ok) { why[item.id] = done.why || "That couldn't be asked."; typed[item.id] = typed[item.id] || words; }
      } finally { sending[item.id] = false; }
      app().render();
    };
    const go = button("btn small primary", "Ask", send);
    go.disabled = box.disabled;
    box.addEventListener("keydown", (event) => { if (event.key === "Enter" && !event.isComposing) { event.preventDefault(); send(); } });
    const shown = open[item.id] ? asked : asked.slice(0, SHOWN);
    says(way);
    return [el("div", "cw-head", "Your questions", asked.length ? el("span", "badge", String(asked.length)) : null),
      ...shown.map((task) => asking().answer(task)),
      asked.length > SHOWN ? button("btn-link due-more", open[item.id] ? "Show less" : `and ${asked.length - SHOWN} more`, () => { open[item.id] = !open[item.id]; app().render(); }) : null,
      off ? null : chips,
      el("div", "ask-line", box, go),
      why[item.id] ? el("p", "part-quiet bad", why[item.id]) : null,
      told];
  }

  function helps(item, space, place, read) {
    // What Noir can answer about a thing it may not draft: from what it asks (brought into the Space first, where it isn't yet) and
    // from the folders read here, with the way each is asked, as if it had been typed in the box beside it.
    const every = store.answerers(space.id, item);
    const brings = !every.some((one) => one.from === "added") && bringable(item, place, read) && store.members(space.id).some((one) => one.capabilities.includes("text"));
    const first = read && read.found ? read.questions.find((one) => one.label) : null;
    const said = first ? first.blocks : read ? [...read.intro, ...read.questions.flatMap((one) => one.blocks)] : [];
    return { label: first ? first.label : "", topic: said.map((block) => (block.runs || []).map((run) => run.t).join("")).join(" ").trim().split(/\s+/).slice(0, 40).join(" "),
      ways: [brings || every.some((one) => one.from === "added") ? "added" : "", every.some((one) => one.from === "folders") ? "folders" : ""].filter(Boolean),
      ask: async (words, way) => {
        const trouble = way === "added" && brings ? await bring(item, space, place, read) : "";
        const done = trouble ? { ok: false, why: trouble } : await store.ask(space.id, words, "", item, way);
        why[item.id] = done.ok ? "" : done.why || "That couldn't be asked.";
        app().render();
      } };
  }

  function from(one) {
    // What an answer here is made from, who writes it, and where: said before anything is asked.
    const sources = one.from === "added" ? ["what you added here"] : one.folders.map((folder) => folder.name);
    // An answer from folders shows the sentence each of its points rests on; one from pasted words has only those words to rest on.
    return `Answers come from ${names(sources)}${one.from === "added" ? "" : ", with the sentence each rests on"}. ${ran(one.agent)}`;
  }

  function ran(agent) {
    const runs = store.runsOn(agent);
    return runs.plan ? `${agent.name} runs on ${runs.label || runs.name}: the question, and what it reads for the answer, go to ${runs.company || "that company"}.` : `${agent.name} runs on this computer.`;
  }

  // ------------------------------------------------------------ the draft
  //
  // A first draft of the open thing, where it is work to hand in and its instructions were added. Who would write it,
  // and where, is said before the press; what that agent is given is said in the question the press asks. The draft
  // is shown part by part as the engine handed it over: whose each part is, what it rests on, what it still needs
  // from the user, where the model was unsure, and what code's checks flagged. A part can be rewritten here, which
  // makes it the user's own. Nothing here judges a draft, and nothing is handed in anywhere.

  const PASTED_WORDS = 8;  // more words than this pasted into a part at once are taken for somebody's text, not a word put right
  const isLongPaste = (event) => (event.clipboardData ? event.clipboardData.getData("text") : "").trim().split(/\s+/).length > PASTED_WORDS;
  const editing = { version: "", at: -1, text: "", pasted: false };  // the part being rewritten: a redraw keeps what is typed
  const wanted = {};  // what is half written under "Tell Noir what to change", by task
  const stuck = {};   // why the last press about a thing's draft did nothing
  const review = () => window.noir.review;
  const giving = () => window.noir.giving;

  function sinceOf(item, told) {
    // The day the one before it of its kind was due in its course, where one is listed: course files are taken from then on.
    const day = store.dayOfThing(item);
    if (!day) return "";
    const key = store.courseKey(item.course);
    // Of its kind: of the same part of the grade, where its course says the parts. By any work to hand in, a lab report's lectures were
    // those of the one day since the last reading quiz.
    const kin = (one) => one.sort === item.sort && (!item.part || Boolean(one.part && one.part.name === item.part.name));
    const before = things(told).filter((one) => one.id !== item.id && kin(one) && store.courseKey(one.course) === key)
      .map((one) => store.dayOfThing(one)).filter((other) => other && other < day).sort();
    return before.length ? before[before.length - 1] : "";
  }

  async function startDraft(item, space, told, ask = true, place = null, read = null) {
    // Whether it was started. The question is asked once for each Space and what its writer runs on: after a yes, one press drafts.
    const who = store.drafterFor(space.id);
    if (!who) { stuck[item.id] = store.NO_DRAFTER; app().render(); return false; }
    if (!(await rules().pass(item, read))) { app().render(); return false; }  // what its course lets AI do is said by the user first
    await writing().ensure();  // what was changed in earlier drafts is known before the next one is written
    const brought = bringable(item, place, read);  // what its place read of it goes with the draft, as it stands now
    const given = store.draftGiven(space.id, item);
    const papers = brought ? papersOf(read).map((one) => one.name) : [];
    const mine = given.filter((one) => one.kind !== "folder" && !(brought && one.from && (papers.length || one.from.key === place.key))).map((one) => one.name);
    const words = brought && place && place.state.gives && item.ref;
    const asked = brought ? [...(words ? [`its instructions as ${place.name} shows them`] : []), ...papers, ...mine] : mine;
    const folders = given.filter((one) => one.kind === "folder").map((one) => one.name);
    const runs = store.runsOn(who);
    const since = sinceOf(item, told);
    const day = store.dayOfThing(item);
    const dates = day ? (since ? `dated from ${since} to ${day}` : `dated up to ${day}`) : "with a date in their names";
    const text = [`${who.name} will be given, in ${space.name}: ${names(asked)}${folders.length ? `, and ${names(folders)} to take course files from` : ""}.`,
      folders.length ? `Noir's own code chooses which files go with the draft: the ones its instructions name, and the ones ${dates}.` : "",
      runs.plan ? `They go to ${runs.company || "the plan's company"}, where ${runs.name} writes the draft in one call${runs.through ? `, through ${runs.through}` : ""}.${papers.length ? ` The pages of ${names(papers)} go as pictures too, so its formulas and drawings are seen.` : ""}` : "",
      runs.plan ? writing().goes() : "",
      rules().goes(item, read), "Nothing is handed in. The draft waits here for you to check.", `After this, Draft it starts at once in ${space.name}.`].filter(Boolean).join(" ");
    if (ask && !store.draftedHere(space.id, who) && !(await confirm({ title: `Draft ${item.title}?`, text, yes: "Draft it" }))) return false;
    stuck[item.id] = "";
    if (brought) {
      const trouble = await bring(item, space, place, read);
      if (trouble) { stuck[item.id] = trouble; app().render(); return false; }
    }
    // The page's own questions, by their labels: the writer is told them, so each answer can be put under its question.
    const labels = read && read.found ? read.questions.map((one) => one.label).filter(Boolean) : [];
    const done = await store.draft(space.id, item, { since, questions: labels });
    if (!done.ok) stuck[item.id] = done.why || "The draft couldn't be started.";
    app().render();
    return done.ok;
  }

  // ------------------------------------------------------------ one press, from wherever the thing is listed
  //
  // The user's choice of 24 December 2026, offered drafts that start by themselves: "Always ask me first". So nothing is
  // drafted unasked, and asking costs one press: "Draft it" stands beside the thing on Home. Where a draft can't be started
  // from there (nobody to write it, a line hidden in its instructions, nothing to draft from), the press opens the thing on
  // its draft, where why is said and what to do about it.

  const pressed = new Set();  // the things whose press is still being worked on: a second one is the same press

  function canDraft(item, told = places().told()) {
    // Whether "Draft it" is offered beside a thing: work still to hand in, of a course this term, whose instructions its place
    // hands over or the user added, and with no draft of it yet, nor one being written. Never an exam or a quiz.
    if (!told || !item || item.sort !== "hand_in" || item.no_draft || !item.course || item.past || item.graded || due.settled(item) || !rules().offers(item)) return false;
    if (store.draftsOf(item).some((one) => one.status !== "cancelled" && (store.runOf(one.id) || reading.versions(one.id).length))) return false;
    const place = (told.connections || []).find((one) => one.key === item.source);
    const space = store.spaceFor(places().courseOf(item), item.course);
    return Boolean((place && place.state && place.state.gives && item.ref && !item.bare) || item.paper || item.sheet || (space && store.materialOf(space.id, item).some((one) => one.kind !== "folder")));
  }

  function toDraft(item, tab = "draft") {
    tabOn[item.id] = tab;
    openThing(item.id);
    app().go("coursework");
  }

  async function draftNow(item) {
    if (pressed.has(item.id)) return;
    pressed.add(item.id);
    try {
      const told = places().told();
      if (!canDraft(item, told)) return toDraft(item);
      if (!(await rules().pass(item))) return undefined;  // its course's rule is read and answered before anything else is asked
      if (!canDraft(item, told)) return toDraft(item);
      let space = store.spaceFor(places().courseOf(item), item.course);
      if (!space) {
        const course = courses().list().find((one) => store.courseKey(one.name) === store.courseKey(item.course));
        if (!course) return toDraft(item);
        if (!(await confirm({ title: `Make a Space for ${course.name}?`, text: `${course.name} has no Space yet. A Space keeps the course's instructions, lectures and drafts together, and says which agent may read what. Nothing at your school changes.`, yes: "Make it" }))) return undefined;
        space = courses().make(course, "");
      }
      const who = store.drafterFor(space.id);
      if (!who || !store.runsOn(who).plan) return toDraft(item);  // said there, with the way to put it right
      const place = (told.connections || []).find((one) => one.key === item.source) || null;
      // What it asks, as it stands now: read from this computer, and nothing is asked of its place.
      const got = store.inApp() && api().thing_asks ? await Promise.resolve(api().thing_asks({ ids: [item.id, ...(item.merged || [])], added: addedFor(space, item) })).catch(() => null) : null;
      const read = got && got.ok ? got : null;
      if (read && (read.hidden || []).length) { toast("Its instructions hold text that is hidden on the page. Read it first."); return toDraft(item, "asks"); }
      if (!bringable(item, place, read) && !store.materialOf(space.id, item).some((one) => one.kind !== "folder")) return toDraft(item);
      if (await startDraft(item, space, told, true, place, read)) toast(`${who.name} is drafting ${item.title}. It waits here for you to check.`);
      else if (stuck[item.id]) toDraft(item);
    } finally { pressed.delete(item.id); }
    return undefined;
  }

  function partRow(version, part, at, can, under = false) {
    // One part of the draft, as the box Noir's answer is in. `under`: it stands under its own question, which names it already.
    const flags = (version.draft.flags || []).filter((flag) => flag.part === part.part);
    const yours = part.by === "you" || part.by === "changed";
    const tag = yours ? el("span", "cw-sure yours", "Yours") : part.unsure ? el("span", "cw-sure unsure", "Unsure") : el("span", "cw-sure", icon("check", 12), "Sure");
    const k = el("div", "cw-part-k", el("span", "cw-part-name", under ? (yours ? "Your answer" : "Noir's answer") : giving().partName(part.part)), tag);
    const done = () => Object.assign(editing, { version: "", at: -1, text: "", pasted: false });
    if (editing.version === version.id && editing.at === at) {
      const box = el("textarea", "input");
      Object.assign(box, { rows: Math.min(14, Math.max(4, Math.ceil(editing.text.length / 70))), value: editing.text });
      box.addEventListener("input", () => { editing.text = box.value; });
      // A stretch of text pasted in is somebody's, and maybe not theirs: nothing is learned from a part that holds one.
      box.addEventListener("paste", (event) => { if (isLongPaste(event)) editing.pasted = true; });
      const save = () => { const kept = store.editPart(version.id, at, editing.text, Boolean(editing.pasted)); if (!kept.ok) return toast(kept.why); done(); app().render(); writing().learn(); };
      return el("div", "cw-part editing", k, el("div", "cw-part-body", box,
        el("div", "row-actions", button("btn small", "Cancel", () => { done(); app().render(); }), button("btn small primary", "Keep my words", save)),
        el("p", "part-quiet", "It becomes your own part. When you tell Noir what to change, your parts come back word for word.")));
    }
    const body = el("div", "cw-part-body",
      part.left ? el("p", "part-quiet", "Left out: it isn't handed in.") : null,
      part.answer ? review().prose(part.answer) : part.left ? null : el("p", "part-quiet", "Nothing is written for this part."),
      !yours && part.rests_on ? el("p", "cw-cite", `from ${part.rests_on}`) : null,
      !yours && part.needs ? el("p", "cw-need", el("b", "", "Needs from you: "), part.needs) : null,
      !yours && part.unsure && part.why ? el("p", "cw-need", el("b", "", "Unsure: "), part.why) : null,
      ...flags.map((flag) => el("p", "cw-flag", el("b", "", "To check: "), flag.says)),
      can ? button("btn-link cw-edit", "Rewrite this part", () => { Object.assign(editing, { version: version.id, at, text: part.answer, pasted: false }); app().render(); }, "Put it in your own words. Noir's version is kept.") : null);
    return el("div", `cw-part${(!yours && (part.unsure || part.needs)) || flags.length ? " look" : ""}`, k, body);
  }

  // A question nothing was written for: its box is there, and says so.
  const noAnswer = (words) => el("div", "cw-part none", el("div", "cw-part-body", el("p", "part-quiet", words)));

  function answered(version, questionsOf, can) {
    // The draft's parts, each under the question it answers where the page's own questions are known: the question as its
    // site shows it, then the box with Noir's answer. A part that answers none of them follows, as it was written.
    const left = version.draft.parts.map((part, at) => ({ part, at }));
    const labels = questionsOf.map((one) => one.label).filter(Boolean);
    const rows = [];
    for (const one of questionsOf) {
      const mine = takeFor(one.label, left, labels);  // one part, or a piece for each of its a, b and c, whose names then say which
      rows.push(el("div", `cw-qa${onPaper(one) ? " paper" : ""}`, questionRow(one), ...(mine.length ? mine.flatMap(({ part, at }) => [partRow(version, part, at, can, mine.length === 1), ...(can ? writing().picked(version.id, at) : [])]) : [noAnswer("Noir wrote no answer for this one.")])));
    }
    return [...rows, ...left.flatMap(({ part, at }) => [partRow(version, part, at, can), ...(can ? writing().picked(version.id, at) : [])])];
  }

  function sheetOf(task, shown, can, read = null) {
    const version = shown.artifact;
    const draft = version.draft;
    const loose = (draft.flags || []).filter((flag) => !flag.part);
    const rests = (draft.rests || []).map((one) => one.name);
    const from = rests.length ? `Written from what it asks and ${count(rests.length, "course file", "course files")}: ${names(rests)}.` : "Written from what it asks alone: no course file went with it.";
    const left = (draft.left || []).length ? ` Not sent, for want of room: ${names(draft.left)}.` : "";
    const whose = version.edited ? `you changed version ${shown.from || shown.number - 1}` : `written by ${version.by}`;
    return [
      el("div", "cw-ver", el("b", "", `Version ${shown.number}`), el("span", "", `· ${whose}`),
        button("btn-link", "Every version, and keeping it as a file", () => app().review(task.id), "Read it whole, see earlier versions, and save it as a file on this computer")),
      draft.note ? el("p", "cw-note", draft.note) : null,
      el("div", "cw-sheet", ...answered(version, read && read.found ? read.questions : [], can)),
      loose.length ? el("div", "cw-loose", el("b", "", "To look at"), ...loose.map((flag) => el("p", "cw-flag", flag.says))) : null,
      el("p", "part-quiet", from + left),
      writing().foot(draft),
    ];
  }

  function drafting(item, space, told, place = null, read = null) {
    const head = null;  // its name is its tab's
    // The page's own questions, each with the box its answer goes in, before anything is written.
    const blank = read && read.found ? el("div", "cw-sheet", ...read.questions.map((one) => el("div", `cw-qa${onPaper(one) ? " paper" : ""}`, questionRow(one), noAnswer("Noir hasn't answered this yet.")))) : null;
    const task = store.draftsOf(item).find((one) => one.space === space.id && one.status !== "cancelled") || null;
    const run = task ? store.runOf(task.id) : null;
    const all = task ? reading.versions(task.id).filter((one) => one.artifact.draft) : [];
    const waits = task ? store.inReview(task.id) : null;
    const shown = all.find((one) => one.artifact === waits) || all.slice().reverse().find((one) => one.artifact.state === "approved") || all[all.length - 1] || null;
    const why = stuck[item.id] ? el("p", "part-quiet bad", stuck[item.id]) : null;
    // The newest try, where it made no draft: said wherever the draft is drawn, so a failure is never left looking like nothing happened.
    const last = task ? store.runsOf(task.id)[0] : null;
    const tried = last && last.ended && (last.state === "failed" || last.state === "stopped") && !(task && store.rewriteOf(task.id))
      ? el("p", "part-quiet bad", last.state === "failed" ? `The last try failed: ${last.error}` : "The last try was stopped.") : null;
    if (run) {
      // Being written now: the engine's own steps, and its question where it asks one.
      return [head, shown ? null : blank, run.approval ? blocks().question(run) : null, blocks().trail(run, "short"),
        el("p", "part-quiet", button("btn-link", "See it in Workflow", () => { window.noir.ops.show(run.id); app().go("operations"); }, "Each step, who did it, and Stop"))];
    }
    if (shown) {
      const version = shown.artifact;
      const can = Boolean(waits) && version === waits;
      // One they checked can still be put in their own words, up to when it is handed in.
      const rows = [head, ...(rules().held(item, read) || []), ...sheetOf(task, shown, can || version.state === "approved", read), rules().credit(item, version, task, read)];
      const failed = store.rewriteOf(task.id);
      if (failed) rows.push(el("p", "part-quiet bad", `The change you asked for did not finish${failed.error ? `: ${failed.error}` : "."} This version is back for you.`));
      if (version.state === "incomplete") {
        // It stopped before it was whole: kept, and never one to check off. The way on is to draft it again.
        rows.push(el("p", "part-quiet bad", version.why || "This draft stopped before it was whole."), tried,
          el("div", "cw-acts", button("btn small", "Draft it again", () => startDraft(item, space, told, false, place, read))));
      } else if (can) {
        const box = el("input", "input");
        Object.assign(box, { type: "text", value: wanted[task.id] || "", placeholder: "Tell Noir what to change" });
        box.addEventListener("input", () => { wanted[task.id] = box.value; });
        const send = async () => {
          const words = box.value.trim();
          if (!words) return box.focus();
          stuck[item.id] = "";
          const sent = await store.sendBack(task.id, words);
          if (!sent.ok) stuck[item.id] = sent.why || "That couldn't be sent.";
          else { wanted[task.id] = ""; writing().learn(); }
          app().render();
        };
        box.addEventListener("keydown", (event) => { if (event.key === "Enter" && !event.isComposing) { event.preventDefault(); send(); } });
        rows.push(el("div", "cw-change", box, button("btn small", "Send", send, "Noir writes the whole draft again with that change, in one more call"),
          button("btn small primary", [icon("check", 12), "I've checked it"], () => { const said = store.approve(task.id); if (!said.ok) toast(said.why); }, "You have read it and it is yours to use. Nothing is handed in.")),
          el("p", "part-quiet", "Sent with a change, the whole draft is written again in one more call, and your own parts come back word for word."));
      } else if (version.state === "approved") {
        rows.push(handing().under(item, read) || el("p", "part-quiet", "You checked this draft. It is kept here, and handing it in is yours to do."));
      }
      return [...rows, why];
    }
    // Its course's rule on AI, or its own, comes before everything else a draft needs: where it allows none, what Noir can do instead.
    const held = rules().held(item, read, helps(item, space, place, read));
    if (held) return [head, ...held, why, read && read.found ? el("div", "cw-sheet", ...read.questions.map((one) => el("div", `cw-qa${onPaper(one) ? " paper" : ""}`, questionRow(one)))) : null];
    // No draft yet: who would write it and where, before the press; or why it can't be written yet.
    const asked = store.materialOf(space.id, item).filter((one) => one.kind !== "folder");
    if (!asked.length && !bringable(item, place, read)) return [head, blank, el("p", "part-quiet", "A draft is written from what it asks. Add that under “What it asks” first.")];
    const who = (task && store.assignee(task.id)) || store.drafterFor(space.id);
    if (!who) return [head, blank, el("p", "part-quiet", store.NO_DRAFTER)];
    const runs = store.runsOn(who);
    if (!runs.plan) {
      return [head, blank, el("p", "part-quiet", `A draft is written by a model that can read the whole assignment and its lectures at once. ${who.name} runs on this computer, where the model can't. Set its “Runs on” to a model of one of your plans.`),
        el("div", "cw-acts", button("btn small", "Open Agents", () => app().go("agents"))), why];
    }
    return [head, blank, tried,
      el("div", "cw-acts", button("btn small primary", task ? "Draft it again" : blank ? "Answer them" : "Draft it", () => startDraft(item, space, told, true, place, read), "A first draft for you to check. Nothing is handed in.")),
      rules().own(item, read),
      el("p", "part-quiet", `${who.name} writes it in one call on ${runs.label}: what it asks, and the course files chosen for it, go to ${runs.company || "that company"}. It waits here for you to check.`),
      why];
  }

  // ------------------------------------------------------------ the open thing

  function detail(item, told, now) {
    const place = (told.connections || []).find((one) => one.key === item.source) || null;
    const space = item.course ? store.spaceFor(places().courseOf(item), item.course) : null;
    const mark = item.due ? due.tag(item, now) : null;
    const where = places().whereOf(item) || places().placeName(item.source);
    // What it is called: the part of the grade it is under. With none, that is asked, and nothing is guessed in its place.
    const list = item.past ? null : listOf(told, item.course);
    const labelled = Boolean(due.label(item)) || Boolean(item.ungraded);
    const asked = !item.past || labelled;  // of a term that is over nothing is asked: what it was called there is only said
    const sort = !asked ? null : button(`btn small cw-sort${labelled ? "" : " ask"}`, [el("span", "", due.label(item) || (item.ungraded ? "Not graded" : list ? "Choose its part" : "Choose what it is")), icon("down", 12)], () => partMenu(item, sort, told),
      list ? "Which part of the grade this is. Change it here." : labelled ? "You said what this is. Change it here." : "What this is. Say it here.");
    const over = !item.due || due.settled(item) || (due.passed(item, now) && !mark) || Boolean(item.past);  // nothing of a term that is over is started on
    const tick = places().tickable(item) ? button(`btn small${item.ticked ? " on" : ""}`, [icon("check", 12), item.ticked ? "Done" : "Mark done"], () => places().tick(item), item.ticked ? "Take the Done tick off" : "Mark it done, in Noir only") : null;
    // Its course and where it is listed, small above its name; where it stands under it. Read in a row, the words are one line.
    const crumb = [item.course, where].filter(Boolean).join(" · ");
    const head = el("div", "cw-top",
      el("div", "cw-top-what", el("h2", "", item.title),
        el("div", "due-sub", crumb ? el("span", "cw-crumb", crumb) : null, crumb ? el("span", "due-sep", " · ") : null, el("span", "cw-stand", standing(item, now))),
        asked ? el("p", "part-quiet cw-placed", due.placed(item, list)) : null, countedAs(item), sites().dates(item),
        item.graded && item.score ? el("div", "cw-scored", el("span", "", "Score"), el("b", "", item.score)) : null),
      sort);
    // Each place that lists it, where a row is two places': the grade is looked at where it was posted.
    const gradedAt = item.graded ? item.graded_at || item.source : "";
    const opens = [item.link ? { source: item.source, link: item.link } : null, ...(item.links || [])].filter(Boolean);
    const acts = el("div", "cw-acts",
      ...opens.map((one) => button("btn small", sites().told() && one.source === sites().told().place ? "Open the page it's from" : `Open in ${places().placeName(one.source)}`, () => api().open_link(one.link), one.source === gradedAt ? "Look at the grade there, in your browser" : "Open it where it is, in your browser")),
      over || item.ignored || rules().off(item.course) ? null : button("btn small", "Start on it", () => courses().startOn(item), "Give an agent this, with its course and when it is due written in"),
      tick, places().ignorable(item) ? button(`btn small${item.ignored ? " on" : ""}`, item.ignored ? [icon("check", 12), "Ignored"] : "Ignore", () => places().ignore(item), item.ignored ? "Take it back: it is to do again" : "Take it off Home and out of To do. It stays here, under Ignored, and nothing changes where it is listed.") : null);
    if (!item.course) return el("div", "cw-detail", head, acts, el("p", "part-quiet", "Its place names no course for it, so there is no Space to keep its instructions and questions in."));
    // A course of a term that is over is kept to look back at: no Space is offered for it, and nothing is drafted or asked.
    if (item.past && !space) return el("div", "cw-detail", head, acts, el("p", "part-quiet cw-past", `${item.course} was in ${item.term || "a term that is over"}${item.term ? ", which is over" : ""}. What ${where} listed of it is kept here to look back at.`));
    if (!space) {
      return el("div", "cw-detail", head, acts,
        el("p", "part-quiet", `${item.course} has no Space yet. A Space keeps this assignment's instructions and the questions you ask about it, and says which agent may read what.`),
        el("div", "row-actions", button("btn small", "Make a Space for it", () => courses().sheet(item.course, places().courseOf(item)))));
    }
    // Two tabs: what it asks, and its draft. A draft is offered of work to hand in only: Noir takes no quiz or exam, and of
    // one it answers questions and nothing more. The draft's tab is the one open once there is a draft, or one is being written.
    const drafts = item.sort === "hand_in" && !item.no_draft;  // nor for what the student answers at its place, homework or not
    const made = drafts && store.draftsOf(item).some((one) => one.space === space.id && one.status !== "cancelled");
    // What it asks, question by question, as the app's side read it. Where the page has questions of its own, the second
    // tab is theirs: each as its site shows it, with the box Noir's answer goes in, and that is the tab that opens.
    const read = asksOf(item, space, told);
    const ids = [item.id, ...(item.merged || [])];
    const added = addedFor(space, item).filter((one) => one.path);
    paperOf = read && (read.papers || []).length && api().thing_pictures ? { key: JSON.stringify([ids, read.papers.map((one) => one.path), read.read]), ask: (which) => api().thing_pictures({ ids, added, which }) } : null;
    const asksThem = Boolean(read && read.found);
    const on = drafts && ["asks", "draft"].includes(tabOn[item.id]) ? tabOn[item.id] : made || (drafts && asksThem) ? "draft" : "asks";
    const tab = (key, label) => {
      const node = button(`cw-tab cw-head${on === key ? " on" : ""}`, label, () => { tabOn[item.id] = key; app().render(); });
      node.setAttribute("aria-pressed", String(on === key));
      return node;
    };
    const body = on === "draft" ? drafting(item, space, told, place, read) : [...instructions(item, space, place, read), ...lectures().line(space, { of: places().courseOf(item), name: item.course }, told)];
    return el("div", "cw-detail", head, acts,
      el("div", "cw-tabs", tab("asks", asks(item).head), drafts ? tab("draft", asksThem ? "Questions" : !made && ["no", "none"].includes(rules().verdict(item, read || undefined).state) ? "Your answer" : "The draft") : null),
      el("div", "cw-body", el("div", "cw-main", ...[on === "draft" && asksThem ? sites().from(item, read) : null, ...body].filter(Boolean)), el("aside", "cw-ask", ...questions(item, space, place, read).filter(Boolean))),
      el("div", "cw-foot", button("btn-link", `Open ${space.name}`, () => app().go(`space/${space.id}`), "The course's Space: its agents, folders and tasks")));
  }

  function resting(told, now) {
    // Nothing to have open. Of a term that is over whose work is not here, that; between two terms, why, and the way back to the
    // one that is over. "Nothing to show here" beside four courses read as something broken (the user, 27 December 2026).
    const old = quarter && !things(told).length ? pastTerms(told).find((term) => term.key === quarter) : null;
    if (old) return el("div", "cw-detail", el("p", "part-quiet", `${old.name} is over. Noir keeps your grade in each of its courses, and not their work.`));
    const between = quarter ? null : places().gap();
    if (!between) return el("div", "cw-detail", el("p", "part-quiet", "Nothing to show here."));
    const back = pastTerms(told).some((term) => term.key === between.over.key);
    return el("div", "cw-detail", el("p", "part-quiet", `${between.over.name} is over. ${due.lull(between, [], now).text}`),
      back ? el("div", "row-actions start", button("btn small", `Look back at ${between.over.name}`, () => toTerm(between.over.key), "Its courses, with your grade in each and all their work")) : null);
  }

  function page() {
    const told = places().told();
    const title = el("div", "page-title", el("h1", "", "Assignments"));
    if (!told && places().unread()) return [el("header", "page-head", title), el("p", "part-quiet", "Reading what is due\u2026")];
    if (!told || !told.due.sources.length) {
      return [el("header", "page-head", title), el("div", "panel", el("div", "empty", el("p", "", "Nothing is connected that knows what is due."),
        button("btn small", "Open Connections", () => app().go("connections"))))];
    }
    const now = Date.now();
    // A term chosen earlier that no place lists any more: back to the one that is now. A thing asked for from elsewhere
    // that is of a past term: that term's list is the one it is on.
    if (quarter && !pastTerms(told).some((term) => term.key === quarter)) quarter = "";
    // Only one that was asked for: a thing left open when its term ended took the whole page back to that term, all through the break.
    const asked = sought ? (told.due.rest || []).find((item) => item.id === sought && item.past) : null;
    if (asked && !things(told).some((item) => item.id === sought)) quarter = asked.past;
    sought = "";
    const all = things(told);
    if (quarter && !all.length) filter = "all";  // its filters are not drawn, so one left on would hide its courses with no way to take it off
    const shown = all.filter(shows);
    // The one open: the one chosen while it is still listed; else the first there is to do (what is overdue, then the
    // soonest), else the first listed.
    // One that was ticked, or graded, while it was open stays open though the filter holds it no more: the next one took its place
    // under the very button that had just been pressed.
    const kept = (narrowed ? shown : all).find((item) => item.id === chosen || (item.merged || []).includes(chosen));
    narrowed = false;
    const standOf = (item) => (told.due.standing || []).find((one) => store.courseKey(one.course) === store.courseKey(item.course) && (one.past || "") === quarter) || null;
    const first = ordered(shown, now);
    const at = kept || first.find((item) => groupOf(item, now, overOf(standOf(item)) || Boolean(quarter)) === "todo") || first[0] || null;
    if (!kept) picked = false;
    chosen = at ? at.id : "";
    const read = told.due.sources.filter((one) => !one.pasted).map((one) => one.checked).filter(Boolean).sort()[0];
    const again = button("icon-btn", icon("refresh", 14), () => places().check(), "Read the places again");
    again.disabled = places().reading();
    const source = el("div", "cw-source", el("span", "due-source", `${told.due.sources.map((one) => one.name).join(", ")}${read ? ` · read ${due.at(read, now)}` : ""}`), again);
    const right = course ? coursePage(told, now) : at ? detail(at, told, now) : resting(told, now);
    return [el("header", "page-head", title, source), el("div", "cw", list(all, now, told), right)];
  }

  // ------------------------------------------------------------ one course, whole
  //
  // What the app's side read of a course, where a place was read whole: its syllabus as the site shows it, how the grade
  // is made up, every piece of work with where it stands, its materials by name, and the other sites it sends students
  // to. Only what was read: nothing here is worked out, and what couldn't be read is said.

  const STANDS = { handed_in: "Handed in", missing: "Missing", excused: "Excused", done: "Done" };

  // ------------------------------------------------------------ a course's grade, part by part
  //
  // What the app's side worked out (Connections._grade): the parts of the grade with their shares, each part's scores from
  // every place that marks the course's work, and the scores no part holds yet. The page only draws it, and hands the
  // user's own word back: the shares (set_shares), and which part a score is in (place_score).

  const BY = { you: "your own shares", site: (read) => `${read.place}'s own weights`, syllabus: (read) => `the syllabus's shares${read.grade.from && read.grade.from !== "the syllabus" ? `, read from ${read.grade.from}` : ""}` };

  async function said(call) {
    const done = await call;
    if (done && done.listing) places().heard(done.listing);  // the listing changed: the course is read again by its mark
    if (done && !done.ok && done.why) toast(done.why);
    for (const key of Object.keys(sheets)) sheets[key].mark = "";
    app().render();
    return Boolean(done && done.ok);
  }

  function sharesSheet(read) {
    // The user's own word on how the grade is made up: rows of a part and its share, which must come to a hundred.
    const grade = read.grade;
    const start = grade.parts.length ? grade.parts : grade.syllabus.length ? grade.syllabus : [{ name: "", weight: "" }, { name: "", weight: "" }];
    const rows = start.map((one) => ({ name: one.name, weight: String(one.weight || "") }));
    const list = el("div", "cw-share-rows");
    const total = el("p", "part-quiet cw-share-total");
    const sum = () => rows.reduce((all, row) => all + (Number(row.weight) || 0), 0);
    const draw = () => {
      list.replaceChildren(...rows.map((row, index) => {
        const name = input(row.name, "A part of the grade, as the syllabus names it");
        const share = input(row.weight, "%");
        name.addEventListener("input", () => { row.name = name.value; });
        share.addEventListener("input", () => { row.weight = share.value.replace(/,/g, ".").replace(/[^0-9.]/g, ""); tally(); });  // "37,5" is a share too
        share.className = "input cw-share-pct";
        return el("div", "cw-share-row", name, share, button("icon-btn", icon("close"), () => { rows.splice(index, 1); draw(); }, "Take this part out"));
      }));
      tally();
    };
    const tally = () => { total.textContent = `These come to ${Number(sum().toFixed(2))}%.${Math.abs(sum() - 100) < 0.51 ? "" : " They must come to 100."}`; };
    draw();
    dialog({
      title: `How ${read.name}'s grade is made up`,
      body: [el("p", "dialog-text", `Type the parts as your syllabus lists them, each with its share of the grade. Noir puts each score in a part by its name and works the grade out from them. Kept in Noir only: nothing at ${read.place} changes.`),
        list, button("btn small", "Add a part", () => { rows.push({ name: "", weight: "" }); draw(); }), total],
      actions: [
        ...(grade.yours ? [{ label: "Use the course's own again", run: () => said(api().set_shares(read.source, read.name, [], read.term || "")) }] : []),
        { label: "Cancel" },
        { label: "Save", kind: "primary", run: async () => (await said(api().set_shares(read.source, read.name, rows.filter((row) => row.name.trim() || row.weight).map((row) => ({ name: row.name.trim(), weight: Number(row.weight) })), read.term || ""))) },
      ],
    });
  }

  function gradeParts(read) {
    const grade = read.grade;
    if (!grade) return [];
    const source = read.source;  // the place that read it, whichever other lists its things too
    const move = (row, placed) => {
      // Which part a score is in is the user's to put right: by its name alone, an "Exam 3" could be a midterm or the final.
      const pick = select([["", placed ? "Move it to another part" : "Which part is it in?"], ...grade.choices.map((name) => [name, (grade.parts.find((one) => one.name === name) || {}).label || name])], "");
      pick.className = "input cw-move";
      pick.title = "Say which part of the grade this score is in. Kept in Noir only.";
      pick.addEventListener("change", () => { if (pick.value) said(api().place_score(source, read.name, row.id, pick.value)); });
      return pick;
    };
    const line = (row, placed) => el("div", `cw-score-row${row.outside ? " outside" : ""}${row.dropped ? " dropped" : ""}`, el("span", "cw-score-what", row.title), el("span", "cw-score-at", row.at), el("b", "cw-score-n", row.score),
      row.dropped ? el("span", "cw-score-dropped", "not counted") : null,
      row.other ? el("span", "cw-score-other", `${row.other.name} shows ${row.other.score}`) : null,
      placed && row.how === "you" ? button("btn-link", "By its name again", () => said(api().place_score(source, read.name, row.id, "")), "Take your word back: its name decides again") : null,
      !placed || row.outside ? move(row, placed) : null);
    const by = grade.by && grade.same ? `By the syllabus's shares${grade.syllabus_from && grade.syllabus_from !== "the syllabus" ? `, read from ${grade.syllabus_from}` : ""}. ${read.place} weighs them the same.` : grade.by ? `By ${typeof BY[grade.by] === "function" ? BY[grade.by](read) : BY[grade.by]}.` : "";
    // More than one way to work the grade out, as the syllabus lists them: each with what it comes to, and which one is the grade.
    const used = (grade.schemes || []).find((one) => one.used), others = (grade.schemes || []).filter((one) => !one.used);
    const pct = (one) => (one.score ? `${one.score}%` : "nothing yet");
    // Where every way comes to the same so far, that is said in place of a list of one number said over and over.
    const alike = used && others.every((one) => one.score === used.score);
    const rest = alike ? (others.length === 1 ? `So far both give ${pct(used)}.` : `So far they all give ${pct(used)}.`) : "";
    const schemes = used ? el("p", "cw-schemes", grade.rule === "best"
      ? `Your syllabus lists ${grade.schemes.length} ways to work the grade out, and the higher one counts. ${rest || `So far that is ${used.name}: ${pct(used)}. ${names(others.map((one) => `${one.name} would give ${pct(one)}`))}.`}`
      : `Your syllabus lists ${grade.schemes.length} ways to work the grade out and doesn't say which one counts. ${rest || `This is its first, ${used.name}: ${pct(used)}. ${names(others.map((one) => `${one.name} would give ${pct(one)}`))}.`}`) : null;
    // What a part's own rule says of which of its scores count, in a few words.
    const rule = (one) => (one.pick ? ` \u00b7 only the ${one.pick === "best" ? "best" : "lowest"}${one.take > 1 ? ` ${one.take} count` : " counts"}` : one.dropped ? ` \u00b7 ${one.dropped} dropped by the part's own rule` : "");
    const table = grade.parts.length ? el("div", "cw-gparts", ...grade.parts.map((one) => {
      const from = [...new Set(one.rows.map((row) => row.at))];
      // Each part: its share, what its scores come to, and how many there are from where. The scores another place holds are
      // listed, since those are the ones the course site's own total leaves out; the site's own are counted, not listed.
      return el("div", `cw-gpart${one.count ? "" : " none"}`, el("div", "cw-gpart-head", el("span", "cw-gpart-name", one.label || one.name), el("span", "cw-gpart-share", `${one.weight}%`),
        el("b", "cw-gpart-score", one.score ? `${one.score}%` : "no score yet"), el("span", "cw-gpart-n", one.count ? `${one.earned} / ${one.possible} \u00b7 ${count(one.count, "score", "scores")}${from.length ? ` from ${names(from)}` : ""}${rule(one)}` : "")),
        // Listed under a part: the scores another place holds, the ones the user placed, and the ones its own rule left out
        // (which of two "methods" counted is the one not listed here as not counted). The rest are counted, not listed.
        ...one.rows.filter((row) => row.outside || row.how === "you" || row.other || row.dropped).map((row) => line(row, true)));
    })) : null;
    // The other place's scores that are not added, because the site keeps those parts' scores itself: one line, opened on a press.
    const held = grade.held || [];
    const heldAt = [...new Set(held.map((row) => row.at))];
    const heldOpen = Boolean(shownHeld[read.name]);
    const same = held.length ? el("div", "cw-held", el("p", "part-quiet", `${count(held.length, "score", "scores")} at ${names(heldAt)} ${held.length === 1 ? "is" : "are"} not added: ${read.place} keeps ${held.length === 1 ? "that part's" : "those parts'"} scores itself, so ${held.length === 1 ? "this is a mark" : "these are marks"} it already has. `,
      button("btn-link", heldOpen ? "Hide them" : "Show them", () => { shownHeld[read.name] = !heldOpen; app().render(); }, "The scores that are not added, each with a way to count it in if it is separate work")),
      ...(heldOpen ? held.map((row) => line(row, false)) : [])) : null;
    // With no parts at all there is nowhere to put a score, so none is listed: the shares come first.
    const loose = grade.unplaced.length && grade.parts.length ? el("div", "cw-unplaced", el("p", "part-quiet", `${count(grade.unplaced.length, "score is", "scores are")} in no part of the grade yet, so ${grade.unplaced.length === 1 ? "it is" : "they are"} not counted:`),
      ...grade.unplaced.map((row) => line(row, false))) : null;
    const none = !grade.parts.length ? el("p", "part-quiet", grade.outside
      ? `Noir found no list of this course's parts with their shares, on the syllabus or the course's pages, so it can't count ${count(grade.outside, "score", "scores")} from ${names(grade.outside_from)} in your grade. Set the shares as your syllabus has them, and it will.`
      : `Noir found no list of this course's parts with their shares. ${read.place}'s own total stands.`) : null;
    const would = read.standing && grade.parts.length && !grade.estimate && grade.would && !grade.outside ? el("p", "part-quiet cw-stands", read.standing.sum
      ? `Every score here is one ${read.place} shows, and is in Noir's sum above.` : `Every score counted here is in ${read.place}'s own total, which stands.`) : null;
    return [schemes, by && !schemes ? el("p", "part-quiet cw-shares-from", by) : null, table, loose, same, none, would,
      grade.weightless ? el("p", "part-quiet", `${count(grade.weightless, "score is", "scores are")} in a part ${read.place} gives no weight, and count for nothing.`) : null,
      el("div", "cw-acts", button("btn small", grade.yours ? "Change the shares" : "Set the shares", () => sharesSheet(read), "Say how the grade is made up, as your syllabus has it. Kept in Noir only."))];
  }

  function syllabusOf(read) {
    // The syllabus as the course gives it: the site's own page of it, and where it is a file, that file as it looks, its first page
    // and the rest on a press. Until 26 December 2026 a syllabus that was a PDF was read for the grade and shown nowhere: the
    // page had only the site's one word, "Syllabus", where the link to it had been.
    const files = read.syllabus_files || [];
    const drawable = Boolean((read.papers || []).length && api().course_pictures);
    const past = course.past || "";
    paperOf = drawable ? { key: JSON.stringify(["course", read.name, past, read.papers.map((one) => one.path), read.read]), ask: (which) => api().course_pictures(read.source, read.name, which, past) } : null;
    const shown = files.filter((file) => (drawable && (file.pics || []).length) || (file.blocks || []).length);
    // A page that is nothing but the way to the file says nothing the file under it doesn't.
    const words = (read.syllabus || []).flatMap((block) => [...(block.runs || []), ...(block.rows || []).flat(2)]).filter((run) => !run.href && String(run.t || "").trim());
    const page = read.syllabus.length && (words.length || !shown.length) ? el("div", "site", ...site(read.syllabus)) : null;
    const rows = files.map((file) => {
      const says = file.state === "read" || file.state === "pictured" ? [file.host ? `on ${file.host}` : "", file.pages ? count(file.pages + (file.more || 0), "page", "pages") : "", file.state === "pictured" ? "a scan: Noir's own code can't read its words" : ""].filter(Boolean).join(", ")
        : file.state === "waiting" ? "being fetched" : file.state === "left" ? "not opened: the page above says how the grade is made up" : file.state === "failed" ? `couldn't be fetched${file.why ? `: ${file.why}` : ""}` : "fetched, but it has no words Noir can read";
      const key = `${read.name} ${file.file || file.href}`;
      const pics = drawable ? file.pics || [] : [];
      const all = Boolean(pagesOpen[key]);
      return el("div", "cw-syllabus", el("div", "cw-file", icon("file", 14), el("span", "cw-file-name", file.name), el("span", `block-meta${file.state === "failed" ? " bad" : ""}`, says),
        file.path && store.inApp() ? button("btn small", "Open", () => api().open_file(file.path), "Open the file in its own program") : null,
        file.href ? button("btn small", file.host ? "Open it there" : `Open in ${read.place}`, () => api().open_link(file.href), "Open it where it is, in your browser") : null),
        pics.length ? el("div", "site paper", ...(all ? pics : pics.slice(0, 1)).map((pic) => paperPiece({ kind: "paper", pic, runs: [] }))) : (file.blocks || []).length ? el("div", "site", ...site(all ? file.blocks : file.blocks.slice(0, 40))) : null,
        pics.length > 1 || (file.blocks || []).length > 40 ? button("btn small", all ? "Show less of it" : pics.length ? `Show all ${pics.length} pages` : "Show all of it", () => { pagesOpen[key] = !all; app().render(); }) : null);
    });
    // Of a course handed over by its name and grade alone nothing was looked for, so nothing is said to be missing.
    return [page, ...rows, page || rows.length || read.past ? null : el("p", "part-quiet", `${read.place} has no syllabus for this course that Noir could find: not on its syllabus page, its other pages or its materials.`)];
  }

  function usesOf(read) {
    // The course's own menu, as its site lists it, and where its work is handed in. A line that leads to a place Noir knows
    // says whether that place is connected and how much of it is under this course: the engine's words, since a page names no place.
    const stands = (place) => (!place ? "" : place.connected ? (place.count ? `connected \u00b7 ${count(place.count, "thing", "things")} of it here` : "connected, with nothing under this course yet") : "not connected");
    const outside = (read.menu || []).filter((one) => one.outside);
    const own = (read.menu || []).filter((one) => !one.outside).map((one) => one.label);
    const where = (read.handed_in || []).map((one) => `${count(one.count, "piece", "pieces")} ${one.at === "site" ? `at ${read.place}` : one.at === "tool" ? `through ${one.place ? one.place.name : one.host || "another site's tool"}` : "nowhere online (on paper, or in class)"}`);
    const rows = outside.map((one) => el("div", "cw-file", icon("note", 14), el("span", "cw-file-name", one.label), el("span", `block-meta${one.place && !one.place.connected ? " need" : ""}`, one.place ? stands(one.place) : "another site"),
      one.place && !one.place.connected ? button("btn small", "Open Connections", () => app().go("connections"), `Connect ${one.place.name}, so its work and scores are read too`) : null));
    // And the other sites its materials and pages send students to, each by its own name there.
    const own_ = sites().uses(read, Boolean(read.past || read.over || quarter));  // the course's own websites, with whether Noir reads each
    const linked = (read.links || []).filter((one) => !own_.hosts.has(one.host)).filter((one) => !outside.some((line) => line.place && one.host.includes(line.place.key))).map((one) => el("div", "cw-file", icon("note", 14), el("span", "cw-file-name", one.name), el("span", "block-meta", one.host),
      button("btn small", "Open", () => api().open_link(one.href), "Open it in your browser")));
    return [own.length ? el("p", "part-quiet", `Its menu at ${read.place}: ${own.join(", ")}.`) : null, ...own_.rows, ...rows,
      where.length ? el("p", "part-quiet cw-handed", `Its work is handed in: ${names(where)}.`) : null, ...linked];
  }

  function hider(told, now) {
    // On a course's own page, the one press that hides it: a course site lists what is no class at all, and nothing it says tells one from
    // the other. Where something of it is still to do, that is said first, since it leaves Home with the course.
    if (!store.inApp() || !api().hide_course) return null;
    const { name, past } = { name: course.name, past: course.past || "" };
    const over = Boolean(past) || overOf((told.due.standing || []).find((one) => !one.past && store.courseKey(one.course) === store.courseKey(name)) || null);
    const todo = past ? 0 : things(told).filter((item) => !item.past && store.courseKey(item.course) === store.courseKey(name) && groupOf(item, now, over) === "todo").length;
    return button("btn small", "Hide this course", async () => {
      if (todo && !(await confirm({ title: `Hide ${name}?`, text: `${count(todo, "thing", "things")} to do in it ${todo === 1 ? "leaves" : "leave"} Home too, and Noir won't tell you of new ones. Nothing changes where the course is listed, and you can show it again.`, yes: "Hide it" }))) return;
      if (!(await places().hideCourse(name, past, true))) return;
      if (course && store.courseKey(course.name) === store.courseKey(name)) course = null;
      toast(`${name} is hidden. It's at the end of the list, under Hidden.`);
      app().render();
    }, "Take it off this list and off Home. Nothing changes where the course is listed.");
  }

  function coursePage(told, now) {
    const past = course.past || "", key = `${past}|${store.courseKey(course.name)}`;  // a course taken twice has a page for each term
    // What it lets the user use AI for comes first on the page of a course they are taking.
    const ruled = (read) => { const rows = quarter || (read && (read.past || read.over)) ? [] : rules().section(course); return rows.length ? [el("div", "cw-head", "AI in this course"), ...rows] : []; };
    const mark = JSON.stringify([(told.connections || []).map((one) => [one.state.checked, one.state.helper ? one.state.helper.mark : one.state.own ? one.state.own.mark : ""]), ((told.sites || {}).sites || []).map((one) => [one.key, one.state, one.checked, one.pages]), places().turned()]);
    if (!sheets[key] || sheets[key].mark !== mark) {
      sheets[key] = { mark, told: sheets[key] ? sheets[key].told : null };
      Promise.resolve(api().course_whole(course.sources, course.name, past)).then((got) => {
        if (!sheets[key] || sheets[key].mark !== mark) return;
        sheets[key].told = got && got.ok ? got : false;
        app().render();
      }).catch(() => {});
    }
    const read = sheets[key].told;
    const space = store.spaceFor(course.of, course.name);
    const toSpace = space ? button("btn small", `Open ${space.name}`, () => app().go(`space/${space.id}`), "The course's Space: its agents, folders and tasks") : null;
    if (!read) {
      const its = lectures().section(course, told, now);  // a course known by its dates alone can have its lectures read all the same
      return el("div", "cw-detail", el("div", "cw-top", el("div", "cw-top-what", el("h2", "", course.name))),
        el("p", "part-quiet", read === null ? "Reading what Noir has of this course." : "Noir hasn't read this course whole: only its dates. Connections lists the ways to have it read whole."),
        el("div", "cw-acts", read === false ? button("btn small", "Open Connections", () => app().go("connections")) : null, toSpace, hider(told, now)),
        el("div", "cw-main", ...sites().section(course), ...ruled(null), ...(its.length ? [el("div", "cw-head", "Lectures"), ...its] : [])));
    }
    const listed = new Map(things(told).flatMap((item) => [item.id, ...(item.merged || [])].map((id) => [id, item])));
    const stand = read.standing ? [read.standing.score ? `${read.standing.score}%` : "", read.standing.grade].filter(Boolean).join(" ") : "";
    // Whose number it is: the course site's own total; its final one, for a course that is over; Noir's own sum, where the site
    // shows none; or Noir's estimate, where another place marks some of the course's work and the site's total leaves that out.
    const whose = !read.standing ? "" : read.standing.estimate ? "Noir\u2019s estimate" : read.standing.sum ? `Noir's sum of your ${count(read.standing.graded, "graded score", "graded scores")}` : read.standing.final ? "Your final grade" : "Your grade so far";
    const estimated = read.standing && read.standing.estimate ? el("p", "part-quiet", `${cap(places().standTitle({ ...read.standing, name: read.place }).replace(/^Noir's estimate /, ""))}`) : null;
    const leftOut = read.standing && read.standing.leaves_out ? el("p", "part-quiet cw-left-out", places().standTitle({ ...read.standing, name: read.place }).replace(/ Open the course to /, " Below, ").replace(/: open the course to set them\./, ": set them below, and Noir will work the grade out.")) : null;
    const head = el("div", "cw-top", el("div", "cw-top-what", el("h2", "", read.full || read.name),
      el("div", "due-sub", el("span", "cw-crumb", [read.name, read.term, read.place].filter(Boolean).join(" · "))),
      stand ? el("div", "cw-scored", el("span", "", whose), el("b", "", stand)) : null,
      estimated, leftOut,
      read.standing && read.standing.sum ? el("p", "part-quiet", `${read.place} shows each score and no total for this course, so Noir added them up the way ${read.place} does. A rule only your instructor keeps is not in it.`) : null,
      !read.standing && read.hides ? el("p", "part-quiet", `${read.place} shows no total for this course, and nothing has been graded yet for Noir to add up.`) : null,
      read.past ? el("p", "part-quiet", read.why) : null));
    const acts = el("div", "cw-acts", read.link ? button("btn small", `Open in ${read.place}`, () => api().open_link(read.link), "Open the course where it is, in your browser") : null, toSpace, hider(told, now));
    const hidden = read.hidden && read.hidden.length ? el("div", "site-hidden", el("b", "", "The syllabus holds words it shows to nobody."), ...read.hidden.map((line) => el("p", "site-hid", `“${line}”`))) : null;
    const weights = read.groups.filter((group) => group.weight || group.count);
    const work = read.work.map((one) => {
      const item = listed.get(one.id) || null;
      const when = one.due ? due.dated({ due: one.due, day: false }).split(",")[0] : "No date";
      const state = one.graded && one.score ? one.score : one.graded ? "Graded" : STANDS[one.state] || (one.due && one.state === "not_handed_in" && due.passed({ due: one.due, day: false, state: one.state }, now) ? "Not handed in" : "");
      const row = button(`cw-work${one.state === "missing" ? " need" : ""}`, [el("span", "cw-work-when", when), el("span", "cw-work-what", one.title), el("span", "cw-work-part", one.group), el("span", "cw-work-state", state)],
        item ? () => { chosen = item.id; course = null; filter = "all"; app().render(); } : null, item ? "Open it" : "Not on the list of what is due now");
      row.disabled = !item;
      return row;
    });
    const materials = read.modules.flatMap((module) => [el("div", "cw-module", module.name), ...module.items.map((one) => el("div", "cw-file", icon(one.type === "File" ? "file" : "note", 14),
      el("span", "cw-file-name", one.title), el("span", "block-meta", one.type.replace(/([a-z])([A-Z])/g, "$1 $2").toLowerCase()),
      one.href ? button("btn small", "Open", () => api().open_link(one.href), "Open it where it is, in your browser") : null))]);
    const part = (name, ...rows) => (rows.filter(Boolean).length ? [el("div", "cw-head", name), ...rows] : []);
    const parted = Boolean(read.grade && read.grade.parts.length);
    const its = part("Lectures", ...lectures().section(course, told, now, read, Boolean(read.past || quarter)));
    return el("div", "cw-detail cw-course-page", head, acts, el("div", "cw-main", ...(read.past || quarter ? [] : sites().section(course)), ...ruled(read),
      ...(lectures().here(told) ? its : []),  // where a place that keeps lectures is connected they lead; else the way to connect one comes last
      // How the grade is made up comes first: it is what the number above rests on. With parts and their shares, each part
      // with what its scores come to, from every place that marks the course's work (gradeParts). With none found, what the
      // course site itself keeps: its own parts and how much work is in each.
      ...part("How the grade is made up", ...gradeParts(read),
        ...(parted ? [] : [weights.length ? el("table", "site-table cw-weights", ...weights.map((group) => el("tr", "",
          el("td", "", group.name), el("td", "", group.weight ? `${group.weight}%` : ""), el("td", "", count(group.count, "piece of work", "pieces of work"))))) : null,
          weights.length && !read.weighted ? el("p", "part-quiet", `${read.place} counts points here, not weighted parts.`) : null]),
        ...(read.syllabus_files || []).filter((file) => !["read", "pictured", "left"].includes(file.state)).map((file) => el("p", "part-quiet", file.state === "waiting" ? `The syllabus links to ${file.name}: Noir has asked for it, to read how the grade is made up.`
          : `The syllabus links to ${file.name}, which Noir couldn't read${file.why ? `: ${file.why}` : "."}`))),
      ...part("Syllabus", hidden, ...syllabusOf(read)),
      ...part("What this course uses", ...usesOf(read)),
      ...part("All its work", ...work),
      ...part("Materials", ...materials),
      ...(lectures().here(told) ? [] : its),
      ...part("What couldn't be read", ...read.trouble.map((one) => el("p", "part-quiet bad", `Its ${one.list}: ${one.why}.`))),
      el("p", "part-quiet site-read", `As ${read.place} shows it${read.read ? `, read ${due.at(read.read, now)}` : ""}.`)));
  }

  function about(stand) {
    // A course's own page, asked for from elsewhere (Home's line for a grade Noir worked out).
    quarter = stand.past || "";
    course = { sources: [stand.source], of: stand.source, name: stand.course, past: quarter };
    app().go("coursework");
    app().render();
  }

  function toCourse(one) {
    // A course's own page, by the course's name alone: from the line of its lectures, and from Home's news of one.
    const told = places().told();
    const mine = (told ? [...told.due.items, ...(told.due.undated || []), ...(told.due.rest || []), ...(told.due.standing || [])] : []).filter((item) => !item.past && store.courseKey(item.course) === store.courseKey(one.name));
    quarter = "";
    course = { sources: [...new Set(mine.flatMap((item) => [item.source, ...(item.links || []).map((each) => each.source)]))], of: one.of || (mine[0] ? places().courseOf(mine[0]) : ""), name: mine[0] ? mine[0].course : one.name };
    app().go("coursework");
    app().render();
  }

  return { formula, page, show, sinceOf, open: openThing, toDraft, readOf, canDraft, draftNow, about, toCourse, toTerm, things, ordered, standing, labelOf, isUnder, takeFor, isLongPaste, SHOWN };
})();
