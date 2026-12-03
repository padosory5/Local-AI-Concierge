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
  const { el, button, icon, avatar, resourceIcon, select, textarea, count, toast, menu, confirm } = window.noir.kit;
  const app = () => window.noir.app;
  const layer = () => document.getElementById("layer");

  let at = null;       // the Brief that is open: what was written, what goes with it, who was chosen
  let pane = null;
  let asked = 0;       // which question to the engine the answers on screen belong to
  let checkTimer = 0;

  const members = () => (at ? store.members(at.space) : []);
  const chosen = () => (at && at.agent ? store.agent(at.agent) : null);
  const verdict = (agent) => (agent && at.verdicts[agent.id]) || null;

  function open({ space = "", text = "", agent = "", materials = [] } = {}) {
    const spaces = store.all("spaces");
    if (!spaces.length) return toast("Make a Space first: a task belongs to one.");
    if (at) close(true);
    const where = store.space(space) ? space : (store.all("spaces").find((one) => one.home) || spaces[0]).id;
    at = { space: where, text, agent: agent && store.membership(where, agent) ? agent : "", picked: Boolean(agent && store.membership(where, agent)), materials: giving.add([], materials), verdicts: {}, checked: false, pasting: false, busy: false };
    build();
    check(true);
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
    if (at.text.trim().length > 80 || at.materials.length) {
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
    const adders = el("div", "dropzone", el("span", "", inApp ? "Drop files or a folder here, or add:" : "Add what it should work from:"),
      inApp ? button("btn small", "Choose files", () => fromComputer(false)) : null, inApp ? button("btn small", "Choose a folder", () => fromComputer(true)) : null,
      more, button("btn small", "Paste text", () => { at.pasting = true; draw(); }));
    return [el("span", "label", at.materials.length ? `What it works from · ${at.materials.length}` : "What should it work from?"), ...rows, pasting, at.pasting ? null : adders];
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
    if (fit.fit === "caution") return { start: true, save: true, says: fit.why, tone: "caution", other: suggested() && suggested() !== who.id ? store.agent(suggested()) : null };
    return { start: true, save: true, says: fit.way === "web" ? `${who.name} will ask before anything goes to a search engine.` : `${who.name} starts at once. You can watch it work in ${space.name}.` };
  }

  async function finish(start) {
    if (at.busy) return;
    at.busy = true;
    const space = at.space;
    const who = chosen();
    const result = await giving.give({ space, text: at.text, agent: at.agent, materials: at.materials, start });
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
  let mats = null;
  let side = null;
  let foot = null;

  function draw() {
    if (!pane || !at) return;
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
    const grow = () => { box.style.height = "auto"; box.style.height = `${Math.min(box.scrollHeight + 2, 340)}px`; };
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
      Object.assign(at, { space: where.value, materials: at.materials.filter((one) => one.source !== "space"), agent: "", picked: false, verdicts: {}, checked: false });
      if (left) toast(`${count(left, "thing", "things")} from the other Space ${left === 1 ? "was" : "were"} taken off: a task uses what is in its own Space.`);
      check(true);
      draw();
    });
    mats = el("div", "brief-mats");
    side = el("div", "brief-side");
    foot = el("div", "brief-foot");
    pane = el("div", "dialog brief",
      el("div", "brief-head", el("h2", "", "Give an agent some work"), el("span", "spring"), el("span", "label", "In"), where, button("icon-btn", icon("close"), cancel, "Close")),
      el("div", "brief-body", el("div", "brief-main", el("span", "label", "What do you need?"), box, mats), side), foot);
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
