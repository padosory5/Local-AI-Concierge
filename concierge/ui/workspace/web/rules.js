// AI in your courses (25 December 2026): what each course lets the user use AI for. The app's side finds the lines in the
// syllabus and keeps what the user said they come to (concierge/ai_rules.py); this page shows the lines, asks, and offers a
// draft only where the user's own answer allows one. The app's side holds every start to the same answer.
// It names no place, plan or company of its own: those come with what it is told.
window.noir = window.noir || {};
window.noir.rules = (() => {
  const store = window.noir.store;
  const due = () => window.noir.due;
  const { el, button, icon, dialog, toast } = window.noir.kit;
  const app = () => window.noir.app;
  const side = (what, told) => (store.api() && store.api().ai_rules ? store.api().ai_rules(what, told) : null);

  let told = null;   // what the app's side last said: each course with its lines, what Noir takes them to mean, and the user's answer
  let asked = false;
  const whole = {};  // the rules shown to their last sentence, by course

  const SHOWN = 5;   // sentences of a rule shown before "and 3 more"
  const NAMED = 4;   // parts of a draft called by name; of more, only how many
  const CREDIT = "How I used AI";  // the part of a draft that says so
  const STANDS = 0.3;  // of a part's words still Noir's: fewer, and the user wrote it anew
  // The six answers: as the user says it, what Noir then does, and as Home says it.
  const ANSWERS = {
    study: ["Not in what I hand in", "Noir explains and quizzes you. It never drafts.", "Not in what you hand in"],
    differs: ["It differs by assignment", "Before each first draft, Noir shows you that assignment's own words.", "It differs by assignment"],
    ask: ["Only if I ask first", "No drafts until you say your instructor agreed.", "Only if you ask first"],
    say: ["Fine, if I say how I used it", "Noir drafts, and has the line you need to add ready.", "Fine, if you say how"],
    fine: ["Fine", "Noir drafts when you press Draft it.", "Fine"],
    none: ["No AI at all", "Noir only shows dates, files and grades here.", "No AI at all"],
  };
  const DRAFTS = { study: "Not allowed, so Noir won't", differs: "It differs, so Noir asks you each time", ask: "Not until your instructor agreed", say: "Fine, and you say how you used it", fine: "Fine", none: "Not allowed, so Noir won't" };

  const called = (label) => { const name = window.noir.giving.partName(label); return /^(?:Question|Part|Problem|Exercise|Q)\b/.test(name) ? name : `“${name}”`; };
  const names = (all) => (all.length < 3 ? all.join(" and ") : `${all.slice(0, -1).join(", ")} and ${all[all.length - 1]}`);
  const day = (when) => { const at = Date.parse(when || ""); return Number.isNaN(at) ? "" : due().dated({ due: when, day: false }).split(",")[0].replace(/^\w+ /, ""); };
  const today = (when) => { const at = due().at(when, Date.now()); return /^\d\d:/.test(at) ? `today ${at}` : at; };

  // ------------------------------------------------------------ what is known

  function take(got) {
    if (!got || !Array.isArray(got.courses)) return got;
    told = got;
    app().render();
    return got;
  }
  async function look() { asked = true; take(await side("")); }
  const ensure = async () => { if (!asked && store.inApp()) await look(); };
  const act = async (what, more) => {
    const got = take(await side(what, more));
    if (got && got.ok === false && got.why) toast(got.why);
    return Boolean(got && got.ok !== false);
  };

  // By its name now, or one another place gives it: a Space made before the course site was connected still has the old one.
  const rowOf = (course) => {
    if (!told || !course) return null;
    const key = store.courseKey(course);
    return told.courses.find((one) => one.key === key) || told.courses.find((one) => (one.also || []).some((name) => store.courseKey(name) === key)) || null;
  };
  const off = (course) => { const row = rowOf(course); return Boolean(row && row.answer === "none"); };
  const OFF = (course) => `You said ${course} allows no AI at all, so Noir answers nothing here. If that changed, change it on the course's page.`;

  function verdict(item, read) {
    // Whether a draft of a thing may be started, and why not. `read`: what the thing asks, with its own words on AI, which come
    // before its course's; null where nothing was read of it. Left out, only the course is looked at, as a list of things does.
    const row = item ? rowOf(item.course) : null;
    if (!told || !item || !item.course) return { ok: true, state: "", row, said: null, lines: [], mark: "", answer: "" };
    const own = read === undefined ? null : (read && read.ai) || { lines: [], mark: "" };
    const all = [item.id, ...(item.merged || [])].map((id) => told.things[id]).filter((one) => one && (!own || one.mark === own.mark)).sort((one, other) => (one.when < other.when ? 1 : -1));
    // Said of a thing that had no words of its own, it gives way to a course answer given since that allows less (AIRules.hold, the same).
    const said = all.find((one) => one.mark || !row || !["none", "study", "ask"].includes(row.answer) || (row.when || "") < one.when) || null;
    const lines = own ? own.lines : [];
    const answer = said ? said.answer : row ? row.answer : "";
    const as = (state) => ({ ok: !state, state, row, said, lines, mark: own ? own.mark : "", answer });
    if (!said && row && row.answer === "none") return as("none");
    if (!said && lines.length) return as("own");
    if (answer === "study") return as("no");
    if (answer === "ask") return as((said || row).agreed ? "" : "ask");
    if (answer === "differs") return as(own ? "differs" : "");
    return as(!answer && row && row.state === "found" ? "unsaid" : "");
  }

  // Whether "Draft it" is offered beside a thing: not where they said drafts aren't allowed, nor before their instructor agreed.
  const offers = (item) => !["no", "none", "ask"].includes(verdict(item).state);

  async function pass(item, read) {
    // Before a draft is started: the question is put where it is still open, and the draft goes on only if the answer allows it.
    await ensure();
    for (let turn = 0; turn < 3; turn += 1) {
      const now = verdict(item, read);
      if (now.ok) return true;
      if (now.state === "unsaid" ? !(await askCourse(now.row)) : now.state === "own" || now.state === "differs" ? !(await askThing(item, now)) : true) return false;
    }
    return false;
  }

  function goes(item, read) {
    // Said in the question before a course's first draft: what its rule is known to be.
    if (!told) return "";
    const { row, answer, said } = verdict(item, read);
    if (answer) return `You said AI is ${answer === "say" ? "fine here if you say how you used it" : answer === "ask" ? "fine here now that your instructor agreed" : "fine here"}${said ? ", for this one" : ""}.`;
    return row && row.state === "silent" ? `Noir found nothing about AI in ${row.course}'s syllabus.` : `Noir hasn't read a syllabus for ${item.course}, so it can't say what it allows.`;
  }

  // ------------------------------------------------------------ the instructor's own words

  function quote(lines, from, key = "", link = "") {
    if (!lines.length) return [];
    const open = whole[key] || lines.length <= SHOWN + 1;
    return [el("q", "", (open ? lines : lines.slice(0, SHOWN)).join(" ")),
      open ? null : button("btn-link", `and ${lines.length - SHOWN} more sentences`, (event) => { whole[key] = true; const at = event && event.target; if (at && at.closest && at.closest(".dialog")) { at.previousElementSibling.textContent = lines.join(" "); at.remove(); } else app().render(); }),
      el("small", "", from, link ? button("btn-link", "Open the syllabus", () => store.api().open_link(link), "See it where it is, in your browser") : null)];
  }
  const placed = (row) => `From ${names(row.from)}${row.place ? ` at ${row.place}` : ""}${row.read ? `, read ${today(row.read)}` : ""}`;
  const youSaid = (one, means = "") => `you said ${one.answer === means ? "Noir read it right" : `“${ANSWERS[one.answer][2]}”`}${one.when ? ` on ${day(one.when)}` : ""}`;

  // ------------------------------------------------------------ the question

  function sheet({ title, lines, from, text, kinds, save }) {
    // Whether an answer was saved. Nothing is picked for them, and Save waits for a pick.
    return new Promise((done) => {
      let picked = "", kept = false;
      const picks = kinds.map((kind) => {
        const one = button("air-pick", [el("b", "", ANSWERS[kind][0]), el("span", "", ANSWERS[kind][1])], () => {
          picked = kind;
          picks.forEach((each, at) => each.setAttribute("aria-pressed", String(kinds[at] === kind)));
          keep.disabled = false;
        });
        one.setAttribute("aria-pressed", "false");
        return one;
      });
      const keep = button("btn primary", "Save", async () => {
        if (!picked || keep.disabled) return;
        keep.disabled = true;
        kept = await save(picked);
        if (kept) shown.close(); else keep.disabled = false;
      });
      keep.disabled = true;
      const shown = dialog({ title, wide: true, note: "Only you can say this. You can change it later.", closed: () => done(kept),
        body: [lines.length ? el("div", "air", ...quote(lines, from, title)) : null, el("p", "dialog-text", text), el("div", "air-picks", ...picks)].filter(Boolean),
        actions: [{ label: "Not now" }, keep] });
    });
  }

  function askCourse(row) {
    const text = row.was ? `These words changed since you said “${ANSWERS[row.was][0]}”. Read them and say again.`
      : row.answer ? `You said “${ANSWERS[row.answer][0]}”. Say what it is now.`
      : row.state !== "found" ? (row.state === "silent" ? "Noir found nothing about AI in its syllabus. If your instructor told you something, say it here." : "Noir hasn't read a syllabus for it. If you know its rule, say it here.")
      : row.means ? `Noir takes this to mean “${ANSWERS[row.means][0]}”. You read it and say.` : "Noir isn't sure what this means for drafts. You read it and say.";
    return sheet({ title: `What does ${row.course} let you use AI for?`, lines: row.lines, from: placed(row), text, kinds: Object.keys(ANSWERS), save: (answer) => act("say", { course: row.course, answer }) });
  }

  function askThing(item, now) {
    const text = now.lines.length ? "This assignment has its own words on AI, and they come before the course's. You read them and say."
      : `You said it differs by assignment in ${item.course}, and Noir found nothing about AI in what this one asks. If you know, say it here.`;
    return sheet({ title: `What does ${item.title} let you use AI for?`, lines: now.lines, from: "From what it asks", text, kinds: ["study", "ask", "say", "fine"], save: (answer) => act("say", { course: item.course, answer, thing: item.id, mark: now.mark }) });
  }

  // ------------------------------------------------------------ Home

  function word(row) {
    if (row.answer || row.means) return ANSWERS[row.answer || row.means][2];
    return row.reading ? "Noir is reading it" : row.state === "found" ? "Read it with Noir" : row.state === "silent" ? "Its syllabus doesn't say" : "No syllabus read";
  }
  const open = (row) => (row.state === "found" && !row.answer && !row.means && !row.reading ? askCourse(row) : window.noir.coursework.toCourse({ name: row.course, of: row.of }));

  function home() {
    // Told once, course by course: after "Got it" it is on each course's page, and only a rule that is new or changed comes back here.
    if (!asked) look();
    const rows = told ? told.courses.filter((one) => one.fresh && !window.noir.connections.isAway(one.course)) : [];
    if (!rows.length) return null;
    const read = rows.map((one) => one.read).filter(Boolean).sort().pop();
    return el("section", "home-news", el("p", "side-label", el("span", "", "AI in your courses"), button("btn-link", "Got it", () => act("seen"), "It stays on each course's page")),
      ...rows.map((row) => button("air-line", [el("b", "", row.course), el("span", row.state === "found" && !row.answer && !row.means && !row.reading ? "need" : "", word(row))], () => open(row), "Read its words, and say what they allow")),
      el("p", "side-fine", `Read from your syllabuses${read ? ` ${today(read)}` : ""}. Say whether Noir read them right on each course's page.`));
  }

  function needs() {
    // What Home says needs the user: a rule Noir can't tell the meaning of, and one whose words changed since they answered.
    if (!asked) look();
    return (told ? told.courses : []).filter((row) => !window.noir.connections.isAway(row.course) && row.state === "found" && !row.answer && !row.reading && (row.was || !row.means)).map((row) => el("div", "row attention need",
      el("span", "need-dot"), el("div", "row-two", el("span", "row-words", row.was ? `${row.course}: its rule on AI changed` : `${row.course}: read its rule on AI with Noir`),
        el("span", "row-why", row.was ? "It won't draft there until you say what the new words allow." : "Noir found the lines and isn't sure what they mean. It won't draft there until you say.")),
      button("btn small primary", "Read it", () => askCourse(row))));
  }

  // ------------------------------------------------------------ the course's page

  function confirmed(row) {
    return el("div", "air-ask", el("p", "", "Did Noir read that right?"), button("btn small", "It says something else", () => askCourse(row)),
      button("btn small primary", "That's right", () => act("say", { course: row.course, answer: row.means })));
  }

  function section(course) {
    if (!asked) look();
    if (!told) return [];
    const row = rowOf(course.name) || { course: course.name, state: "unread", lines: [], from: [], unread: [], answer: "", means: "", was: "" };
    const as = row.answer || row.means;
    const line = (what, says, not) => el("div", `air-row${not ? " off" : ""}`, el("span", "", what), el("span", "", says));
    const means = as ? el("div", "air-means", line("Ask Noir about a reading, or have it quiz you", as === "none" ? "Not allowed, so Noir won't" : as === "ask" || as === "differs" ? "You can" : "Fine", as === "none"),
      line("Have Noir draft what you hand in", as === "ask" && row.agreed ? "Fine, your instructor agreed" : DRAFTS[as], ["study", "none"].includes(as))) : null;
    const change = (words, more = []) => el("div", "air-ask", el("p", "", words), ...more, button("btn small", row.answer ? "Change it" : "Say what it allows", () => askCourse(row)));
    const none = row.state === "silent" ? "Noir found nothing about AI in its syllabus." : row.unread.length ? `Its syllabus links to ${names(row.unread)}, which Noir hasn't read.` : "Noir hasn't read a syllabus for this course.";
    return [el("div", "air", ...quote(row.lines, placed(row), row.key, row.link), row.lines.length ? null : el("p", "", none), means,
      row.answer ? change(`${youSaid(row, row.means).replace(/^y/, "Y")}.`, row.answer === "ask" && !row.agreed ? [button("btn small primary", "My instructor agreed", () => act("agreed", { course: row.course }))] : [])
        : row.reading ? el("p", "part-quiet", "Noir is reading what it means.")
        : row.was ? el("div", "air-ask", el("p", "", `These words changed since you said “${ANSWERS[row.was][2]}”.`), button("btn small primary", "Read it and say", () => askCourse(row)))
        : row.means ? confirmed(row)
        : row.lines.length ? el("div", "air-ask", el("p", "", "Noir isn't sure what this means for drafts. It won't draft here until you say."), button("btn small primary", "Say what it allows", () => askCourse(row)))
        : change("If your instructor told you something, say it here."))];
  }

  // ------------------------------------------------------------ one assignment

  function chipsFor(item, help) {
    // What Noir can still do towards writing one it may not draft: each asks a question that asks for no answer to hand in.
    const chip = (label, words, way) => (help.ways.includes(way) ? button("btn small", label, () => help.ask(words, way), "Asked beside this, with your other questions") : null);
    return [chip(help.label ? `Explain what question ${help.label} wants` : "Explain what it wants", `Explain what ${help.label ? `question ${help.label}` : "this"} asks for, in plain words. Don't answer it.`, "added"),
      chip("Find it in my course files", `Where do the course files cover this? ${help.topic || item.title}`, "folders"),
      chip("Quiz me on it", "Ask me three short questions that test whether I understand what this needs. Don't give the answers.", "added")].filter(Boolean);
  }

  function held(item, read, help = null) {
    // In place of its draft, where none may be started: the words, why, and what Noir can do instead or needs first. Null where a draft
    // may be. With no `help` there is a draft already, made before they said so: it stays as it is, under this.
    const now = verdict(item, read || undefined);
    if (now.ok) return null;
    const row = now.row, chips = help ? chipsFor(item, help) : [];
    const mine = now.said || now.state === "own" || now.state === "differs";
    const said = now.said || (row && row.answer ? row : null);
    const lines = mine ? now.lines : row.lines;
    const from = mine ? `From what it asks${now.said ? ` · ${youSaid(now.said)}` : ""}` : `${row.course}'s rule, from ${names(row.from)}${said ? ` · ${youSaid(said, row.means)}` : ""}`;
    const again = () => (mine ? askThing(item, now) : askCourse(row));
    const quiet = el("p", "part-quiet", "If the rule changed, or your instructor told you something else, ", button("btn-link", `change it for ${mine ? "this one" : row.course}`, again), ".");
    const card = (...more) => el("div", "air", ...quote(lines, from, `${item.id}/held`), ...more);
    const untold = lines.length ? "" : `You said ${mine ? "this one" : row.course} ${now.state === "none" ? "allows no AI at all" : "doesn't allow AI in what you hand in"}. `;
    if (!help && ["no", "none"].includes(now.state)) return [card(el("p", "", `${untold}This draft was written before you said so. Noir writes no more of it.`)), quiet];
    if (now.state === "none") return [card(el("p", "", `${untold}So Noir doesn't draft this one, and answers no questions about it.`)), quiet];
    if (now.state === "no") return [card(el("p", "", `${untold}So Noir doesn't draft this one.${chips.length ? " It can still help you get ready to write it:" : ""}`), chips.length ? el("div", "air-chips", ...chips) : null), quiet];
    if (now.state === "ask") {
      return [card(el("div", "air-ask", el("p", "", `You said AI is only allowed here if you ask first. Once your instructor agreed, say so and Noir can draft it.`),
        button("btn small primary", "My instructor agreed", () => act("agreed", { course: item.course, ...(now.said ? { thing: [item.id, ...(item.merged || [])].find((id) => told.things[id]) } : {}) })))), quiet];
    }
    if (now.state === "unsaid" && row.means && !row.was) return [card(el("p", "", `Noir takes this to mean “${ANSWERS[row.means][2]}”. It drafts nothing here until you say.`), confirmed(row))];
    return [card(el("div", "air-ask", el("p", "", now.state === "own" ? "This assignment has its own words on AI. Noir drafts it once you say what they allow." : now.state === "differs" ? `You said it differs by assignment in ${item.course}, and Noir found nothing about AI in what this one asks.`
      : "Noir isn't sure what this means for drafts. It drafts nothing here until you say."), button("btn small primary", "Say what it allows", again)))];
  }

  // Under a draft that may be written by an assignment's own answer: what they said, and the way to change it.
  function own(item, read) {
    const now = verdict(item, read || undefined);
    return now.ok && now.said ? el("p", "part-quiet", `Of using AI in this one, ${youSaid(now.said)}. `, button("btn-link", "Change it", () => askThing(item, now))) : null;
  }

  // ------------------------------------------------------------ saying how it was used

  const isCredit = (part) => part.part === CREDIT;
  const wordsIn = (text) => String(text || "").toLowerCase().match(/[\p{L}\p{N}]+/gu) || [];
  function stands(before, after) {
    // How much of Noir's wording is still there: the share of its words found in the user's.
    const had = wordsIn(before), left = new Map();
    for (const one of wordsIn(after)) left.set(one, (left.get(one) || 0) + 1);
    const kept = had.filter((one) => { const n = left.get(one) || 0; if (n) left.set(one, n - 1); return n > 0; }).length;
    return had.length ? kept / had.length : 0;
  }

  function used(version, task, item) {
    // A true sentence, from the draft's own record and nothing else: which model wrote it, and what became of each part.
    const chain = [];
    for (let one = version; one && !chain.includes(one); one = one.from ? store.artifact(one.from) : null) chain.push(one);
    const runs = store.runsOf(task.id).filter((run) => chain.some((one) => one.run === run.id));
    const models = [...new Set(runs.map((run) => (run.plan ? run.plan.model : run.model)).filter(Boolean))].reverse();
    const kinds = { rewrote: [], edited: [], wrote: [], kept: [] };
    for (const part of version.draft.parts) {
      if (isCredit(part)) continue;
      const name = called(part.part);
      const was = part.by === "noir" ? null : chain.map((one) => one.draft && one.draft.parts.find((each) => each.part === part.part && each.by === "noir")).find(Boolean);
      kinds[part.by === "noir" ? "kept" : !was ? "wrote" : stands(was.answer, part.answer) < STANDS ? "rewrote" : "edited"].push(name);
    }
    const all = Object.values(kinds).flat().length;
    const [only] = Object.keys(kinds).filter((kind) => kinds[kind].length === all);
    const which = (kind) => (all <= NAMED ? names(kinds[kind]) : `${kinds[kind].length} of its ${all} parts`);
    const mine = [kinds.rewrote.length ? `rewrote ${which("rewrote")}` : "", kinds.edited.length ? `edited ${which("edited")}` : "", kinds.wrote.length ? `wrote ${which("wrote")} myself` : "", kinds.kept.length ? `kept ${which("kept")} as drafted` : ""].filter(Boolean);
    const told = mine.some((one) => one.includes(" and ")) && mine.length > 1 ? `${mine.slice(0, -1).join(", ")}, and ${mine[mine.length - 1]}` : names(mine);
    const what = !only ? `I ${told}.` : only === "kept" ? "I kept its wording." : only === "rewrote" ? (all === 1 ? "I rewrote it." : "I rewrote every part of it.") : only === "edited" ? (all === 1 ? "I edited it." : "I edited every part of it.") : "Its words are my own.";
    const questions = store.questionsAbout(item).some((one) => store.runsOf(one.id).some((run) => run.state === "done"));
    return `I used ${models.length ? names(models) : "an AI model"}, through Noir, for a first draft of this${runs.length > 1 ? " and to write it again with changes I asked for" : ""}. ${what}${questions ? " I also asked Noir questions about it." : ""}`;
  }

  const typed = {};  // the line as the user is changing it, by version, with the one it was made from

  function wants(item, version, task, read) {
    // The line a course wants, where this draft hasn't it yet or it is no longer true: {"line", "who", "there": the one it has}. Null where nothing is missing.
    const now = verdict(item, read || undefined);
    if (now.answer !== "say" || !version.draft || !["review", "approved"].includes(version.state)) return null;
    const line = used(version, task, item);
    const there = version.draft.parts.find(isCredit) || null;
    if (there && (there.wrote ? there.wrote === line : there.answer === line)) return null;  // it is in the draft, and still true
    return { line, there, who: now.said ? item.title : now.row.course };
  }

  function credit(item, version, task, read) {
    // Where the course wants the user to say how they used AI, the line that says it, ready to add. Nothing is added until they press.
    const now = verdict(item, read || undefined);
    const missing = wants(item, version, task, read);
    if (!missing) return null;
    const { line, there } = missing;
    const mine = typed[version.id] && typed[version.id].of === line ? typed[version.id] : (typed[version.id] = { of: line, says: line });
    const box = el("textarea", "input");
    Object.assign(box, { rows: 3, value: mine.says });
    box.addEventListener("input", () => { mine.says = box.value; });
    const copy = async () => { try { await navigator.clipboard.writeText(box.value); toast("Copied."); } catch (error) { toast("It couldn't be copied. Select the text and copy it."); } };
    const add = () => { const done = store.addCredit(version.id, CREDIT, box.value, line); if (!done.ok) return toast(done.why); delete typed[version.id]; app().render(); };
    const lines = now.said ? now.lines : now.row.lines;
    return el("div", "air", el("b", "", there ? "Your draft changed since you said how you used AI" : `${now.said ? item.title : now.row.course} wants you to say how you used AI`),
      ...quote(lines, now.said ? "From what it asks" : placed(now.row), `${item.id}/credit`), box,
      el("div", "air-ask", el("p", "", "Written by code from this draft's own record: who wrote which part. Change it if you did more outside Noir."),
        button("btn small", "Copy it", copy), button("btn small primary", there ? "Put it in place" : "Add it to the draft", add)));
  }

  return { ensure, heard: look, told: () => told, verdict, offers, pass, goes, off, OFF, home, needs, section, held, own, credit, wants, used, isCredit, ANSWERS, CREDIT };
})();
