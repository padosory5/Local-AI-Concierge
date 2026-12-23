"use strict";

// The Brief: how an agent is given work. It is written the way one asks a person: what is
// needed, in the person's own words, then what to work from, then who does it. The words
// come first and have the most room; what was added is listed with where it comes from;
// each agent says whether it can do this and why, by the engine's own answer; and what the
// chosen agent would be given access to is said before anything is done. Starting and
// saving for later are two different buttons, and Cancel makes nothing.
window.noir = window.noir || {};
window.noir.brief = (() => {
  const store = window.noir.store;
  const giving = window.noir.giving;
  const { el, button, icon, avatar, resourceIcon, select, textarea, count, day, toast, menu, confirm } = window.noir.kit;
  const app = () => window.noir.app;
  const layer = () => document.getElementById("layer");

  let at = null;       // the Brief that is open: what was written, what goes with it, who was chosen
  let pane = null;
  let asked = 0;       // which question to the engine the answers on screen belong to
  let checkTimer = 0;
  let offered = [];    // the skills a task can be started from, as the app's side lists them: words only
  let givers = [];     // the connected places that can hand a task something to work from, as the app's side declares them

  const members = () => (at ? store.members(at.space) : []);
  const chosen = () => (at && at.agent ? store.agent(at.agent) : null);
  const verdict = (agent) => (agent && at.verdicts[agent.id]) || null;

  function open({ space = "", text = "", agent = "", materials = [], written = "", starts = "", fetch = null, about = null } = {}) {
    // `about`: the thing a course site lists that this was opened for; the task made here is kept with it.
    // `written`: what the opener wrote in (a thing that is due: what, for which course, by when), kept under a skill's words.
    // `starts`: the skill made for it is chosen by that setting of its own once the skills are listed. `fetch`: the thing's
    // own words, fetched from the connected place on this press (one read), or said why they aren't there.
    const spaces = store.all("spaces");
    if (!spaces.length) return toast("Make a Space first: a task belongs to one.");
    if (at) close(true);
    const where = store.space(space) ? space : (store.all("spaces").find((one) => one.home) || spaces[0]).id;
    at = { space: where, text: text || written, agent: agent && store.membership(where, agent) ? agent : "", picked: Boolean(agent && store.membership(where, agent)), materials: giving.add([], materials), verdicts: {}, checked: false, pasting: false, from: null, busy: false,
      skill: null, keep: false, folder: store.space(where).keeps || "", written, starts, fetching: null, about };
    build();
    check(true);
    look();
    if (fetch) fetchFor(fetch);
  }

  async function fetchFor({ key, name, what, gives, pasted }) {
    // A thing that is due, fetched from where it lives as it was asked for: one read, and only of what was asked. A thing from a
    // list the user pasted has nothing to fetch: Noir never reaches the place it came from.
    const mine = { name, why: "", busy: Boolean(what && gives) };
    at.fetching = mine;
    if (pasted) {
      mine.why = `Its instructions are in ${name}: Noir has only its title and when it is due, from the list you pasted. Paste them here, or add them as a file.`;
      return draw();
    }
    if (!what || !gives) {
      mine.why = `${name} gave only its title and when it is due. Paste its instructions, or add them as a file.`;
      return draw();
    }
    draw();
    const got = await store.api().fetch_material(key, what);
    if (!at || at.fetching !== mine) return;
    mine.busy = false;
    if (!got || !got.ok) { mine.why = `Its instructions weren't read. ${(got && got.why) || "That didn't work."}`; return draw(); }
    at.fetching = null;
    take([giving.fromPlace(got)]);
  }

  async function look() {
    // Which skills there are is the app's side's answer. A page outside the app offers none.
    const api = store.api();
    if (!api || !api.skills) return;
    const told = await api.skills();
    offered = (told && told.skills) || [];
    if (!at) return;
    // Opened for a thing that is due: the skill made for that, by its own setting, with what was written in kept under its words.
    // One of the user's own made for it comes before Noir's own.
    const fits = at.starts && !at.skill ? offered.find((one) => one.starts === at.starts && !one.shipped) || offered.find((one) => one.starts === at.starts) : null;
    if (fits && at.text.trim() === written(null)) {
      Object.assign(at, { skill: fits, keep: Boolean(fits.keeps), text: written(fits) });
      box.value = at.text;
      grow();
      check();
    }
    draw();
    // Which places are connected and can hand a task something is the app's side's answer too. Nothing is asked of a place for it.
    const places = api.connections ? await api.connections() : null;
    givers = ((places && places.connections) || []).filter((one) => one.state && one.state.gives && one.gives);
    draw();
  }

  async function fromPlace(one) {
    // What a connected place lists is asked for when its list is opened, and one thing is fetched when it is picked: never before.
    const link = el("input", "input");
    Object.assign(link, { type: "text", placeholder: one.gives.placeholder || "", spellcheck: false });
    link.addEventListener("keydown", (event) => { if (event.key === "Enter" && !event.ctrlKey && !event.metaKey && !event.isComposing) { event.preventDefault(); pick(link.value); } });
    const mine = { key: one.key, name: one.name, gives: one.gives, items: null, why: "", busy: "", link };
    Object.assign(at, { from: mine, pasting: false });
    draw();
    const told = await store.api().material(one.key);
    if (!at || at.from !== mine) return;  // closed, or another place opened, while it was asked
    mine.items = told && told.ok ? told.items || [] : [];
    mine.why = told && told.ok ? "" : (told && told.why) || "That didn't work.";
    draw();
  }

  async function pick(what) {
    const mine = at && at.from;
    const asked = String(what || "").trim();
    if (!mine || mine.busy) return;
    if (!asked) return mine.link.focus();
    Object.assign(mine, { busy: asked, why: "" });
    draw();
    const got = await store.api().fetch_material(mine.key, asked);
    if (!at || at.from !== mine) return;
    mine.busy = "";
    if (!got || !got.ok) { mine.why = (got && got.why) || "That didn't work."; return draw(); }
    at.from = null;
    take([giving.fromPlace(got)]);
  }

  function close(quiet = false) {
    if (!pane) return;
    clearTimeout(checkTimer);
    pane.remove();
    pane = null;
    at = null;
    layer().hidden = !layer().children.length;
    if (!quiet) app().render();
  }

  async function cancel() {
    // Nothing has been made, so there is nothing to undo; only a long request is asked about, since it can't be got back.
    const own = at.text.trim().length > 80 && at.text.trim() !== written(at.skill);  // a skill's own words, and what was written in, untouched, can be had again
    if (own || at.materials.length) {
      if (!(await confirm({ title: "Discard this?", text: "What you wrote and added here hasn't been saved as a task.", yes: "Discard" }))) return;
    }
    close();
  }

  // ------------------------------------------------------------ who can do it

  function check(now = false) {
    // Ask the engine, a moment after the last change, whether each agent here can do this as it stands.
    clearTimeout(checkTimer);
    checkTimer = setTimeout(async () => {
      if (!at) return;
      const mine = ++asked;
      const who = members();
      const api = store.api();
      if (!api || !api.fit || !at.text.trim() || !who.length) {
        at.verdicts = {};
        at.checked = Boolean(api && api.fit);
      } else {
        const answers = await api.fit(who.map((one) => giving.briefFor(one, at.text, at.materials)));
        if (!at || mine !== asked) return;  // something changed while it was asked: a newer answer is on its way
        at.verdicts = Object.fromEntries(who.map((one, index) => [one.id, answers[index]]));
        at.checked = true;
      }
      // The suggestion follows what is written until the person chooses for themselves.
      if (!at.picked) at.agent = giving.rank(who, at.verdicts);
      draw();
    }, now ? 0 : 280);
  }

  const suggested = () => giving.rank(members(), at.verdicts);

  function inOrder(who) {
    // The one suggested first, then those that can, then those that can't; otherwise as they are in the Space.
    const first = suggested();
    const place = (one) => (one.id === first ? 0 : { yes: 1, caution: 2, no: 3 }[(verdict(one) || {}).fit] || 1);
    return who.slice().sort((a, b) => place(a) - place(b) || who.indexOf(a) - who.indexOf(b));
  }

  function agentCard(one) {
    const fit = verdict(one);
    const on = at.agent === one.id;
    const free = !giving.busy(one);
    const node = button(`fit-card${on ? " on" : ""}${fit && fit.fit === "no" ? " off" : ""}`, [], () => { at.agent = one.id; at.picked = true; draw(); });
    node.setAttribute("aria-pressed", String(on));
    const tags = [suggested() === one.id ? el("span", "tag", "Suggested") : null, one.paused ? el("span", "tag", "Paused") : !free ? el("span", "tag", store.agentStatus(one) === "review" ? "Needs your yes" : "Busy") : null];
    // In the engine's own words: why it fits, what it would not do, or why it can't.
    const asks = fit && fit.way === "web" && fit.fit !== "no" && one.execution !== "auto" ? " It asks before it searches." : "";
    const line = !at.text.trim() ? one.role || "No description yet" : !fit ? (at.checked ? one.role : "Checking…") : fit.fit === "no" ? `Can’t do this one. ${fit.line}` : `${fit.line}${asks}`;
    const gets = on && at.materials.length ? giving.grants(at.space, one.id, at.materials) : null;
    const list = (names) => (names.length < 3 ? names.join(" and ") : `${names.slice(0, -1).join(", ")} and ${names[names.length - 1]}`);
    const given = gets && (gets.given.length || gets.has.length) ? el("p", "fit-gets", [gets.given.length ? `It will be given ${list(gets.given)} in this Space.` : "", gets.has.length ? `It can already use ${list(gets.has)}.` : ""].filter(Boolean).join(" ")) : null;
    node.append(avatar(one, "md"), el("div", "fit-words", el("div", "fit-name", one.name, ...tags.filter(Boolean)), el("p", fit && fit.fit === "caution" ? "caution" : "", line), given));
    return node;
  }

  // ------------------------------------------------------------ what it works from

  function sourceOf(one) {
    const kind = { folder: "A folder", file: "A file", note: "A note", link: "A link" }[one.kind] || "Something";
    if (one.source === "space") return `${kind} already in this Space${one.sample ? ", a sample that comes with Noir" : ""}`;
    if (one.source === "computer") return `${kind} from your computer. It will be added to this Space. ${one.where}`;
    // Fetched from a connected place when it was picked: what it is, how much it says, and where it now is, in that side's words.
    if (one.source === "place") return [`${one.what || kind} from ${one.from}`, one.minutes ? `${one.minutes} min` : "", count(one.words, "word", "words")].filter(Boolean).join(" · ") + (one.kind === "file" ? ". Read just now and kept on this computer. It will be added to this Space." : ". It will be kept as a note in this Space.");
    return `${count(giving.words(one.where), "word", "words")} you pasted. It will be kept as a note in this Space: “${one.where.slice(0, 70).replace(/\s+/g, " ")}${one.where.length > 70 ? "…" : ""}”`;
  }

  function take(more, refused = []) {
    // Add what was chosen, dropped or pasted, once each; what can't be read is said and left out.
    const before = at.materials.length;
    at.materials = giving.add(at.materials, more);
    if (refused.length) toast(refused.length === 1 ? `${refused[0].name} was left out. ${refused[0].why}` : `${refused.length} things were left out: Noir can't read them.`);
    else if (more.length && at.materials.length === before) toast("That is already here.");
    check();
    draw();
  }

  async function fromComputer(folder) {
    const api = store.api();
    const places = folder ? [await api.pick(true)].filter(Boolean) : await api.pick_files();
    if (!at || !places.length) return;
    const told = await api.describe(places);
    take(told.filter((one) => one.ok).map(giving.fromComputer), told.filter((one) => !one.ok));
  }

  function dropped(told) {
    // Files or folders dropped on the window, already looked at by the app's side. With no Brief open, one opens in the Space on screen.
    const fine = told.filter((one) => one.ok).map(giving.fromComputer);
    const refused = told.filter((one) => !one.ok);
    if (!at) {
      const [name, id] = app().route().split("/");
      open({ space: name === "space" ? id : "", materials: fine });
      if (refused.length) take([], refused);
      return;
    }
    take(fine, refused);
  }

  function materials() {
    const rows = at.materials.map((one) => el("div", "mrow", el("span", "block-icon", resourceIcon(one.kind)), el("div", "mrow-words", el("b", "", one.name, one.sample ? el("span", "tag", "Sample") : null), el("span", "", sourceOf(one))),
      button("icon-btn", icon("close", 14), () => { at.materials = at.materials.filter((other) => other !== one); check(); draw(); }, "Take it off")));
    const inApp = store.inApp() && store.api().describe;
    const free = store.resourcesIn(at.space).filter((one) => !at.materials.some((other) => other.resource === one.id));
    const more = button("btn small", "From this Space", () => menu(more, free.map((one) => ({ label: one.name, icon: { folder: "folder", file: "file", link: "link", note: "note" }[one.kind], run: () => take([giving.fromSpace(one)]) }))), free.length ? "Something already in this Space" : "Nothing else is in this Space yet");
    more.disabled = !free.length;
    const paste = el("textarea", "input paste-box");
    paste.placeholder = "Paste or type the text it should work from";
    paste.rows = 4;
    const pasting = at.pasting ? el("div", "paste-row", paste, el("div", "row-actions", button("btn small", "Cancel", () => { at.pasting = false; draw(); }),
      button("btn small primary", "Add this text", () => { if (!paste.value.trim()) return paste.focus(); at.pasting = false; take([giving.pasted(paste.value, at.materials, at.space)]); }))) : null;
    if (at.pasting) requestAnimationFrame(() => paste.focus());
    // A connected place that can hand a task something: its own list, and a box for one thing's link. The box is made once, so a redraw never empties it.
    const from = at.from;
    const item = (one) => {
      const node = button("place-item", [el("span", "", one.name), el("span", "place-when", [one.when ? day(one.when) : "", one.minutes ? `${one.minutes} min` : ""].filter(Boolean).join(" · "))], () => pick(one.id), one.folder || "");
      node.disabled = Boolean(from.busy);
      return node;
    };
    const add = from ? button("btn small primary", "Add", () => pick(from.link.value)) : null;
    if (add) add.disabled = Boolean(from.busy);
    const placing = from ? el("div", "paste-row place-row", el("span", "label", from.gives.listed),
      from.items === null ? el("p", "part-quiet", `Asking ${from.name}…`) : !from.items.length && !from.why ? el("p", "part-quiet", `${from.name} lists nothing yet.`) : null,
      ...(from.items || []).map(item), el("span", "label", from.gives.paste), el("div", "place-link", from.link, add),
      from.busy ? el("p", "part-quiet", `Fetching it from ${from.name}…`) : null, from.why ? el("p", "part-quiet bad", from.why) : null,
      el("div", "row-actions", button("btn small", "Cancel", () => { at.from = null; draw(); }))) : null;
    const adders = el("div", "dropzone", el("span", "", inApp ? "Drop files or a folder here, or add:" : "Add what it should work from:"),
      inApp ? button("btn small", "Choose files", () => fromComputer(false)) : null, inApp ? button("btn small", "Choose a folder", () => fromComputer(true)) : null,
      more, button("btn small", "Paste text", () => { Object.assign(at, { pasting: true, from: null }); draw(); }),
      ...(inApp ? givers.map((one) => button("btn small", `From ${one.name}`, () => fromPlace(one), `${one.gives.what}, fetched when you pick`)) : []));
    const fetching = at.fetching ? el("p", `part-quiet${at.fetching.why ? " bad" : ""}`, at.fetching.busy ? `Reading its instructions from ${at.fetching.name}…` : at.fetching.why) : null;
    return [el("span", "label", at.materials.length ? `What it works from · ${at.materials.length}` : "What should it work from?"), ...rows, fetching, pasting, placing, at.pasting || from ? null : adders];
  }

  // ------------------------------------------------------------ a skill to start from, and a result to keep

  // The box as a skill and what the opener wrote in would leave it, before the person changed a word.
  const written = (skill) => `${skill ? skill.ask : ""}\n\n${(at && at.written) || ""}`.trim();

  function choose(skill) {
    // The words in the box are the person's own: a skill's words go in only where the box is empty, or still holds,
    // unchanged, the words of the skill chosen before. What the skill sets besides (reading all of it, keeping a file) follows it.
    const untouched = !at.text.trim() || at.text.trim() === written(at.skill);
    at.skill = skill;
    at.keep = Boolean(skill && skill.keeps);
    if (untouched) { at.text = written(skill); box.value = at.text; grow(); }
    check();
    draw();
  }

  function skills() {
    if (!offered.length) return [];
    const chip = (label, one, title) => {
      const node = button("segment", label, () => choose(one), title);
      node.setAttribute("aria-pressed", String((at.skill ? at.skill.id : "") === (one ? one.id : "")));
      return node;
    };
    const about = at.skill ? el("p", "part-quiet", `${at.skill.about}${at.skill.reads ? " What goes with it is read whole: a long text is read a part at a time." : ""}`) : null;
    // What was asked can be kept as a skill of the user's own, to start from next time: the form opens with it, and nothing is saved until Save.
    const keep = at.text.trim() && store.inApp() && store.api().save_skill ? button("btn-link", "Save as a skill", () => window.noir.skills.fromTask(at.text, at.skill), "Keep what you asked as a skill to start from another time") : null;
    return [el("div", "skill-row", el("span", "label", "Start from"), el("div", "segments words", chip("Your own words", null, "No skill"), ...offered.map((one) => chip(one.name, one, one.about))), keep), about];
  }

  function keeping() {
    // A result that is one to keep as a file: where it would go is chosen once for the Space, and not keeping one
    // is as much a choice. Nothing is written here, or by the run: only when the result is approved, on a press that says the place.
    if (!at.skill || !at.skill.keeps) return [];
    const inApp = store.inApp() && store.api().pick;
    const pick = async () => { const place = await store.api().pick(true); if (at && place) { Object.assign(at, { folder: place, keep: true }); draw(); } };
    const says = !at.keep ? "No file will be kept. The result stays in Noir, where it can be read and copied."
      : at.folder ? `As a file in ${at.folder}, once you have read the result and pressed Approve and save. Nothing is written before that.`
        : "No folder is chosen yet. Choose one now, or when you approve the result.";
    return [el("span", "label", "Keep the result"), el("div", "mrow keep", el("span", "block-icon", resourceIcon("folder")), el("div", "mrow-words", el("span", "", says)),
      el("div", "row-actions", at.keep && inApp ? button("btn small", at.folder ? "Change" : "Choose a folder", pick) : null,
        button("btn small", at.keep ? "Don’t keep a file" : "Keep it as a file", () => { at.keep = !at.keep; draw(); })))];
  }

  // ------------------------------------------------------------ the two ways out

  function verdictOnStart() {
    // Whether it can start right now, and the one sentence that says what happens next.
    const who = chosen();
    const fit = verdict(who);
    const runtime = store.runtime();
    const space = store.space(at.space);
    if (!at.text.trim()) return { start: false, save: false, says: "Say what you need, then choose who does it." };
    if (!who) {
      // Where nobody can, the engine's own reason says what to do about it: "Nobody is chosen" said nothing of the text that was missing.
      const said = members().map(verdict);
      const stuck = !at.picked && said.length && said.every((one) => one && one.fit === "no") && said.find((one) => !one.needs);
      if (stuck) return { start: false, save: true, says: `Nobody in ${space.name} can do this as it stands. ${stuck.why}`, tone: "caution" };
      return { start: false, save: true, says: members().length ? `Nobody is chosen: it will be saved in ${space.name} for you to give to an agent later.` : `${space.name} has no agents yet: it will be saved there for later.` };
    }
    if (!runtime.connected) return { start: false, save: true, says: runtime.why };
    if (!fit) return { start: false, save: true, says: "Checking who can do this…" };
    if (fit.fit === "no") return { start: false, save: true, says: `${who.name} can’t do this as it stands. ${fit.line}`, tone: "caution", other: suggested() && suggested() !== who.id ? store.agent(suggested()) : null };
    if (who.paused) return { start: false, save: true, says: `${who.name} is paused. Save it for later, or choose another agent.` };
    // An agent whose task waits for the person's own yes is not said to be working: nothing is, until they answer.
    if (giving.busy(who)) return { start: false, save: true, says: store.agentStatus(who) === "review" ? `${who.name} is waiting for your answer on another task. Answer that first, or save this for later.` : `${who.name} is working on another task. Save it for later and start it when ${who.name} is free.` };
    // An agent that runs on a plan: said before Start, every time, since pressing it is what sends the task there.
    const sent = fit.writes ? ` Its answer is written by ${fit.writes.name} through ${fit.writes.plan}: the task and what goes with it are sent to ${fit.writes.company}.` : "";
    if (fit.fit === "caution") return { start: true, save: true, says: fit.why + sent, tone: "caution", other: suggested() && suggested() !== who.id ? store.agent(suggested()) : null };
    return { start: true, save: true, says: (fit.way === "web" ? `${who.name} will ask before anything goes to a search engine.` : `${who.name} starts at once. You can watch it work in ${space.name}.`) + sent };
  }

  async function finish(start) {
    if (at.busy) return;
    at.busy = true;
    const space = at.space;
    const who = chosen();
    const keeps = Boolean(at.skill && at.skill.keeps && at.keep);
    const result = await giving.give({ space, text: at.text, agent: at.agent, materials: at.materials, start, skill: giving.fromSkill(at.skill, keeps), folder: keeps ? at.folder : "", about: at.about });
    if (!result.task) { at.busy = false; return; }
    close(true);
    // The next step is on the screen: the task where it lives, running or waiting for Start.
    app().go(`space/${space}`);
    if (result.started) toast(`${who.name} has started.`);
    else {
      app().select("task", result.task.id);
      toast(result.why ? `Saved, not started. ${result.why}` : who ? `Saved for ${who.name}. Press Start on the task when you want it done.` : "Saved. Give it to an agent when you are ready.");
    }
    app().render();
  }

  // ------------------------------------------------------------ the sheet

  let box = null;   // the words: made once, so typing is never interrupted by a redraw
  let grow = () => {};
  let from = null;  // the skills to start from
  let keeps = null; // where the result is kept, when it is one to keep
  let mats = null;
  let side = null;
  let foot = null;

  function draw() {
    if (!pane || !at) return;
    from.replaceChildren(...skills().filter(Boolean));
    keeps.replaceChildren(...keeping().filter(Boolean));
    mats.replaceChildren(...materials().filter(Boolean));
    const who = members();
    const nobody = button(`btn-link${at.agent ? "" : " on"}`, at.agent ? "Or save it without an agent" : "No agent chosen", () => { at.agent = ""; at.picked = true; draw(); });
    // A part that isn't there is left out, not written as a word.
    side.replaceChildren(...[el("span", "label", "Who should do it?"),
      ...(who.length ? inOrder(who).map(agentCard) : [el("p", "part-quiet", "This Space has no agents yet."), button("btn small", "Add agents", () => window.noir.forms.addAgents(at.space))]),
      who.length ? nobody : null, store.inApp() ? null : el("p", "part-quiet", "Who can do this is checked when Noir runs as the app.")].filter(Boolean));
    const out = verdictOnStart();
    const start = button("btn primary", [icon("play", 14), "Start now"], () => finish(true), "Ctrl Enter");
    start.disabled = !out.start;
    const save = button("btn", "Save for later", () => finish(false));
    save.disabled = !out.save;
    const other = out.other ? button("btn small", `Give it to ${out.other.name}`, () => { at.agent = out.other.id; at.picked = true; draw(); }) : null;
    foot.replaceChildren(...[button("btn danger-quiet", "Cancel", cancel), el("span", "spring"), el("span", `next${out.tone ? ` ${out.tone}` : ""}`, out.says), other, save, start].filter(Boolean));
  }

  function build() {
    box = textarea(at.text, "What do you need? Say it the way you would to a person.", 4);
    box.classList.add("brief-box");
    grow = () => { box.style.height = "auto"; box.style.height = `${Math.min(box.scrollHeight + 2, 340)}px`; };
    box.addEventListener("input", () => { at.text = box.value; grow(); check(); draw(); });
    box.addEventListener("paste", (event) => {
      // A long paste is material to work from, not the request itself: it is kept apart, and the request stays short.
      const text = (event.clipboardData || { getData: () => "" }).getData("text");
      if (!giving.isLong(text)) return;
      event.preventDefault();
      take([giving.pasted(text, at.materials, at.space)]);
      toast("Kept as pasted text to work from, so what you ask stays short.");
    });
    const where = select(store.all("spaces").map((one) => [one.id, one.name]), at.space);
    where.classList.add("where");
    where.addEventListener("change", () => {
      // A task belongs to one Space, and so does everything it may use: what was picked from the other Space stays there.
      const left = at.materials.filter((one) => one.source === "space").length;
      Object.assign(at, { space: where.value, materials: at.materials.filter((one) => one.source !== "space"), agent: "", picked: false, verdicts: {}, checked: false, folder: store.space(where.value).keeps || "" });
      if (left) toast(`${count(left, "thing", "things")} from the other Space ${left === 1 ? "was" : "were"} taken off: a task uses what is in its own Space.`);
      check(true);
      draw();
    });
    mats = el("div", "brief-mats");
    from = el("div", "brief-from");
    keeps = el("div", "brief-mats");
    side = el("div", "brief-side");
    foot = el("div", "brief-foot");
    pane = el("div", "dialog brief",
      el("div", "brief-head", el("h2", "", "Give an agent some work"), el("span", "spring"), el("span", "label", "In"), where, button("icon-btn", icon("close"), cancel, "Close")),
      el("div", "brief-body", el("div", "brief-main", el("span", "label", "What do you need?"), from, box, mats, keeps), side), foot);
    pane.setAttribute("role", "dialog");
    pane.setAttribute("aria-label", "Give an agent some work");
    pane.addEventListener("keydown", (event) => {
      if (event.key === "Escape") { event.stopPropagation(); cancel(); }
      if (event.key === "Enter" && (event.ctrlKey || event.metaKey) && verdictOnStart().start) { event.preventDefault(); finish(true); }
    });
    layer().append(pane);
    layer().hidden = false;
    draw();
    requestAnimationFrame(() => { grow(); box.focus(); box.setSelectionRange(box.value.length, box.value.length); });
  }

  // Agents and resources can change while it is open (an agent added, one finishing its work): the Brief follows.
  store.on(() => { if (pane && at) { if (!store.space(at.space)) return close(true); draw(); } });

  return { open, close, dropped, isOpen: () => Boolean(pane) };
})();
