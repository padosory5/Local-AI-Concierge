"use strict";

// The command bar: Ctrl K from anywhere. Make an agent, a Space or a task, jump to a
// screen, or find an agent, a Space or a task by name. It only opens things and starts
// forms; anything with a consequence is confirmed where it is done.
window.noir = window.noir || {};
window.noir.command = (() => {
  const store = window.noir.store;
  const { el, button, icon, avatar, count, toast } = window.noir.kit;
  const forms = window.noir.forms;
  const app = () => window.noir.app;
  const box = () => document.getElementById("command");
  let found = [];
  let at = 0;

  function here() {
    const [name, id] = app().route().split("/");
    return name === "space" && store.space(id) ? id : "";
  }

  function search(text) {
    const wanted = text.trim().toLowerCase();
    const has = (...words) => !wanted || words.join(" ").toLowerCase().includes(wanted);
    const running = store.all("tasks").filter((task) => store.runOf(task.id));
    const out = [];
    const add = (group, items) => items.forEach((item) => out.push({ group, ...item }));
    add("Create", [
      { lead: icon("agents"), label: "Create an agent", run: () => forms.agent(null, { space: here() }) },
      { lead: icon("spaces"), label: "Create a Space", run: () => forms.space() },
      { lead: icon("task"), label: "Give an agent some work", hint: "A new task", run: () => window.noir.brief.open({ space: here() }) },
    ].filter((item) => has(item.label, "new make create task")));
    add("Find", [{ lead: icon("play"), label: "Find running tasks", hint: running.length ? count(running.length, "task", "tasks") : "None running", run: () => (running.length ? app().open({ type: "task", id: running[0].id, space: running[0].space }) : toast("No tasks are running.")) }].filter((item) => has(item.label)));
    add("Agents", store.all("agents").filter((one) => has(one.name, one.role)).slice(0, 6).map((one) => ({ lead: avatar(one, "sm"), label: one.name, hint: one.role, run: () => app().open({ type: "agent", id: one.id }) })));
    add("Spaces", store.all("spaces").filter((one) => has(one.name, one.description)).slice(0, 6).map((one) => ({ lead: icon("spaces"), label: one.name, hint: one.description, run: () => app().go(`space/${one.id}`) })));
    if (wanted) add("Tasks", store.all("tasks").filter((one) => !one.question && has(one.title, one.description)).slice(0, 6).map((one) => ({ lead: icon("task"), label: one.title, hint: store.TASK_STATUS[one.status], run: () => app().open({ type: "task", id: one.id, space: one.space }) })));
    add("Help", [{ lead: icon("play"), label: "Show the introduction", hint: "Meet the starter agents", run: () => { window.noir.starter.restart(); app().go("home"); } }].filter((item) => has(item.label, "getting started tutorial welcome starter")));
    add("Go to", [["home", "Home"], ["coursework", "Assignments"], ["agents", "Agents"], ["spaces", "Spaces"], ["workflows", "Workflows"], ["activity", "Activity"], ["connections", "Connections"], ["settings", "Settings"]]
      .filter(([, label]) => has(label)).map(([route, label]) => ({ lead: icon(route), label, run: () => app().go(route) })));
    return out;
  }

  function draw(list) {
    list.replaceChildren();
    if (!found.length) return list.append(el("div", "command-none", "Nothing matches."));
    let group = "";
    found.forEach((item, index) => {
      if (item.group !== group) { group = item.group; list.append(el("div", "command-group", group)); }
      const node = button(`command-item${index === at ? " at" : ""}`, [el("span", "command-lead", item.lead), el("span", "command-label", item.label), item.hint ? el("span", "command-hint", item.hint) : null], () => pick(index));
      node.addEventListener("pointermove", () => { if (at !== index) { at = index; draw(list); } });
      list.append(node);
    });
    list.querySelector(".at")?.scrollIntoView({ block: "nearest" });
  }

  function pick(index) {
    const item = found[index];
    close();
    if (item) item.run();
  }

  function open() {
    const field = el("input", "command-input");
    field.type = "text";
    field.placeholder = "Search, or type a command";
    field.spellcheck = false;
    const list = el("div", "command-list");
    const refresh = () => { found = search(field.value); at = 0; draw(list); };
    field.addEventListener("input", refresh);
    field.addEventListener("keydown", (event) => {
      if (event.key === "ArrowDown" || event.key === "ArrowUp") {
        event.preventDefault();
        at = (at + (event.key === "ArrowDown" ? 1 : found.length - 1)) % Math.max(1, found.length);
        draw(list);
      } else if (event.key === "Enter") { event.preventDefault(); pick(at); }
      else if (event.key === "Escape") { event.preventDefault(); event.stopPropagation(); close(); }
    });
    const pane = el("div", "command-pane", el("div", "command-top", icon("search"), field, el("kbd", "", "esc")), list,
      el("div", "command-foot", el("span", "", el("kbd", "", "↑"), el("kbd", "", "↓"), " move"), el("span", "", el("kbd", "", "enter"), " open")));
    box().replaceChildren(pane);
    box().hidden = false;
    refresh();
    field.focus();
  }

  function close() {
    box().hidden = true;
    box().replaceChildren();
  }

  const isOpen = () => !box().hidden;
  document.addEventListener("pointerdown", (event) => { if (isOpen() && event.target === box()) close(); });

  return { open, close, isOpen };
})();
