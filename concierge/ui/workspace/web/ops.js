"use strict";

// Operations: what every agent is doing, on one screen. Each task in hand has a column,
// and its run is drawn down the column as connected nodes: a node is a stage the engine
// told or planned (reading.flow), under it hang the things its steps said they read or
// found, and what the user does (the yes a run asks for, the review a result waits for)
// is a node of its own, with its buttons on it. Under the columns is what has finished.
// Everything here is drawn from the run's record and holds nothing of its own: no node
// is supposed, and nothing moves by itself but the kit's clock on the step under way.
window.noir = window.noir || {};
window.noir.ops = (() => {
  const store = window.noir.store;
  const reading = window.noir.reading;
  const { el, button, icon, glyph, avatar, seconds, since, time, day, count, toast } = window.noir.kit;
  const blocks = window.noir.blocks;
  const app = () => window.noir.app;

  // How a step stands, said the same on the screen, in the legend and in the panel.
  const WORDS = { done: "Done", running: "Running", asking: "Needs you", queued: "Waiting its turn", failed: "Failed", stopped: "Stopped", incomplete: "Ran out of room",
    skipped: "Not reached", upcoming: "Upcoming", told: "Told" };
  const LEGEND = ["done", "running", "asking", "queued", "failed", "incomplete", "skipped", "upcoming"];
  const MAX_KIDS = 8;       // things shown under one node; the rest are counted
  const MAX_FINISHED = 8;   // finished runs shown under the columns; all of them are under Activity
  const WRITES = ["write", "parts"];  // the stages whose words are shown as they come: the answer being written, a long text being noted part by part
  const MAX_READY = 6;

  const ahead = (node) => node.status === "upcoming" || node.status === "skipped";
  const last = (view) => view.nodes[view.nodes.length - 1];
  const resultOf = (run) => store.all("artifacts").find((one) => one.run === run.id) || null;

  // In hand: a run that has not ended, or the run that made the version its task waits on. After a send-back
  // that did not finish, that is the run that made the version sent back, which is in review again.
  function inHand(run) {
    if (!run.ended) return true;
    const result = resultOf(run);
    return Boolean(result && store.inReview(result.task) === result);
  }

  // A run whose end still stands: the newest of a task still failed, or still incomplete. Either is the one thing
  // under Finished still to be done, so it comes before newer finished work.
  const stillStands = (run) => store.stillFailed(run) || (run.state === "incomplete" && store.runsOf(run.task)[0] === run && (store.task(run.task) || {}).status === "incomplete");

  function standing(run, view) {
    // Where a run stands, in a word, read from its nodes: nothing here is decided by the page.
    const has = (status) => view.nodes.some((node) => node.status === status);
    if (!run.ended) {
      if (run.state === "stopping") return { key: "stopped", words: "Stopping" };
      if (has("asking")) return { key: "asking", words: "Needs your yes" };
      if (has("queued")) return { key: "queued", words: "Waiting its turn" };
      if (has("running")) return { key: "running", words: "Working" };
      return { key: "upcoming", words: "Starting" };
    }
    if (last(view).status === "asking") return { key: "asking", words: "Result to review" };
    if (run.state === "incomplete") return { key: "incomplete", words: "Incomplete" };
    if (run.state === "failed") return { key: "failed", words: "Failed" };
    if (run.state === "stopped") return { key: "stopped", words: "Stopped" };
    const line = last(view).line;
    if (line === "Cancelled") return { key: "stopped", words: "Cancelled" };
    if (last(view).gone) return { key: "stopped", words: "Result deleted" };
    return { key: "done", words: line.startsWith("Sent back") ? "Sent back" : line === "Kept" ? "Kept" : "Approved" };
  }

  function agentNow(one) {
    // What an agent is doing, for the list at the left: its run's own standing, else what waits.
    if (one.paused) return { key: "paused", words: "Paused", sub: "Not being given work" };
    const runs = store.runsBy(one.id).filter((run) => !run.ended);
    const run = runs.find((it) => it.approval) || runs.find((it) => it.state !== "queued") || runs[0];
    if (run) {
      const view = reading.flow(run);
      const at = standing(run, view);
      const what = store.task(run.task);
      return { key: at.key, words: at.words, sub: at.key === "running" ? view.now : what ? what.title : "" };
    }
    const tasks = store.tasksOf(one.id);
    const waits = tasks.filter((task) => task.status === "review").length;
    if (waits) return { key: "free", words: "Free", sub: `${count(waits, "result waits", "results wait")} for your review` };
    const failed = tasks.find((task) => task.status === "failed");
    if (failed) return { key: "failed", words: "A task failed", sub: failed.title };
    // An answer that ran out of room waits on the user as a failure does: Try again, or with a note, is theirs to press.
    const cut = tasks.find((task) => task.status === "incomplete");
    if (cut) return { key: "incomplete", words: "Ran out of room", sub: cut.title };
    const open = tasks.filter(store.open).length;
    if (open) return { key: "free", words: "Free", sub: `${count(open, "task", "tasks")} not started` };
    return { key: "free", words: "Free", sub: store.runsBy(one.id).length ? "Nothing in hand" : "Nothing given yet" };
  }

  // ------------------------------------------------------------ a run as nodes

  function shortly(kid) {
    // The few words beside a thing under a node: for a page, how it went, without its date.
    if (kid.status === "running") return "reading";
    if (kid.passage || !kid.sub) return "";
    return kid.page ? kid.sub.split(" · ").pop() : kid.sub;
  }

  function kidRow(run, kid) {
    const side = shortly(kid);
    const row = el("div", `kid ${kid.status}`, glyph(kid.status, 12), el("span", "kid-words", kid.text), side ? el("i", "", side) : null);
    row.title = kid.title || kid.text;
    return blocks.selectable(row, "step", `${run.id}:${kid.id}`);
  }

  function kidsBox(run, node) {
    if (!node.kids.length) return null;
    const more = node.kids.length - MAX_KIDS;
    return el("div", "kids", ...node.kids.slice(0, MAX_KIDS).map((kid) => kidRow(run, kid)), more > 0 ? el("div", "kid more", `and ${more} more`) : null);
  }

  function acts(run, node) {
    // What only the user can do is done on its node: the engine's own two answers, or the review.
    if (node.approval) {
      return el("div", "node-acts", button("btn small primary", node.approval.yes, () => store.answerRun(run.id, true)), button("btn small", node.approval.no, () => store.answerRun(run.id, false)));
    }
    if (node.key === "review" && node.status === "asking") return el("div", "node-acts", button("btn small primary", "Review", () => app().review(node.task)));
    return null;
  }

  function took(node) {
    // How long a step took, by the engine's clock; the one under way counts on. A step over in an instant has no time worth saying.
    if (node.you) return null;  // the user's own wait is not work: the panel says how long, the column does not count it at them
    if (node.since) return el("span", "node-time", since(node.since));
    return node.seconds !== null && node.seconds >= 0.1 ? el("span", "node-time", seconds(node.seconds)) : null;
  }

  function nodeBox(run, node) {
    // The line under a node is the last thing the engine said in it, unless that is already one of the things hanging under it.
    // A step that is over and whose last word was only that it was writing has nothing more to say there.
    const spent = node.status === "done" && node.lines.length && (node.lines[node.lines.length - 1].detail || {}).kind === "model";
    const said = spent || node.kids.some((kid) => kid.status === "running" || kid.text === node.line) ? "" : node.line;
    const line = node.approval ? node.approval.detail : said;
    const writing = WRITES.includes(node.key) && node.status === "running" && run.text;
    const box = el("div", `node ${node.status}${node.you ? " you" : ""}`,
      el("div", "node-top", glyph(node.status), el("span", "node-label", node.label), took(node)),
      line ? el("div", "node-line", line) : null,
      writing ? el("div", "draft live-draft", run.text) : null,
      acts(run, node));
    return blocks.selectable(box, "step", `${run.id}:${node.id}`);
  }

  function chain(run, view) {
    // The nodes in the order the run went, joined by a line: solid where it has been, dashed where it has not.
    const parts = [];
    view.nodes.forEach((node, at) => {
      if (at) parts.push(el("div", `down${ahead(node) ? " ahead" : ""}`));
      parts.push(nodeBox(run, node), kidsBox(run, node));
    });
    // Handed over, and nothing told yet: no step is made up for it.
    if (view.nodes.length === 1 && !run.ended) parts.unshift(el("p", "col-note", "Handed to the engine. Its steps are shown as it tells them."), el("div", "down ahead"));
    return parts.filter(Boolean);
  }

  function column(run, view, at) {
    const who = store.agent(run.agent);
    const what = store.task(run.task);
    const waiting = view.nodes.find((node) => node.status === "queued");
    const clock = at.key === "running" && view.since ? ["working for ", since(view.since)] : at.key === "queued" && waiting && waiting.since ? ["waiting for ", since(waiting.since)]
      : run.ended && run.seconds ? [`took ${seconds(run.seconds)}`] : null;
    const stop = !run.ended && run.state !== "stopping" && !run.approval ? button("btn small", "Stop", () => store.stopRun(run.id)) : null;
    const head = el("div", "col-head", who ? avatar(who, "sm") : el("span", "avatar sm none", icon("agents", 14)),
      el("div", "col-who", el("span", "col-name", who ? who.name : "An agent"), el("span", `col-state ${at.key}`, glyph(at.key, 12), at.words)),
      el("div", "col-task", what ? what.title : "A task that was deleted"),
      clock || stop ? el("div", "col-foot", clock ? el("span", "col-clock", ...clock) : null, el("span", "spring"), stop) : null);
    if (what) blocks.selectable(head, "task", what.id);
    return el("section", `col ${at.key}`, head, ...chain(run, view));
  }

  // ------------------------------------------------------------ what has finished

  function finishedCard(run) {
    const view = reading.flow(run);
    const at = standing(run, view);
    const who = store.agent(run.agent);
    const what = store.task(run.task);
    const result = view.result;
    const cut = run.state === "incomplete";
    const stuck = view.nodes.find((node) => node.status === "failed" || node.status === "stopped");
    // A run ended by the user's own no was never working: it says what they answered, not that work was cut short.
    const refused = stuck && stuck.you;
    // A run that ended after its task was cancelled is at no stage: the sentence that says so is the window's, and why is on the run.
    const late = stuck && stuck.label === store.AFTER_CANCEL;
    const words = cut ? "Incomplete: ran out of room" : late ? "Cancelled" : refused ? `${at.words} at the question` : stuck ? `${at.words} at “${stuck.label}”` : last(view).line || at.words;
    const text = result ? reading.lead(result.text) : run.error || (refused ? `${stuck.line || "You said no"}. Nothing was done.` : run.state === "stopped" ? "Stopped before it finished."
      : last(view).gone ? "Its result was deleted." : "");
    // A task whose last run failed, was stopped or ran out of room can be tried again from here, by the same rule as any
    // Start button: never while a version waits for review, so a send-back that did not finish offers none.
    const again = (!result || (cut && what && what.status === "incomplete")) && what && store.runsOf(what.id)[0] === run && !store.runOf(what.id) && store.canStart(what.id).ok;
    const retry = again ? button("btn small", "Try again", async () => { const answer = await store.startTask(what.id); if (!answer.ok && answer.why) toast(answer.why); }) : null;
    // An incomplete result opens on itself: the review would otherwise open on the version in review, or the approved one.
    // A failure that was the plan's own offers this computer beside Try again, as the task's own block does.
    const here = retry && what && blocks.onThisComputer ? blocks.onThisComputer(what) : null;
    const act = result && what ? el("div", "row-actions", button("btn small", "Open", () => app().review(what.id, cut ? result.id : "")), cut ? retry : null) : here ? el("div", "row-actions", retry, here) : retry;
    const pips = el("div", "pips", ...view.nodes.flatMap((node, index) => [index ? el("u", ahead(node) ? "ahead" : "") : null, glyph(node.status, 13)]).filter(Boolean));
    const when = new Date(run.ended).toDateString() === new Date().toDateString() ? time(run.ended) : `${day(run.ended)}, ${time(run.ended)}`;
    const card = el("div", `outc ${at.key}`,
      el("div", "outc-top", glyph(at.key, 12), el("b", "", who ? who.name : "An agent"), el("i", "", `${when}${run.seconds ? ` · ${seconds(run.seconds)}` : ""}`)),
      el("div", "outc-title", what ? what.title : "A task that was deleted"),
      el("div", `outc-text${result ? "" : " plain"}`, text),
      pips,
      el("div", "outc-foot", el("span", "", words), act));
    return blocks.selectable(card, "step", `${run.id}:${(stuck || last(view)).id}`);
  }

  function readyRow(one) {
    // A task that has an agent and has not been started: starting it is its own step, here as anywhere.
    const who = store.assignee(one.id);
    const row = el("div", "row link ready", avatar(who, "sm"), el("div", "row-two", el("span", "row-words", one.title), el("span", "row-why", who.name)), blocks.startRow(one, true));
    return blocks.selectable(row, "task", one.id);
  }

  // ------------------------------------------------------------ the screen

  function page() {
    const runs = store.all("executions");
    const hand = runs.filter(inHand);
    // A question's run is in hand while it is answered; once over, its answer is under the Ask box it was asked in (and in All runs).
    const over = runs.filter((run) => !hand.includes(run) && !run.question).sort((a, b) => b.ended - a.ended);
    // A failure nobody has tried again stays in front of newer finished work: it is the one thing down here still to be done.
    const cards = reading.shown(over, MAX_FINISHED, stillStands);
    const stands = cards.filter(stillStands).length;
    const tally = { running: 0, queued: 0, asking: 0 };
    const cols = hand.map((run) => {
      const view = reading.flow(run);
      const at = standing(run, view);
      if (at.key in tally) tally[at.key] += 1;
      return column(run, view, at);
    });
    const pill = (key, n, one, many) => el("span", `count${n ? ` ${key}` : ""}`, glyph(n ? key : "free", 12), `${n} ${n === 1 ? one : many}`);
    const spaces = store.all("spaces");
    const home = spaces.find((one) => one.home) || spaces[0];
    const ready = store.all("tasks").filter((one) => store.open(one) && store.assignee(one.id) && !one.question);
    const runtime = store.runtime();
    const legend = el("div", "legend", ...LEGEND.map((key) => el("span", "", glyph(key, 12), WORDS[key])));
    return [
      el("header", "page-head", el("div", "page-title", el("h1", "", "Operations"), el("p", "", "What every agent is doing, step by step, as the engine reports it.")),
        el("div", "page-actions", window.noir.connections.dueCount(), pill("running", tally.running, "working", "working"), pill("queued", tally.queued, "waiting its turn", "waiting their turn"), pill("asking", tally.asking, "needs you", "need you"))),
      home ? blocks.askBar(home, spaces.length > 1 ? `What do you need done in ${home.name}?` : "What do you need done?") : null,
      runtime.connected ? null : el("p", "notice", icon("warn", 14), `Tasks can't be started right now. ${runtime.why}`),
      el("div", "ops-head", el("span", "eyebrow", hand.length ? `In hand · ${count(hand.length, "task", "tasks")}` : "In hand"), legend),
      cols.length ? el("div", "cols", ...cols)
        : el("div", "empty", el("p", "", ready.length ? "Nothing is in hand. Start a task below, or say what you need in the line above." : "Nothing is in hand. Say what you need in the line above, and the agent's work is drawn here as it goes.")),
      ready.length ? el("div", "panel", el("div", "panel-head", el("h2", "", "Not started"), el("span", "badge", String(ready.length))), ...ready.slice(0, MAX_READY).map(readyRow),
        ready.length > MAX_READY ? el("p", "panel-more", `and ${ready.length - MAX_READY} more, in their Spaces`) : null) : null,
      over.length ? el("div", "ops-head", el("span", "eyebrow", "Finished"),
        el("span", "ops-note", over.length > MAX_FINISHED ? (stands ? `What failed or ran out of room and was not tried again, then the latest: ${MAX_FINISHED} of ${over.length}. ` : `The latest ${MAX_FINISHED} of ${over.length}. `) : "What came out, and the steps that made it. "),
        button("btn-link", "All runs", () => window.noir.pages.runs())) : null,
      over.length ? el("div", "outs", ...cards.map(finishedCard)) : null,
    ];
  }

  // ------------------------------------------------------------ one step, in the panel at the right

  const part = (title, ...children) => el("section", "part", el("h3", "part-title", title), ...children);
  const quiet = (text) => el("p", "part-quiet", text);
  const fact = (label, value) => el("div", "fact", el("span", "fact-label", label), el("span", "fact-value", value));
  const into = (at) => `${Number(at).toFixed(2)} s`;

  function said(lines) {
    // Every sentence the engine said in this step, with how far into the work it came by the engine's own clock.
    const rows = lines.flatMap((line) => {
      const detail = line.detail && ["read", "sent", "results"].includes(line.detail.kind) ? blocks.told(line.detail) : null;
      return [el("i", "", typeof line.at === "number" ? into(line.at) : time(line.when)), el("div", "said-words", el("span", "", line.text), detail)];
    });
    return el("div", "said", ...rows);
  }

  function standsAs(status, words, ...more) {
    return el("div", "step-state", glyph(status), el("b", status, words), ...more.filter(Boolean).map((one) => (typeof one === "string" ? el("span", "block-meta", one) : one)));
  }

  function foot(run, result) {
    const what = store.task(run.task);
    return [
      !run.ended && run.state !== "stopping" && !run.approval ? button("btn", "Stop the run", () => store.stopRun(run.id)) : null,  // a question is ended by its own no
      what ? button("btn", "Open the task", () => app().select("task", what.id)) : null,
      el("span", "spring"),
      result && what ? button("btn primary", "Open the review", () => app().review(what.id, result.state === "incomplete" ? result.id : "")) : null,
    ];
  }

  function inspectKid(run, view, node, kid, about) {
    const stands = kid.page ? (kid.status === "running" ? "Being read" : kid.status === "done" ? "Read" : kid.sub.startsWith("not opened") ? "Not opened" : kid.status === "skipped" ? "Not reached" : "Picked")
      : WORDS[kid.status] || "Told";
    const source = kid.page && view.result ? (view.result.sources || []).find((one) => one.path === kid.address) : null;
    const body = [];
    if (kid.page) {
      body.push(part("Address", el("div", "where", kid.address),
        button("btn small", "Open in your browser", () => window.noir.review.open({ kind: "link", target: kid.address }))));
      body.push(part("On the engine's clock", typeof kid.picked === "number" ? fact("Picked", `${into(kid.picked)} in`) : null,
        typeof kid.at === "number" && kid.at !== kid.picked ? fact("Reading began", `${into(kid.at)} in`) : null,
        typeof kid.end === "number" ? fact(kid.status === "done" ? "Noted" : "Given up", `${into(kid.end)} in`) : null,
        kid.sub ? fact("How it went", kid.sub) : quiet(kid.status === "running" ? "How it went is told when the engine has read it." : kid.status === "upcoming" ? "Picked to be opened. Nothing has been read from it yet." : "The run ended before the engine said how it went.")));
      if (source) body.push(part("In the result", quiet(source.note || "Listed as a source."), source.excerpt ? el("div", "draft short", source.excerpt) : null));
    } else if (kid.passage) {
      body.push(part("The passage", el("div", "draft", kid.sub)), part("From", fact("File", kid.text), typeof kid.at === "number" ? fact("Found", `${into(kid.at)} in`) : null));
    } else if (kid.sent) {
      body.push(part("Sent to the search engine", el("div", "where", kid.sent), quiet("Written from the task's own words. This is what left the computer for the search.")));
    } else if (kid.detail) {
      body.push(part("What came back", blocks.told(kid.detail)));
    } else {
      body.push(part("What the engine said", el("div", "said", el("i", "", typeof kid.at === "number" ? into(kid.at) : ""), el("div", "said-words", el("span", "", kid.text))), kid.sub ? quiet(kid.sub) : null));
    }
    const back = button("btn small", [glyph(node.status, 12), node.label], () => app().select("step", `${run.id}:${node.id}`), "The step this belongs to");
    body.push(part("Belongs to", back));
    return {
      label: kid.page ? "Page" : kid.file ? "File" : kid.passage ? "Passage" : kid.sent ? "Search" : "Step detail", title: kid.title || kid.text,
      head: el("div", "who-words", el("div", "who-name", kid.title || kid.text), el("div", "who-role", kid.page ? `${kid.text} · ${about}` : about), standsAs(kid.status, stands)),
      body, foot: foot(run, view.result),
    };
  }

  function inspect(run, id) {
    // The panel for a selected step of a run, or one thing under it: only what the record holds.
    const view = reading.flow(run);
    const found = reading.part(run, String(id).split(":")[1] || "");
    const node = found.node || view.nodes[0];
    const who = store.agent(run.agent);
    const what = store.task(run.task);
    const about = `${who ? who.name : "An agent"} · ${what ? what.title : "a task that was deleted"}`;
    if (found.kid) return inspectKid(run, view, node, found.kid, about);
    const began = typeof node.at === "number" && !node.you ? `began ${into(node.at)} in` : "";
    const length = node.since ? el("span", "block-meta", since(node.since), " so far") : node.seconds !== null && node.seconds >= 0.1 ? `took ${seconds(node.seconds)}` : "";
    const body = [];
    if (node.key === "ask") {
      body.push(part("The question", el("p", "step-words", node.ask), node.approval ? quiet(node.approval.detail) : null, acts(run, node),
        node.status !== "asking" && node.line && node.line !== node.ask ? quiet(node.line) : null,
        node.status === "stopped" ? quiet("The run ended there. Nothing was done.") : null, node.status === "asking" ? quiet("Nothing is done until you answer. The steps after it are what a yes would set going.") : null));
    } else if (node.key === "review") {
      body.push(part("Your review", node.line ? el("p", "step-words", node.line) : null,
        node.status === "upcoming" ? quiet("When the run finishes, its result waits here for you to read, approve or send back.") : null,
        // An answer that ran out of room always leaves a version: with none, it was deleted.
        node.status === "skipped" && !view.result && !node.gone ? quiet(run.state === "incomplete" ? "What it wrote before it ran out of room was deleted afterwards, so there is nothing to read."
          : "The run ended without a result, so there is nothing to review.") : null,
        // Deleted by the user: the run did end with a result, and the panel a "Result deleted" card opens says so.
        node.gone ? quiet("It finished with a result, which was deleted afterwards, so there is nothing to review.") : null,
        node.status === "skipped" && view.result && view.result.state === "incomplete" ? quiet("Its answer ran out of room before it was done. It is kept, and can be read on the review page, but it is never approved.") : null,
        node.line === "Cancelled" ? quiet("The task was cancelled, so this result waits for nobody. It is kept.") : null,
        acts(run, node)));
      if (view.result) body.push(part("The result begins", el("div", "draft short", reading.lead(view.result.text))));
    } else {
      // The sentence that a run ended after its task was cancelled is the window's own, and is not put in the engine's mouth.
      if (node.lines.length) body.push(part(node.label === store.AFTER_CANCEL ? "What happened" : "What the engine said", said(node.lines)));
      if (node.status === "upcoming") body.push(part("Not started", quiet("It is in the plan the engine gave for this run. Nothing of it has been done yet.")));
      if (node.status === "skipped") body.push(part("Not reached", quiet("The run ended before it got to this step.")));
      if (node.status === "queued") body.push(part("Why it waits", quiet("One task uses the model at a time. This one goes on when the other is done.")));
      if (node.kids.length) body.push(part(node.key === "pages" ? "The pages" : "Under this step", el("div", "kids flat", ...node.kids.map((kid) => kidRow(run, kid)))));
      if (WRITES.includes(node.key) && run.text && !run.ended) body.push(part("Being written", el("div", "draft", run.text)));
      if (node.status === "failed" && run.error) body.push(part("What went wrong", el("p", "part-quiet bad", run.error)));
      if (node.status === "incomplete" && run.why) body.push(part("Why it stopped", el("p", "part-quiet", run.why)));
    }
    if (run.note && node.id === "0") body.push(part("Asked of this version", quiet(run.note)));
    return {
      label: node.you ? "Your step" : "Step", title: node.label,
      head: el("div", "who-words", el("div", "who-name", node.label), el("div", "who-role", about), standsAs(node.status, node.gone ? "Result deleted" : WORDS[node.status] || "", began, length)),  // a review that was reached, and its result deleted, is not "Not reached"
      body, foot: foot(run, view.result),
    };
  }

  return { page, inspect, agentNow, inHand, standing, stillStands, WORDS, MAX_KIDS, MAX_FINISHED };
})();
