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
  const { el, button, icon, status, avatar, input, time, day, count, toast } = window.noir.kit;
  const app = () => window.noir.app;

  // What the person is looking at, per task: which version, which way of reading it, and a note being written.
  const looking = new Map();
  const at = (taskId) => { if (!looking.has(taskId)) looking.set(taskId, { pick: "", tab: "result", against: "", noting: false, note: "" }); return looking.get(taskId); };

  function prose(text) {
    // The result's words as paragraphs and lists, each set as text.
    // An address is something to press, opened by the app's side in the user's own browser:
    // it is never a link the window itself could follow.
    const address = (piece) => button("address", piece.text, () => open({ kind: "link", target: piece.link }), "Open in your browser");
    const words = (line) => reading.inline(line).map((piece) => (piece.link ? address(piece) : piece.bold ? el("b", "", piece.text) : piece.text));
    return el("div", "prose", ...reading.blocks(text).map((block) => {
      if (block.type === "ol" || block.type === "ul") return el(block.type, "", ...block.items.map((item) => el("li", "", ...words(item))));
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
      quiet(`${run.model || "The built-in model"}${run.seconds ? ` · ${run.seconds} s` : ""}${view.way === "web" ? " · searched the web, wrote on this computer" : " · on this computer"}`)] : [quiet("The record of this run is no longer kept.")];
    return el("aside", "review-side",
      part("The brief", el("div", "brief", view.brief.title ? el("b", "", view.brief.title) : null, view.brief.description ? el("p", view.brief.title ? "" : "whole", view.brief.description) : null), asked),
      part("Worked from", ...(made.length ? made : [quiet(view.way === "web" ? "Nothing of yours: it searched the web." : view.way === "documents" ? "The folder it was given: see the sources below." : "Nothing was attached: only the task's own words.")])),
      view.sources.length ? part(view.way === "web" ? "Sources on the web" : "Sources", ...from) : null,
      part("How it went", ...how));
  }

  function bar(view, mine) {
    const who = view.agent ? el("span", "owner", avatar(view.agent, "sm"), view.agent.name) : el("span", "owner", view.by);
    const where = view.space;
    const back = button("btn-link back", [icon("right", 14), where ? where.name : "Back"], () => app().go(where ? `space/${where.id}` : "home"), "Back to the Space");
    const copy = button("btn", "Copy", async () => {
      try { await navigator.clipboard.writeText(view.shown.artifact.text); toast("Copied."); } catch (error) { toast("It couldn't be copied. Select the text and copy it."); }
    });
    const send = async () => {
      const answer = await store.sendBack(view.task.id, mine.note);
      if (answer.ok) Object.assign(mine, { noting: false, note: "", pick: "", tab: "result" });
      else if (answer.why) toast(answer.why);
    };
    const word = { review: ["To review", "wait"], approved: ["Approved", "done"] }[view.shown.artifact.state] || ["An earlier version", "off"];
    // The decision is always here, at the top, however long the result is.
    const decide = view.can.approve
      ? [button("btn", "Send back", () => { mine.noting = !mine.noting; app().render(); }), button("btn primary", [icon("check", 14), "Approve"], () => { store.approve(view.task.id); toast("Approved."); })]
      : view.going ? [button("btn", "Stop", () => store.stopRun(view.going.id))] : [];
    const top = el("div", "review-top", back, el("div", "review-title", el("h1", "", view.task.title),
      el("div", "review-by", who, el("span", "block-meta", `Version ${view.shown.number} of ${view.versions.length} · ${count(view.words, "word", "words")} · ${day(view.shown.artifact.created)}, ${time(view.shown.artifact.created)}`))),
      el("span", `status ${word[1]}`, word[0]), copy, ...decide);
    let noting = null;
    if (mine.noting && view.can.sendBack) {
      const note = input(mine.note, "What should be different?");
      note.addEventListener("input", () => { mine.note = note.value; });
      note.addEventListener("keydown", (event) => { if (event.key === "Enter" && !event.isComposing) send(); });
      requestAnimationFrame(() => { note.focus(); note.setSelectionRange(note.value.length, note.value.length); });
      noting = el("div", "review-note", note, button("btn", "Cancel", () => { mine.noting = false; app().render(); }), button("btn primary", "Send back", send),
        el("span", "part-quiet", `${view.agent ? view.agent.name : "It"} writes it again from this version and your note. This version is kept.`));
    }
    return el("header", "review-bar", top, noting);
  }

  function page(taskId) {
    const mine = at(taskId);
    const view = reading.of(taskId, mine.pick);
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
    const which = view.versions.length > 1 ? el("div", "segments words", ...view.versions.map((one) => {
      const node = button("segment", `Version ${one.number}${one.latest ? " · latest" : ""}`, () => { mine.pick = one.latest ? "" : one.artifact.id; mine.against = ""; app().render(); }, one.sentBack ? `Sent back: ${one.sentBack}` : "");
      node.setAttribute("aria-pressed", String(one === view.shown));
      return node;
    })) : null;
    // Reading an earlier version says so, and what was asked of the next one.
    const earlier = view.shown.latest ? null : el("div", "banner", el("span", "", `This is version ${view.shown.number}, kept as it was.${view.shown.sentBack ? ` You sent it back: “${view.shown.sentBack}”` : ""}`),
      button("btn small", "Show the latest", () => { mine.pick = ""; app().render(); }));
    // A new version being written shows what the engine says, and nothing more.
    const going = view.going;
    const live = going ? el("div", "review-live", going.approval
      ? el("div", "approval", el("b", "", going.approval.text), el("p", "", going.approval.detail), el("div", "row-actions", button("btn small", going.approval.no, () => store.answerRun(going.id, false)), button("btn small primary", going.approval.yes, () => store.answerRun(going.id, true))))
      : window.noir.blocks.trail(going, "short"), going.text ? el("div", "draft", going.text) : null,
      el("span", "part-quiet", `A new version is being written${going.note ? ` from your note: “${going.note}”` : ""}. The one below is kept.`)) : null;
    const main = el("main", "review-main", el("div", "review-tools", tabs, el("span", "spring"), which), earlier, live,
      mine.tab === "compare" ? compared(view, mine) : el("article", "result", prose(view.shown.artifact.text)));
    return [bar(view, mine), el("div", "review-body", main, side(view))];
  }

  return { page, prose, open };
})();
