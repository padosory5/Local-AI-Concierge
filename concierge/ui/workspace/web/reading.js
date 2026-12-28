"use strict";

// Reading a result: everything the review page shows, worked out from what is saved and
// with no page in it, so it can be checked on its own. A result is read beside what it
// was asked for and what it was made from; every version a task has had is kept and can
// be read again; and two texts can be set side by side with what changed marked.
window.noir = window.noir || {};
window.noir.reading = (() => {
  const store = window.noir.store;
  const MAX_DIFF_WORDS = 1500;  // of each text: more than this is shown side by side unmarked
  const LONG_ENOUGH = 200;      // a description this long is taken to hold the text the task works on

  const count = (text) => (String(text || "").trim().match(/\S+/g) || []).length;

  function blocks(text) {
    // The model's plain words as paragraphs and lists. Nothing here is ever HTML: the page
    // makes elements from these and sets their words as text.
    // Code and tables are drawn as they are handed in (hand_in._blocks): shown with its marks, a line of code looked as if they went with it.
    const out = [];
    let list = null;
    const lines = String(text || "").replace(/\r/g, "").split("\n");
    const cells = (line) => (/^\|.+\|$/.test(line || "") ? line.replace(/^\|+|\|+$/g, "").split(/(?<!\\)\|/).map((cell) => cell.trim().replace(/\\\|/g, "|")) : []);
    const isRule = (row) => row.length > 0 && row.every((cell) => /^:?-+:?$/.test(cell));
    for (let at = 0; at < lines.length; at += 1) {
      const line = lines[at].trim();
      if (line.startsWith("```")) {
        const code = [];
        for (at += 1; at < lines.length && !lines[at].trim().startsWith("```"); at += 1) code.push(lines[at]);
        list = null;
        out.push({ type: "pre", text: code.join("\n") });
        continue;
      }
      if (!line) { list = null; continue; }
      const row = cells(line), last = out[out.length - 1], within = Boolean(last) && last.type === "table" && last.at === at - 1, below = cells((lines[at + 1] || "").trim());
      if (row.length && (within || isRule(below) || (row.length > 1 && below.length === row.length))) {
        list = null;
        if (!within) out.push({ type: "table", rows: [row], at });
        else { if (!(last.rows.length === 1 && isRule(row))) last.rows.push(row); last.at = at; }
        continue;
      }
      const numbered = line.match(/^(\d+)[.)]\s+(.*)$/);
      const dotted = line.match(/^[-*•]\s+(.*)$/);
      const headed = line.match(/^(#{1,6})\s+(.*)$/);
      if (numbered || dotted) {
        const kind = numbered ? "ol" : "ul";
        if (!list || list.type !== kind) { list = { type: kind, items: [] }; out.push(list); }
        list.items.push(numbered ? numbered[2] : dotted[1]);
        continue;
      }
      list = null;
      out.push(headed ? { type: "h", level: headed[1].length, text: headed[2] } : { type: "p", text: line });
    }
    return out;
  }

  const ADDRESS = /(https?:\/\/[^\s<>"“”]+)/i;
  const ADDRESS_END = /[.,;:!?\]]/;  // what closes a sentence is not part of an address

  // A formula as a draft may write one, told from money the way the app's side tells it (concierge/hand_in.py, MATHS): a test holds the two
  // to the same. In code a dollar is a dollar, and a number alone between dollars is the number.
  const MATHS = /(```[^]*?(?:```|$)|`[^`\n]+`)|(\\\$)|\$\$([^]+?)\$\$|\\\[([^]+?)\\\]|\\\(([^]+?)\\\)|(?<![\\$\p{L}\p{N}_])\$(?![\s/),;:])([^$\n]+?)(?<!\s)\$(?![$\p{L}\p{N}_])/gu;
  const A_WORD = /(?<![A-Za-z])(?!(?:sin|cos|tan|log|ln|exp|max|min|mod|gcd|det|lim)(?![A-Za-z]))[A-Za-z]{2,}/g;

  const IN_PROSE = /(?<![A-Za-z])(?:and|at|that|is|are|the|for|to|of|per|or|about|each|with|from|so|then|you|it|on|was|be|by|as)(?![A-Za-z])|[.;]\s+[A-Z]/i;

  function isMaths(body) {
    // Whether what stands between two dollars is a formula, and not the words between two amounts (hand_in.is_maths).
    if (/[\\^_{}]/.test(body)) return true;
    const said = body.match(A_WORD) || [];
    if (/^\d/.test(body) && said.some((one) => one.length > 2) && (IN_PROSE.test(body) || !/[=<>+*/]/.test(body))) return false;
    if (/[=<>+*/]/.test(body)) return true;
    return /[A-Za-z]/.test(body) && (/\s/.test(body) ? !said.length : !/^\d[\d.,]*(?:[KMB]|bn)$/.test(body));
  }

  function formulas(text) {
    // The words with each formula taken out and a mark left where it stood, and the formulas in their order.
    const held = [];
    const words = String(text || "").replace(/[\ue000-\ue003]/g, "").replace(MATHS, (whole, code, money, block, bracket, paren, line, at, all) => {
      if (code !== undefined) return whole;
      if (money !== undefined) return "$";
      if (line !== undefined && /^[-+]?\d[\d.,]*$/.test(line)) return line;
      // Not maths, or two cells of a table with a dollar in each.
      if (line !== undefined && (!isMaths(line) || (line.includes(" | ") && all.slice(all.lastIndexOf("\n", at - 1) + 1).trimStart().startsWith("|")))) return whole;
      held.push({ text: (block || bracket || paren || line).trim(), block: Boolean(block || bracket) });
      return `\ue000${held.length - 1}\ue001`;
    });
    return { words, held };
  }

  // One star each side of a word or more. Between spaces or figures it is a product, and in a formula the formula's own.
  const SLANTED = /(?<![\w*^$\\])\*(?=[^\s*$])([^*\n$]+?)(?<=[^\s*$^])\*(?![\w*$])/;

  function inline(text) {
    // **bold**, *slanted* and a web address are the marks kept; anything else stays as it was written.
    // An address is a piece of its own so the page can make it something to press: a result
    // used to name its sources in words nobody could follow anywhere.
    const out = [];
    const whole = String(text);
    if (/`[^`\n]+`/.test(whole)) return whole.split(/(`[^`\n]+`)/).filter(Boolean).flatMap((part) => (/^`[^`\n]+`$/.test(part) ? [{ text: part.slice(1, -1), bold: false, code: true }] : inline(part)));
    // Two stars are bold at the edge of a word and a power inside one ("x**2 + y**2").
    for (const piece of whole.replace(/(?<![\w*])\*\*\*(?=\S)([^*\n]+?)(?<=\S)\*\*\*(?![\w*])/g, "**$1**").split(/((?<![A-Za-z0-9_*])\*\*(?=\S)[^*\n]+?(?:(?<=[:.!?])\*\*(?!\*)|(?<=\S)\*\*(?![A-Za-z0-9_*])))/).filter(Boolean)) {
      if (/^\*\*[^*\n]+\*\*$/.test(piece)) { out.push({ text: piece.slice(2, -2), bold: true }); continue; }
      for (const part of piece.split(ADDRESS).filter(Boolean)) {
        if (!/^https?:\/\//i.test(part)) { part.split(SLANTED).forEach((words, at) => { if (words) out.push({ text: words, bold: false, ...(at % 2 ? { slanted: true } : {}) }); }); continue; }
        let address = part;
        for (;;) {  // a bracket that closes one opened inside the address belongs to it: .../Tower_(Paris)
          const last = address.slice(-1);
          const unopened = last === ")" && address.split(")").length > address.split("(").length;
          if (!ADDRESS_END.test(last) && !unopened) break;
          address = address.slice(0, -1);
        }
        const tail = part.slice(address.length);
        out.push({ text: address, bold: false, link: address });
        if (tail) out.push({ text: tail, bold: false });
      }
    }
    return out;
  }

  function lead(text) {
    // The answer itself, for the small places that show a result: what comes before its first
    // heading. A report's list of sources is for the review page, where it is drawn as one.
    const lines = String(text || "").replace(/\r/g, "").split("\n");
    let code = false;  // "# note" in a block of code is a comment, and no heading
    const at = lines.findIndex((line) => { if (line.trim().startsWith("```")) code = !code; return !code && /^#{1,6}\s+\S/.test(line.trim()); });
    const before = (at < 0 ? lines : lines.slice(0, at)).join("\n").trim();
    return before || String(text || "").trim();
  }

  function diff(before, after) {
    // Word by word: what of the first text is gone from the second, and what in the second
    // is new. The longest run of words the two share, in order, is what stayed.
    const cut = (text) => String(text || "").match(/\s+|\S+/g) || [];
    const a = cut(before), b = cut(after);
    const aw = a.filter((piece) => /\S/.test(piece)), bw = b.filter((piece) => /\S/.test(piece));
    if (!aw.length || !bw.length || aw.length > MAX_DIFF_WORDS || bw.length > MAX_DIFF_WORDS) return null;
    const wide = bw.length + 1;
    const table = new Uint16Array((aw.length + 1) * wide);
    for (let i = aw.length - 1; i >= 0; i--) {
      for (let j = bw.length - 1; j >= 0; j--) {
        table[i * wide + j] = aw[i] === bw[j] ? table[(i + 1) * wide + j + 1] + 1 : Math.max(table[(i + 1) * wide + j], table[i * wide + j + 1]);
      }
    }
    const keptA = new Set(), keptB = new Set();
    for (let i = 0, j = 0; i < aw.length && j < bw.length;) {
      if (aw[i] === bw[j]) { keptA.add(i); keptB.add(j); i++; j++; }
      else if (table[(i + 1) * wide + j] >= table[i * wide + j + 1]) i++;
      else j++;
    }
    const marked = (pieces, kept) => {
      // Back into runs of text, each either changed or not, with its spaces where they were.
      const runs = [];
      let word = 0;
      for (const piece of pieces) {
        const space = !/\S/.test(piece);
        const changed = space ? (runs.length ? runs[runs.length - 1].changed : false) : !kept.has(word++);
        if (runs.length && runs[runs.length - 1].changed === changed) runs[runs.length - 1].text += piece;
        else runs.push({ text: piece, changed });
      }
      return runs;
    };
    return { before: marked(a, keptA), after: marked(b, keptB), kept: keptA.size, gone: aw.length - keptA.size, added: bw.length - keptB.size };
  }

  function trail(run) {
    // A run as a trail of stages: what is done, what it is at now, and what is still to
    // come. A stage is done or under way only if the engine told a step of it; the ones
    // still to come are the rest of the plan the engine gave when it started. A record
    // from before stages were told is a plain list of its steps, each done.
    const plan = run.stages || [];
    const named = (key) => (plan.find((one) => one.key === key) || {}).label || "";
    // Who does a stage, where the engine says: "code" is this computer's own code with no model, and no face is shown there.
    const by = (key) => (plan.find((one) => one.key === key) || {}).by || "";
    const rows = [];
    for (const step of run.steps || []) {
      const key = step.stage || "";
      let row = key && rows.length && rows[rows.length - 1].key === key ? rows[rows.length - 1] : null;
      if (!row) { row = { key, label: named(key) || step.text, planned: Boolean(named(key)), by: by(key), lines: [], at: typeof step.at === "number" ? step.at : null, when: step.when }; rows.push(row); }
      row.lines.push({ text: step.text, detail: step.detail || null, when: step.when, at: typeof step.at === "number" ? step.at : null });
      if ("answer" in step) row.answered = step.when;
    }
    const ended = Boolean(run.ended);
    // An incomplete end is its own: the answer ran out of the model's room, which is neither done nor failed.
    const how = { failed: "failed", stopped: "stopped", incomplete: "incomplete" }[run.state] || "done";
    const close = typeof run.last === "number" ? run.last : typeof run.seconds === "number" && run.seconds ? run.seconds : null;
    // A run can give up in a stage it had told no step of (a file with no words, a folder gone).
    // The engine says which with the failure: that stage failed, and the last one told was done.
    // Without this every step of such a run read "not reached" and none had failed.
    const stuck = ended && how === "failed" && run.stuck && named(run.stuck) && !rows.some((row) => row.key === run.stuck) ? run.stuck : "";
    rows.forEach((row, at) => {
      const last = at === rows.length - 1;
      // A question that has been answered yes is done with, though the engine has not yet said what it does next.
      row.state = !last ? "done" : ended ? (stuck ? "done" : how) : run.approval ? "asking" : run.state === "stopping" ? "stopped" : row.key === "ask" && row.answered ? "done" : "now";
      // How long it took, from the engine's own times; a question's wait is the user's, by this side's clock.
      const next = rows.slice(at + 1).find((one) => one.at !== null);
      const end = next ? next.at : ended ? close : null;
      row.seconds = row.key === "ask" ? (row.answered ? Math.round((row.answered - row.when) / 100) / 10 : null) : row.at !== null && end !== null ? Math.max(0, Math.round((end - row.at) * 10) / 10) : null;
      row.since = row.state === "now" || row.state === "asking" ? row.when : null;
    });
    const seen = new Set(rows.map((row) => row.key));
    // The rest of the plan: to come while it runs, not reached if it ended early, and left out of a run that finished without it.
    const rest = plan.filter((one) => !seen.has(one.key)).map((one) => ({ key: one.key, label: one.label, planned: true, by: one.by || "", lines: [], state: one.key === stuck ? "failed" : ended ? "unreached" : "next", seconds: null, since: null }));
    const all = rows.concat(ended && how === "done" ? [] : rest);
    const current = rows.length ? rows[rows.length - 1] : null;
    const reached = plan.filter((one) => seen.has(one.key)).length;
    return {
      rows: all, ended, state: run.state, total: ended && run.seconds ? run.seconds : null, since: !ended && run.began ? run.began : null,
      now: !current || (current.key === "ask" && current.state === "done") ? "Starting" : run.approval ? "Waiting for your answer" : run.state === "stopping" ? "Stopping" : current.lines[current.lines.length - 1].text,
      step: plan.length && current && current.planned ? { at: reached, of: plan.length } : null, words: count(run.text),
    };
  }

  const site = (address) => { try { return new URL(address).hostname.replace(/^www\./, ""); } catch (error) { return String(address || ""); } };
  const NODE = { done: "done", now: "running", asking: "asking", failed: "failed", stopped: "stopped", incomplete: "incomplete", unreached: "skipped", next: "upcoming" };

  function flow(run) {
    // A run as connected nodes, for the operations screen. A node is a stage the engine told
    // or planned, never one supposed here: its state is the trail's, and under it hang the
    // things its steps said they read or found. What the user does is a node too (the yes a
    // run asked for, the review its result waits for), marked as theirs. The engine never
    // says a stage was skipped: one a run that ended never reached is "skipped" here, and a
    // page that would not open says why in the engine's words.
    const view = trail(run);
    const nodes = view.rows.map((row, index) => {
      const you = row.key === "ask";
      const node = { id: String(index), key: row.key, you, label: row.label, status: row.key === "queue" && row.state === "now" ? "queued" : NODE[row.state],
        seconds: row.seconds, since: row.since, at: row.at, lines: row.lines, kids: [], line: "", planned: row.planned, by: row.by || "" };
      const pages = new Map();
      const page = (item, at) => {
        if (!pages.has(item.address)) { const kid = { page: true, status: "upcoming", text: site(item.address), title: item.title || "", address: item.address, sub: "", at, picked: at }; pages.set(item.address, kid); node.kids.push(kid); }
        return pages.get(item.address);
      };
      for (const line of row.lines) {
        const detail = line.detail;
        const said = { text: line.text, at: line.at };
        if (!detail || detail.kind === "model") { if (!you && line.text !== row.label && !detail) node.kids.push({ status: "told", ...said }); continue; }
        if (detail.kind === "read") node.kids.push({ status: "done", ...said, sub: detail.items.map((one) => `${one.words} ${one.words === 1 ? "word" : "words"}`).join(", ") });
        else if (detail.kind === "files") node.kids.push(...detail.items.map((name) => ({ status: "done", text: name, at: line.at, file: true })), ...(detail.more ? [{ status: "told", text: `and ${detail.more} more`, at: line.at }] : []));
        else if (detail.kind === "passages") node.kids.push(...detail.items.map((one) => ({ status: "done", text: one.file, sub: one.text, at: line.at, passage: true })));
        else if (detail.kind === "sent") node.kids.push({ status: "told", text: `Sent “${detail.note}”`, at: line.at, sent: detail.note });
        else if (detail.kind === "results") node.kids.push({ status: "told", ...said, detail });
        // What code's checks of a draft flagged, each in its own sentence: for the user to look at, and nothing the run changed.
        else if (detail.kind === "flags") node.kids.push(...detail.items.map((says) => ({ status: "told", text: says, at: line.at, flag: true })));
        else if (detail.kind === "picked") detail.items.forEach((item) => page(item, line.at));
        else if (detail.kind === "page") {
          const kid = page(detail, line.at);
          if (detail.reading) Object.assign(kid, { status: "running", at: line.at });
          else Object.assign(kid, { status: detail.read ? "done" : "skipped", sub: detail.went || "", end: line.at });
        } else if (detail.kind === "pages") detail.items.forEach((item) => Object.assign(page(item, line.at), { status: item.read ? "done" : "skipped", sub: item.went || "" }));
        else node.kids.push({ status: "told", ...said });
      }
      // What a stage that is over was in the middle of is over too; what it never got to was not reached.
      // (These are the screen's words for a node, made here and kept nowhere: no task or run is changed.)
      if (node.status !== "running") for (const kid of node.kids) {
        if (kid.status === "running") Object.assign(kid, { status: node.status });
        else if (kid.status === "upcoming") Object.assign(kid, { status: "skipped" });
      }
      node.kids.forEach((kid, at) => { kid.id = `${node.id}.${at}`; });
      const last = row.lines.length ? row.lines[row.lines.length - 1].text : "";
      node.line = last && last !== row.label ? last : "";
      // Waiting for the model is a stage the engine tells only when it happens: named as the task is, with the engine's sentence under it.
      if (row.key === "queue") Object.assign(node, { label: "Waiting its turn", line: last, kids: [] });
      if (you) { node.ask = row.lines[0] ? row.lines[0].text : row.label; node.approval = node.status === "asking" ? run.approval : null; }
      // The step an answer ran out of room in says so, whatever its last sentence was.
      if (node.status === "incomplete") node.line = "Ran out of room";
      return node;
    });
    // The review a finished result waits for is the user's step, and the last one. It asks only for the one
    // version its task waits on; an incomplete one is never for approval, and a cancelled task's waits for nobody.
    const result = store.all("artifacts").find((one) => one.run === run.id) || null;
    const version = result ? versions(result.task).find((one) => one.artifact.id === result.id) : null;
    const review = { id: "review", key: "review", you: true, label: "Your review", kids: [], lines: [], line: "", seconds: null, since: null, at: null, task: run.task, planned: true,
      ...(result ? { version: result.id } : {}) };
    const held = result ? standing(result) : "";
    if (!run.ended) Object.assign(review, { status: "upcoming" });
    else if (run.state === "incomplete" || held === "incomplete") Object.assign(review, { status: "skipped", line: "Not for approval" });
    else if (run.state === "failed" || run.state === "stopped") Object.assign(review, { status: "skipped" });
    else if (held === "review") Object.assign(review, { status: "asking", line: `Version ${version ? version.number : 1} is ready to read.`, since: run.ended });
    else if (held === "cancelled") Object.assign(review, { status: "skipped", line: "Cancelled" });
    else if (held === "earlier" && yours(result)) {
      // The user changed it themselves: nothing was sent back. What stands in its place is their own version, and this
      // step is said by where that one stands.
      const mine = yours(result);
      const own = versions(result.task).find((one) => one.artifact.id === mine.id);
      const where = standing(mine);
      if (where === "review") Object.assign(review, { status: "asking", line: `Version ${own ? own.number : 2}, with your changes, is ready to read.`, since: mine.created, version: mine.id });
      else if (where === "approved") Object.assign(review, { status: "done", line: "Approved", version: mine.id });
      else if (where === "earlier") Object.assign(review, { status: "done", line: own && own.sentBack ? `Sent back: ${own.sentBack}` : "Sent back" });
      else Object.assign(review, { status: "done", line: where === "cancelled" ? "Cancelled" : "Kept" });
    }
    else if (held === "earlier") {
      // What was asked of the next version is on the run that sent this one back, whether or not that run has finished.
      const note = version ? version.sentBack : "";
      Object.assign(review, { status: "done", line: note ? `Sent back: ${note}` : "Sent back" });
    }
    // A result deleted before it was decided on was never approved: the run says so, whatever it was waiting for.
    else if (!result && run.state !== "done") Object.assign(review, { status: "skipped", line: "Result deleted", gone: true });
    else Object.assign(review, { status: "done", line: run.state === "done" || held === "approved" ? "Approved" : held === "kept" ? "Kept" : "" });
    if (!run.question) nodes.push(review);  // a question's answer waits for no decision: there is no review to draw
    return { run: run.id, nodes, state: view.state, ended: view.ended, now: view.now, since: view.since, total: view.total, words: view.words, result };
  }

  // The user's own version of a result: the one made when they changed a part of a draft themselves (store.editPart).
  // It has no run of its own, so the run that made the result it was changed from speaks for it.
  const yours = (result) => (result ? store.all("artifacts").find((one) => one.edited && one.from === result.id) || null : null);

  function part(run, id) {
    // One node of a run, or one thing under it, by the id the screen gave it.
    const [at, kid] = String(id).split(".");
    const node = flow(run).nodes.find((one) => one.id === at) || null;
    return { node, kid: node && kid !== undefined ? node.kids[Number(kid)] || null : null };
  }

  // What a version is, in a word (R1, milestone 3). "review" only for the one version its task waits on; a
  // version of a cancelled task that would have waited reads "cancelled"; one whose task is gone, and that was
  // in review or earlier, is "kept", with nothing left to decide. Approved and incomplete keep their own words.
  function standing(artifact) {
    const task = store.task(artifact.task);
    if (artifact.state === "approved" || artifact.state === "incomplete" || artifact.state === "answer") return artifact.state;
    if (!task) return "kept";
    if (store.inReview(task.id) === artifact) return "review";
    if (artifact.state === "earlier") return "earlier";
    return task.status === "cancelled" ? "cancelled" : "kept";
  }
  const STANDING = { review: "To review", approved: "Approved", incomplete: "Incomplete", cancelled: "Cancelled", kept: "Kept", earlier: "Earlier", answer: "Answer" };

  function word(artifact) {
    // The words and the colour of a version's state. An incomplete version needs the user while its task is incomplete
    // (Try again is the way on); one a send-back made is history once the version it rewrote is back in review.
    const key = standing(artifact);
    const task = store.task(artifact.task);
    const tone = { review: "wait", approved: "done", incomplete: task && task.status === "incomplete" && !store.runOf(task.id) ? "wait" : "off" }[key] || "off";
    return { key, words: STANDING[key], tone };
  }

  function versions(taskId) {
    // Every result this task has had, oldest first. One that was sent back stays, with what was asked of it: the note of
    // the newest run that sent it back (`sentBack` names it), or of the version that came of it. A version saved before
    // the window kept those is read by number, from the version after it, as it always was.
    const all = store.artifactsOf(taskId).slice().reverse();
    const runs = store.runsOf(taskId);
    return all.map((artifact, at) => {
      const run = store.all("executions").find((one) => one.id === artifact.run) || null;
      const next = all[at + 1];
      const after = next ? store.all("executions").find((one) => one.id === next.run) : null;
      const told = runs.find((one) => one.sentBack === artifact.id) || all.slice().reverse().find((one) => one.from === artifact.id);
      // By number only where the next version is from before then too: one made since says itself what it came from, and
      // the note of a later Try again with a note went with a fresh run, which sent nothing of this version.
      const byNumber = typeof artifact.answer !== "string" && next && typeof next.answer !== "string" && !("from" in next) ? next.note || (after ? after.note : "") || "" : "";
      return { number: at + 1, artifact, run, latest: at === all.length - 1, asked: artifact.note || (run ? run.note : "") || "", sentBack: told ? told.note || "" : byNumber,
        from: artifact.from ? all.findIndex((one) => one.id === artifact.from) + 1 || null : null };
    });
  }

  function sourcesOf(artifact) {
    // Where a result came from, and how each can be opened: a page in the browser, a document in its own program.
    return (artifact.sources || []).map((source) => {
      const web = /^https?:\/\//i.test(source.path || "");
      return {
        title: source.quote || source.path, where: source.path, excerpt: source.excerpt || "", web,
        // Whether the page itself was read, and its date, as the engine said them: a source
        // from before that was told keeps neither, and the page then claims neither.
        note: source.note || "", read: source.read === undefined ? null : Boolean(source.read),
        open: web ? { kind: "link", target: source.path } : source.open ? { kind: "file", target: source.open } : null,
      };
    });
  }

  function materialOf(task, artifact) {
    // What it was made from, as the engine read it. A result from before that was kept
    // falls back to the notes still attached to the task.
    const samples = store.attached(task.id).filter((file) => file.sample).map((file) => file.name);  // sample content says so here too
    if (artifact.material && artifact.material.length) return artifact.material.map((one) => ({ ...one, sample: samples.includes(one.name) }));
    return store.attached(task.id).filter((file) => file.kind === "note" && file.where).map((file) => ({ name: file.name, kind: "note", text: file.where, sample: Boolean(file.sample) }));
  }

  function of(taskId, pick = "") {
    // The whole review of one task: `pick` is the id of the version to read; otherwise the version in review,
    // else the approved one, else the newest (r1-design 2.2). Decisions are the task's: Approve and Send back act
    // on its version in review, and are offered only while that is the version shown.
    const task = store.task(taskId);
    const all = task ? versions(taskId) : [];
    if (!task || !all.length) return null;
    const waits = store.inReview(taskId);
    const inReview = waits ? all.find((one) => one.artifact === waits) : null;
    const approved = all.slice().reverse().find((one) => one.artifact.state === "approved") || null;
    const first = inReview || approved || all[all.length - 1];
    const shown = all.find((one) => one.artifact.id === pick) || first;
    const run = shown.run;
    const material = materialOf(task, shown.artifact);
    const way = shown.artifact.way || (run ? run.way : "");
    // Before and after: only where one text went in and one came out.
    const compare = [];
    // Notes of a text, read whole or part by part, are no rewrite of it: setting the two side by side word by word shows nothing.
    if ((way === "text" || !way) && !shown.artifact.parts && !(task.skill && task.skill.reads)) {
      if (material.length === 1 && material[0].text) compare.push({ key: "original", label: material[0].name, text: material[0].text });
      else if (!material.length && (task.brief || task.description).length >= LONG_ENOUGH) compare.push({ key: "original", label: "What you asked", text: task.brief || task.description });
    }
    // "Previous" is the version this one was written again from, when it says; else the one before it by number.
    const previous = (shown.from && all[shown.from - 1]) || all[shown.number - 2];
    if (previous) compare.push({ key: "previous", label: `Version ${previous.number}`, text: previous.artifact.text });
    const going = store.runOf(taskId);
    const state = store.taskState(task);
    const decide = Boolean(inReview) && shown === inReview;
    // A send-back of the version in review that did not finish: the way on is Send back again, with its note.
    const rewrite = store.rewriteOf(taskId);
    return {
      task, space: store.space(task.space), agent: store.agent(shown.artifact.agent), by: shown.artifact.by, versions: all, shown, run, going, state,
      // What was asked, whole: a task written in the Brief keeps its words as one piece.
      brief: task.brief ? { title: "", description: task.brief } : { title: task.title, description: task.description }, material, sources: sourcesOf(shown.artifact), compare, way,
      // Sent back only while someone is assigned to write it again: a task in review can't be given to anyone.
      words: count(shown.artifact.text), can: { approve: decide, sendBack: decide && Boolean(store.assignee(taskId)) },
      // An incomplete task is tried again, as it was or with a note, whichever version is on screen: the decision is the task's.
      retry: task.status === "incomplete" && !going,
      standing: word(shown.artifact), first, inReview, approved, rewrite: rewrite ? { state: rewrite.state, note: rewrite.note || "", error: rewrite.error || "" } : null,
      // What a send-back of the version in review would carry, by the rule the store sends it by: its words, or the task and the note alone.
      sends: inReview ? store.sentWith(inReview.artifact) : null,
      raw: shown.artifact.state === "incomplete" && run && run.raw ? run.raw : "",
    };
  }

  // Of many finished runs, the few that are shown: the ones `first` picks, then the rest, each in the order given.
  // Twelve approved results once pushed two failed runs out of the eight on the operations screen (4 Dec 2026).
  function shown(runs, max, first) {
    return [...runs.filter(first), ...runs.filter((run) => !first(run))].slice(0, max);
  }

  // A question about the work itself (what to hand in, how it is marked, one of its own questions) and not about what was taught. Asked
  // of the lectures, "What do I have to submit, and where?" was answered with six sentences about electric fields.
  const OF_THE_WORK = /\b(?:submit\w*|submission|hand(?:ed|ing)?[ -](?:it |this )?in|turn(?:ed|ing)? (?:it |this )?in|upload\w*|due(?! to\b)|deadline|rubric|graded|worth|how (?:long|many (?:words|pages|problems|questions|parts))|word (?:count|limit)|instructions?|format(?:ted)?|(?:problem|question|part|exercise)s? #?\d+\w?|(?:this|the) (?:assignment|homework|lab|report|essay|paper|project|problem set|worksheet)|(?:do|should) i (?:have to|need to)? ?(?:write|include|attach|cite|bring)|supposed to)\b|\bpart \([a-z]\)|제출|마감|과제|분량|형식|몇 ?(?:장|쪽|번)/i;
  const ofTheWork = (words) => OF_THE_WORK.test(String(words || ""));

  return { ofTheWork, blocks, formulas, inline, lead, diff, count, trail, flow, part, site, versions, of, shown, standing, word, STANDING, MAX_DIFF_WORDS, sourcesOf, yours };
})();
