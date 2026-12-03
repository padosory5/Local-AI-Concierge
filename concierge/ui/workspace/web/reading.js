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
    const out = [];
    let list = null;
    for (const raw of String(text || "").replace(/\r/g, "").split("\n")) {
      const line = raw.trim();
      if (!line) { list = null; continue; }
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

  function inline(text) {
    // **bold** and a web address are the marks kept; anything else stays as it was written.
    // An address is a piece of its own so the page can make it something to press: a result
    // used to name its sources in words nobody could follow anywhere.
    const out = [];
    for (const piece of String(text).split(/(\*\*[^*]+\*\*)/).filter(Boolean)) {
      if (/^\*\*[^*]+\*\*$/.test(piece)) { out.push({ text: piece.slice(2, -2), bold: true }); continue; }
      for (const part of piece.split(ADDRESS).filter(Boolean)) {
        if (!/^https?:\/\//i.test(part)) { out.push({ text: part, bold: false }); continue; }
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
    const at = lines.findIndex((line) => /^#{1,6}\s+\S/.test(line.trim()));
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
    const rows = [];
    for (const step of run.steps || []) {
      const key = step.stage || "";
      let row = key && rows.length && rows[rows.length - 1].key === key ? rows[rows.length - 1] : null;
      if (!row) { row = { key, label: named(key) || step.text, planned: Boolean(named(key)), lines: [], at: typeof step.at === "number" ? step.at : null, when: step.when }; rows.push(row); }
      row.lines.push({ text: step.text, detail: step.detail || null, when: step.when });
      if ("answer" in step) row.answered = step.when;
    }
    const ended = Boolean(run.ended);
    const how = { failed: "failed", stopped: "stopped" }[run.state] || "done";
    const close = typeof run.last === "number" ? run.last : typeof run.seconds === "number" && run.seconds ? run.seconds : null;
    rows.forEach((row, at) => {
      const last = at === rows.length - 1;
      // A question that has been answered yes is done with, though the engine has not yet said what it does next.
      row.state = !last ? "done" : ended ? how : run.approval ? "asking" : run.state === "stopping" ? "stopped" : row.key === "ask" && row.answered ? "done" : "now";
      // How long it took, from the engine's own times; a question's wait is the user's, by this side's clock.
      const next = rows.slice(at + 1).find((one) => one.at !== null);
      const end = next ? next.at : ended ? close : null;
      row.seconds = row.key === "ask" ? (row.answered ? Math.round((row.answered - row.when) / 100) / 10 : null) : row.at !== null && end !== null ? Math.max(0, Math.round((end - row.at) * 10) / 10) : null;
      row.since = row.state === "now" || row.state === "asking" ? row.when : null;
    });
    const seen = new Set(rows.map((row) => row.key));
    // The rest of the plan: to come while it runs, not reached if it ended early, and left out of a run that finished without it.
    const rest = plan.filter((one) => !seen.has(one.key)).map((one) => ({ key: one.key, label: one.label, planned: true, lines: [], state: ended ? "unreached" : "next", seconds: null, since: null }));
    const all = rows.concat(ended && how === "done" ? [] : rest);
    const current = rows.length ? rows[rows.length - 1] : null;
    const reached = plan.filter((one) => seen.has(one.key)).length;
    return {
      rows: all, ended, state: run.state, total: ended && run.seconds ? run.seconds : null, since: !ended && run.began ? run.began : null,
      now: !current || (current.key === "ask" && current.state === "done") ? "Starting" : run.approval ? "Waiting for your answer" : run.state === "stopping" ? "Stopping" : current.lines[current.lines.length - 1].text,
      step: plan.length && current && current.planned ? { at: reached, of: plan.length } : null, words: count(run.text),
    };
  }

  function versions(taskId) {
    // Every result this task has had, oldest first. One that was sent back stays, with what was asked of the next.
    const all = store.artifactsOf(taskId).slice().reverse();
    return all.map((artifact, at) => {
      const run = store.all("executions").find((one) => one.id === artifact.run) || null;
      const next = all[at + 1];
      const after = next ? store.all("executions").find((one) => one.id === next.run) : null;
      return { number: at + 1, artifact, run, latest: at === all.length - 1, asked: artifact.note || (run ? run.note : "") || "", sentBack: next ? next.note || (after ? after.note : "") || "" : "" };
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
    // The whole review of one task: `pick` is the id of the version to read, the newest otherwise.
    const task = store.task(taskId);
    const all = task ? versions(taskId) : [];
    if (!task || !all.length) return null;
    const shown = all.find((one) => one.artifact.id === pick) || all[all.length - 1];
    const run = shown.run;
    const material = materialOf(task, shown.artifact);
    const way = shown.artifact.way || (run ? run.way : "");
    // Before and after: only where one text went in and one came out.
    const compare = [];
    if (way === "text" || !way) {
      if (material.length === 1 && material[0].text) compare.push({ key: "original", label: material[0].name, text: material[0].text });
      else if (!material.length && (task.brief || task.description).length >= LONG_ENOUGH) compare.push({ key: "original", label: "What you asked", text: task.brief || task.description });
    }
    const previous = all[shown.number - 2];
    if (previous) compare.push({ key: "previous", label: `Version ${previous.number}`, text: previous.artifact.text });
    const going = store.runOf(taskId);
    const state = store.taskState(task);
    const decide = task.status === "review" && shown.latest && shown.artifact.state === "review";
    return {
      task, space: store.space(task.space), agent: store.agent(shown.artifact.agent), by: shown.artifact.by, versions: all, shown, run, going, state,
      // What was asked, whole: a task written in the Brief keeps its words as one piece.
      brief: task.brief ? { title: "", description: task.brief } : { title: task.title, description: task.description }, material, sources: sourcesOf(shown.artifact), compare, way,
      words: count(shown.artifact.text), can: { approve: decide, sendBack: decide },
    };
  }

  return { blocks, inline, lead, diff, count, trail, versions, of, MAX_DIFF_WORDS };
})();
