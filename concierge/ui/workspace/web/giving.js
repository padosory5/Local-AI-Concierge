"use strict";

// Giving an agent work: everything the Brief does with what the person wrote and added,
// worked out with no page in it so it can be checked on its own. The words are kept whole,
// exactly as written; what goes with them becomes resources of the Space; and an agent is
// given access only to what goes with its task, through the same grant as anywhere else,
// said beforehand. Who can do a task is the engine's answer, never decided here.
window.noir = window.noir || {};
window.noir.giving = (() => {
  const store = window.noir.store;
  const MAX_TITLE = 84;     // of the line a task goes by on its block
  const LONG_PASTE = 1500;  // characters, or LONG_LINES lines: pasted into the request, this much is material, not the request
  const LONG_LINES = 20;

  function titleOf(text) {
    // What a task goes by, from its own first sentence. The whole of what was asked is
    // kept apart, as `brief`: this is only for showing it in a small place.
    const whole = String(text || "").trim();
    const first = whole.split(/\n/)[0].trim();
    const sentence = (first.match(/^.*?[.!?](?=\s|$)/) || [first])[0];
    if (sentence.length <= MAX_TITLE) return { title: sentence, description: whole.slice(whole.indexOf(sentence) + sentence.length).trim() };
    return { title: `${sentence.slice(0, MAX_TITLE - 1).replace(/\s+\S*$/, "")}…`, description: whole };
  }

  const isLong = (text) => text.length >= LONG_PASTE || text.split("\n").length >= LONG_LINES;
  const words = (text) => (String(text || "").trim().match(/\S+/g) || []).length;

  function pasted(text, materials, spaceId) {
    // Text pasted as material: a note of its own, named so it can be told from the others.
    const taken = [...materials.map((one) => one.name), ...store.resourcesIn(spaceId).map((one) => one.name)];
    let name = "Pasted text";
    for (let n = 2; taken.includes(name); n++) name = `Pasted text ${n}`;
    return { source: "pasted", kind: "note", name, where: text.trim() };
  }

  function fromSpace(resource) {
    return { source: "space", kind: resource.kind, name: resource.name, where: store.placeOf(resource), resource: resource.id, sample: Boolean(resource.sample) };
  }

  function fromComputer(told) {
    // `told` is what the app's side said a place on this computer is (Bridge.describe).
    return { source: "computer", kind: told.kind, name: told.name, where: told.path };
  }

  function fromPlace(told) {
    // `told` is what the app's side fetched from a connected place when the person picked it (Bridge.fetch_material):
    // a file it keeps in its own folder, or the words themselves where nothing is kept. Which place, and what
    // the thing is, are that side's words: nothing here knows a place by name.
    const more = { source: "place", name: told.name, from: told.from || "", what: told.what || "", words: told.words || 0, minutes: told.minutes || 0 };
    return told.kind === "file" ? { ...more, kind: "file", where: told.path } : { ...more, kind: "note", where: String(told.text || "").trim() };
  }

  const same = (a, b) => (a.source === "space" && b.source === "space" ? a.resource === b.resource : a.source === b.source && a.where === b.where);
  const add = (materials, more) => materials.concat(more.filter((one) => !materials.some((other) => same(one, other))).filter((one, at, all) => all.findIndex((other) => same(one, other)) === at));

  function briefFor(agent, text, materials) {
    // The question put to the engine while a task is being written: this agent, these
    // words, this material, as it would stand once given (what goes with a task is what
    // its agent is given). The engine reads nothing for it.
    return {
      agent: { name: agent.name, role: agent.role, instructions: agent.instructions, capabilities: agent.capabilities, execution: agent.execution, model: agent.model },
      task: { title: String(text || "").trim(), description: "" },
      resources: materials.map((one) => ({ name: one.name, kind: one.kind, where: one.where, allowed: true })),
    };
  }

  const busy = (agent) => agent.paused || store.runsBy(agent.id).some((run) => !run.ended);

  function rank(agents, verdicts) {
    // Whom to suggest: one that can do it before one that can with a caution, a free one
    // before a busy one, then the order they are in. Nobody, when nobody can.
    const order = { yes: 0, caution: 1 };
    const fits = agents.filter((one) => verdicts[one.id] && verdicts[one.id].fit in order);
    fits.sort((a, b) => order[verdicts[a.id].fit] - order[verdicts[b.id].fit] || Number(busy(a)) - Number(busy(b)) || agents.indexOf(a) - agents.indexOf(b));
    return fits.length ? fits[0].id : "";
  }

  function grants(spaceId, agentId, materials) {
    // What giving this task to this agent would change about what it may use, by name:
    // said in the Brief before anything is done.
    const held = store.access(spaceId, agentId).map((one) => one.id);
    const has = materials.filter((one) => one.source === "space" && held.includes(one.resource));
    return { has: has.map((one) => one.name), given: materials.filter((one) => !has.includes(one)).map((one) => one.name), added: materials.filter((one) => one.source !== "space").map((one) => one.name) };
  }

  // ------------------------------------------------------------ a skill, and a result kept as a file

  function fromSkill(skill, keep) {
    // What a task keeps of the skill it was started from. Not keeping a file is the person's choice, made in the Brief.
    return skill ? { id: skill.id, name: skill.name, reads: skill.reads || "", gather: skill.gather || [], keeps: keep ? skill.keeps || "" : "" } : null;
  }

  const stem = (name) => String(name || "").replace(/\.[A-Za-z0-9]{1,5}$/, "");
  const lastPart = (place) => String(place || "").replace(/[\\/]+$/, "").split(/[\\/]/).pop() || String(place || "");

  // A draft's parts go by their labels as the engine's own text of a draft has them (concierge/drafting.py, `heading`).
  const partName = (label) => (/^(?:[\divxlc]{1,6}[.)]?|[a-z][.)]?)$/i.test(String(label).trim()) ? `Part ${label}` : String(label).trim());

  function draftText(draft) {
    // A draft as plain text, as the engine writes one (`as_text` there, which a test keeps the same as this): what a
    // version the user changed shows wherever a result is read as text, and what is kept as a file.
    const flags = draft.flags || [];
    const out = draft.note ? [draft.note] : [];
    for (const part of draft.parts || []) {
      const lines = [`## ${partName(part.part)}${part.by === "you" || part.by === "changed" ? " (yours)" : ""}`, part.answer || "(nothing written yet)"];
      if (part.rests_on) lines.push(`Rests on: ${part.rests_on}`);
      if (part.needs) lines.push(`Needs from you: ${part.needs}`);
      if (part.unsure) lines.push(`Unsure: ${part.why || "the model could not tell whether this is right"}`);
      for (const flag of flags) if (flag.part === part.part) lines.push(`Flagged: ${flag.says}`);
      out.push(lines.join("\n\n"));
    }
    const loose = flags.filter((flag) => !flag.part).map((flag) => flag.says);
    if (loose.length) out.push(`## To look at\n\n${loose.map((says) => `- ${says}`).join("\n")}`);
    return out.join("\n\n");
  }

  function keptName(task) {
    // What a result's file goes by: the first file it was made from, then what the skill is called; with no file, the task's own title.
    if (task.draft) return `${task.title} - Draft`;
    const file = store.attached(task.id).find((one) => one.kind === "file");
    const called = task.skill ? task.skill.name : "";
    return file && called ? `${stem(file.name)} - ${called}` : file ? `${stem(file.name)} - result` : task.title;
  }

  function beside(task) {
    // What the result was made from, to put beside it: files are copied and pasted text is written out. A folder is left where it is.
    return store.attached(task.id).filter((one) => (one.kind === "file" || one.kind === "note") && store.placeOf(one)).map((one) => ({ name: one.name, kind: one.kind, where: store.placeOf(one) }));
  }

  function fileText(task, artifact) {
    // The result as it was reviewed, code's own lines about how much was read included, under a heading and over a line that says where it came from.
    const day = new Date(artifact.created);
    const when = `${day.getFullYear()}-${String(day.getMonth() + 1).padStart(2, "0")}-${String(day.getDate()).padStart(2, "0")}`;
    const from = store.attached(task.id).map((one) => one.name);
    return `# ${keptName(task)}\n\n${String(artifact.text || "").trim()}\n\n---\n\n*Written by ${artifact.by || "an agent"} in Noir on ${when}${from.length ? `, from ${from.join(", ")}` : ""}.*\n`;
  }

  function keptIn(spaceId, folder) {
    // The folder results are kept in becomes one of the Space's resources, once, so an agent that reads folders can be
    // given it. Nobody is given access by this: that is still one agent and one resource at a time.
    const same = (a, b) => String(a).replace(/[\\/]+$/, "").toLowerCase() === String(b).replace(/[\\/]+$/, "").toLowerCase();
    if (!folder || !store.space(spaceId) || store.resourcesIn(spaceId).some((one) => one.kind === "folder" && same(store.placeOf(one), folder))) return null;
    return store.createResource({ space: spaceId, name: lastPart(folder), kind: "folder", where: folder });
  }

  async function give({ space, text, agent = "", materials = [], start = false, skill = null, folder = "", about = null }) {
    // `about`: the thing a course site lists that the task was started on. The task, and what is added with it, are kept with that thing.
    // Make the task, with what goes with it, and give it to its agent. Starting is a
    // separate wish: without it, everything is saved and nothing runs. If the engine will
    // not start it, the task is still there, saved, with the reason handed back.
    const whole = String(text || "").trim();
    const who = agent ? store.agent(agent) : null;
    if (!whole || !store.space(space) || (agent && (!who || !store.membership(space, agent)))) return { task: null, started: false, why: "" };
    let task = null;
    const { title, description } = titleOf(whole);
    store.quietly(() => {
      task = store.createTask({ space, title, description, brief: whole, skill, about });
      // Where this Space keeps results as files is chosen once, and said in the Brief before this.
      if (folder && store.space(space).keeps !== folder) store.updateSpace(space, { keeps: folder });
      const with_ = materials.map((one) => (one.source === "space" ? store.resource(one.resource) : store.createResource({ space, name: one.name, kind: one.kind, where: one.where, about })))
        .filter((one) => one && one.space === space);
      for (const one of with_) store.attach(one.id, task.id);
      if (who) {
        store.assign(task.id, who.id);
        // Access is given per Space, one resource at a time, here as anywhere: only what goes with this task.
        const held = store.access(space, who.id).map((one) => one.id);
        for (const one of with_) if (!held.includes(one.id)) store.grant(one.id, who.id);
      }
    }, { kind: "task", text: who ? `Gave ${who.name} “${title}”` : `Saved the task “${title}”`, space, ref: { type: "task", id: task ? task.id : "" } });
    if (!start || !who) return { task, started: false, why: "" };
    const result = await store.startTask(task.id);
    return { task, started: Boolean(result.ok), why: result.ok ? "" : result.why || "" };
  }

  return { MAX_TITLE, LONG_PASTE, LONG_LINES, titleOf, isLong, words, pasted, fromSpace, fromComputer, fromPlace, add, briefFor, busy, rank, grants, give, fromSkill, keptName, beside, fileText, keptIn, lastPart, draftText, partName };
})();
