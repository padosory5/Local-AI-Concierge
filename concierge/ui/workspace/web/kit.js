"use strict";

// The kit: the small pieces every screen is built from, so they look and behave the same
// everywhere. Elements, icons, form fields, a dialog, a menu, a status pill, an agent's
// face, and the one way things are dragged.
window.noir = window.noir || {};
window.noir.kit = (() => {
  const store = window.noir.store;
  const cast = window.noir.cast;

  function el(tag, className, ...children) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    for (const child of children) if (child !== null && child !== undefined && child !== false) node.append(child);
    return node;
  }

  function button(className, content, onClick, title) {
    const node = el("button", className, ...(Array.isArray(content) ? content : [content]));
    node.type = "button";
    if (onClick) node.addEventListener("click", onClick);
    if (title) node.title = title;
    return node;
  }

  // One family of icons: sixteen units square, one thin round line, nothing filled.
  const ICONS = {
    home: "M2.5 7.5 8 3l5.5 4.5V13H9.75V9.5h-3.5V13H2.5Z",
    agents: "M8 7.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5ZM3 13.5c.4-2.4 2.3-4 5-4s4.6 1.6 5 4",
    spaces: "M2.5 2.5H7V7H2.5ZM9 2.5h4.5V7H9ZM2.5 9H7v4.5H2.5ZM9 9h4.5v4.5H9Z",
    workflows: "M4 4.5a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3ZM12 9.5a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3ZM4 14.5a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3ZM4 4.5v7M4 8h6.5",
    activity: "M1.5 8h3l2-5 3 10 2-5h3",
    settings: "M2 4.5h7M12 4.5h2M2 11.5h2M7 11.5h7M10.5 6a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3ZM5.5 13a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3Z",
    plus: "M8 3v10M3 8h10",
    search: "M7 12A5 5 0 1 0 7 2a5 5 0 0 0 0 10ZM11 11l3 3",
    close: "M4 4l8 8M12 4l-8 8",
    pin: "M6 2.5h4l-.5 4 2 2v1h-7v-1l2-2ZM8 9.5V14",
    right: "M6 4l4 4-4 4",
    down: "M4 6l4 4 4-4",
    more: "M3.5 8h.01M8 8h.01M12.5 8h.01",
    folder: "M2 4.5h4l1.5 1.5H14v6.5H2Z",
    file: "M4 2h5l3 3v9H4ZM9 2v3h3",
    link: "M6.5 9.5l3-3M7 5l1-1a2.5 2.5 0 0 1 3.5 3.5l-1 1M9 11l-1 1a2.5 2.5 0 0 1-3.5-3.5l1-1",
    note: "M3 3h10v7l-3 3H3ZM10 13v-3h3M5.5 6h5M5.5 8.5h3",
    play: "M5 3.5v9l7-4.5Z",
    pause: "M5.5 3.5v9M10.5 3.5v9",
    check: "M3.5 8.5l3 3 6-7",
    code: "M5.5 4.5 2.5 8l3 3.5M10.5 4.5l3 3.5-3 3.5",  // Noir's own code did this step: no model
    grip: "M6 4h.01M10 4h.01M6 8h.01M10 8h.01M6 12h.01M10 12h.01",
    task: "M3 3h10v10H3ZM5.5 8l2 2 3-4",
    output: "M2.5 5.5 8 2.5l5.5 3v5L8 13.5l-5.5-3ZM2.5 5.5 8 8.5l5.5-3M8 8.5v5",
    warn: "M8 2.5 14 13H2ZM8 6.5v3M8 11.2h.01",
    compact: "M3 4h10M3 8h10M3 12h10",
    standard: "M2.5 3H7v4.5H2.5ZM9 3h4.5v4.5H9ZM2.5 9H7v4H2.5ZM9 9h4.5v4H9Z",
    expanded: "M2.5 3h11v10h-11ZM5 6h6M5 8.5h6M5 11h3",
    trash: "M3 4.5h10M6 4.5V3h4v1.5M4.5 4.5l.5 9h6l.5-9",
    edit: "M3 13l.5-2.5 7-7 2 2-7 7Z",
    collapse: "M4 10l4-4 4 4",
    operations: "M2.5 4h3M2.5 8h3M2.5 12h3M7.5 2.5h6v3h-6ZM7.5 6.5h6v3h-6ZM7.5 10.5h6v3h-6Z",
    connections: "M6 2v3M10 2v3M4.5 5h7v2.5a3.5 3.5 0 0 1-7 0ZM8 11v3",
    refresh: "M13 8a5 5 0 1 1-1.6-3.7M13 2.5v2.5h-2.5",
    due: "M3 4h10v9.5H3ZM3 7h10M5.5 2.5v3M10.5 2.5v3",
    skills: "M4 2.5h8v11H4ZM6 5.5h4M6 8h4M6 10.5h2.5",
    coursework: "M5.5 3.5h5v2h-5ZM5.5 4.5H3.5v9h9v-9h-2M5.5 8.5l1.2 1.2 2-2.4M5.5 11.5h5",
    bell: "M4 11V7.5a4 4 0 0 1 8 0V11l1 1.5H3ZM6.8 14h2.4",
  };

  function icon(name, size = 16) {
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", "0 0 16 16");
    svg.setAttribute("width", size);
    svg.setAttribute("height", size);
    svg.setAttribute("class", `icon${name === "more" || name === "grip" ? " dots" : ""}`);
    svg.setAttribute("aria-hidden", "true");
    const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
    path.setAttribute("d", ICONS[name] || ICONS.close);
    svg.append(path);
    return svg;
  }

  // How a step of a run stands, as one small mark: the same mark wherever a run is drawn
  // as nodes. Its colour is the status colour and nothing else: green is under way, amber
  // waits on the user, red failed, and everything that needs nobody is grey.
  const RING = ["circle", { cx: 8, cy: 8, r: 6.2 }];
  const GLYPHS = {
    done: [RING, ["path", { d: "M5.2 8.2l1.9 1.9 3.7-4" }]],
    running: [RING, ["circle", { cx: 8, cy: 8, r: 2.7, class: "fill" }]],
    asking: [RING, ["path", { d: "M8 4.7v3.9" }], ["circle", { cx: 8, cy: 11.1, r: 0.7, class: "fill" }]],
    failed: [RING, ["path", { d: "M5.8 5.8l4.4 4.4M10.2 5.8l-4.4 4.4" }]],
    stopped: [RING, ["path", { d: "M6 6h4v4H6Z" }]],
    incomplete: [RING, ["path", { d: "M4.6 8h4.2" }], ["circle", { cx: 11, cy: 8, r: 0.7, class: "fill" }]],  // a line that stops part-way
    queued: [RING, ["path", { d: "M8 4.6V8l2.4 1.5" }]],
    paused: [RING, ["path", { d: "M6.6 5.6v4.8M9.4 5.6v4.8" }]],
    skipped: [["circle", { cx: 8, cy: 8, r: 6.2, "stroke-dasharray": "2 2" }], ["path", { d: "M5.2 8h5.6" }]],
    upcoming: [["circle", { cx: 8, cy: 8, r: 6.2, "stroke-dasharray": "2 2.3" }]],
    told: [["circle", { cx: 8, cy: 8, r: 2.6, class: "fill" }]],
    free: [["circle", { cx: 8, cy: 8, r: 3.4 }]],
  };

  function glyph(state, size = 14) {
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", "0 0 16 16");
    svg.setAttribute("width", size);
    svg.setAttribute("height", size);
    svg.setAttribute("class", `glyph ${state}`);
    svg.setAttribute("aria-hidden", "true");
    for (const [tag, attrs] of GLYPHS[state] || GLYPHS.told) {
      const shape = document.createElementNS("http://www.w3.org/2000/svg", tag);
      for (const [key, value] of Object.entries(attrs)) shape.setAttribute(key, value);
      svg.append(shape);
    }
    return svg;
  }

  function sync(box, items, key, make, update) {
    // Keep the element each thing already has, so nothing flickers when the workspace
    // changes: only what is new is made, and only what is gone is taken out.
    const kept = new Map([...box.children].map((child) => [child.dataset.key, child]));
    let here = box.firstElementChild;
    for (const item of items) {
      const name = key(item);
      let node = kept.get(name);
      if (node) kept.delete(name);
      else { node = make(item); node.dataset.key = name; }
      if (update) update(node, item);
      if (node === here) here = here.nextElementSibling;
      else box.insertBefore(node, here);
    }
    for (const node of kept.values()) node.remove();
  }

  const time = (when) => new Date(when).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" });
  const day = (when) => new Date(when).toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short" });
  const count = (n, one, many) => `${n} ${n === 1 ? one : many}`;

  function ago(when) {
    const minutes = Math.round((Date.now() - when) / 60000);
    if (minutes < 1) return "just now";
    if (minutes < 60) return `${minutes} min ago`;
    return minutes < 60 * 24 ? `${Math.round(minutes / 60)} h ago` : `${Math.round(minutes / 1440)} d ago`;
  }

  // Time that has really gone by. `since` is the one thing on a page that changes by
  // itself: it shows how long ago a moment was, and the clock below only ever rewrites
  // that number. It moves nothing on and reports nothing the engine did not.
  const seconds = (n) => (n < 10 ? `${Math.round(n * 10) / 10} s` : n < 60 ? `${Math.round(n)} s` : `${Math.floor(n / 60)} min ${Math.round(n % 60)} s`);
  const elapsed = (when) => seconds(Math.max(0, Math.round((Date.now() - when) / 1000)));
  function since(when) {
    const node = el("span", "since", elapsed(when));
    node.dataset.since = String(when);
    return node;
  }
  setInterval(() => { for (const node of document.querySelectorAll("[data-since]")) node.textContent = elapsed(Number(node.dataset.since)); }, 1000);

  // ------------------------------------------------------------ what a thing looks like

  function status(kind, key) {
    // One pill for every status in the app. The colour says how much it needs the user:
    // grey is fine, green is working, amber is waiting on the user, red is trouble. Waiting
    // its turn at the model needs nobody, so it is grey: amber is kept for what only the user can move on.
    const words = (kind === "agent" ? store.AGENT_STATUS : store.TASK_STATUS)[key] || key;
    // An incomplete task waits on the user (Try again, or with a note, is theirs to press), so it is amber, not trouble.
    const tone = { working: "go", running: "go", completed: "done", review: "wait", asking: "wait", incomplete: "wait", error: "bad", failed: "bad", paused: "off", cancelled: "off", stopping: "off" }[key] || "calm";
    return el("span", `status ${tone}`, words);
  }

  const BEAT = 600;  // the working face's two frames, in milliseconds: the same as at-work in noir.css

  function wear(agent) {
    const first = store.CAPABILITIES[agent.capabilities[0]];
    return first ? { coat: first.coat, at: first.at } : { coat: "noir", at: "laptop" };
  }

  function avatar(agent, size = "md") {
    // An agent's small drawn face, wherever it is shown. For a day (4 Dec 2026) it was a plain
    // tile with its initials; the user saw both and asked for the faces back.
    const scale = { sm: 0.6, md: 1, lg: 2 }[size];
    const drawn = cast.dress(el("span", size === "sm" ? "soft" : ""), agent.name, wear(agent), scale, agent.look);
    const state = store.agentStatus(agent);
    // It looks up and asks only when the user has something to answer. Waiting its turn at the
    // model asks nobody anything, so it rests: it used to look the same as one that needs a yes.
    const pose = state === "paused" ? "sleep" : state === "working" ? "work" : state === "review" ? "ask" : "idle";
    cast.pose(drawn, pose);
    // The page is drawn again whenever a run speaks, several times a second while an answer's
    // words arrive, and a new picture began its two frames again each time and never reached
    // the second: the face stood still exactly while the agent wrote. It starts where the
    // clock is instead, so it keeps its beat however often it is drawn, and every working
    // face moves together. No timer: only where in its own animation it begins.
    if (pose === "work") drawn.style.animationDelay = `-${Math.round(performance.now() % BEAT)}ms`;
    return el("span", `avatar ${size}`, drawn);
  }

  const resourceIcon = (kind) => icon({ folder: "folder", file: "file", link: "link", note: "note" }[kind] || "file");

  // ------------------------------------------------------------ forms

  function field(label, control, hint) {
    const box = el("label", "field", el("span", "field-label", label), control, hint ? el("span", "field-hint", hint) : null);
    return box;
  }

  function input(value = "", placeholder = "") {
    const node = el("input", "input");
    node.type = "text";
    node.value = value;
    node.placeholder = placeholder;
    node.spellcheck = false;
    return node;
  }

  function textarea(value = "", placeholder = "", rows = 3) {
    const node = el("textarea", "input");
    node.value = value;
    node.placeholder = placeholder;
    node.rows = rows;
    return node;
  }

  function select(options, value) {
    const node = el("select", "input");
    for (const [key, label] of options) {
      const option = el("option", "", label);
      option.value = key;
      node.append(option);
    }
    node.value = value;
    return node;
  }

  function choices(options, value, { many = false, onChange } = {}) {
    // A row of things to pick from, one or several. Each says what it means underneath.
    const picked = new Set(many ? value : [value]);
    const box = el("div", `choices${options.some((option) => option[2]) ? " told" : ""}`);
    const draw = () => {
      for (const node of box.children) node.setAttribute("aria-pressed", String(picked.has(node.dataset.value)));
    };
    for (const [key, label, about] of options) {
      const node = button("choice", [el("b", "", label), about ? el("span", "", about) : null], () => {
        if (many) picked.has(key) ? picked.delete(key) : picked.add(key);
        else { picked.clear(); picked.add(key); }
        draw();
        if (onChange) onChange(box.value);
      });
      node.dataset.value = key;
      box.append(node);
    }
    Object.defineProperty(box, "value", { get: () => (many ? [...picked] : [...picked][0]) });
    box.set = (next) => {  // chosen from outside, as when a form is filled in from a template
      picked.clear();
      for (const key of many ? next : [next]) picked.add(key);
      draw();
    };
    draw();
    return box;
  }

  // ------------------------------------------------------------ things that float

  let toastTimer = 0;
  function toast(text) {
    const box = document.getElementById("toast");
    box.textContent = text;
    box.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { box.hidden = true; }, 3800);
  }

  function dialog({ title, body, actions, wide = false, note = "", closed = null }) {
    // An action is a label with what it runs, or a button of the caller's own. `closed`: told when the dialog goes, however it went.
    const layer = document.getElementById("layer");
    const close = () => { if (!pane.isConnected) return; pane.remove(); layer.hidden = !layer.children.length; if (closed) closed(); };
    const foot = el("div", "dialog-foot", note ? el("span", "dialog-note", note) : null, el("span", "spring"), ...actions.map((action) => {
      if (action.nodeType) return action;
      const node = button(`btn ${action.kind || ""}`, action.label, async () => {
        if ((await action.run?.()) !== false) close();
      });
      if (action.disabled) node.disabled = true;
      return node;
    }));
    const pane = el("div", `dialog${wide ? " wide" : ""}`, el("div", "dialog-head", el("h2", "", title), button("icon-btn", icon("close"), close, "Close")), el("div", "dialog-body", ...body), foot);
    pane.setAttribute("role", "dialog");
    pane.setAttribute("aria-label", title);
    pane.addEventListener("keydown", (event) => {
      if (event.key === "Escape") { event.stopPropagation(); close(); }
      if (event.key === "Enter" && event.target.matches("input") && !event.isComposing) foot.querySelector(".btn.primary")?.click();
    });
    layer.append(pane);
    layer.hidden = false;
    requestAnimationFrame(() => (pane.querySelector("input, textarea, select") || pane.querySelector(".btn.primary") || pane).focus());
    return { close, pane };
  }

  function confirm({ title, text, yes = "Confirm", danger = false }) {
    return new Promise((done) => {
      let answered = false;
      const answer = (value) => { answered = true; done(value); };
      const shown = dialog({ title, body: [el("p", "dialog-text", text)], actions: [{ label: "Cancel", run: () => answer(false) }, { label: yes, kind: danger ? "danger" : "primary", run: () => answer(true) }] });
      new MutationObserver(() => { if (!shown.pane.isConnected && !answered) done(false); }).observe(document.getElementById("layer"), { childList: true });
    });
  }

  function menu(anchor, items) {
    document.querySelector(".menu")?.remove();
    const box = el("div", "menu", ...items.filter(Boolean).map((item) => {
      if (item.label === "-") return el("div", "menu-rule");
      const node = button(`menu-item${item.danger ? " danger" : ""}${item.on ? " on" : ""}`, [item.icon ? icon(item.icon) : null, el("span", "", item.label), item.hint ? el("span", "menu-hint", item.hint) : null], () => { box.remove(); item.run(); });
      node.disabled = Boolean(item.disabled);
      return node;
    }));
    document.body.append(box);
    const at = anchor.getBoundingClientRect();
    box.style.left = `${Math.max(8, Math.min(at.left, innerWidth - box.offsetWidth - 8))}px`;
    box.style.top = `${at.bottom + 6 + box.offsetHeight > innerHeight ? Math.max(8, at.top - box.offsetHeight - 6) : at.bottom + 6}px`;
    const away = (event) => {
      if (event.type === "keydown" ? event.key === "Escape" : !box.contains(event.target)) {
        box.remove();
        document.removeEventListener("pointerdown", away, true);
        document.removeEventListener("keydown", away, true);
      }
    };
    setTimeout(() => { document.addEventListener("pointerdown", away, true); document.addEventListener("keydown", away, true); });
    return box;
  }

  // ------------------------------------------------------------ dragging
  //
  // One way to drag, for everything. A thing that can be picked up says what it is; a
  // place that takes things says, for what is being held, exactly what letting go there
  // would do. That sentence is shown beside the pointer before the drop, a place that
  // won't take it says why, and nothing happens until the drop. A drop only ever ties
  // things together or moves them: it never starts work.

  const carried = new WeakMap();
  const places = new WeakMap();
  let held = null;
  let swallowClick = false;

  function draggable(node, what) {
    node.dataset.drag = "";
    carried.set(node, what);
  }

  function droppable(node, place) {
    // place.offer(what, zone) answers { says, blocked? } or nothing; place.take(what, zone) does it.
    // With place.edges, the top and bottom of the node mean "before" and "after" it.
    node.dataset.drop = "";
    places.set(node, place);
  }

  function offerAt(x, y) {
    let node = document.elementFromPoint(x, y);
    for (node = node && node.closest("[data-drop]"); node; node = node.parentElement && node.parentElement.closest("[data-drop]")) {
      const place = places.get(node);
      if (!place || node === held.source) continue;
      const box = node.getBoundingClientRect();
      const part = (y - box.top) / Math.max(1, box.height);
      const zones = !place.edges ? ["onto"] : part < 0.28 ? ["before", "onto"] : part > 0.72 ? ["after", "onto"] : ["onto", part < 0.5 ? "before" : "after"];
      for (const zone of zones) {
        const offer = place.offer(held.what, zone);
        if (offer) return { node, place, zone, offer };
      }
    }
    return null;
  }

  function settle() {
    for (const node of document.querySelectorAll(".drop-can, .drop-onto, .drop-before, .drop-after, .lifted")) node.classList.remove("drop-can", "drop-onto", "drop-before", "drop-after", "lifted");
    document.body.classList.remove("dragging");
    document.getElementById("ghost").hidden = true;
    held = null;
    window.dispatchEvent(new Event("noir-settled"));
  }

  document.addEventListener("pointerdown", (event) => {
    const source = event.target.closest("[data-drag]");
    if (!source || event.button || event.target.closest("button, input, textarea, select, a, [data-nodrag]")) return;
    held = { source, what: carried.get(source)(), x: event.clientX, y: event.clientY, moving: false, over: null };
  });

  window.addEventListener("pointermove", (event) => {
    if (!held) return;
    if (!held.moving) {
      if (Math.hypot(event.clientX - held.x, event.clientY - held.y) < 5) return;
      held.moving = true;
      document.body.classList.add("dragging", `dragging-${held.what.type}`);
      held.source.classList.add("lifted");
      const ghost = document.getElementById("ghost");
      held.says = el("div", "ghost-says");
      ghost.replaceChildren(el("div", "ghost-chip", held.what.label), held.says);
      ghost.hidden = false;
      for (const node of document.querySelectorAll("[data-drop]")) {
        const place = places.get(node);
        const offer = place && node !== held.source && (place.offer(held.what, "onto") || (place.edges && place.offer(held.what, "before")));
        if (offer && !offer.blocked) node.classList.add("drop-can");
      }
    }
    document.getElementById("ghost").style.transform = `translate(${event.clientX + 14}px, ${event.clientY + 14}px)`;
    for (const node of document.querySelectorAll(".drop-onto, .drop-before, .drop-after")) node.classList.remove("drop-onto", "drop-before", "drop-after");
    held.over = offerAt(event.clientX, event.clientY);
    held.says.hidden = !held.over;
    if (held.over) {
      held.says.textContent = held.over.offer.says;
      held.says.classList.toggle("blocked", Boolean(held.over.offer.blocked));
      if (!held.over.offer.blocked) held.over.node.classList.add(`drop-${held.over.zone}`);
    }
  });

  window.addEventListener("pointerup", () => {
    if (!held) return;
    const { moving, over, what } = held;
    document.body.classList.remove(`dragging-${what.type}`);
    settle();
    if (!moving) return;
    swallowClick = true;
    setTimeout(() => { swallowClick = false; });
    if (over && over.offer.blocked) toast(over.offer.says);
    else if (over) over.place.take(what, over.zone);
  });
  window.addEventListener("pointercancel", () => { if (held) { document.body.classList.remove(`dragging-${held.what.type}`); settle(); } });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && held && held.moving) { document.body.classList.remove(`dragging-${held.what.type}`); settle(); }
  });
  document.addEventListener("click", (event) => {  // letting go after a drag is not a click on what was dragged
    if (swallowClick) { event.stopPropagation(); event.preventDefault(); }
  }, true);

  return { el, button, icon, glyph, sync, time, day, ago, count, seconds, since, status, avatar, wear, resourceIcon, field, input, textarea, select, choices, toast, dialog, confirm, menu, draggable, droppable };
})();
