"use strict";

// The review: a whole screen for reading what an agent produced and deciding about it.
// The result has the wide column; what was asked, what it was made from, where it came
// from and how the run went sit beside it; Approve and Send back stay at the top however
// far the page is scrolled. A text that was rewritten can be read against what went in,
// and a result that was sent back stays, to be read again or set against the next one.
// Nothing here moves a task on by itself: approving and sending back are the store's.
window.noir = window.noir || {};
window.noir.review = (() => {
  const store = window.noir.store;
  const reading = window.noir.reading;
  const giving = window.noir.giving;
  const { el, button, icon, status, avatar, input, time, day, count, toast, confirm } = window.noir.kit;
  const app = () => window.noir.app;

  // What the person is looking at, per task: which version, which way of reading it, and a note being written.
  const looking = new Map();
  const at = (taskId) => { if (!looking.has(taskId)) looking.set(taskId, { pick: "", held: "", routed: "", last: "", tab: "result", against: "", noting: false, retrying: false, note: "" }); return looking.get(taskId); };
  // Why a send-back carries only the task and the note, by the same reasons the engine says (store.sentWith, NOT_SENT).
  const NOTHING_OF = {
    code: "this version was written by code, not the model",
    no_words: "this version has no words of the model's left once its excerpt numbers are taken out",
    older: "this version was saved before Noir kept the model's own words",
  };
  // What a send-back of the version in review that did not finish left, said on that version.
  const REWRITE = {
    incomplete: () => "The rewrite you asked for ran out of room before it was done, so this version is back for your review.",
    failed: (run) => `The rewrite you asked for failed: ${run.error || "the engine gave no reason."} This version is back for your review.`,
    stopped: (run) => `The rewrite you asked for was stopped${run.error ? `: ${run.error}` : "."} This version is back for your review.`,
  };

  function prose(text) {
    // The result's words as paragraphs and lists, each set as text.
    // An address is something to press, opened by the app's side in the user's own browser:
    // it is never a link the window itself could follow.
    const address = (piece) => button("address", piece.text, () => open({ kind: "link", target: piece.link }), "Open in your browser");
    // A formula is drawn by the maths library shipped beside the page, and shown as it was written where it can't be.
    const { words: said, held } = reading.formulas(text);
    const drawn = (part) => part.split(/\ue000(\d+)\ue001/).map((one, at) => (at % 2 ? window.noir.coursework.formula(held[one].text, held[one].block) : one)).filter((one) => one !== "");
    const words = (line) => reading.inline(line).flatMap((piece) => (piece.link ? [address(piece)] : piece.code ? [el("code", "", piece.text)] : piece.bold ? [el("b", "", ...drawn(piece.text))] : piece.slanted ? [el("i", "", ...drawn(piece.text))] : drawn(piece.text)));
    return el("div", "prose", ...reading.blocks(said).map((block) => {
      if (block.type === "ol" || block.type === "ul") return el(block.type, "", ...block.items.map((item) => el("li", "", ...words(item))));
      if (block.type === "pre") return el("pre", "", block.text);
      if (block.type === "table") return el("table", "", ...block.rows.map((row) => el("tr", "", ...row.map((cell) => el("td", "", ...words(cell))))));
      if (block.type === "h") return el(block.level <= 2 ? "h3" : "h4", "", ...words(block.text));
      return el("p", "", ...words(block.text));
    }));
  }

  async function open(source) {
    // A source is opened by the app's side, in the user's own browser or the document's own program.
    const api = store.api();
    if (!api || !api[source.kind === "link" ? "open_link" : "open_file"]) return toast("Opening needs Noir running as the app.");
    const opened = await (source.kind === "link" ? api.open_link(source.target) : api.open_file(source.target));
    if (!opened) toast(source.kind === "link" ? "That address couldn't be opened." : "That file isn't there any more, or isn't a document.");
  }

  function compared(view, mine) {
    // Two texts side by side, with what went and what is new marked word by word.
    const other = view.compare.find((one) => one.key === mine.against) || view.compare[0];
    const changes = reading.diff(other.text, view.shown.artifact.text);
    const pane = (title, text, runs, mark, words) => el("div", "compare-pane", el("div", "compare-head", el("span", "eyebrow", title), el("span", "block-meta", count(words, "word", "words"))),
      el("div", "compare-text", ...(runs ? runs.map((run) => (run.changed ? el("span", mark, run.text) : run.text)) : [text])));
    const choose = view.compare.length > 1 ? el("div", "segments words", ...view.compare.map((one) => {
      const node = button("segment", one.key === "original" ? "The original" : one.label, () => { mine.against = one.key; app().render(); });
      node.setAttribute("aria-pressed", String(one === other));
      return node;
    })) : null;
    const told = changes ? `${count(changes.gone, "word", "words")} gone, ${count(changes.added, "word", "words")} new, ${changes.kept} kept` : "Too long to mark word by word: shown side by side.";
    return el("div", "compare", el("div", "compare-top", el("span", "part-quiet", told), el("span", "spring"), choose),
      el("div", "compare-panes", pane(`Before · ${other.label}`, other.text, changes && changes.before, "gone", reading.count(other.text)),
        pane(`After · Version ${view.shown.number}`, view.shown.artifact.text, changes && changes.after, "added", view.words)));
  }

  function side(view) {
    const cut = view.shown.artifact.state === "incomplete";
    const part = (title, ...children) => el("section", "part", el("h3", "part-title", title), ...children);
    const quiet = (text) => el("p", "part-quiet", text);
    const asked = view.shown.asked ? el("div", "asked", el("span", "eyebrow", "You asked for a change"), el("p", "", view.shown.asked)) : null;
    const made = view.material.map((one) => {
      const head = el("div", "material-head", icon(one.kind === "note" ? "note" : "file", 14), el("b", "", one.name), one.sample ? el("span", "tag", "Sample") : null, el("span", "spring"),
        one.open ? button("btn small", "Open", () => open({ kind: "file", target: one.open })) : null);
      return el("div", "material", head, el("div", "material-text", one.text));
    });
    // What is behind a source is called what it is: the page's own words only when the page
    // was opened, the search result's when it was not, and neither when the engine never said.
    const behind = (source) => (!source.web ? "The passage it read" : source.read === true ? "The start of the page as it was read" : source.read === false ? "The search result’s own words" : "");
    const from = view.sources.map((source) => el("div", "source-row", el("div", "source-words", el("b", "", source.title), el("span", "", source.where),
      source.note ? el("span", `source-note${source.read === false ? " unread" : ""}`, source.note) : null,
      source.excerpt && behind(source) ? el("details", "source-more", el("summary", "", behind(source)), el("div", "material-text", source.excerpt)) : null),
      source.open ? button("btn small", "Open", () => open(source.open), source.web ? "Open in your browser" : "Open the document") : null));
    const run = view.run;
    const how = run ? [window.noir.blocks.trail(run, "full"),
      quiet(`${run.model || "The built-in model"}${run.seconds ? ` · ${run.seconds} s` : ""}${run.plan ? `${view.way === "web" ? " · searched the web on this computer" : ""} · wrote through ${run.plan.plan}`
        : view.way === "web" ? " · searched the web, wrote on this computer" : " · on this computer"}`)] : [quiet("The record of this run is no longer kept.")];
    // Written on a plan: what went to the company, by name, as the engine wrote it down, and what the plan's app counted.
    const plan = run && run.plan && Array.isArray(run.plan.sent) ? run.plan : null;
    const sent = plan ? part(`Sent to ${plan.company}`, el("ul", "sent-list", ...plan.sent.map((what) => el("li", "", what))),
      quiet(`${plan.app} read ${Number(plan.read || 0).toLocaleString("en-US")} tokens and wrote ${Number(plan.written || 0).toLocaleString("en-US")}, by its own count. Most of what it read is its own instructions.`)) : null;
    return el("aside", "review-side",
      part("The brief", el("div", "brief", view.brief.title ? el("b", "", view.brief.title) : null, view.brief.description ? el("p", view.brief.title ? "" : "whole", view.brief.description) : null), asked),
      part("Worked from", ...(made.length ? made : [quiet(view.way === "web" ? "Nothing of yours: it searched the web." : view.way === "documents" ? "The folder it was given: see the sources below." : "Nothing was attached: only the task's own words.")])),
      view.sources.length ? part(view.way === "web" ? "Sources on the web" : "Sources", ...from)
        // An answer that ran out of room has the sources it got as far as naming; a text task never has any, and says nothing of them.
        : cut && (view.way === "documents" || view.way === "web") ? part(view.way === "web" ? "Sources on the web" : "Sources", quiet("It stopped before it named its sources.")) : null,
      sent, part("How it went", ...how));
  }

  function askAbout(view, kept) {
    // A result kept as a file can be asked about where it was kept: in the Space's Ask box, by an agent that may read
    // that folder there. Where one reads documents but hasn't that folder, giving it is the user's press, said first.
    const space = view.space;
    const bare = (place) => String(place || "").replace(/[\\/]+$/, "").toLowerCase();
    const where = bare(String(kept.path || "").replace(/[\\/][^\\/]*$/, ""));  // the folder it was written into
    const folder = where ? store.resourcesIn(space.id).find((one) => one.kind === "folder" && bare(one.where) === where) : null;
    if (!folder) return null;
    const go = () => { app().go(`space/${space.id}`); requestAnimationFrame(() => document.querySelector(".asking .ask-line input")?.focus()); };
    if (store.askers(space.id).some((one) => one.folders.includes(folder))) return button("btn-link", "Ask about it", go, `Ask ${space.name} about what is in ${folder.name}`);
    const reader = store.members(space.id).find((one) => one.capabilities.includes("documents"));
    if (!reader) return null;
    return button("btn-link", "Ask about it", async () => {
      if (!(await confirm({ title: "Ask about it?", text: `${reader.name} will be able to read ${folder.name} in ${space.name}, and answer from it. Nothing else changes.`, yes: `Let ${reader.name} read it` }))) return;
      const given = store.grant(folder.id, reader.id);
      if (given && given.ok === false) return toast(given.why || "That couldn't be given.");
      go();
    }, `Let ${reader.name} read ${folder.name} here, and ask about it`);
  }

  function keeping(view, mine) {
    // A result that is one to keep as a file (its task was started from a skill that says so). No run writes a
    // file: it is written by the app's side on the person's own press, and where it would go is said first, whole.
    // Not keeping one is as much a choice, so Approve stays, without it.
    const api = store.api();
    const version = view.shown.artifact;
    // A first draft of an assignment is one to keep as well: it is the file the user works on and hands in.
    if (!((view.task.skill && view.task.skill.keeps === "file") || view.task.draft) || !api || !api.keep_result || !view.space) return null;
    if (version.kept) {
      const show = button("btn-link", "Open it", async () => { if (!(await api.open_file(version.kept.path))) toast("It isn't where it was written any more."); });
      return { line: el("p", "review-keep", `Kept as ${version.kept.path}`, show, askAbout(view, version.kept)), button: () => null };
    }
    if (!view.can.approve && version.state !== "approved") return null;
    const folder = view.space.keeps || "";
    const name = giving.keptName(view.task);
    const key = `${version.id}|${folder}|${name}`;
    if (mine.whereKey !== key) {
      // Where it would go is the app's side's answer: a name nothing has yet, in a folder that is there. Asked once for each folder and name.
      Object.assign(mine, { whereKey: key, where: null });
      if (folder) api.keep_where({ folder, name }).then((told) => { if (mine.whereKey === key) { mine.where = told || { ok: false, why: "The folder couldn't be looked at." }; app().render(); } });
    }
    const beside = giving.beside(view.task);
    const names = beside.map((one) => one.name);
    const ready = Boolean(folder && mine.where && mine.where.ok) && !mine.saving;
    const choose = async () => { const place = await api.pick(true); if (place) store.updateSpace(view.space.id, { keeps: place }); };
    const save = async (approveToo) => {
      if (mine.saving) return;
      mine.saving = true;
      const told = await api.keep_result({ folder, name, text: giving.fileText(view.task, version), beside: mine.alone ? [] : beside });
      Object.assign(mine, { saving: false, whereKey: "" });  // the name it took is taken now
      // Not written: nothing is approved either, and the reason is the app's side's own sentence.
      if (!told || !told.ok) { toast((told && told.why) || "It couldn't be saved."); return app().render(); }
      store.keptAs(version.id, told);
      const added = giving.keptIn(view.space.id, told.folder);
      const done = approveToo ? store.approve(view.task.id) : { ok: true };
      const left = (told.left || []).map((one) => `${one.name} was not put beside it: ${one.why}.`).join(" ");
      toast(`${approveToo && done.ok ? "Approved and saved" : "Saved"} as ${told.path}.${left ? ` ${left}` : ""}${added ? ` ${added.name} is now among this Space’s resources.` : ""}`);
      app().render();
    };
    const press = view.can.approve ? "Approve and save" : "Save as a file";
    const withIt = mine.alone || !names.length ? "" : `, and ${names.length < 3 ? names.join(" and ") : `${names.slice(0, -1).join(", ")} and ${names[names.length - 1]}`} beside it`;
    const says = !folder ? `No folder is chosen for what ${view.space.name} keeps as files.` : !mine.where ? "Looking at the folder…"
      : !mine.where.ok ? mine.where.why : `${press} writes ${mine.where.path}${withIt}. Nothing is written until you press it.`;
    const alone = names.length && folder ? button("btn-link", mine.alone ? "Put what it was made from beside it" : "Only the result", () => { mine.alone = !mine.alone; app().render(); }) : null;
    return {
      line: el("p", "review-keep", says, button("btn-link", folder ? "Change the folder" : "Choose a folder", choose), alone),
      button: (label, approveToo) => {
        const node = button("btn primary", [icon("check", 14), label], () => save(approveToo));
        if (!ready) Object.assign(node, { disabled: true, title: folder ? "This folder can't be used. Choose another." : "Choose a folder first." });
        return node;
      },
    };
  }

  function bar(view, mine) {
    const who = view.agent ? el("span", "owner", avatar(view.agent, "sm"), view.agent.name) : el("span", "owner", view.by);
    const where = view.space;
    const back = button("btn-link back", [icon("right", 14), where ? where.name : "Back"], () => app().go(where ? `space/${where.id}` : "home"), "Back to the Space");
    const copy = button("btn", "Copy", async () => {
      try { await navigator.clipboard.writeText(view.shown.artifact.text); toast("Copied."); } catch (error) { toast("It couldn't be copied. Select the text and copy it."); }
    });
    const name = view.agent ? view.agent.name : "It";
    const show = (entry) => { Object.assign(mine, { pick: entry.artifact.id, against: "", noting: false, retrying: false }); app().render(); };
    const send = async () => {
      const was = view.inReview ? view.inReview.artifact.id : "";
      // The version sent back is held on screen while it is written again, whatever newer version there is; `page`
      // lets go of it once that run is over, and the page opens on the version to review: the new one, or this one again.
      Object.assign(mine, { pick: was, held: was });
      const answer = await store.sendBack(view.task.id, mine.note);
      if (answer.ok) Object.assign(mine, { noting: false, note: "", tab: "result" });
      else if (answer.why) toast(answer.why);
      // The run's end can be heard before this answer comes. The page drawn then still had the box open with the
      // note in it, which is no longer held, so it is drawn once more as it now is.
      if (answer.ok) app().render();
    };
    const retry = async (note = "") => {
      const answer = await store.startTask(view.task.id, note);
      if (answer.ok) Object.assign(mine, { retrying: false, note: "", pick: "", tab: "result" });
      else if (answer.why) toast(answer.why);
      if (answer.ok) app().render();
    };
    // Beside the box, Try again goes with what is written there, and needs it: with nothing written it is the plain one.
    const noted = () => (mine.note.trim() ? retry(mine.note) : toast("Say what should be different."));
    const again = button("btn", "Send back", () => { mine.noting = !mine.noting; if (mine.noting && !mine.note && view.rewrite) mine.note = view.rewrite.note; app().render(); });
    // Nobody to write it again: said on the button, which then does nothing.
    if (!view.can.sendBack) Object.assign(again, { disabled: true, title: store.NOBODY_ASSIGNED });
    const stand = view.standing;
    const keep = keeping(view, mine);
    const approve = () => { const done = store.approve(view.task.id); toast(done.ok ? "Approved." : done.why); };
    // The decision is always here, at the top, however long the result is. Decisions are the task's: Approve and Send
    // back on its version in review, Try again on an incomplete task, and on any other version a way to the one that matters.
    const decide = view.can.approve
      ? keep ? [again, button("btn", "Approve without saving", approve), keep.button("Approve and save", true)]
        : [again, button("btn primary", [icon("check", 14), "Approve"], approve)]
      : view.going ? [button("btn", "Stop", () => store.stopRun(view.going.id))]
      // With the note box open there is one Try again, beside the box: two that did different things stood here once.
      : view.retry ? [mine.retrying ? null : button("btn", [icon("play", 14), "Try again"], () => retry()), button("btn", "Try again with a note", () => { mine.retrying = !mine.retrying; app().render(); })]
      : view.inReview && view.shown !== view.inReview ? [button("btn-link", `Version ${view.inReview.number} waits for your review.`, () => show(view.inReview))]
      : view.approved && view.shown !== view.approved ? [button("btn-link", `Version ${view.approved.number} was approved.`, () => show(view.approved))]
      // Approved without a file: it can still be kept as one, by the same press with the same words.
      : keep && view.shown.artifact.state === "approved" ? [keep.button("Save as a file", false)] : [];
    // An answer that ran out of room says why at the top, in the engine's words with its counts.
    const why = view.shown.artifact.state === "incomplete" ? el("p", "review-why", view.shown.artifact.why || "It ran out of room before it was done.",
      view.retry && view.way === "documents" ? " Asked the same way, it will most likely stop at the same place. Try again with a note (for example \u201conly the total\u201d) to ask for less." : "") : null;
    const top = el("div", "review-top", back, el("div", "review-title", el("h1", "", view.task.title),
      el("div", "review-by", who, el("span", "block-meta", `Version ${view.shown.number} of ${view.versions.length} · ${count(view.words, "word", "words")} · ${day(view.shown.artifact.created)}, ${time(view.shown.artifact.created)}`)), why),
      el("span", `status ${stand.tone}`, stand.key === "earlier" ? "An earlier version" : stand.words), copy, ...decide);
    let noting = null;
    const box = (go) => {
      const note = input(mine.note, "What should be different?");
      note.addEventListener("input", () => { mine.note = note.value; });
      note.addEventListener("keydown", (event) => { if (event.key === "Enter" && !event.isComposing) go(); });
      requestAnimationFrame(() => { note.focus(); note.setSelectionRange(note.value.length, note.value.length); });
      return note;
    };
    if (mine.noting && view.can.sendBack) {
      // What goes with the note is said as it is: the version's own words where it has them, else the task and the note alone.
      // A version noted part by part is not written again from itself: every part is read again, with the note.
      const sends = view.inReview && view.inReview.artifact.parts ? "reads all of it again, part by part, with your note; this version is not sent with it"
        : view.sends && view.sends.before ? "writes it again from this version and your note"
        : `starts again from the task and your note, since ${NOTHING_OF[view.sends && view.sends.before_why] || "this version holds none of the model's own words"}`;
      noting = el("div", "review-note", box(send), button("btn", "Cancel", () => { mine.noting = false; app().render(); }), button("btn primary", "Send back", send),
        el("span", "part-quiet", `${name} ${sends}. This version is kept.`));
    } else if (mine.retrying && view.retry) {
      noting = el("div", "review-note", box(noted), button("btn", "Cancel", () => { mine.retrying = false; app().render(); }), button("btn primary", "Try again", noted),
        el("span", "part-quiet", `${name} starts again from the task and your note. What it wrote before ran out of room, and is not sent.`));
    }
    return el("header", "review-bar", top, keep ? keep.line : null, noting);
  }

  function page(taskId, version = "") {
    // `version` comes with the route when a version was asked for by its id (Open on an incomplete run's card, an output).
    const mine = at(taskId);
    if (version !== mine.routed) Object.assign(mine, { routed: version, pick: version, held: "", against: "", tab: "result", noting: false, retrying: false });
    // A version held on screen while it was written again is let go once that run is over, so the page opens on the
    // version to review. One the person picked meanwhile is theirs and stays.
    if (mine.held && (mine.pick !== mine.held || !store.runOf(taskId))) { if (mine.pick === mine.held) mine.pick = ""; mine.held = ""; }
    const view = reading.of(taskId, mine.pick);
    mine.last = view ? view.shown.artifact.id : "";  // the version this page last showed, for `ask`
    if (!view) {
      const task = store.task(taskId);
      return [el("div", "empty", el("p", "", task ? "This task has no result to review yet." : "That task is gone."), button("btn small", "Back", () => app().go(task ? `space/${task.space}` : "home")))];
    }
    if (mine.tab === "compare" && !view.compare.length) mine.tab = "result";
    const tabs = view.compare.length ? el("div", "segments words", ...[["result", "Result"], ["compare", "Before and after"]].map(([key, label]) => {
      const node = button("segment", label, () => { mine.tab = key; app().render(); });
      node.setAttribute("aria-pressed", String(mine.tab === key));
      return node;
    })) : null;
    // Each tab picks its version by id, so a newer incomplete version opens from its own tab whatever the page opens on.
    const which = view.versions.length > 1 ? el("div", "segments words", ...view.versions.map((one) => {
      const marked = one.artifact.state === "incomplete" ? " · incomplete" : one.latest ? " · latest" : "";
      const node = button("segment", `Version ${one.number}${marked}`, () => { Object.assign(mine, { pick: one.artifact.id, against: "", noting: false, retrying: false }); app().render(); }, one.sentBack ? `Sent back: ${one.sentBack}` : "");
      node.setAttribute("aria-pressed", String(one === view.shown));
      return node;
    })) : null;
    // Reading an earlier version says so, and what was asked of the next one; the button goes to the version the page opens on.
    const to = view.first === view.inReview ? "Show the version to review" : view.first === view.approved ? "Show the approved version" : "Show the latest";
    const earlier = view.standing.key === "earlier" ? el("div", "banner", el("span", "", `This is version ${view.shown.number}, kept as it was.${view.shown.sentBack ? ` You sent it back: “${view.shown.sentBack}”` : ""}`),
      view.shown !== view.first ? button("btn small", to, () => { Object.assign(mine, { pick: view.first.artifact.id, against: "" }); app().render(); }) : null) : null;
    // A send-back of the version on screen that did not finish: said once, on that version, with the way on.
    const undone = view.rewrite && view.shown === view.inReview && !view.going && REWRITE[view.rewrite.state]
      ? el("div", "banner", el("span", "", `${REWRITE[view.rewrite.state](view.rewrite)} ${view.can.sendBack ? "Send it back again (your note is in the box), or approve it."
        : "Nobody is assigned to this task now, so it can be approved but not sent back."}`)) : null;
    // A form that broke as it ran out of room: what the model sent, whole, behind a click.
    const raw = view.raw ? el("details", "raw-reply", el("summary", "", "Show the model's whole reply"), el("pre", "", view.raw)) : null;
    // A new version being written shows what the engine says, and nothing more.
    const going = view.going;
    const live = going ? el("div", "review-live", going.approval
      ? el("div", "approval", el("b", "", going.approval.text), el("p", "", going.approval.detail), el("div", "row-actions", button("btn small", going.approval.no, () => store.answerRun(going.id, false)), button("btn small primary", going.approval.yes, () => store.answerRun(going.id, true))))
      : window.noir.blocks.trail(going, "short"), going.text ? el("div", "draft", going.text) : null,
      el("span", "part-quiet", `A new version is being written${going.note ? ` from your note: “${going.note}”` : ""}. The one below is kept.`)) : null;
    const main = el("main", "review-main", el("div", "review-tools", tabs, el("span", "spring"), which), earlier, undone, live,
      mine.tab === "compare" ? compared(view, mine) : el("article", "result", prose(view.shown.artifact.text)), raw);
    return [bar(view, mine), el("div", "review-body", main, side(view))];
  }

  function ask(taskId, version) {
    // The review asked for from elsewhere: a block's Review, a card's Open, an output's block, a panel. The route alone
    // can't say that it was asked for again, so the app tells the page each time. A version named by its id is the one
    // shown, whatever tab was picked since; with none named it is the version the task waits on, not a tab picked on an
    // earlier visit. A version held while it is written again stays held either way.
    const mine = at(taskId);
    // A hold whose rewrite is over is let go here, as the page lets go of it when it is drawn. The page may not have
    // been drawn since (the user walked away during the rewrite), and it then let go of the very version asked for.
    if (mine.held && !store.runOf(taskId)) mine.held = "";
    const next = version || mine.held;
    const view = reading.of(taskId, next);
    // Another version than the page last showed opens on its result with no box, as its tab does: by what the page
    // drew, not by what its choice comes to now, since the version it showed may be gone or no longer the one that
    // waits. The one already on the page is left as the user has it: its box, what is written there, and its tab.
    if ((view ? view.shown.artifact.id : "") !== mine.last) Object.assign(mine, { against: "", tab: "result", noting: false, retrying: false });
    Object.assign(mine, { pick: next, routed: version });
  }

  return { page, prose, open, ask };
})();
