"use strict";

// The shell: the side list of five tabs, the screen beside it and the panel at the right
// for what is selected, and the two things that tie them together: which screen is open,
// and what is selected. Everything is drawn again whenever the workspace changes.
window.noir = window.noir || {};
window.noir.app = (() => {
  const store = window.noir.store;
  const { el, button, icon } = window.noir.kit;
  const pages = window.noir.pages;
  const inspector = window.noir.inspector;
  const $ = (id) => document.getElementById(id);

  // The tabs of the side list, and nothing else in it (the user's decision of 22 December 2026: "way too much
  // functions and tabs"). Workflow is the screen that was Operations, and keeps its route. Workspace, the Spaces
  // where agents are given work, came back out of Settings the same day: "Workspace should come out of there and
  // be on the side tab".
  const NAV = [["home", "Home"], ["coursework", "Assignments"], ["operations", "Workflow"], ["spaces", "Workspace"], ["settings", "Settings"]];
  const ICON = { operations: "workflows" };  // two steps joined: what Workflow shows
  // Settings' own pages, as words across its top with Settings first. They were a line of links at the page's
  // foot, which the user found "so hard to see".
  const SETTINGS = [["settings", "Settings"], ["agents", "Agents"], ["skills", "Skills"], ["activity", "History"], ["connections", "Connections"]];
  // The pages that are not tabs, each under the tab it is reached from: that tab stays lit while one is open.
  const UNDER = { review: "operations", space: "spaces", workflows: "spaces", writing: "settings", ...Object.fromEntries(SETTINGS.map(([key]) => [key, "settings"])) };
  // The window opens on Home: what needs the user, and what is due.
  let route = location.hash.replace(/^#\/?/, "");
  let chosen = null;
  let drawn = "";

  // The Space the screen is about: its own page, or the review of one of its tasks.
  const reviewing = () => { const [name, id] = route.split("/"); return name === "review" ? store.task(id) : null; };
  const here = () => { const [name, id] = route.split("/"); return name === "space" ? id : reviewing() ? reviewing().space : ""; };
  // The tab a screen is under. A course's own Space is under Assignments, where its course is.
  const tabOf = (to) => {
    const [name, id] = to.split("/");
    if (name === "space" && (store.space(id) || {}).course) return "coursework";
    return NAV.some(([key]) => key === name) ? name : UNDER[name] || "home";
  };
  const labelOf = (key) => (NAV.find(([name]) => name === key) || NAV[0])[1];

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
    const lit = tabOf(route);
    const nav = NAV.map(([key, label]) => button(`nav-item${lit === key ? " on" : ""}`, [icon(ICON[key] || key), el("span", "", label)], () => go(key), label));
    // The foot says something only when it is off: tasks can't be started, or nothing here is kept.
    const runtime = store.runtime();
    const kept = store.isKept() ? "" : store.keptWhy() ? "Nothing is being saved" : store.inApp() ? "Practice run: nothing is kept" : "Preview: nothing is kept";
    // Folded to icons, a line is only its dot: its words are then its tooltip.
    const line = (words, why = "") => { const node = el("div", "side-line", el("span", "dot off"), el("span", "", words)); node.title = why ? `${words}. ${why}` : words; return node; };
    const foot = [runtime.connected ? null : line("Tasks can't be started", runtime.why), kept ? line(kept, store.keptWhy()) : null,
      store.isKept() && store.unsaved() ? line("Not saved", "Your last changes couldn't be kept on this computer. Noir tries again at your next one. If this stays, there may be no room left: delete Spaces or drafts you no longer need.") : null].filter(Boolean);
    $("sidebar").replaceChildren(...[el("div", "brand", "Noir"), el("nav", "nav", ...nav), foot.length ? el("div", "side-foot", ...foot) : null].filter(Boolean));
  }

  // A page that is not a tab says the way back to the tab it is under. One of Settings' own pages has the row
  // of them across its top instead.
  function back() {
    const [name] = route.split("/");
    if (NAV.some(([key]) => key === name) || SETTINGS.some(([key]) => key === name)) return null;
    const to = tabOf(route);
    return button("back", [icon("right", 14), labelOf(to)], () => go(to), `Back to ${labelOf(to)}`);
  }

  function tabs() {
    // Settings and its pages, as words in a row: the one that is open is the page's heading.
    const [name] = route.split("/");
    if (!SETTINGS.some(([key]) => key === name)) return null;
    return el("div", "tabs", ...SETTINGS.map(([key, label]) => {
      const node = button(`tab${key === name ? " on" : ""}`, label, () => go(key), key === name ? label : `Open ${label}`);
      node.setAttribute("aria-current", key === name ? "page" : "false");
      return node;
    }));
  }

  let waiting = false;
  let composing = null;  // the box a letter is being put together in (Korean, Japanese, Chinese): drawn again under it, it would lose it

  function held() {
    // The box being typed in is drawn anew with the page, several times a second while an answer is written: the cursor goes
    // back where it was, or the next letter would go nowhere. The same for a button reached by the keyboard.
    const node = document.activeElement;
    const root = node && node.matches && node.matches("input, textarea, select, button") ? ["content", "inspector", "sidebar"].map($).find((one) => one && one.contains && one.contains(node)) : null;
    if (!root) return () => {};
    const sign = (one) => (one.tagName === "BUTTON" ? one.textContent : [one.type, one.placeholder, one.getAttribute("aria-label")].join("|"));
    const alike = () => [...root.querySelectorAll(node.tagName)].filter((one) => sign(one) === mine);
    const mine = sign(node), were = alike(), nth = were.indexOf(node);
    let at = null;
    try { at = [node.selectionStart, node.selectionEnd, node.selectionDirection || "none"]; } catch (error) { /* a kind of box with no cursor to keep */ }
    return () => {
      if (document.activeElement === node && root.contains(node)) return;
      const all = alike(), now = all[nth];
      // One of them gone, this one may be another's: a yes to one search put the keyboard on the yes to the next.
      if (!now || now.disabled || all.length !== were.length) return;
      now.focus({ preventScroll: true });
      if (at && typeof at[0] === "number") try { now.setSelectionRange(...at); } catch (error) { /* it has the focus all the same */ }
    };
  }

  function render() {
    if (!store.isReady()) return;
    if (!route) { route = "home"; remember(); }
    // A run can speak while something is in the hand, or a letter is being put together: the screen is drawn again once that is done.
    // A box that is no longer the one typed in has no letter under way, whether or not its end was told.
    if (composing && document.activeElement !== composing) composing = null;
    if (document.body.classList.contains("dragging") || composing) { waiting = true; return; }
    const back_ = drawn === route ? held() : () => {};
    if (chosen && !store.find(chosen.type, chosen.id)) chosen = null;
    sidebar();
    const content = $("content");
    const scrolled = drawn === route ? content.scrollTop : 0;
    const row = tabs();
    content.replaceChildren(el("div", `page ${route.split("/")[0]}${row ? " tabbed" : ""}`, ...[back(), row, ...pages.render(route)].filter(Boolean)));
    content.scrollTop = scrolled;
    drawn = route;
    inspector.render($("inspector"), chosen);
    document.body.classList.toggle("inspecting", Boolean(chosen));
    back_();
  }

  // ------------------------------------------------------------ asked by the app's side (background.py)

  function closing() {
    // The window was closed for the first time with a school connected: whether Noir goes on by the clock is the user's to say, once.
    const told = window.noir.connections.told();
    const names = (told ? told.connections : []).filter((one) => one.state && one.state.connected).map((one) => one.name);
    const where = names.length > 1 ? `${names.slice(0, -1).join(", ")} and ${names[names.length - 1]}` : names[0] || "your school";
    const answer = (keep) => { store.api().close_answer(keep); };
    window.noir.kit.dialog({
      title: "Keep Noir running by the clock?",
      body: [el("p", "dialog-text", `It goes on reading ${where} as it does now, and Windows tells you when work or a grade is posted. Nothing is drafted or handed in unless you press.`),
        el("p", "part-quiet", "Right-click its icon by the clock to quit. You can change this in Settings.")],
      actions: [{ label: "Close Noir", run: () => answer(false) }, { label: "Keep it running", kind: "primary", run: () => answer(true) }],
    });
    return true;
  }

  function noticed(target) {
    // The user pressed a notice: the thing it was about, or Home where it was about several.
    if (target && target !== "home") {
      window.noir.coursework.open(target);
      return route === "coursework" ? render() : go("coursework");  // the page may be up already, with something else open
    }
    return go("home");
  }

  function drafted(id) {
    // What a run was a draft of, for the app's side to say it has ended: nothing for any other run.
    const run = store.all("executions").find((one) => one.id === id);
    const what = run ? store.task(run.task) : null;
    return what && what.draft && what.about ? { id: what.about.id, title: what.about.title || what.title } : null;
  }

  $("content").addEventListener("click", (event) => {
    if (chosen && !event.target.closest("[data-type], button, a, input, select, textarea, .link")) select(null);
  });

  document.addEventListener("keydown", (event) => {
    // Ctrl J gives work from anywhere. The Ctrl K list of every page left with the pages it listed.
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "j" && $("layer").hidden) {
      event.preventDefault();
      window.noir.brief.open({ space: here() });  // give work from anywhere
    } else if (event.key === "Escape" && !event.defaultPrevented && $("layer").hidden && !document.querySelector(".menu") && chosen) {
      select(null, null, true);
    } else if (event.key === "Escape" && !event.defaultPrevented && $("layer").hidden && !document.querySelector(".menu") && reviewing() && !event.target.matches("input, textarea")) {
      go(tabOf(route));  // Esc leaves the review for the tab it is under
    }
  });

  document.addEventListener("compositionstart", (event) => { composing = event.target; });
  // What was put together is in the box by the next turn: the page is drawn again only then.
  document.addEventListener("compositionend", () => { composing = null; setTimeout(() => { if (waiting && !composing) { waiting = false; render(); } }, 0); });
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

  return { go, select, open, review, render, closing, noticed, drafted, route: () => route, selected: () => chosen };
})();
