// Skills made and changed in the app (the school pilot, step 4). A skill is words: what a task starts
// from, and three settings (read everything a part at a time, the lists to gather, offer to keep the result
// as a file). The app's side keeps each as a SKILL.md in the user's own skills folder; nothing in a skill
// runs. Noir's own skills can be copied, never changed. A task started from a skill keeps it as it stood,
// so changing or deleting one changes no task.
window.noir = window.noir || {};
window.noir.skills = (() => {
  const store = window.noir.store;
  const { el, button, icon, field, input, textarea, dialog, confirm, toast } = window.noir.kit;
  const app = () => window.noir.app;
  const api = () => store.api();

  const MAX_GATHERS = 3;
  let told = null;  // what the app's side last said: every skill, and where the user's own are kept
  let asked = false;

  async function load() {
    asked = true;
    const got = api() && api().skills ? await api().skills() : null;
    told = got || { skills: [], where: "" };
    app().render();
  }

  function take(done) {
    // What the app's side answered to a save, a delete or an addition: its sentence, and the list as it now is.
    if (!done || !done.ok) { toast((done && done.why) || "That didn't work."); return false; }
    if (done.listing) told = done.listing;
    app().render();
    return true;
  }

  const flags = (one) => [one.reads ? "Reads everything with it, a part at a time" : "", one.gather && one.gather.length ? `Gathers ${one.gather.map((row) => row.heading).join(", ")}` : "",
    one.keeps ? "Offers to keep the result as a file" : "", one.starts ? "Offered on Start on it" : ""].filter(Boolean);

  function row(one, keeps = true) {
    // A practice run keeps nothing, so nothing is offered that would save: the skills are only listed.
    const actions = !keeps ? [] : one.shipped
      ? [button("btn small", "Copy", () => form(one, true), "Make a copy of your own to change")]
      : [button("btn small", "Edit", () => form(one)), button("btn small", "Delete", () => remove(one))];
    return el("div", "row skill", el("span", "block-icon", icon("skills", 14)),
      el("div", "row-two", el("span", "row-words", one.name, one.shipped ? el("span", "tag", "Noir's own") : null), el("span", "row-why", one.about || "No description"),
        flags(one).length ? el("span", "row-why faint", flags(one).join(" · ")) : null),
      el("span", "row-actions", ...actions));
  }

  function page() {
    if (!asked) load();
    const inApp = store.inApp() && api().skills;
    const all = told ? told.skills : [];
    const own = all.filter((one) => !one.shipped);
    const shipped = all.filter((one) => one.shipped);
    const practice = told && !told.where;
    return [
      el("header", "page-head", el("div", "page-title", el("h1", "", "Skills"), el("p", "", "Ways of asking that a task can start from. A skill is only words: nothing in one runs.")),
        el("div", "page-actions", inApp && !practice ? button("btn", [icon("file", 14), "Add a skill file"], add, "A SKILL.md written for another app, or the folder holding one") : null,
          inApp && !practice ? button("btn primary", [icon("plus", 14), "New skill"], () => form(null)) : null)),
      !inApp ? el("p", "notice", "Skills are kept when Noir runs as the app.") : null,
      practice ? el("p", "notice", "This is a practice run, which keeps nothing: no skill can be made or changed.") : null,
      el("div", "panel", el("div", "panel-head", el("h2", "", "Yours"), own.length ? el("span", "badge", String(own.length)) : null),
        ...own.map((one) => row(one, inApp && !practice)), own.length ? null : el("div", "empty", el("p", "", told ? "None yet. Make one, copy one of Noir's own, or save what you asked for in a task as a skill." : "Asking…")),
        told && told.where ? el("p", "part-quiet", `Kept as SKILL.md files in ${told.where}`) : null),
      el("div", "panel", el("div", "panel-head", el("h2", "", "Noir's own")), ...shipped.map((one) => row(one, inApp && !practice))),
    ];
  }

  function form(existing, copy = false, from = null) {
    // One skill's form. `existing`: the skill being changed (or copied); `from`: a task's words to start a new one from.
    const start = existing || from || {};
    const name = input(copy ? `${start.name} (my copy)` : start.name || "", "A name, like Weekly reading summary");
    const about = textarea(start.about || "", "What is it for? One or two sentences.", 2);
    const ask = textarea(start.ask || "", "What a task starting from it asks, in the words you would use with a person.", 6);
    const box = (label, on) => { const node = el("input", ""); Object.assign(node, { type: "checkbox", checked: Boolean(on) }); return { node, line: el("label", "check-line", node, el("span", "", label)) }; };
    const reads = box("Read everything that goes with it, a part at a time", start.reads);
    const keeps = box("Offer to keep the result as a file", start.keeps);
    const rows = (start.gather || []).map((one) => ({ heading: input(one.heading, "A heading, like To do"), what: input(one.what, "What belongs under it") }));
    const gathers = el("div", "gather-rows");
    const drawGathers = () => {
      gathers.hidden = !reads.node.checked;
      gathers.replaceChildren(el("span", "field-hint", "Lists gathered from every part and put at the end, each under its heading."),
        ...rows.map((one) => el("div", "gather-row", one.heading, one.what, button("icon-btn", icon("close", 14), () => { rows.splice(rows.indexOf(one), 1); drawGathers(); }, "Take this list off"))),
        rows.length < MAX_GATHERS ? button("btn small", [icon("plus", 12), "A list to gather"], () => { rows.push({ heading: input("", "A heading, like To do"), what: input("", "What belongs under it") }); drawGathers(); }) : null);
    };
    reads.node.addEventListener("change", drawGathers);
    drawGathers();
    dialog({
      title: existing && !copy ? "Change the skill" : "A new skill",
      wide: true,
      body: [field("Name", name), field("What it's for", about, "Shown when it is chosen"), field("What it asks", ask), reads.line, gathers, keeps.line],
      note: existing && !copy ? "Tasks already given with it keep it as it was." : "",
      actions: [{ label: "Cancel" }, {
        label: "Save", kind: "primary", async run() {
          if (!name.value.trim()) { name.focus(); return false; }
          if (!ask.value.trim()) { ask.focus(); return false; }
          const done = await api().save_skill({
            id: existing && !copy ? existing.id : "", name: name.value, about: about.value, ask: ask.value, reads: reads.node.checked, keeps: keeps.node.checked,
            starts: Boolean(start.starts), gather: reads.node.checked ? rows.map((one) => ({ heading: one.heading.value, what: one.what.value })) : [],
          });
          if (!take(done)) return false;
          toast(existing && !copy ? `Saved ${done.skill.name}.` : `Made the skill ${done.skill.name}.`);
        },
      }],
    });
  }

  async function remove(one) {
    if (!(await confirm({ title: `Delete ${one.name}?`, text: "Its SKILL.md is deleted. Tasks already given with it keep it as it was.", yes: "Delete", danger: true }))) return;
    if (take(await api().delete_skill(one.id))) toast(`Deleted ${one.name}.`);
  }

  async function add() {
    // A skill written for another app: its SKILL.md, or the folder holding one. Only its words are kept.
    const place = await api().pick(false);
    if (!place) return;
    const done = await api().add_skill(place);
    if (take(done)) toast(done.said ? `Added ${done.skill.name}. ${done.said}` : `Added ${done.skill.name}.`);
  }

  function fromTask(text, skill) {
    // "Save as a skill" in the task form: what was asked, and the settings of the skill it started from.
    if (!store.inApp() || !api().save_skill) return toast("Skills are kept when Noir runs as the app.");
    form(null, false, { ask: text, reads: skill ? skill.reads : "", keeps: skill ? skill.keeps : "", gather: skill ? skill.gather || [] : [], starts: skill ? skill.starts : "" });
  }

  return { page, form, fromTask, told: () => told, load };
})();
