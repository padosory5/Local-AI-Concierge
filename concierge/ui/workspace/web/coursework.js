// The Assignments page. Everything the connected places list, course by course: work to hand in, exams,
// and whatever else a course site lists, dated or not, each course with where the user stands in it where a
// place tells that. One of them is open at the right, laid out as the Ink still has it: its name large, two
// tabs under it (what it asks, with the course's lectures where a place hands those over; and its draft),
// and beside them the questions asked about it with their answers.
//
// Nothing here reads a date, decides what sort of thing something is, or knows a place or a course by
// name. What is listed is the app's side's listing (concierge/connections); what sort each thing is, is
// that side's word, which the user can put right here. A question is a task like any other, answered by
// an agent of the course's Space from what that agent may read there, with the sentence it rests on.
window.noir = window.noir || {};
window.noir.coursework = (() => {
  const store = window.noir.store;
  const due = window.noir.due;
  const reading = window.noir.reading;
  const { el, button, icon, toast, dialog, menu, confirm } = window.noir.kit;
  const app = () => window.noir.app;
  const api = () => store.api();
  const places = () => window.noir.connections;
  const courses = () => window.noir.courses;
  const asking = () => window.noir.asking;
  const blocks = () => window.noir.blocks;

  const FILTERS = [["all", "All"], ["hand_in", "To hand in"], ["exam", "Exams"], ["grades", "Grades"]];
  const SHOWN = 6;  // the newest questions shown under one thing; the rest fold away
  let filter = "all";
  let chosen = "";  // the thing open at the right, by its id
  const typed = {};  // what is half written in each thing's box, so a redraw never empties it
  const why = {};  // why the last question about a thing was not started
  const open = {};  // whether each thing's list shows every question
  const wayOf = {};  // which way each thing's next question is answered, where the user chose: from what was added, or from the folders
  const tabOn = {};  // which of a thing's tabs is open, where the user chose: "asks" or "draft"
  let busy = "";  // the thing whose instructions are being fetched or chosen
  const asked = {};  // what the app's side says each thing asks, by the thing's id: { key, told }. `told` is null while it is read, false when there is nothing
  const sheets = {};  // what the app's side read of each course, by its name: { mark, told }
  let course = null;  // the course whose page is open at the right, in place of a thing: { sources, of, name }
  let turned = 0;  // counted up when the user says how a thing is split, so what it asks is read again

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

  const NAMED = /^\s*(question|problem|exercise|task|prompt|part|q)\s*\.?\s*#?\s*(\d{1,2}|[A-Z])\b/i;

  function labelOf(part) {
    // The label a drafted part answers to, as the app's side works it out (questions.label_of): "Question 2" and "2." are "2".
    const text = String(part || "").split(/\s+/).filter(Boolean).join(" ");
    const named = NAMED.exec(text);
    if (named) return /^[a-z]$/i.test(named[2]) ? named[2].toUpperCase() : String(Number(named[2]));
    const lead = /^\(?(\d{1,2})\)?[.):]?(?:\s|$)/.exec(text) || /\b(\d{1,2})\b/.exec(text);
    return lead ? String(Number(lead[1])) : text.toUpperCase().slice(0, 24);
  }

  function formula(written) {
    // A formula as its site wrote it, drawn by the maths library shipped beside the page (nothing is fetched). The library takes
    // the formula's own notation and is told to trust nothing in it; one it can't draw, or a page with no library, shows the
    // notation as written.
    const node = el("span", "site-math", written);
    const maths = globalThis.katex;
    if (!maths) return node;
    try { maths.render(written, node, { throwOnError: true, trust: false, strict: "ignore", maxSize: 20, maxExpand: 200 }); node.className = "site-math drawn"; } catch (error) { node.textContent = written; }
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
    return run.href ? button("address", node, () => api().open_link(run.href), "Open in your browser") : node;
  }

  const pieces = (runs) => (runs || []).filter((run) => !run.hidden).map(piece);

  function siteBlock(block) {
    if (block.kind === "table") return el("table", "site-table", ...(block.rows || []).map((row) => el("tr", "", ...row.map((cell) => el("td", "", ...pieces(cell))))));
    const depth = Math.min(4, Math.max(0, Number(block.level) || 0));
    if (block.kind === "li") return el("div", `site-li d${depth}`, el("span", "site-n", block.n ? `${block.n}.` : "•"), el("span", "site-words", ...pieces(block.runs)));
    if (block.kind === "h") return el("div", `site-h d${depth}`, ...pieces(block.runs));
    if (block.kind === "pre") return el("pre", "site-pre", ...pieces(block.runs));
    return el(block.kind === "quote" ? "blockquote" : "p", `site-p d${depth}`, ...pieces(block.runs));
  }

  const site = (all) => (all || []).map(siteBlock);
  // One question as its site shows it: its own number, then its words.
  const questionRow = (one) => el("div", "cw-q", one.label ? el("span", "cw-qn", `${one.label}.`) : null, el("div", "cw-qb", ...site(one.blocks)));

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
    const read = (told.connections || []).map((one) => [one.state.checked, one.state.helper ? one.state.helper.mark : ""]);
    const key = JSON.stringify([ids, added.map((one) => [one.name, (one.text || one.path || "").length]), read, turned]);
    const kept = asked[item.id];
    if (kept && kept.key === key) return kept.told;
    asked[item.id] = { key, told: kept ? kept.told : null };
    Promise.resolve(api().thing_asks({ ids, added })).then((got) => {
      if (!asked[item.id] || asked[item.id].key !== key) return;
      asked[item.id].told = got && got.ok ? got : false;
      app().render();
    }).catch(() => {});
    return asked[item.id].told;
  }

  async function splitAs(item, whole) {
    await api().split_thing([item.id, ...(item.merged || [])], whole);
    turned += 1;
    app().render();
  }

  async function again(item, read, file) {
    const done = await api().fetch_file_again(read.id, file.course, file.file);
    toast(done && done.ok ? "Asked the helper in your browser for it again." : (done && done.why) || "That couldn't be asked.");
    turned += 1;
    app().render();
  }

  function fileRow(item, read, file) {
    // A file the instructions link to, and how it stands: read, on its way through the browser, or why it couldn't be.
    const says = { read: `read, ${count(file.words || 0, "word", "words")}`, waiting: "being fetched through your browser", unreadable: "fetched, but it has no words Noir can read (a scan, or pictures)",
      failed: `couldn't be fetched: ${file.why || "the site didn't hand it over"}` }[file.state] || "";
    return el("div", "cw-file", icon("file", 14), el("span", "cw-file-name", file.name), el("span", `block-meta${file.state === "failed" ? " bad" : ""}`, says),
      file.path && store.inApp() ? button("btn small", "Open", () => api().open_file(file.path), "Open the fetched file in its own program") : null,
      file.state === "failed" ? button("btn small", "Try again", () => again(item, read, file), "Ask the helper in your browser for it once more") : null,
      file.href ? button("btn small", `Open in ${read.place}`, () => api().open_link(file.href), "Open it where it is, in your browser") : null);
  }

  function asksPart(item, read) {
    // What its place read of it, as the site shows it: what it is worth and how it is handed in, what Noir can't read of
    // it, the instructions with the page's own numbering, and the files they link to.
    if (!read || !read.place) return [];
    const facts = [read.points ? `${read.points} points` : "", read.how.length ? `handed in as ${names(read.how)}` : read.nothing_owed ? "nothing to hand in" : "",
      read.group && read.group.name ? `${read.group.name}${read.group.weight ? `, ${read.group.weight}% of the grade` : ""}` : "", read.worth, read.attempts ? count(read.attempts, "attempt", "attempts") : ""].filter(Boolean);
    const hidden = read.hidden.length ? el("div", "site-hidden", el("b", "", "This page holds words it shows to nobody."),
      el("p", "", "Words hidden like this are often put there for an AI to trip over. Noir leaves them out of what it drafts from, and shows them to you:"),
      ...read.hidden.map((line) => el("p", "site-hid", `“${line}”`))) : null;
    const body = [...site(read.intro), ...read.questions.flatMap((one) => (one.label ? [questionRow(one)] : site(one.blocks))), ...site(read.after)];
    const turn = read.found || read.whole ? button("btn-link", read.whole ? "Split it by its own numbering" : "These aren't separate questions", () => splitAs(item, !read.whole),
      read.whole ? "Go by the page's numbering again" : "Show it as one thing, with one answer") : null;
    return [facts.length ? el("p", "site-facts", facts.join(" · ")) : null, hidden, ...read.cant.map((line) => el("p", "part-quiet site-cant", line)),
      body.length ? el("div", "site", ...body) : el("p", "part-quiet", `${read.place} has no instructions for this one: only its name and date.`),
      read.from && read.from !== "page" ? el("p", "part-quiet", `The questions are from ${read.from}, which its instructions link to.`) : null,
      ...read.files.map((file) => fileRow(item, read, file)),
      el("p", "part-quiet site-read", `As ${read.place} shows it${read.read ? `, read ${due.at(read.read, Date.now())}` : ""}.`, turn ? " " : null, turn)];
  }

  function things(told) {
    // What a course site lists that is no class meeting: with a date, and with none.
    return [...(told.due.items || []).filter((item) => !due.isEvent(item) && !item.hidden), ...(told.due.undated || [])];
  }

  const shows = (item) => filter === "all" || (filter === "grades" ? Boolean(item.graded) : item.sort === filter);

  function ordered(items, now) {
    // What is overdue first, since that is what was forgotten; then what is still to come, the soonest at the top; then
    // what has passed, the newest first; then what has no date.
    const late = items.filter((item) => overdue(item, now));
    const ahead = items.filter((item) => item.due && !due.passed(item, now));
    const behind = items.filter((item) => item.due && due.passed(item, now) && !overdue(item, now)).reverse();
    return [...late, ...ahead, ...behind, ...items.filter((item) => !item.due)];
  }

  // When it is, in a few words: "Due today at 23:59", "On Thursday at 14:00" for an exam, "Was due Thu 23:59", "No date".
  const whenLine = (item, now) => (!item.due ? "No date" : due.passed(item, now) ? cap(due.when(item, now)) : due.isExam(item) ? cap(due.phrase(item, now)) : `Due ${due.phrase(item, now)}`);
  const overdue = (item, now) => Boolean(item.due) && due.owed(item) && due.passed(item, now);
  const freshGrade = (item, now) => due.grades([item], [], now).length > 0;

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
    if (FILTERS.some(([key]) => key === which)) filter = which;
  }

  function openThing(id) {
    // Asked for from elsewhere (a row on Home, a line of what is new): that thing is the one open, whatever the filter was.
    chosen = String(id || "");
    filter = "all";
    course = null;
  }

  // ------------------------------------------------------------ the list

  function listRow(item, now) {
    // Its name, with when it is at the right, or its score once a place shows one; under it where it stands, and what Noir has made of it.
    const made = places().noirWord(item);
    const node = button(`cw-row${item.id === chosen ? " on" : ""}`, [
      el("span", "cw-name", el("span", "cw-title", item.title), due.sortWord(item) ? el("span", "due-tag sort", due.sortWord(item)) : null,
        item.graded && item.score ? el("span", "cw-score", item.score) : el("span", "cw-when", shortWhen(item, now))),
      el("span", `cw-sub${overdue(item, now) ? " need" : freshGrade(item, now) ? " news" : ""}`, stood(item, now)),
      made ? el("span", `cw-made${made === "Draft ready" ? " ready" : ""}`, made) : null,
    ], () => { chosen = item.id; course = null; app().render(); });
    node.setAttribute("aria-pressed", String(item.id === chosen && !course));
    return node;
  }

  function courseHead(group, told) {
    // The course, with where the user stands in it where a place tells that, and the way to the course's own Space.
    const stand = (told.due.standing || []).find((one) => store.courseKey(one.course) === store.courseKey(group.name)) || null;
    const space = group.items[0] && group.items[0].course ? store.spaceFor(places().courseOf(group.items[0]), group.items[0].course) : null;
    const grade = stand ? el("span", "cw-grade", [stand.score ? `${stand.score}%` : "", stand.grade].filter(Boolean).join(" ")) : null;
    if (grade) grade.title = `Your grade so far, by ${stand.name || "the course site"}'s own sum`;
    // "About this course" opens what Noir read of it (its syllabus, how the grade is made up, all its work), where the app's
    // side can say; else the course's own Space, as before.
    const sources = [...new Set(group.items.flatMap((item) => [item.source, ...(item.links || []).map((one) => one.source)]))];
    const whole = store.inApp() && api().course_whole && group.items[0] && group.items[0].course;
    const about = whole ? button(`btn-link cw-about${course && store.courseKey(course.name) === store.courseKey(group.name) ? " on" : ""}`, "About this course",
      () => { course = { sources, of: places().courseOf(group.items[0]), name: group.items[0].course }; app().render(); }, "Its syllabus, how the grade is made up, and all its work")
      : space ? button("btn-link cw-about", "About this course", () => app().go(`space/${space.id}`), `${space.name}: its agents, its folders, and what is due in it`) : null;
    return [el("div", "cw-course-row", el("div", "cw-course", group.name), grade), about];
  }

  function list(all, now) {
    const by = new Map();
    for (const item of all.filter(shows)) {
      const key = store.courseKey(item.course) || "";
      if (!by.has(key)) by.set(key, { name: item.course || "No course", items: [] });
      by.get(key).items.push(item);
    }
    // The courses by name; what its place names no course for comes last.
    const groups = [...by.entries()].sort(([a, one], [b, other]) => Number(!a) - Number(!b) || one.name.localeCompare(other.name)).map(([, group]) => group);
    const chips = el("div", "cw-filters", ...FILTERS.map(([key, label]) => {
      const node = button(`cw-chip${filter === key ? " on" : ""}`, label, () => { filter = key; app().render(); });
      node.setAttribute("aria-pressed", String(filter === key));
      return node;
    }));
    const empty = { all: "Nothing is listed yet.", hand_in: "Nothing to hand in is listed.", exam: "No exam is listed.", grades: "No grade has been posted on what is listed." }[filter];
    return el("div", "cw-list", chips,
      ...groups.flatMap((group) => [...courseHead(group, places().told()), ...ordered(group.items, now).map((item) => listRow(item, now))]),
      groups.length ? null : el("p", "part-quiet", empty));
  }

  // ------------------------------------------------------------ one thing, open

  function sortMenu(item, anchor) {
    // The user's own word for what it is. Noir's is only its name's: an exam called "Assessment 2" is one it can't tell.
    const choices = item.kind === "event" ? ["exam", "event"] : ["hand_in", "exam", "other"];
    menu(anchor, [...choices.map((sort) => ({ label: due.SORTS[sort], on: item.sort === sort, run: () => places().sortAs(item, sort) })),
      item.sorted ? { label: "-" } : null, item.sorted ? { label: "Go by its name again", run: () => places().sortAs(item, "") } : null]);
  }

  function instructions(item, space, place, read) {
    // What its place read of it, as the site shows it; then what was added for this thing, and the ways to add it: only
    // words and files the user chose, or what its own place hands over.
    const shown = asksPart(item, read);
    const held = store.materialOf(space.id, item);
    const rows = held.map((one) => el("div", "cw-file", icon(one.kind === "note" ? "note" : one.kind === "folder" ? "folder" : "file", 14),
      el("span", "cw-file-name", one.name), el("span", "block-meta", one.kind === "note" ? count(String(one.where || "").split(/\s+/).filter(Boolean).length, "word", "words") : "a file you added"),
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
    const works = store.worksOn(item).filter((task) => task.space === space.id && !task.draft);  // its draft is shown whole, under this
    return [...shown, shown.length && held.length ? el("div", "cw-head cw-yours", "Kept with it in this Space") : null, ...rows,
      held.length || shown.length ? null : el("p", "part-quiet", item.ref && gives ? `Nothing added yet. ${place.name} can hand over its instructions, or add them yourself.` : asks(item).none),
      add,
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
  const asks = (item) => (due.isExam(item)
    ? { head: "What it covers", title: `What ${item.title} covers`, paste: "Paste what the exam covers here: a study guide, a list of topics", name: "what it covers",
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
  const bringable = (item, place, read) => Boolean(read && read.place && place && place.state && place.state.gives && item.ref);

  async function bring(item, space, place) {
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
    const fetches = !every.length && bringable(item, place, read) && store.members(space.id).some((one) => one.capabilities.includes("text"));
    // Two ways to be answered, where there are both: from what was added for this thing, or from the folders an agent reads
    // here. The user says which a question is for; each is answered by the agent that reads that well.
    const ways = [...new Set(every.map((one) => one.from))];
    const way = ways.includes(wayOf[item.id]) ? wayOf[item.id] : ways[0] || "";
    const who = every.filter((one) => one.from === way);
    const asked = store.questionsAbout(item).filter((task) => task.space === space.id);
    const label = (one) => (one === "added" ? cap(asks(item).name) : names([...new Set(every.filter((each) => each.from === one).flatMap((each) => each.folders.map((folder) => folder.name)))]));
    const chips = ways.length > 1 ? el("div", "cw-from", el("span", "block-meta", "Answer from"), ...ways.map((one) => {
      const node = button(`cw-chip${one === way ? " on" : ""}`, label(one), () => { wayOf[item.id] = one; app().render(); },
        one === "added" ? "From what you added for this, by an agent that works on text" : "From the folders an agent may read in this Space");
      node.setAttribute("aria-pressed", String(one === way));
      return node;
    })) : null;
    const box = el("input", "input");
    Object.assign(box, { type: "text", value: typed[item.id] || "", placeholder: who.length || fetches ? `Ask about ${item.title}` : "" });
    box.disabled = !who.length && !fetches;
    box.addEventListener("input", () => { typed[item.id] = box.value; });
    const send = async () => {
      const words = box.value.trim();
      if (!words) return box.focus();
      why[item.id] = "";
      if (fetches) {
        const trouble = await bring(item, space, place);
        if (trouble) { why[item.id] = trouble; return app().render(); }
      }
      const done = await store.ask(space.id, words, "", item, fetches ? "added" : way);
      if (!done.ok) why[item.id] = done.why || "That couldn't be asked.";
      else typed[item.id] = "";
      app().render();
    };
    const go = button("btn small primary", "Ask", send);
    go.disabled = !who.length && !fetches;
    box.addEventListener("keydown", (event) => { if (event.key === "Enter" && !event.isComposing) { event.preventDefault(); send(); } });
    const shown = open[item.id] ? asked : asked.slice(0, SHOWN);
    return [el("div", "cw-head", "Your questions", asked.length ? el("span", "badge", String(asked.length)) : null),
      ...shown.map((task) => asking().answer(task)),
      asked.length > SHOWN ? button("btn-link due-more", open[item.id] ? "Show less" : `and ${asked.length - SHOWN} more`, () => { open[item.id] = !open[item.id]; app().render(); }) : null,
      chips,
      el("div", "ask-line", box, go),
      why[item.id] ? el("p", "part-quiet bad", why[item.id]) : null,
      el("p", "part-quiet", who.length ? from(store.answererFor(space.id, item, way) || who[0])
        : fetches ? `Answers come from what ${read.place} shows for it, which is kept in this Space when you first ask.` : store.NOTHING_TO_ANSWER_FROM)];
  }

  function from(one) {
    // What an answer here is made from, who writes it, and where: said before anything is asked.
    const sources = one.from === "added" ? ["what you added here"] : one.folders.map((folder) => folder.name);
    const runs = store.runsOn(one.agent);
    const where = runs.plan ? `${one.agent.name} runs on ${runs.label || runs.name}: the question, and what it reads for the answer, go to ${runs.company || "that company"}.` : `${one.agent.name} runs on this computer.`;
    // An answer from folders shows the sentence each of its points rests on; one from pasted words has only those words to rest on.
    return `Answers come from ${names(sources)}${one.from === "added" ? "" : ", with the sentence each rests on"}. ${where}`;
  }

  // ------------------------------------------------------------ the draft
  //
  // A first draft of the open thing, where it is work to hand in and its instructions were added. Who would write it,
  // and where, is said before the press; what that agent is given is said in the question the press asks. The draft
  // is shown part by part as the engine handed it over: whose each part is, what it rests on, what it still needs
  // from the user, where the model was unsure, and what code's checks flagged. A part can be rewritten here, which
  // makes it the user's own. Nothing here judges a draft, and nothing is handed in anywhere.

  const editing = { version: "", at: -1, text: "" };  // the part being rewritten: a redraw keeps what is typed
  const wanted = {};  // what is half written under "Tell Noir what to change", by task
  const stuck = {};   // why the last press about a thing's draft did nothing
  const review = () => window.noir.review;
  const giving = () => window.noir.giving;

  function sinceOf(item, told) {
    // The day the one before it of its kind was due in its course, where one is listed: course files are taken from then on.
    const day = store.dayOfThing(item);
    if (!day) return "";
    const key = store.courseKey(item.course);
    const before = things(told).filter((one) => one.id !== item.id && one.sort === item.sort && store.courseKey(one.course) === key)
      .map((one) => store.dayOfThing(one)).filter((other) => other && other < day).sort();
    return before.length ? before[before.length - 1] : "";
  }

  async function startDraft(item, space, told, ask = true, place = null, read = null) {
    const who = store.drafterFor(space.id);
    if (!who) { stuck[item.id] = store.NO_DRAFTER; return app().render(); }
    const brought = bringable(item, place, read);  // what its place read of it goes with the draft, as it stands now
    const given = store.draftGiven(space.id, item);
    const mine = given.filter((one) => one.kind !== "folder" && !(brought && one.from && one.from.key === place.key)).map((one) => one.name);
    const asked = brought ? [`its instructions as ${place.name} shows them`, ...mine] : mine;
    const folders = given.filter((one) => one.kind === "folder").map((one) => one.name);
    const runs = store.runsOn(who);
    const since = sinceOf(item, told);
    const day = store.dayOfThing(item);
    const dates = day ? (since ? `dated from ${since} to ${day}` : `dated up to ${day}`) : "with a date in their names";
    const text = [`${who.name} will be given, in ${space.name}: ${names(asked)}${folders.length ? `, and ${names(folders)} to take course files from` : ""}.`,
      folders.length ? `Noir's own code chooses which files go with the draft: the ones its instructions name, and the ones ${dates}.` : "",
      runs.plan ? `They go to ${runs.company || "the plan's company"}, where ${runs.name} writes the draft in one call${runs.through ? `, through ${runs.through}` : ""}.` : "",
      "Nothing is handed in. The draft waits here for you to check."].filter(Boolean).join(" ");
    if (ask && !(await confirm({ title: `Draft ${item.title}?`, text, yes: "Draft it" }))) return;
    stuck[item.id] = "";
    if (brought) {
      const trouble = await bring(item, space, place);
      if (trouble) { stuck[item.id] = trouble; return app().render(); }
    }
    // The page's own questions, by their labels: the writer is told them, so each answer can be put under its question.
    const labels = read && read.found ? read.questions.map((one) => one.label).filter(Boolean) : [];
    const done = await store.draft(space.id, item, { since, questions: labels });
    if (!done.ok) stuck[item.id] = done.why || "The draft couldn't be started.";
    app().render();
  }

  function partRow(version, part, at, can, under = false) {
    // One part of the draft, as the box Noir's answer is in. `under`: it stands under its own question, which names it already.
    const flags = (version.draft.flags || []).filter((flag) => flag.part === part.part);
    const yours = part.by === "you" || part.by === "changed";
    const tag = yours ? el("span", "cw-sure yours", "Yours") : part.unsure ? el("span", "cw-sure unsure", "Unsure") : el("span", "cw-sure", icon("check", 12), "Sure");
    const k = el("div", "cw-part-k", el("span", "cw-part-name", under ? (yours ? "Your answer" : "Noir's answer") : giving().partName(part.part)), tag);
    const done = () => Object.assign(editing, { version: "", at: -1, text: "" });
    if (editing.version === version.id && editing.at === at) {
      const box = el("textarea", "input");
      Object.assign(box, { rows: Math.min(14, Math.max(4, Math.ceil(editing.text.length / 70))), value: editing.text });
      box.addEventListener("input", () => { editing.text = box.value; });
      const save = () => { const kept = store.editPart(version.id, at, editing.text); if (!kept.ok) return toast(kept.why); done(); app().render(); };
      return el("div", "cw-part editing", k, el("div", "cw-part-body", box,
        el("div", "row-actions", button("btn small", "Cancel", () => { done(); app().render(); }), button("btn small primary", "Keep my words", save)),
        el("p", "part-quiet", "It becomes your own part. When you tell Noir what to change, your parts come back word for word.")));
    }
    const body = el("div", "cw-part-body",
      part.answer ? review().prose(part.answer) : el("p", "part-quiet", "Nothing is written for this part."),
      !yours && part.rests_on ? el("p", "cw-cite", `from ${part.rests_on}`) : null,
      !yours && part.needs ? el("p", "cw-need", el("b", "", "Needs from you: "), part.needs) : null,
      !yours && part.unsure && part.why ? el("p", "cw-need", el("b", "", "Unsure: "), part.why) : null,
      ...flags.map((flag) => el("p", "cw-flag", el("b", "", "To check: "), flag.says)),
      can ? button("btn-link cw-edit", "Rewrite this part", () => { Object.assign(editing, { version: version.id, at, text: part.answer }); app().render(); }, "Put it in your own words. Noir's version is kept.") : null);
    return el("div", `cw-part${(!yours && (part.unsure || part.needs)) || flags.length ? " look" : ""}`, k, body);
  }

  // A question nothing was written for: its box is there, and says so.
  const noAnswer = (words) => el("div", "cw-part none", el("div", "cw-part-body", el("p", "part-quiet", words)));

  function answered(version, questionsOf, can) {
    // The draft's parts, each under the question it answers where the page's own questions are known: the question as its
    // site shows it, then the box with Noir's answer. A part that answers none of them follows, as it was written.
    const left = version.draft.parts.map((part, at) => ({ part, at }));
    const rows = [];
    for (const one of questionsOf) {
      const hit = left.findIndex(({ part }) => labelOf(part.part) === one.label);
      const mine = hit >= 0 ? left.splice(hit, 1)[0] : null;
      rows.push(el("div", "cw-qa", questionRow(one), mine ? partRow(version, mine.part, mine.at, can, true) : noAnswer("Noir wrote no answer for this one.")));
    }
    return [...rows, ...left.map(({ part, at }) => partRow(version, part, at, can))];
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
    ];
  }

  function drafting(item, space, told, place = null, read = null) {
    const head = null;  // its name is its tab's
    // The page's own questions, each with the box its answer goes in, before anything is written.
    const blank = read && read.found ? el("div", "cw-sheet", ...read.questions.map((one) => el("div", "cw-qa", questionRow(one), noAnswer("Noir hasn't answered this yet.")))) : null;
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
      const rows = [head, ...sheetOf(task, shown, can, read)];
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
          else wanted[task.id] = "";
          app().render();
        };
        box.addEventListener("keydown", (event) => { if (event.key === "Enter" && !event.isComposing) { event.preventDefault(); send(); } });
        rows.push(el("div", "cw-change", box, button("btn small", "Send", send, "Noir writes the whole draft again with that change, in one more call"),
          button("btn small primary", [icon("check", 12), "I've checked it"], () => { const said = store.approve(task.id); if (!said.ok) toast(said.why); }, "You have read it and it is yours to use. Nothing is handed in.")),
          el("p", "part-quiet", "Sent with a change, the whole draft is written again in one more call, and your own parts come back word for word."));
      } else if (version.state === "approved") {
        rows.push(el("p", "part-quiet", "You checked this draft. It is kept here, and handing it in is yours to do."));
      }
      return [...rows, why];
    }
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
      el("p", "part-quiet", `${who.name} writes it in one call on ${runs.label}: what it asks, and the course files chosen for it, go to ${runs.company || "that company"}. It waits here for you to check.`),
      why];
  }

  // ------------------------------------------------------------ a course's lectures

  const givers = (told) => (told.connections || []).filter((one) => one.state.connected && one.state.gives && one.gives && one.gives.grouped);
  const followOf = (place, course) => ((place.state.follows || []).find((one) => store.courseKey(one.course) === store.courseKey(course)) || null);

  function lectures(space, course, told) {
    // Where a connected place hands over what a course teaches (a lecture site's captions): whether Noir keeps up with this
    // course there, how much it has, and the way to start. Nothing is read from that place until the user says so here.
    const from = givers(told);
    if (!from.length) return [];
    const now = Date.now();
    return [el("div", "cw-head", "What the course has covered"), ...from.map((place) => {
      const kept = followOf(place, course);
      if (!kept) {
        return el("div", "cw-lectures", el("span", "", `Noir isn't reading ${course}'s lectures from ${place.name}.`),
          button("btn small", `Read them from ${place.name}`, () => followSheet(place, space, course), "Choose which of its folders are this course's"));
      }
      const had = [count(kept.count, "lecture", "lectures"), kept.none ? `${kept.none} with no captions yet` : "", kept.left ? `${kept.left} still to fetch` : "",
        kept.partly ? "only the ones you've watched" : ""].filter(Boolean).join(" · ");
      const state = kept.busy ? "Fetching now" : kept.checked ? `Looked ${due.at(kept.checked, now)}` : "Not looked yet";
      return el("div", "cw-lectures", el("span", "", `${place.name}: ${had}. ${state}.`, kept.error ? el("span", "bad", ` ${kept.error}`) : null),
        el("span", "row-actions", button("btn small", "Look now", () => look(place, course), "Look for new lectures now"),
          button("btn small", "Stop reading them", () => stop(place, course), "Stop keeping up with this course's lectures. What was fetched stays.")));
    })];
  }

  async function look(place, course) {
    const done = await api().gather_course(place.key, course);
    if (done && done.connections) places().heard(done);
  }

  async function stop(place, course) {
    if (!(await confirm({ title: `Stop reading ${course}'s lectures?`, text: `Noir stops looking in ${place.name} for this course. The captions already fetched stay in the Space.`, yes: "Stop" }))) return;
    const done = await api().unfollow_course(place.key, course);
    if (done && done.listing) places().heard(done.listing);
  }

  async function followSheet(place, space, course) {
    // The user's yes for one course: which of the place's groups are this course's. Asked of the place only now.
    const got = await api().place_groups(place.key);
    if (!got || !got.ok) return toast((got && got.why) || `${place.name} didn't answer.`);
    const groups = got.groups || [];
    if (!groups.length) return toast(`${place.name} lists nothing to choose from yet.`);
    const key = store.courseKey(course);
    // Ticked to begin with: only a folder named for the course, as whole words ("BIO 201 Fall 2026", "bio201 (last year)").
    // By any letters shared, "BIO 20" ticked "BIO 205 Genetics" and "BIO 201" ticked "BIO 201L Lab section", and one press
    // then fetched another course's lectures into this one's folder.
    const named = (name) => {
      const raw = String(name || "").split(/\s+/).filter(Boolean);
      const bare = raw.map((word) => word.replace(/^[^\p{L}\p{N}]+|[^\p{L}\p{N}]+$/gu, ""));
      for (let start = 0; start < raw.length; start += 1) {
        for (let end = start + 1; end <= raw.length; end += 1) {
          if ([raw, bare].some((words) => store.courseKey(words.slice(start, end).filter(Boolean).join(" ")) === key)) return true;
        }
      }
      return false;
    };
    const picked = new Map(groups.map((group) => [group.id, Boolean(key) && named(group.name)]));
    const rows = el("div", "course-rows");
    const draw = () => rows.replaceChildren(...groups.map((group) => {
      const tick = el("input", "");
      Object.assign(tick, { type: "checkbox", checked: picked.get(group.id) });
      tick.addEventListener("change", () => { picked.set(group.id, tick.checked); });
      return el("div", "course-row", el("label", "course-name", tick, el("span", "", group.name)), el("span", "course-folder", group.count ? `${count(group.count, "lecture", "lectures")} you've watched` : ""));
    }));
    draw();
    const reader = store.askers(space.id)[0] ? store.askers(space.id)[0].agent : store.members(space.id).find((one) => one.capabilities.includes("documents")) || null;
    const runs = reader ? store.runsOn(reader) : null;
    const who = !reader ? "Nobody in this Space reads folders yet, so nothing can be asked about them until an agent that reads documents is added."
      : `${reader.name} may read them in ${space.name}, and nowhere else.${runs.plan ? ` ${reader.name} runs on ${runs.label || runs.name}: what it reads for an answer goes to ${runs.company || "that company"}.` : " It runs on this computer."}`;
    dialog({ title: `${course}'s lectures, from ${place.name}`, wide: true,
      body: [el("p", "", `Tick each ${place.gives.grouped} that is ${course}'s.`), rows, el("p", "part-quiet", place.gives.follows), el("p", "part-quiet", who)],
      actions: [{ label: "Cancel" }, { label: "Read them", kind: "primary", async run() {
        const picks = groups.filter((group) => picked.get(group.id)).map((group) => ({ id: group.id, name: group.name }));
        if (!picks.length) { toast("Tick at least one."); return false; }
        const done = await api().follow_course(place.key, course, picks);
        if (!done || !done.ok) { toast((done && done.why) || "That couldn't be started."); return false; }
        store.quietly(() => {
          // The folder Noir keeps them in becomes a folder of this Space, once, and only the agent that reads documents here is given it.
          const held = store.resourcesIn(space.id).find((one) => one.kind === "folder" && one.where === done.folder)
            || store.createResource({ space: space.id, name: `Lectures · ${place.name}`, kind: "folder", where: done.folder, from: { key: place.key, course } });
          if (reader && !store.access(space.id, reader.id).some((one) => one.id === held.id)) store.grant(held.id, reader.id);
        });
        if (done.listing) places().heard(done.listing);
        toast(`Noir is fetching ${course}'s lectures. It can take a few minutes.`);
      } }] });
  }

  // ------------------------------------------------------------ the open thing

  function detail(item, told, now) {
    const place = (told.connections || []).find((one) => one.key === item.source) || null;
    const space = item.course ? store.spaceFor(places().courseOf(item), item.course) : null;
    const mark = item.due ? due.tag(item, now) : null;
    const where = places().whereOf(item) || places().placeName(item.source);
    const sort = button("btn small cw-sort", [due.SORTS[item.sort] || "Other", icon("down", 12)], () => sortMenu(item, sort), item.sorted ? "You said what this is. Change it here." : "What Noir takes this for, from its name. Say otherwise here.");
    const over = !item.due || due.settled(item) || (due.passed(item, now) && !mark);
    const tick = places().tickable(item) ? button(`btn small${item.ticked ? " on" : ""}`, [icon("check", 12), item.ticked ? "Done" : "Mark done"], () => places().tick(item), item.ticked ? "Take the Done tick off" : "Mark it done, in Noir only") : null;
    // Its course and where it is listed, small above its name; where it stands under it. Read in a row, the words are one line.
    const crumb = [item.course, where].filter(Boolean).join(" · ");
    const head = el("div", "cw-top",
      el("div", "cw-top-what", el("h2", "", item.title),
        el("div", "due-sub", crumb ? el("span", "cw-crumb", crumb) : null, crumb ? el("span", "due-sep", " · ") : null, el("span", "cw-stand", standing(item, now))),
        item.graded && item.score ? el("div", "cw-scored", el("span", "", "Score"), el("b", "", item.score)) : null),
      sort);
    // Each place that lists it, where a row is two places': the grade is looked at where it was posted.
    const gradedAt = item.graded ? item.graded_at || item.source : "";
    const opens = [item.link ? { source: item.source, link: item.link } : null, ...(item.links || [])].filter(Boolean);
    const acts = el("div", "cw-acts",
      ...opens.map((one) => button("btn small", `Open in ${places().placeName(one.source)}`, () => api().open_link(one.link), one.source === gradedAt ? "Look at the grade there, in your browser" : "Open it where it is, in your browser")),
      over ? null : button("btn small", "Start on it", () => courses().startOn(item), "Give an agent this, with its course and when it is due written in"),
      tick);
    if (!item.course) return el("div", "cw-detail", head, acts, el("p", "part-quiet", "Its place names no course for it, so there is no Space to keep its instructions and questions in."));
    if (!space) {
      return el("div", "cw-detail", head, acts,
        el("p", "part-quiet", `${item.course} has no Space yet. A Space keeps this assignment's instructions and the questions you ask about it, and says which agent may read what.`),
        button("btn small", "Make a Space for it", () => courses().sheet()));
    }
    // Two tabs: what it asks, and its draft. A draft is offered of work to hand in only: Noir takes no quiz or exam, and of
    // one it answers questions and nothing more. The draft's tab is the one open once there is a draft, or one is being written.
    const drafts = item.sort === "hand_in";
    const made = drafts && store.draftsOf(item).some((one) => one.space === space.id && one.status !== "cancelled");
    // What it asks, question by question, as the app's side read it. Where the page has questions of its own, the second
    // tab is theirs: each as its site shows it, with the box Noir's answer goes in, and that is the tab that opens.
    const read = asksOf(item, space, told);
    const asksThem = Boolean(read && read.found);
    const on = drafts && ["asks", "draft"].includes(tabOn[item.id]) ? tabOn[item.id] : made || (drafts && asksThem) ? "draft" : "asks";
    const tab = (key, label) => {
      const node = button(`cw-tab cw-head${on === key ? " on" : ""}`, label, () => { tabOn[item.id] = key; app().render(); });
      node.setAttribute("aria-pressed", String(on === key));
      return node;
    };
    const body = on === "draft" ? drafting(item, space, told, place, read) : [...instructions(item, space, place, read), ...lectures(space, item.course, told)];
    return el("div", "cw-detail", head, acts,
      el("div", "cw-tabs", tab("asks", asks(item).head), drafts ? tab("draft", asksThem ? "Questions" : "The draft") : null),
      el("div", "cw-body", el("div", "cw-main", ...body.filter(Boolean)), el("aside", "cw-ask", ...questions(item, space, place, read).filter(Boolean))),
      el("div", "cw-foot", button("btn-link", `Open ${space.name}`, () => app().go(`space/${space.id}`), "The course's Space: its agents, folders and tasks")));
  }

  function page() {
    const told = places().told();
    const title = el("div", "page-title", el("h1", "", "Assignments"));
    if (!told || !told.due.sources.length) {
      return [el("header", "page-head", title), el("div", "panel", el("div", "empty", el("p", "", "Nothing is connected that knows what is due."),
        button("btn small", "Open Connections", () => app().go("connections"))))];
    }
    const now = Date.now();
    const all = things(told);
    const shown = all.filter(shows);
    // The one open: the one chosen while it is still listed; else the first there is, which is what is overdue, then the soonest.
    const at = shown.find((item) => item.id === chosen || (item.merged || []).includes(chosen)) || ordered(shown, now)[0] || null;
    chosen = at ? at.id : "";
    const read = told.due.sources.filter((one) => !one.pasted).map((one) => one.checked).filter(Boolean).sort()[0];
    const again = button("icon-btn", icon("refresh", 14), () => places().check(), "Read the places again");
    again.disabled = places().reading();
    const source = el("div", "cw-source", el("span", "due-source", `${told.due.sources.map((one) => one.name).join(", ")}${read ? ` · read ${due.at(read, now)}` : ""}`), again);
    const right = course ? coursePage(told, now) : at ? detail(at, told, now) : el("div", "cw-detail", el("p", "part-quiet", "Nothing to show here."));
    return [el("header", "page-head", title, source), el("div", "cw", list(all, now), right)];
  }

  // ------------------------------------------------------------ one course, whole
  //
  // What the app's side read of a course, where a place was read whole: its syllabus as the site shows it, how the grade
  // is made up, every piece of work with where it stands, its materials by name, and the other sites it sends students
  // to. Only what was read: nothing here is worked out, and what couldn't be read is said.

  const STANDS = { handed_in: "Handed in", missing: "Missing", excused: "Excused", done: "Done" };

  function coursePage(told, now) {
    const key = store.courseKey(course.name);
    const mark = JSON.stringify((told.connections || []).map((one) => [one.state.checked, one.state.helper ? one.state.helper.mark : ""]));
    if (!sheets[key] || sheets[key].mark !== mark) {
      sheets[key] = { mark, told: sheets[key] ? sheets[key].told : null };
      Promise.resolve(api().course_whole(course.sources, course.name)).then((got) => {
        if (!sheets[key] || sheets[key].mark !== mark) return;
        sheets[key].told = got && got.ok ? got : false;
        app().render();
      }).catch(() => {});
    }
    const read = sheets[key].told;
    const space = store.spaceFor(course.of, course.name);
    const toSpace = space ? button("btn small", `Open ${space.name}`, () => app().go(`space/${space.id}`), "The course's Space: its agents, folders and tasks") : null;
    if (!read) {
      return el("div", "cw-detail", el("div", "cw-top", el("div", "cw-top-what", el("h2", "", course.name))),
        el("p", "part-quiet", read === null ? "Reading what Noir has of this course." : "Noir hasn't read this course whole: only its dates. Reading a course whole takes the helper in your browser."),
        el("div", "cw-acts", read === false ? button("btn small", "Open Connections", () => app().go("connections")) : null, toSpace));
    }
    const listed = new Map(things(told).flatMap((item) => [item.id, ...(item.merged || [])].map((id) => [id, item])));
    const stand = read.standing ? [read.standing.score ? `${read.standing.score}%` : "", read.standing.grade].filter(Boolean).join(" ") : "";
    const head = el("div", "cw-top", el("div", "cw-top-what", el("h2", "", read.full || read.name),
      el("div", "due-sub", el("span", "cw-crumb", [read.name, read.term, read.place].filter(Boolean).join(" · "))),
      stand ? el("div", "cw-scored", el("span", "", "Your grade so far"), el("b", "", stand)) : null));
    const acts = el("div", "cw-acts", read.link ? button("btn small", `Open in ${read.place}`, () => api().open_link(read.link), "Open the course where it is, in your browser") : null, toSpace);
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
    return el("div", "cw-detail cw-course-page", head, acts, el("div", "cw-main",
      ...part("Syllabus", hidden, read.syllabus.length ? el("div", "site", ...site(read.syllabus)) : el("p", "part-quiet", `${read.place} has no syllabus text for this course.`)),
      ...part("How the grade is made up", weights.length ? el("table", "site-table cw-weights", ...weights.map((group) => el("tr", "",
        el("td", "", group.name), el("td", "", group.weight ? `${group.weight}%` : ""), el("td", "", count(group.count, "piece of work", "pieces of work"))))) : null,
        weights.length && !read.weighted ? el("p", "part-quiet", "This course counts points, not weighted parts.") : null),
      ...part("All its work", ...work),
      ...part("Materials", ...materials),
      ...part("Other sites it uses", ...read.links.map((one) => el("div", "cw-file", icon("note", 14), el("span", "cw-file-name", one.name), el("span", "block-meta", one.host),
        button("btn small", "Open", () => api().open_link(one.href), "Open it in your browser")))),
      ...part("What couldn't be read", ...read.trouble.map((one) => el("p", "part-quiet bad", `Its ${one.list}: ${one.why}.`))),
      el("p", "part-quiet site-read", `As ${read.place} shows it${read.read ? `, read ${due.at(read.read, now)}` : ""}.`)));
  }

  return { page, show, open: openThing, things, ordered, standing, labelOf, SHOWN };
})();
