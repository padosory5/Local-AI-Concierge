"use strict";

// Handing in: what goes, how it goes in, and what came of it (25 December 2026, to the five pictures the user said "Build it" to).
//
// It ends where the user's own press begins: the page opens in their own browser, and only they press Submit there. How a thing stands
// where it is handed in, the file, what is left to do on the page and whether it arrived are the app's side's (concierge/hand_in.py);
// this page decides which of the draft's words go (the answers alone, never a note of Noir's), copies them, and says what it is told.
// It names no place, no browser and no plan of its own.

window.noir = window.noir || {};
window.noir.handing = (() => {
  const store = window.noir.store;
  const { el, button, icon, toast, dialog } = window.noir.kit;
  const app = () => window.noir.app;
  const coursework = () => window.noir.coursework;
  const places = () => window.noir.connections;
  const rules = () => window.noir.rules;
  const giving = () => window.noir.giving;
  const due = () => window.noir.due;
  const review = () => window.noir.review;

  let told = null;     // what was opened and how it stands, and whether the helper puts answers in, as the app's side says it
  let asked = false;
  let sheet = null;    // the open sheet, while there is one
  const WAYS = { typed: "Typed into the page", file: "As a PDF", own: "A file of my own" };
  const count = (n, one, many) => `${n} ${n === 1 ? one : many}`;
  const names = (all) => (all.length < 3 ? all.join(" and ") : `${all.slice(0, -1).join(", ")} and ${all[all.length - 1]}`);
  const idsOf = (item) => [item.id, ...(item.merged || [])];

  async function side(what, more) {
    const api = store.api();
    if (!store.inApp() || !api.hand_in) return null;
    try { return await api.hand_in(what, more); } catch (error) { return null; }
  }
  function take(got) {
    if (!got || !Array.isArray(got.opened)) return got;
    const before = JSON.stringify(told);
    told = got;
    if (JSON.stringify(told) !== before) app().render();
    return got;
  }
  async function look() { asked = true; take(await side("")); }
  const ensure = () => { if (!asked && store.inApp()) look(); };
  // Whether answers are put in the hand-in page's box: what is said elsewhere of only reading there is then no longer the whole of it.
  const fills = () => { ensure(); return Boolean(told && told.fill && told.fill.on); };
  // What was opened for one thing, and how it stands since.
  const openedOf = (item) => (told ? told.opened.find((one) => one.ids.some((id) => idsOf(item).includes(id))) : null) || null;

  // ------------------------------------------------------------ what goes

  const called = (label) => (/^(?:\d|[a-z]$)/i.test(label) ? `Question ${label}` : label);
  // A part is headed by its question only where its name begins with one, or is one of the page's own: "Initial post (week 3)" went in as "Question 3".
  const NAMED = /^\s*(?:(?:question|problem|exercise|task|prompt|part|answer|number|no|ex|q)(?![a-z])\s*\.?\s*#?\s*\(?|(?:문제|질문|문항)\s*)\d/i;
  const NUMBERED = /^\s*(?:#\s*)?\(?\d{1,2}(?:[.\-–]\d{1,3}){0,2}[a-z]?(?:[).:]|\s*\((?:[a-z]|[ivx]{2,4})\)|\s*$)/i;
  // "3 takeaways" is no question 3: a number with words right after it is a question's only where the parts count up from 1.
  const COUNTED = /^\s*(\d{1,2})\s+\S/;
  const countsUp = (names) => { const all = names.map((name) => COUNTED.exec(name)).filter(Boolean).map((hit) => Number(hit[1])); return all.length > 1 && all.every((one, at) => one === at + 1); };
  const headed = (name, labels, counts) => {
    const label = coursework().labelOf(name, labels);
    return labels.includes(label) ? /\d/.test(label) : NAMED.test(name) || NUMBERED.test(name) || (counts && COUNTED.test(name));
  };
  // What it is headed by: its question, or, a piece of one, as it was called ("Question 1a").
  const headOf = (name, labels) => {
    const label = coursework().labelOf(name, labels);
    if (labels.includes(label) && !coursework().isUnder(name, label)) return called(label);
    const said = String(name).trim().replace(/[\s.:]+$/, "").replace(/^q\s*\.?\s*#?\s*(?=\d)/i, "");  // "Q1(ii)" is question 1's
    return NAMED.test(said) ? called(/^\d/.test(label) && !coursework().isUnder(name, label) ? label : said) : /^[\d(]/.test(said) ? `Question ${said}` : called(label);
  };

  function goes(version, read) {
    // The draft as it would be handed in: {"pieces": each {"head", "text"}, "holds": the questions that still need something of the user,
    // "out": the ones they left out}. A part that answers a numbered question is headed by it; a post's parts are not. Nothing else of
    // the draft goes: not what a part rests on, nor what it needs, nor a word of Noir's to the user.
    const parts = version.draft.parts.map((part, at) => ({ part, at })).filter(({ part }) => !rules().isCredit(part));
    const labels = read && read.found ? read.questions.map((one) => one.label).filter(Boolean) : [];
    const rows = [];
    const left = parts.slice();
    for (const label of labels) {
      const hits = coursework().takeFor(label, left, labels);
      rows.push(...(hits.length ? hits.map((one) => ({ ...one, name: hits.length === 1 ? called(label) : headOf(one.part.part, labels), head: true })) : [{ part: null, at: -1, name: called(label), label, head: true }]));
    }
    const counts = countsUp(parts.map((one) => one.part.part));
    for (const one of left) {
      const head = headed(one.part.part, labels, counts);
      rows.push({ ...one, name: head ? headOf(one.part.part, labels) : giving().partName(one.part.part), head });
    }
    const heads = rows.length > 1;
    const out = { pieces: [], holds: [], out: [] };
    for (const row of rows) {
      const { part } = row;
      if (part && part.left) { out.out.push(row); continue; }
      const mine = part && (part.by === "you" || part.by === "changed");
      if (!part || !part.answer || (part.needs && !mine)) out.holds.push(row);
      if (part && part.answer) out.pieces.push({ head: heads && row.head ? row.name : "", text: part.answer });
    }
    const credit = version.draft.parts.find((part) => rules().isCredit(part));
    if (credit && credit.answer) out.pieces.push({ head: out.pieces.length && out.pieces.every((one) => one.head) ? credit.part : "", text: credit.answer });
    return { ...out, credit: Boolean(credit && credit.answer) };
  }

  // ------------------------------------------------------------ whether it is offered

  function versionOf(item) {
    // The version the user checked, newest first: the only one that is ever handed over.
    for (const task of store.draftsOf(item)) {
      if (task.status === "cancelled" || store.runOf(task.id) || store.inReview(task.id)) continue;
      const all = window.noir.reading.versions(task.id).filter((one) => one.artifact.draft);
      const checked = all.slice().reverse().find((one) => one.artifact.state === "approved");
      if (checked) return { task, version: checked.artifact, number: checked.number };
    }
    return null;
  }
  const can = (item, read) => Boolean(store.inApp() && store.api().hand_in && item.sort === "hand_in" && !item.no_draft && !item.past && !item.nothing && !item.graded && !window.noir.sites.alone(item) && versionOf(item) && rules().verdict(item, read || undefined).ok);

  function under(item, read) {
    // Under a checked draft: the way to hand it in, or what came of it.
    ensure();
    if (!can(item, read)) return null;
    const was = openedOf(item);
    const again = (label, kind) => button(`btn small${kind ? ` ${kind}` : ""}`, label, () => start(item, read), "See what goes, then open the page. Nothing is handed in until you press Submit there.");
    if (was && was.state === "in") return el("div", "hin-done", icon("check", 14), el("p", "", `${was.place} has it. ${was.says}${was.number ? `, version ${was.number}` : ""}.`), again("Hand it in again"));
    if (was) return el("div", "hin-done", el("p", "", was.state === "not_in" || was.before ? was.says : `You opened its page. Noir says so here when ${was.place} has it.`), again("Open it again", "primary"));
    return el("div", "hin-done", el("p", "", "You checked this draft. Handing it in is yours to do: Noir opens the page with it ready."), again("Hand it in", "primary"));
  }

  // ------------------------------------------------------------ the sheet before the press

  function start(item, read = null) {
    const got = versionOf(item);
    if (!got) return toast("There is no checked draft of this to hand in.");
    if (sheet) sheet.close();
    const box = el("div", "hin");
    const note = el("span", "", "");
    const go = button("btn primary mine", "Open the hand-in page", () => press());
    sheet = { item, read, box, note, go, seen: null, place: "", way: "", own: null, pdf: null, elsewhere: false, writing: null, busy: false, wrong: "", ...got };
    const mine = sheet;
    const shown = dialog({ title: `Hand in ${item.title}`, wide: true, note, body: [box], actions: [{ label: "Not now" }, go], closed: () => { if (sheet === mine) sheet = null; } });
    mine.close = shown.close;
    draw();
    refresh(true);
  }

  // The version may have changed since the sheet opened: a part written here, or the line on AI added.
  const now = () => { const got = versionOf(sheet.item); if (got) Object.assign(sheet, got); sheet.read = coursework().readOf(sheet.item) || sheet.read; return goes(sheet.version, sheet.read); };
  const told_ = () => ({ ids: idsOf(sheet.item), pieces: now().pieces, title: sheet.item.title, course: sheet.item.course, number: sheet.number, version: sheet.version.id });

  async function refresh(ask = false) {
    // How it stands where it is handed in, and what would go as the page takes it. `ask`: the place is asked again beside this.
    const mine = sheet;
    const got = await side("look", { ...told_(), ask });
    if (sheet !== mine || !got) return;
    mine.seen = got;
    if (got.ok) {
      const lines = got.places;
      if (!lines.some((one) => one.key === mine.place)) mine.place = lines.length ? lines[0].key : "";
      const line = lineNow();
      const ways = line ? waysOf(line) : [];
      if (!ways.includes(mine.way)) mine.way = got.formulas && ways.includes("file") ? "file" : ways[0] || "";
    }
    draw();
    if (mine.way === "file") make();
  }

  const lineNow = () => (sheet.seen && sheet.seen.ok ? sheet.seen.places.find((one) => one.key === sheet.place) : null) || null;
  // The ways a place takes it, as this sheet offers them: a file is the PDF Noir makes, where the place takes a PDF, or one of the user's own.
  const waysOf = (line) => (line.hold ? [] : line.ways.flatMap((way) => (way === "file" ? (line.pdf ? ["file", "own"] : ["own"]) : [way])));

  async function make() {
    // The PDF, made once for these very words.
    const mine = sheet;
    const { pieces, holds } = now();
    const key = JSON.stringify([pieces, mine.number]);
    if (!pieces.length || (mine.pdf && mine.pdf.key === key)) return;
    mine.pdf = { key, waiting: true };
    draw();
    const got = await side("pdf", told_());
    if (sheet !== mine || !mine.pdf || mine.pdf.key !== key) return;
    mine.pdf = { key, ...(got || { ok: false, why: "The PDF couldn't be made." }), holds: holds.length };
    draw();
  }

  function choose(way) { sheet.way = way; sheet.wrong = ""; draw(); if (way === "file") make(); }

  function settle(row, how, text = "", pasted = false) {
    // What the user does about a question that needs something of them: their own answer, left out, or as it is.
    const done = store.settlePart(sheet.version.id, row.at, row.part ? row.part.part : row.label || row.name, how, text, pasted);
    if (!done.ok) return toast(done.why);
    sheet.writing = null;
    app().render();
    if (how === "write") window.noir.writing.learn();
    refresh();
  }

  function held(row) {
    const key = `${row.at}/${row.name}`;
    const needs = row.part && row.part.needs ? row.part.needs : "";
    if (sheet.writing && sheet.writing.key === key) {
      const area = el("textarea", "input");
      Object.assign(area, { rows: 4, value: sheet.writing.text });
      area.addEventListener("input", () => { sheet.writing.text = area.value; });
      // Somebody's words pasted in show nothing of how the user writes, here as where a part is rewritten.
      area.addEventListener("paste", (event) => { if (coursework().isLongPaste(event)) sheet.writing.pasted = true; });
      return el("div", "hin-q need write", el("b", "", row.name), needs ? el("span", "", `Needs from you: ${needs}`) : el("span", "", "Nothing is written for it yet."), area,
        el("div", "hin-acts", button("btn small", "Cancel", () => { sheet.writing = null; draw(); }), button("btn small primary", "Keep my words", () => settle(row, "write", sheet.writing.text, sheet.writing.pasted === true))));
    }
    return el("div", "hin-q need", el("b", "", row.name), el("span", "", needs ? `needs something from you: ${needs}` : "has no answer yet."),
      button("btn small", "Leave it out", () => settle(row, "leave"), "It is handed in without this question"),
      row.part && row.part.answer ? button("btn small", "It's fine as it is", () => settle(row, "as_is"), "Hand in what is written for it") : null,
      button("btn small primary mine", "Write it", () => { sheet.writing = { key, text: row.part ? row.part.answer : "" }; draw(); }));
  }

  function facts(line) {
    const at = line.strong ? line.says.indexOf(line.strong) : -1;
    return el("p", "hin-facts", ...(at < 0 ? [line.says] : [line.says.slice(0, at), el("b", "", line.strong), line.says.slice(at + line.strong.length)]));
  }

  function leaves(what) {
    // The PDF as it looks, page by page, and which question each page answers; a question with nothing yet has a page that says so.
    const pdf = sheet.pdf;
    if (!what.pieces.length) return null;
    if (!pdf || pdf.waiting) return el("p", "hin-says", "Making the PDF…");
    if (!pdf.ok) return el("p", "hin-says bad", pdf.why);
    const on = (page) => (pdf.on || []).filter((one) => one.from <= page && page <= one.to).map((one) => one.head);
    return el("div", "hin-leaves", ...pdf.pages.map((page, at) => {
      const picture = el("img", "hin-leaf");
      Object.assign(picture, { src: page.src, alt: `Page ${at + 1}${on(at + 1).length ? `, ${names(on(at + 1))}` : ""}` });
      return el("div", "hin-page", picture, el("span", "", `Page ${at + 1}`));
    }), ...what.holds.filter((row) => !row.part || !row.part.answer).map((row) => el("div", "hin-page", el("div", "hin-leaf empty", el("b", "", row.name)), el("span", "need", "Not written yet"))),
    pdf.more ? el("p", "hin-says", `and ${count(pdf.more, "page", "pages")} more`) : null);
  }

  function ownFile() {
    const pick = async () => {
      const [path] = (await store.api().pick_files()) || [];
      if (path && sheet) { sheet.own = path; sheet.wrong = ""; draw(); }
    };
    const line = lineNow();
    const name = sheet.own ? sheet.own.split(/[\\/]/).pop() : "";
    return el("div", "hin-own", name ? el("b", "", name) : el("span", "", `Handwriting, plots, code, or your own document.${line.takes ? ` ${line.name} takes ${line.takes} for this one.` : ""}`),
      button("btn small", name ? "Choose another" : "Choose a file", pick));
  }

  function draw() {
    if (!sheet) return;
    const what = now(), line = lineNow(), seen = sheet.seen;
    const wants = sheet.elsewhere ? null : rules().wants(sheet.item, sheet.version, sheet.task, sheet.read);
    const file = sheet.way === "file" || sheet.way === "own";
    const rows = [];
    if (!seen) rows.push(el("p", "hin-facts", "Looking at how it stands…"));
    else if (!seen.ok) rows.push(el("p", "hin-facts bad", seen.why));
    else if (!line) rows.push(el("p", "hin-facts", "Noir reads no place that takes this one. Open it where it is handed in, and copy your answer from the draft."));
    else {
      // Which place, where more than one takes it: one that only points to the other is no choice.
      const taking = seen.places.filter((one) => waysOf(one).length || one === line);
      if (taking.length > 1) rows.push(el("div", "hin-ways", ...taking.map((one) => way(one.name, one.key === sheet.place, () => { sheet.place = one.key; sheet.way = ""; refresh(); }))));
      rows.push(facts(line));
      if (line.why) rows.push(el("p", "hin-says", line.why));
    }
    const ways = line ? waysOf(line) : [];
    // How the course wants it said comes before anything goes: the line, ready, or their word that they say it elsewhere.
    if (ways.length && wants && sheet.way !== "own") {
      const area = el("textarea", "input");
      Object.assign(area, { rows: 3, value: wants.line });
      rows.push(el("div", "hin-q need write", el("b", "", `${wants.who} wants you to say how you used AI`), area, el("div", "hin-acts",
        button("btn small", "I say it elsewhere", () => { sheet.elsewhere = true; draw(); }),
        button("btn small primary", "Add it", () => { const done = store.addCredit(sheet.version.id, rules().CREDIT, area.value, wants.line); if (!done.ok) return toast(done.why); app().render(); refresh(); }))));
    }
    if (ways.length) {
      const label = (key) => (key === "file" && !ways.includes("typed") ? "The PDF Noir makes" : WAYS[key]);
      const chooser = el("div", "hin-ways", ...ways.map((key) => way(label(key), key === sheet.way, () => choose(key))));
      const change = button("btn-link", "Change it", () => { const { item } = sheet; sheet.close(); coursework().toDraft(item); });
      const whole = sheet.way === "file" && sheet.pdf && sheet.pdf.ok ? button("btn-link", "Read the PDF", () => review().open({ kind: "file", target: sheet.pdf.path }), "Open it whole, in its own program") : null;
      const paper = el("div", "hin-part", el("div", "hin-head", el("span", "", "This is all that goes"), whole, change),
        sheet.way === "typed" ? el("div", "hin-paper", ...what.pieces.map((one) => el("div", "", one.head ? el("b", "", one.head) : null, review().prose(one.text)))) : sheet.way === "file" ? leaves(what) : ownFile());
      const goods = sheet.way === "own" ? null : el("div", "hin-goods", good(`It's version ${sheet.number}, the one you checked. None of Noir's own notes are in it.`),
        what.credit ? good(`It says how you used AI${rules().verdict(sheet.item, sheet.read || undefined).answer === "say" ? `, as ${sheet.item.course} asks` : ""}.`) : null,
        ...what.out.map((row) => el("div", "hin-good", el("span", "", `${row.name} is left out.`), button("btn-link", "Put it back", () => settle(row, "back")))));
      rows.push(...(file ? [chooser, paper] : [paper]), ...(sheet.way === "own" ? [] : what.holds.map(held)), goods,
        file ? null : el("div", "hin-part", el("div", "hin-head", el("span", "", "How it goes in")), chooser), el("p", "hin-says", ends(line, seen)));
    }
    if (sheet.wrong) rows.push(el("p", "hin-says bad", sheet.wrong));
    sheet.box.replaceChildren(...rows.filter(Boolean));
    // What still stands in the way, in the order it is dealt with, beside the button it holds.
    const waits = !line || !ways.length ? " " : wants && sheet.way !== "own" ? "The line on AI first." : sheet.way === "own" ? (sheet.own ? "" : "Choose your file first.") : what.holds.length ? `${what.holds[0].name} first.` : seen.nothing || seen.long
      || (sheet.way === "file" && !(sheet.pdf && sheet.pdf.ok) ? (sheet.pdf && !sheet.pdf.waiting ? "Choose another way." : "Making the PDF…") : "");
    sheet.go.disabled = Boolean(waits) || sheet.busy;
    sheet.go.textContent = line && file && !ways.includes("typed") ? `Open ${line.name}` : "Open the hand-in page";
    sheet.note.textContent = waits.trim() || (line && line.fresh ? `Noir asked ${line.name} just now.` : line && line.read ? `As ${line.name} had it ${due().at(line.read, Date.now())}.` : "");
  }

  const way = (label, on, run) => { const node = button("hin-way", label, run); node.setAttribute("aria-pressed", String(on)); return node; };
  const good = (words) => el("div", "hin-good", icon("check", 14), el("span", "", words));

  function ends(line, seen) {
    // What the press does, in a sentence true to the way it is set to go.
    if (sheet.way === "typed") {
      const paste = seen.formulas ? " It has formulas, which may not paste as formulas: read it there." : "";
      return line.fills ? `Your browser opens on the page with this in the box. ${line.name} may keep it there as a draft. It's handed in only when you press Submit.`
        : `Your browser opens on the page, and this is copied, ready to paste.${paste} It's handed in only when you press ${line.reply ? "Post Reply" : "Submit"}.`;
    }
    const own = sheet.way === "file" && line.by_page ? `${line.name} will ask which page each question is on, so each one starts a new page. For handwriting, plots or code, use a file of your own. `
      : sheet.way === "file" && seen.formulas && line.ways.includes("typed") ? "It has formulas, and a PDF keeps them as they are. " : "";
    return `${own}Your browser opens on the page, and the folder with your file opens beside it. It's handed in only when you press Submit.`;
  }

  // ------------------------------------------------------------ the press, and what is left to do

  async function copyIt(what) {
    // What was made ready goes on the clipboard, formatting and all where the browser under this window takes that.
    try {
      if (what.html && typeof ClipboardItem === "function" && navigator.clipboard.write) {
        await navigator.clipboard.write([new ClipboardItem({ "text/html": new Blob([what.html], { type: "text/html" }), "text/plain": new Blob([what.text], { type: "text/plain" }) })]);
      } else await navigator.clipboard.writeText(what.text);
      return true;
    } catch (error) {
      try { await navigator.clipboard.writeText(what.text); return true; } catch (again) { return false; }
    }
  }

  async function press() {
    const mine = sheet;
    const line = lineNow();
    if (!line || mine.busy) return;
    mine.busy = true; mine.wrong = ""; draw();
    const file = mine.way === "typed" ? "" : mine.way === "own" ? mine.own : mine.pdf.path;
    const what = file ? { text: file, html: "" } : { text: mine.seen.text, html: mine.seen.html };
    const ask = { ...told_(), key: mine.place, way: mine.way, path: file, on: mine.way === "file" && mine.pdf.on ? mine.pdf.on : [] };
    const copied = await copyIt(what);  // first, while the press is still theirs: what is on the clipboard is there whatever the page does
    const got = await side("open", ask);
    mine.busy = false;
    if (!got || !got.ok) { mine.wrong = (got && got.why) || "The page couldn't be opened."; if (sheet === mine) draw(); return; }
    mine.close();
    after(mine, got, what, copied, () => side("open", ask));
    look();
  }

  // One step's words as the page draws them: what the page there calls a thing in bold, a key as a key.
  const runs = (step) => step.flatMap((one, at) => [at && one.k && step[at - 1].k ? " " : null, one.k ? el("kbd", "", one.k) : one.b ? el("b", "", one.b) : one.t]).filter(Boolean);

  function after(was, got, what, copied, open) {
    const file = was.way !== "typed", helper = got.how === "helper";
    const how = el("p", "dialog-text", "");
    const say = (words) => { how.textContent = words; };
    say(helper ? "The page is opening in your browser." : `The hand-in page for ${was.item.title} is open in your browser. ${["No", "One", "Two", "Three", "Four"][got.steps.length] || got.steps.length} things are left, all of them yours:`);
    const list = el("div", "hin-steps", ...got.steps.map((step, at) => el("div", "hin-step", el("b", "", String(at + 1)), el("span", "", ...runs(step)))));
    const again = button("btn small", "Open the page again", async () => { const more = await open(); if (!more || !more.ok) toast((more && more.why) || "The page couldn't be opened."); });
    const copy = button("btn small", "Copy it again", async () => toast(await copyIt(what) ? "Copied." : "It couldn't be copied."));
    const fill = told && told.fill;
    const offer = !file && !helper && fill && fill.here && !fill.on && was.seen.places.some((one) => one.key === was.place && one.can_fill) ? el("div", "hin-offer",
      el("div", "", el("b", "", "Want step 2 done for you?"), el("span", "", "Noir's helper for your browser can put the answer in the box. You set it up once. It can't press Submit.")),
      button("btn small", "Show me how", () => { shown.close(); fillSheet(); })) : null;
    const item = was.item;
    const mark = !got.tells && places().tickable(item) && !item.ticked ? button("btn small", "Mark it done", () => { places().tick(item); shown.close(); }, "In Noir only") : null;
    const shown = dialog({ title: helper ? "Your answer is on its way in" : file ? "Your file is ready" : copied ? "Your answer is copied" : "The page is open",
      body: [how, copied || helper ? null : el("p", "hin-says bad", `It couldn't be copied. ${file ? `Your file is at ${what.text}` : "Select it in the draft and copy it."}`), helper ? null : list, el("div", "hin-acts", copy, again), offer].filter(Boolean),
      note: got.tells ? `Noir looks at ${got.place} again soon, and tells you when it's there.` : `Noir can't see at ${got.place} whether it was handed in. Mark it done when it is.`, actions: [mark, { label: "Done", kind: "primary" }].filter(Boolean) });
    if (helper) follow(got.order, say, () => shown.pane.isConnected);
  }

  async function follow(order, say, there) {
    // How the helper's filling goes, as it tells it, for as long as this sheet is up.
    for (let turn = 0; turn < 260 && there(); turn += 1) {
      const got = await side("filled", { order });
      if (got && got.says) say(got.says);
      if (got && got.how && got.how !== "opened") return;
      await new Promise((done) => setTimeout(done, 900));
    }
  }

  // ------------------------------------------------------------ the helper that puts it in, off until they switch it on

  function fillSheet() {
    const fill = told && told.fill;
    if (!fill) return;
    const tick = el("input", "");
    tick.type = "checkbox";
    const go = button("btn primary", fill.go, async () => {
      const got = take(await side("fill", { on: true, agreed: tick.checked }));
      if (!got || !got.ok) return toast((got && got.why) || "That couldn't be switched on.");
      shown.close();
      stepsSheet();
    });
    go.disabled = true;
    tick.addEventListener("change", () => { go.disabled = !tick.checked; });
    const shown = dialog({ title: fill.title, body: [el("ul", "hin-told", ...fill.told.map((one) => el("li", "", one))), el("p", "conn-weigh", icon("warn", 14), el("span", "", fill.warning)), el("label", "check-line", tick, el("span", "", fill.agree))], actions: [{ label: "Not now" }, go] });
  }

  function helperSteps(fill) {
    const copy = button("btn small", "Copy", async () => toast(await copyIt({ text: fill.folder, html: "" }) ? "Copied." : "It couldn't be copied. Select the text and copy it."), "Copy the folder's place");
    return [fill.old ? el("p", "dialog-text", "The helper in your browser is an older one. On your browser's extensions page, press the reload arrow on it.") : el("ol", "hin-told", ...fill.steps.map((step) => el("li", "", step))),
      el("div", "fact conn-copy", el("span", "fact-label", "The helper's folder"), el("span", "fact-value", fill.folder), copy, store.api().show_helper ? button("btn small", "Show it", () => store.api().show_helper(), "Open that folder") : null)];
  }

  function stepsSheet() {
    const { fill } = told;
    if (fill.there && !fill.old && fill.sites.length) return toast("Switched on. Noir's helper is in your browser already.");
    dialog({ title: "Add the helper to your browser, once", body: helperSteps(fill), note: "Until it is there, your answer is copied as it is now.", actions: [{ label: "Done", kind: "primary" }] });
  }

  function section(set) {
    // Among the settings: whether the helper puts answers in, and how it stands. Nothing where this computer can't have it.
    ensure();
    const fill = told && told.fill;
    if (!fill || !fill.here) return null;
    const box = el("input", "");
    Object.assign(box, { type: "checkbox", checked: fill.on });
    box.addEventListener("change", async () => {
      if (!fill.on && !fill.agreed) { box.checked = false; return fillSheet(); }
      const got = take(await side("fill", { on: !fill.on }));
      if (got && !got.ok && got.why) toast(got.why);
      app().render();
      if (got && got.ok && got.fill.on) stepsSheet();
    });
    const stands = !fill.on ? "Off: your answer is copied, and you paste it. It never presses Submit either way."
      : fill.old ? "The helper in your browser is an older one. Load it again from its folder." : fill.there ? (fill.sites.length ? `Ready for ${names(fill.sites)}. Quizzes, timed work and other sites are never filled.` : "The helper is in your browser. Open your course site and let it in there.")
      : "Waiting for the helper: it is added to your browser once, and works while that is open.";
    return set("Handing in", el("div", "set-lines", el("label", "set-line", el("span", "", fill.title), box, el("small", "", stands))),
      fill.on && (!fill.there || fill.old) ? el("div", "settings-actions", button("btn", "How to add it", stepsSheet)) : null);
  }

  // ------------------------------------------------------------ Home

  const itemOf = (one) => { const all = places().told() && places().told().due; return all ? [...(all.items || []), ...(all.undated || []), ...(all.rest || [])].find((item) => idsOf(item).some((id) => one.ids.includes(id))) || null : null; };

  function needs() {
    // A page that was opened and whose place still has nothing: what is easiest to forget, a tab left open with an answer in it.
    ensure();
    return (told ? told.opened : []).filter((one) => one.state === "not_in").map((one) => ({ one, item: itemOf(one) })).filter(({ item }) => item && !item.past && !item.ignored && !due().settled(item) && !item.graded).map(({ one, item }) => el("div", "row attention need whole",
      el("span", "need-dot"), el("div", "row-two", el("span", "row-words", `${one.title} isn't handed in yet`), el("span", "row-why", one.says)),
      button("btn small", "Leave it", async () => take(await side("drop", { ids: one.ids })), "Noir says no more of this one"),
      button("btn small primary", "Open it again", () => { coursework().toDraft(item); start(item); })));
  }

  function news(now) {
    // What arrived where it is handed in, since the start of yesterday.
    ensure();
    const start = new Date(now); start.setHours(0, 0, 0, 0); start.setDate(start.getDate() - 1);
    return (told ? told.opened : []).filter((one) => one.state === "in" && Date.parse(one.in) >= start.getTime()).reverse().map((one) => button("news-row",
      [el("span", "news-what", `${one.place} has ${one.title}`), el("span", "news-sub", [one.says, one.number ? `version ${one.number}` : "", one.course].filter(Boolean).join(" \u00b7 "))],
      () => { const item = itemOf(one); if (item) coursework().toDraft(item); }, "Open it on the Assignments page"));
  }

  function heard() {
    // The places were read again: what was opened may have arrived, and the open sheet says how it stands now.
    if (asked) look();
    if (sheet && sheet.seen) refresh();
  }

  // What a thing asks was read after its sheet opened: which question each part answers is known now.
  function read(item) { if (sheet && sheet.seen && sheet.item.id === item.id) refresh(); }

  // Back from the browser: the place of what was opened is looked at now.
  if (window.addEventListener) window.addEventListener("focus", async () => { if (told && told.opened.some((one) => one.state !== "in")) take(await side("back")); });

  return { can, under, start, goes, needs, news, section, heard, read, told: () => told, fills, fillSheet };
})();
