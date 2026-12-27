// Asking a Space's documents (the school pilot, step 4). Offered on a Space where an agent that reads
// folders may read one there: a question goes to that agent with those folders, and is answered by the
// engine's own documents way, as any task given that agent would be. Nothing here reads a document,
// chooses what answers, or knows what the documents are about.
//
// An answer needs no decision, so nothing is approved: each is kept in a list under the box, with the
// sentence it rests on and its file, which opens in its own program. Each is a run on Operations too.
window.noir = window.noir || {};
window.noir.asking = (() => {
  const store = window.noir.store;
  const reading = window.noir.reading;
  const { el, button, icon, toast, confirm } = window.noir.kit;
  const blocks = () => window.noir.blocks;
  const review = () => window.noir.review;

  const SHOWN = 6;  // the newest answers shown; the rest fold under "and N more"
  const typed = {};  // what is half written in each Space's box, so a redraw never empties it
  const open = {};  // whether each Space's list shows every answer
  const sending = {};  // the Spaces a question is on its way in
  const why = {};  // why the last question asked in a Space was not started

  const list = (names) => (names.length < 3 ? names.join(" and ") : `${names.slice(0, -1).join(", ")} and ${names[names.length - 1]}`);

  function panel(space) {
    const who = store.askers(space.id);
    const asked = store.questionsIn(space.id);
    if (!who.length && !asked.length) return null;
    const off = space.course && window.noir.rules.off(space.course.name);
    if (off && !asked.length) return null;
    const box = el("input", "input");
    Object.assign(box, { type: "text", value: typed[space.id] || "", placeholder: who.length ? `Ask about ${list([...new Set(who.flatMap((one) => one.folders.map((folder) => folder.name)))])}` : "" });
    box.disabled = off || !who.length;
    box.addEventListener("input", () => { typed[space.id] = box.value; });
    const go = button("btn small primary", "Ask", () => send(space, box), `Answered by ${who.length ? who[0].agent.name : "nobody yet"} from this Space's folders`);
    go.disabled = off || !who.length;
    box.addEventListener("keydown", (event) => { if (event.key === "Enter" && !event.isComposing) { event.preventDefault(); send(space, box); } });
    const shown = open[space.id] ? asked : asked.slice(0, SHOWN);
    return el("div", "panel asking", el("div", "panel-head", el("h2", "", `Ask ${space.name}`), asked.length ? el("span", "badge", String(asked.length)) : null),
      el("div", "ask-line", box, go),
      el("p", "part-quiet", off ? window.noir.rules.OFF(space.course.name) : who.length ? `Answered from what is in this Space's ${who[0].folders.length === 1 ? "folder" : "folders"}, by ${who[0].agent.name}, with the sentence each answer rests on. Nothing to approve.`
        : store.NO_ASKER),
      why[space.id] ? el("p", "part-quiet bad", why[space.id]) : null,
      ...shown.map(answer),
      asked.length > SHOWN ? button("btn-link due-more", open[space.id] ? "Show less" : `and ${asked.length - SHOWN} more`, () => { open[space.id] = !open[space.id]; window.noir.app.render(); }) : null);
  }

  async function send(space, box) {
    const words = box.value.trim();
    if (!words) return box.focus();
    if (sending[space.id]) return;  // one press asks once, and what is typed next stays
    sending[space.id] = true;
    why[space.id] = "";
    typed[space.id] = box.value = "";
    try {
      const asked = await store.ask(space.id, words);
      if (!asked.ok) { why[space.id] = asked.why || "That couldn't be asked."; typed[space.id] = typed[space.id] || words; }
    } finally { sending[space.id] = false; }
    window.noir.app.render();
  }

  function answer(task) {
    // One question, and what became of it, in the engine's words.
    const run = store.runOf(task.id);
    const last = store.runsOf(task.id)[0] || null;
    // The answer is what the newest run that ended made, if it made one: asked again and failed, the failure is what stands.
    const result = last && last.ended ? store.all("artifacts").find((one) => one.run === last.id && one.state === "answer") || null : null;
    const who = store.assignee(task.id);
    const head = el("div", "ask-q", el("b", "", task.brief || task.title), el("span", "block-meta", who ? who.name : ""),
      button("icon-btn", icon("close", 14), () => forget(task), "Delete this question and its answer"));
    if (run && run.approval) return el("div", "ask-item", head, blocks().question(run));
    if (run) return el("div", "ask-item", head, blocks().trail(run, "line"), button("btn small", "Stop", () => store.stopRun(run.id)));
    if (result) {
      // The same sentence of the same file is shown once: an answer that used two passages of one file named one sentence
      // for both, and the row stood there twice (the real window, 21 Dec 2026).
      const said = new Set();
      const once = reading.sourcesOf(result).filter((one) => !said.has(`${one.where}\n${one.title}`) && said.add(`${one.where}\n${one.title}`));
      const sources = once.slice(0, 4).map((one) => el("div", "ask-source", el("span", "ask-quote", `“${one.title}”`), el("span", "block-meta", one.where),
        one.open ? button("btn small", "Open", () => review().open(one.open), one.web ? "Open in your browser" : "Open the file in its own program") : null));
      return el("div", "ask-item", head, review().prose(result.text), ...sources);
    }
    // It did not finish: why, in the engine's words, and the way on.
    const said = last ? last.error || (last.state === "incomplete" ? "The answer ran out of room before it was finished." : last.state === "stopped" ? "Stopped before it was answered." : "") : "";
    return el("div", "ask-item", head, el("p", "part-quiet bad", said || "It wasn't answered."), button("btn small", "Ask again", () => again(task)));
  }

  async function again(task) {
    const started = await store.startTask(task.id);
    if (!started.ok) toast(started.why || "That couldn't be asked again.");
  }

  async function forget(task) {
    if (store.runOf(task.id)) return toast("Stop it first: it is being answered.");
    if (!(await confirm({ title: "Delete this question?", text: "The question and its answer go from this Space. The files it was answered from are not touched.", yes: "Delete", danger: true }))) return;
    store.deleteTask(task.id);
  }

  return { panel, answer, SHOWN };
})();
