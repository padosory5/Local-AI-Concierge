// A Space for each course (the school pilot, step 4). The courses are the ones a connected place
// already names on what is due: nothing is asked of a place for them, and nothing here knows a place,
// a school or a subject by name. A Space is made only when the user ticks it and presses Make; a course
// that is gone from the place leaves its Space as it is.
//
// Each Space made here gets the agents that write and that read documents, joins with nothing, and is
// given only what the user chose for it: the course's folder, which the agent that reads documents may
// read in that Space alone, and where a result kept as a file goes.
window.noir = window.noir || {};
window.noir.courses = (() => {
  const store = window.noir.store;
  const { el, button, toast, dialog, icon, field } = window.noir.kit;
  const app = () => window.noir.app;
  const api = () => store.api();
  const connections = () => window.noir.connections;

  function list() {
    // Every course the place names on what is due, once, with the Space it has if it has one.
    const told = connections().told();
    if (!told) return [];
    const names = new Map((told.connections || []).map((one) => [one.key, one.name]));
    const pasted = new Set(((told.due && told.due.sources) || []).filter((one) => one.pasted).map((one) => one.key));
    const seen = new Map();
    // Work of this term from weeks ago, or with no date, is a course's as much: at the end of a term one had nothing else, and the
    // way to make its Space said every course had one.
    for (const item of [...(told.due.items || []), ...(told.due.undated || []), ...(told.due.rest || []).filter((one) => !one.past)]) {
      // One course however each place writes it and whichever lists it: by place, a course with a list pasted for it and later listed
      // by another place too was two courses, and its work split between two Spaces. Named as a place that reads it writes it.
      const source = connections().courseOf(item);  // the place it joined, while that place is connected
      const name = String(item.course || "").trim();
      const key = store.courseKey(name);
      const was = seen.get(key);
      if (name && (!was || (pasted.has(was.source) && !pasted.has(source)))) seen.set(key, { source, from: names.get(source) || "", name });
    }
    return [...seen.values()].sort((a, b) => a.name.localeCompare(b.name)).map((one) => ({ ...one, space: store.spaceFor(one.source, one.name) }));
  }

  const missing = () => list().filter((one) => !one.space);

  function crew() {
    // Who goes into a course's Space: the first agent that writes and the first that reads documents (one agent can be both).
    const agents = store.all("agents");
    const writer = agents.find((one) => one.capabilities.includes("text"));
    const reader = agents.find((one) => one.capabilities.includes("documents"));
    return { writer, reader, all: [writer, reader].filter((one, at, both) => one && both.indexOf(one) === at) };
  }

  const names = (agents) => (agents.length < 3 ? agents.map((one) => one.name).join(" and ") : `${agents.slice(0, -1).map((one) => one.name).join(", ")} and ${agents[agents.length - 1].name}`);

  function sheet(only = "", source = "") {
    // `only`: the course whose page the press came from. The others are not offered ready-ticked beside it. `source`: the place that
    // course is of, since one with nothing due is on no list of what is, and was said to have a Space.
    let open = missing().filter((one) => !only || store.courseKey(one.name) === store.courseKey(only));
    if (!open.length && only && !store.spaceFor(source, only)) open = [{ source, from: "", name: only, space: null }];
    if (!open.length) return toast(only ? `${only} has a Space already.` : "Every course already has a Space.");
    const { reader, all } = crew();
    const picked = new Map(open.map((one) => [one, { on: true, folder: "" }]));
    const rows = el("div", "course-rows");
    const inApp = store.inApp() && api().pick;
    const draw = () => rows.replaceChildren(...open.map((one) => {
      const mine = picked.get(one);
      const tick = el("input", "");
      Object.assign(tick, { type: "checkbox", checked: mine.on });
      tick.addEventListener("change", () => { mine.on = tick.checked; draw(); });
      const choose = inApp ? button("btn small", mine.folder ? "Change" : "Choose a folder", async () => {
        const place = await api().pick(true);
        if (place) { mine.folder = place; draw(); }
      }, "Where its notes and other files are kept") : null;
      const clear = mine.folder ? button("btn small", "No folder", () => { mine.folder = ""; draw(); }) : null;
      if (choose) choose.disabled = !mine.on;
      return el("div", `course-row${mine.on ? "" : " off"}`, el("label", "course-name", tick, el("span", "", one.name)),
        el("span", "course-folder", mine.folder || "No folder yet"), el("span", "row-actions", choose, clear));
    }));
    draw();
    const who = all.length ? `Each Space gets ${names(all)}.${reader ? ` ${reader.name} may read the course's folder there, and nowhere else.` : ""}` : "There is no agent to put in them yet: add agents to each Space afterwards.";
    dialog({
      title: only ? `A Space for ${open[0].name}` : "A Space for each course",
      wide: true,
      body: [
        only ? null : el("p", "", `These are the courses ${[...new Set(open.map((one) => one.from).filter(Boolean))].join(" and ") || "your connected place"} lists work for. Tick the ones you want a Space for.`),
        rows,
        el("p", "part-quiet", who),
        el("p", "part-quiet", "A course's folder is optional. Results you keep as a file go there, and an agent that reads documents can answer from it."),
      ],
      actions: [{ label: "Cancel" }, {
        label: only ? "Make the Space" : "Make the Spaces", kind: "primary", run() {
          const chosen = open.filter((one) => picked.get(one).on);
          if (!chosen.length) { toast("Tick at least one course."); return false; }
          const made = chosen.map((one) => make(one, picked.get(one).folder));
          toast(made.length === 1 ? `Made the Space ${made[0].name}.` : `Made ${made.length} Spaces.`);
          app().render();
        },
      }],
    });
  }

  function make(course, folder) {
    // One course's Space, made as the user asked for it: its agents with nothing, then only its folder, for the agent that reads documents.
    const { reader, all } = crew();
    const made = store.createSpace({ name: course.name, description: `For ${course.name}.`, course: { source: course.source, name: course.name }, keeps: folder || "" });
    store.quietly(() => {
      for (const one of all) store.addToSpace(one.id, made.id);
      if (folder) {
        const kept = store.createResource({ space: made.id, name: folder.split(/[\\/]/).filter(Boolean).pop() || folder, kind: "folder", where: folder });
        if (reader) store.grant(kept.id, reader.id);
      }
    });
    connections().fill();  // what a connected place already keeps for this course goes into its Space
    return made;
  }

  function line() {
    // Under what is due, once there is a course with no Space: the way to make them. Nothing is made until it is pressed.
    const open = missing();
    if (!open.length) return null;
    return el("div", "due-courses", el("span", "", open.length === 1 ? `${open[0].name} has no Space yet.` : `${open.length} courses have no Space yet.`),
      button("btn small", "Make a Space for each course", () => sheet()));
  }

  function startOn(item) {
    // "Start on it": the task form, in the course's Space, with the thing, its course and when it is due written in. A skill made
    // for things that are due is chosen by its own setting; the thing's own words are fetched from the place now, on this press.
    const told = connections().told();
    const place = told ? (told.connections || []).find((one) => one.key === item.source) : null;
    const where = store.spaceFor(connections().courseOf(item), item.course);
    const due = window.noir.due;
    const when = due.when(item, Date.now());
    const words = [`${item.title}${item.course ? `, for ${item.course}` : ""}.`, when ? `Due ${when.replace(/^was (?:due )?/, "")}${due.passed(item, Date.now()) ? ", which has passed" : ""}.` : ""].filter(Boolean).join(" ");
    window.noir.brief.open({ space: where ? where.id : "", written: words, starts: "due", about: item,
      fetch: place ? { key: place.key, name: place.name, what: item.ref || "", gives: Boolean(place.state && place.state.gives), pasted: Boolean(place.pastes) } : null });
  }

  return { list, missing, crew, sheet, make, line, startOn };
})();
