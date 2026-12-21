"use strict";

// The shell: the sidebar, the bar across the top, the screen in the middle and the
// inspector at the right, and the two things that tie them together: which screen is
// open, and what is selected. Everything is drawn again whenever the workspace changes.
window.noir = window.noir || {};
window.noir.app = (() => {
  const store = window.noir.store;
  const { el, button, icon, glyph, avatar, count, menu, droppable } = window.noir.kit;
  const ops = window.noir.ops;
  const blocks = window.noir.blocks;
  const forms = window.noir.forms;
  const pages = window.noir.pages;
  const inspector = window.noir.inspector;
  const command = window.noir.command;
  const $ = (id) => document.getElementById(id);

  const NAV = [["operations", "Operations"], ["home", "Home"], ["agents", "Agents"], ["skills", "Skills"], ["spaces", "Spaces"], ["workflows", "Workflows"], ["activity", "Activity"], ["connections", "Connections"], ["settings", "Settings"]];
  // The app opens on Operations: what every agent is doing. The one exception is a workspace
  // still in its introduction, which opens on Home, where the introduction is (see render).
  let route = location.hash.replace(/^#\/?/, "");
  let chosen = null;
  let drawn = "";

  // The Space the screen is about: its own page, or the review of one of its tasks.
  const reviewing = () => { const [name, id] = route.split("/"); return name === "review" ? store.task(id) : null; };
  const here = () => { const [name, id] = route.split("/"); return name === "space" ? id : reviewing() ? reviewing().space : ""; };

  function remember() {
    // The address keeps the screen that is open. Where it can't be written, going there still works.
    try { history.replaceState(null, "", `#/${route}`); } catch (error) { /* nothing depends on it */ }
  }

  function go(to) {
    if (route === to) return;
    route = to;
    remember();
    if (!store.prefs().pinned) chosen = null;
    render();
  }

  function select(type, id, close = false) {
    // Clicking away closes the panel unless it is pinned; its own close button always does.
    if (!type && !close && store.prefs().pinned) return;
    chosen = type ? { type, id } : null;
    render();
  }

  function open(item) {
    // Go to where a thing lives, and select it there.
    if (item.space && store.space(item.space)) route = `space/${item.space}`;
    else if (item.type === "agent" && here() && !store.membership(here(), item.id)) route = "agents";
    remember();
    chosen = { type: item.type, id: item.id };
    render();
  }

  function sidebar() {
    const spaces = store.all("spaces");
    const nav = NAV.map(([key, label]) => {
      const node = button(`nav-item${route.split("/")[0] === key || (key === "spaces" && here()) ? " on" : ""}`, [icon(key), el("span", "", label)], () => go(key), label);
      return node;
    });
    const list = spaces.map((one) => {
      const dot = el("span", "space-dot");
      dot.style.background = one.colour;
      const node = button(`nav-item space${here() === one.id ? " on" : ""}`, [dot, el("span", "", one.name), el("span", "nav-count", String(store.members(one.id).length))], () => go(`space/${one.id}`), one.name);
      droppable(node, blocks.spacePlace(one));
      return node;
    });
    // Every agent, with what it is doing in a word, whichever screen is open.
    const agents = store.all("agents").map((one) => {
      const at = ops.agentNow(one);
      // The same glyph again as a small mark on the face: all that is left of its standing when the list folds to faces.
      return button(`side-agent${chosen && chosen.type === "agent" && chosen.id === one.id ? " on" : ""}`, [avatar(one, "sm"), el("span", `side-agent-mark ${at.key}`, glyph(at.key, 10)),
        el("span", "side-agent-words", el("span", "side-agent-name", one.name), el("span", `side-agent-state ${at.key}`, glyph(at.key, 12), at.words), at.sub ? el("span", "side-agent-sub", at.sub) : null)],
      () => select("agent", one.id), at.sub ? `${one.name}: ${at.words}. ${at.sub}` : `${one.name}: ${at.words}`);
    });
    const kept = store.isKept() ? "Saved on this computer" : store.inApp() ? "Practice run: nothing is kept" : "Preview: nothing is kept";
    const runtime = store.runtime();
    const engine = el("div", "side-line", el("span", `dot ${runtime.connected ? "go" : "off"}`), el("span", "", runtime.connected ? "Runtime connected" : "Runtime not connected"));
    engine.title = runtime.connected ? `Tasks are done by ${runtime.model}, on this computer, unless an agent is set to run on a plan.` : runtime.why;
    $("sidebar").replaceChildren(
      el("div", "brand", el("span", "brand-mark"), el("span", "brand-name", "Noir")),
      el("nav", "nav", ...nav),
      el("div", "nav-label", el("span", "", "Agents"), button("icon-btn", icon("plus", 14), () => forms.agent(null, { space: here() }), "New agent")),
      el("nav", "nav agents", ...agents, agents.length ? null : el("p", "nav-empty", "No agents yet.")),
      el("div", "nav-label", el("span", "", "Spaces"), button("icon-btn", icon("plus", 14), () => forms.space(), "New Space")),
      el("nav", "nav spaces", ...list, spaces.length ? null : el("p", "nav-empty", "No Spaces yet.")),
      el("div", "side-foot", engine, el("div", "side-line faint", el("span", "", kept))));
  }

  function top() {
    const one = here() && store.space(here());
    const label = (NAV.find(([key]) => key === route.split("/")[0]) || NAV[0])[1];
    const crumb = !one ? [el("span", "crumb now", label)] : reviewing()
      ? [button("crumb", "Spaces", () => go("spaces")), el("span", "crumb-gap", "/"), button("crumb", one.name, () => go(`space/${one.id}`)), el("span", "crumb-gap", "/"), el("span", "crumb now", "Review")]
      : [button("crumb", "Spaces", () => go("spaces")), el("span", "crumb-gap", "/"), el("span", "crumb now", one.name)];
    const find = button("command-open", [icon("search"), el("span", "", "Search or run a command"), el("kbd", "", "Ctrl K")], () => command.open());
    const make = button("btn primary", [icon("plus", 14), "New"], () => menu(make, [
      { label: "Agent", icon: "agents", run: () => forms.agent(null, { space: here() }) },
      { label: "Space", icon: "spaces", run: () => forms.space() },
      { label: "Task", icon: "task", run: () => window.noir.brief.open({ space: here() }) },
    ]));
    $("top").replaceChildren(el("div", "crumbs", ...crumb), el("span", "spring"), find, make);
  }

  let waiting = false;

  function render() {
    if (!store.isReady()) return;
    if (!route) { route = window.noir.guide.card() ? "home" : "operations"; remember(); }
    // A run can speak while something is in the hand: the screen is drawn again once it is put down.
    if (document.body.classList.contains("dragging")) { waiting = true; return; }
    if (chosen && !store.find(chosen.type, chosen.id)) chosen = null;
    sidebar();
    top();
    const content = $("content");
    const scrolled = drawn === route ? content.scrollTop : 0;
    content.replaceChildren(el("div", `page ${route.split("/")[0]}`, ...pages.render(route)));
    content.scrollTop = scrolled;
    drawn = route;
    inspector.render($("inspector"), chosen);
    document.body.classList.toggle("inspecting", Boolean(chosen));
  }

  $("content").addEventListener("click", (event) => {
    if (chosen && !event.target.closest("[data-type], button, a, input, select, textarea, .link")) select(null);
  });

  document.addEventListener("keydown", (event) => {
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
      event.preventDefault();
      command.isOpen() ? command.close() : command.open();
    } else if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "j" && $("layer").hidden) {
      event.preventDefault();
      window.noir.brief.open({ space: here() });  // give work from anywhere
    } else if (event.key === "Escape" && !event.defaultPrevented && $("layer").hidden && !command.isOpen() && !document.querySelector(".menu") && chosen) {
      select(null, null, true);
    } else if (event.key === "Escape" && !event.defaultPrevented && $("layer").hidden && !command.isOpen() && !document.querySelector(".menu") && reviewing() && !event.target.matches("input, textarea")) {
      go(`space/${reviewing().space}`);  // Esc leaves the review for the Space it belongs to
    }
  });

  window.addEventListener("noir-settled", () => { if (waiting) { waiting = false; render(); } });

  // A window of an app does not zoom like a page in a browser.
  window.addEventListener("wheel", (event) => { if (event.ctrlKey) event.preventDefault(); }, { passive: false });

  store.on(render);
  store.start();

  // Reading a task's result and deciding about it has a screen of its own.
  // The review of a task, on the version it waits on, or on the version named (an incomplete run's card, an output).
  const review = (taskId, versionId = "") => {
    const to = versionId ? `review/${taskId}/${versionId}` : `review/${taskId}`;
    // The review page is told which version was asked for, since asking for the same one again leaves the route as it was.
    window.noir.review.ask(taskId, versionId);
    if (route === to) render(); else go(to);
  };

  return { go, select, open, review, render, route: () => route, selected: () => chosen };
})();
