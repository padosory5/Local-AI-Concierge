"use strict";

// Forms: making and changing things. Each asks only what is needed to start, with usual
// answers already chosen; what a few people will want sits under "Advanced settings".
window.noir = window.noir || {};
window.noir.forms = (() => {
  const store = window.noir.store;
  const { el, button, field, input, textarea, select, choices, dialog, avatar, toast } = window.noir.kit;
  const app = () => window.noir.app;

  function space(existing) {
    const name = input(existing ? existing.name : "", "A name, like Research");
    const about = textarea(existing ? existing.description : "", "What is this Space for?", 2);
    let colour = existing ? existing.colour : store.SPACE_COLOURS[store.all("spaces").length % store.SPACE_COLOURS.length];
    const swatches = el("div", "swatches", ...store.SPACE_COLOURS.map((value) => {
      const one = button("swatch", "", () => { colour = value; for (const other of swatches.children) other.setAttribute("aria-pressed", String(other === one)); }, value);
      one.style.background = value;
      one.setAttribute("aria-pressed", String(value === colour));
      return one;
    }));
    // A Space can be for one course that a connected place names on what is due: what is due in it is shown there,
    // and "Start on it" opens there. The courses are the place's own names, offered as they are; none is the usual.
    const courses = window.noir.courses ? window.noir.courses.list() : [];
    const mine = existing && existing.course ? existing.course : null;
    const keyOf = (one) => store.courseKey(one.name);  // a course is one course whichever place lists it
    const offered = courses.filter((one) => !one.space || (existing && one.space.id === existing.id) || (mine && keyOf(one) === keyOf(mine)));
    if (mine && !offered.some((one) => keyOf(one) === keyOf(mine))) offered.push({ ...mine, from: "" });
    const course = offered.length ? select([["", "No course"], ...offered.map((one) => [keyOf(one), one.from ? `${one.name} · ${one.from}` : one.name])], mine ? keyOf(mine) : "") : null;
    const chosen = () => offered.find((one) => course && keyOf(one) === course.value) || null;
    dialog({
      title: existing ? "Edit Space" : "New Space",
      body: [field("Name", name), field("Description", about, "Optional"), field("Colour", swatches),
        course ? field("Course", course, "What is due in it is shown in this Space, and Start on it opens here.") : null].filter(Boolean),
      actions: [{ label: "Cancel" }, {
        label: existing ? "Save" : "Create Space", kind: "primary", run() {
          if (!name.value.trim()) { name.focus(); return false; }
          const tie = chosen();
          const tied = tie ? { source: tie.source, name: tie.name } : null;
          if (existing) return store.updateSpace(existing.id, { name: name.value.trim(), description: about.value.trim(), colour, course: tied });
          app().go(`space/${store.createSpace({ name: name.value, description: about.value, colour, course: tied }).id}`);
        },
      }],
    });
  }

  function agent(existing, { space: intoSpace = "" } = {}) {
    // Five things to make an agent: a name, what it is for, what it can do, how far it goes
    // before checking with you, and what it runs on. Its standing instructions are advanced.
    // A new one can start from a template, which only fills the form in.
    const starter = window.noir.starter;
    const all = Object.entries(store.CAPABILITIES);
    // Only what a task can really be started with is offered. One set earlier that can't be yet is kept as it is, and said.
    const kept = existing ? existing.capabilities.filter((key) => !store.CAPABILITIES[key].works) : [];
    const later = all.filter(([, one]) => !one.works).map(([, one]) => one.short.toLowerCase()).join(", ");
    const name = input(existing ? existing.name : "", "A name, like Reader");
    const role = textarea(existing ? existing.role : "", "What is it for, in a sentence?", 2);
    const can = choices(all.filter(([, one]) => one.works).map(([key, one]) => [key, one.label, one.about]), existing ? existing.capabilities.filter((key) => store.CAPABILITIES[key].works) : [], { many: true, onChange: preview });
    const how = choices(Object.entries(store.EXECUTION).map(([key, one]) => [key, one.label, one.about]), existing ? existing.execution : "unsure");
    // What it runs on: this computer, or a model of a plan that is switched on under Connections. The plans may still
    // be looked for when the form opens, so the choice is drawn again when they are known, keeping what was picked.
    const models = window.noir.models;
    const runs = el("div", "runs-on");
    const leaves = el("span", "field-hint");
    let model = null;
    const drawRuns = (key) => {
      model = choices(models.options(existing), key, { onChange: (next) => { leaves.textContent = models.says(next, existing); } });
      leaves.textContent = models.says(key, existing);
      runs.replaceChildren(model, leaves);
    };
    drawRuns(existing ? store.runsOn(existing).key : "local");
    models.ready(() => drawRuns(model.value));
    const instructions = textarea(existing ? existing.instructions : "", "Anything it should always do or never do, in your own words.", 3);
    const into = select([["", "No Space yet"], ...store.all("spaces").map((one) => [one.id, one.name])], intoSpace);
    const face = el("div", "form-face");
    const taken = store.all("agents").map((one) => one.look).filter(Boolean);
    function preview() {
      // The face it will have: its own if it has one, else the one its name picks, as it will be when made.
      const called = name.value.trim() || "New agent";
      const look = existing ? existing.look : window.noir.cast.pick(called, taken);
      face.replaceChildren(avatar({ name: called, capabilities: can.value, paused: false, id: existing ? existing.id : "", look }, "lg"));
    }
    name.addEventListener("input", preview);
    let made = "";  // the template the form was filled in from
    const from = choices([["", "From scratch", "An empty form."], ...starter.ORDER.map((key) => [key, starter.TEMPLATES[key].name, starter.TEMPLATES[key].category])], "", {
      onChange(key) {
        made = key;
        const template = starter.TEMPLATES[key];
        if (!template) return;  // back to scratch: what has been typed stays
        const names = store.all("agents").map((one) => one.name);
        let called = template.name;
        for (let n = 2; names.includes(called); n++) called = `${template.name} ${n}`;
        name.value = called;
        role.value = template.role;
        can.set(template.capabilities);
        how.set(template.execution);
        preview();
      },
    });
    preview();
    const advanced = el("details", "advanced", el("summary", "", "Advanced settings"), field("Standing instructions", instructions, "Optional"));
    dialog({
      title: existing ? `Edit ${existing.name}` : "New agent",
      wide: true,
      note: "Everything here can be changed later.",
      body: [
        existing ? null : field("Start from", from, "A template only fills this form in. Everything can be changed."),
        el("div", "form-top", el("div", "form-main", field("Name", name), field("Role or description", role)), face),
        field("What it can do", can, `Each of these can be used for a task today. Not available yet: ${later}.${kept.length ? ` This agent also has ${kept.map((key) => store.CAPABILITIES[key].short.toLowerCase()).join(" and ")}, which is kept.` : ""}`),
        field("How it works", how),
        field("Runs on", runs),
        existing ? null : field("Add it to a Space", into, "It joins with access to nothing there; you grant resources one by one."),
        advanced,
      ],
      actions: [{ label: "Cancel" }, {
        label: existing ? "Save" : "Create agent", kind: "primary", run() {
          if (!name.value.trim()) { name.focus(); return false; }
          const values = { name: name.value.trim(), role: role.value.trim(), capabilities: [...can.value, ...kept], execution: how.value, model: model.value, on: models.on(model.value, existing), instructions: instructions.value.trim() };
          if (existing) return store.updateAgent(existing.id, values);
          const one = store.createAgent({ ...values, template: made });
          if (into.value) store.addToSpace(one.id, into.value);
          app().select("agent", one.id);
        },
      }],
    });
  }

  function task(existing, given = {}) {
    // A new task is given through the Brief. This is for changing one that exists: what
    // was asked, in one piece when it was written as one, and how much it matters.
    if (!existing) return window.noir.brief.open(given);
    const whole = existing.brief ? textarea(existing.brief, "What do you need?", 7) : null;
    const title = input(existing.title, "What needs doing?");
    const about = textarea(existing.description, "Anything that makes it clear when it is done.", 3);
    const priority = choices(Object.entries(store.PRIORITIES), existing.priority);
    dialog({
      title: "Edit task",
      wide: Boolean(whole),
      body: [...(whole ? [field("What you asked", whole)] : [field("Title", title), field("Description", about, "Optional")]), field("Priority", priority)],
      actions: [{ label: "Cancel" }, {
        label: "Save", kind: "primary", run() {
          if (whole) {
            if (!whole.value.trim()) { whole.focus(); return false; }
            return store.updateTask(existing.id, { ...window.noir.giving.titleOf(whole.value), brief: whole.value.trim(), priority: priority.value });
          }
          if (!title.value.trim()) { title.focus(); return false; }
          store.updateTask(existing.id, { title: title.value.trim(), description: about.value.trim(), priority: priority.value });
        },
      }],
    });
  }

  function resource({ space: inSpace }) {
    const kind = choices(Object.entries(store.RESOURCE_KINDS), "folder", { onChange: retitle });
    const name = input("", "A name, like Studies");
    const where = input("", "");
    const choose = button("btn", "Choose…", async () => {
      const chosen = await store.api().pick(kind.value === "folder");
      if (!chosen) return;
      where.value = chosen;
      if (!name.value.trim()) name.value = chosen.split(/[\\/]/).filter(Boolean).pop() || "";
    });
    const row = el("div", "input-row", where, choose);
    const whereField = field("Where it is", row, "Noir keeps where it is. Nothing in it is opened until an agent with access works on a task.");
    function retitle() {
      const picked = kind.value;
      choose.hidden = !store.inApp() || (picked !== "folder" && picked !== "file");
      where.placeholder = { folder: "A folder on this computer", file: "A file on this computer", link: "https://…", note: "The note itself" }[picked];
      whereField.querySelector(".field-label").textContent = picked === "note" ? "The note" : picked === "link" ? "Address" : "Where it is";
    }
    retitle();
    dialog({
      title: "Add a resource",
      body: [field("Kind", kind), field("Name", name), whereField],
      actions: [{ label: "Cancel" }, {
        label: "Add resource", kind: "primary", run() {
          if (!name.value.trim()) { name.focus(); return false; }
          app().select("resource", store.createResource({ space: inSpace, name: name.value, kind: kind.value, where: where.value }).id);
        },
      }],
    });
  }

  function addAgents(spaceId) {
    // The way to bring agents into a Space without dragging: tick the ones to add.
    const here = store.space(spaceId);
    const others = store.all("agents").filter((one) => !store.membership(spaceId, one.id));
    if (!others.length) return dialog({ title: `Add agents to ${here.name}`, body: [el("p", "dialog-text", store.all("agents").length ? "Every agent you have is already in this Space." : "You have no agents yet.")], actions: [{ label: "Close" }, { label: "New agent", kind: "primary", run: () => { setTimeout(() => agent(null, { space: spaceId })); } }] });
    const picked = new Set();
    const list = el("div", "pick-list", ...others.map((one) => {
      const node = button("pick", [avatar(one, "md"), el("div", "block-words", el("div", "block-name", one.name), el("div", "block-sub", one.role || "No description yet"))], () => {
        picked.has(one.id) ? picked.delete(one.id) : picked.add(one.id);
        node.setAttribute("aria-pressed", String(picked.has(one.id)));
      });
      node.setAttribute("aria-pressed", "false");
      return node;
    }));
    dialog({
      title: `Add agents to ${here.name}`,
      note: "An agent keeps its own settings. What it may use here starts empty.",
      body: [list],
      actions: [{ label: "Cancel" }, { label: "Add", kind: "primary", run() { for (const id of picked) store.addToSpace(id, spaceId); } }],
    });
  }

  function collaborate(spaceId, first, second) {
    // Two agents dropped together: offered, never assumed. What is saved is who hands to
    // whom; running it comes with the runtime.
    const mode = choices([["handoff", "Hand-off", "One finishes, then the other carries on from its result."], ["review", "Review", "One does the work, the other checks it before you see it."]], "handoff");
    const order = choices([["ab", `${first.name} first`], ["ba", `${second.name} first`]], "ab");
    const name = input(`${first.name} and ${second.name}`, "A name for this pairing");
    dialog({
      title: `Set up ${first.name} and ${second.name}`,
      note: "This is saved as a workflow. It can't run until tasks can.",
      body: [el("div", "pair", avatar(first, "lg"), el("span", "pair-arrow", "→"), avatar(second, "lg")), field("How they work together", mode), field("Who goes first", order), field("Name", name)],
      actions: [{ label: "Cancel" }, {
        label: "Save workflow", kind: "primary", run() {
          const pair = order.value === "ab" ? [first, second] : [second, first];
          const made = store.createWorkflow({ space: spaceId, name: name.value, mode: mode.value, steps: pair.map((one) => ({ agent: one.id })) });
          app().select("workflow", made.id);
        },
      }],
    });
  }

  return { space, agent, task, resource, addAgents, collaborate };
})();
