"use strict";

// Connections: where Noir is connected to the places the user's work lives, and what those
// places say is due, wherever that is shown. A connection is set up here and nowhere else,
// from its own declaration (concierge/connections): this script knows no place by name.
// Nothing of a connection is in the workspace's saved file. What was typed goes to the
// app's side once, a secret from there to the computer's password store, and this page is
// only ever told whether one is kept.
//
// A place Noir has no allowed way to reach is added by pasting a course's list copied from its
// own page (pasteSheet): read on the app's side, shown before anything is kept. What is due is
// put together there too: a thing two places list comes as one row, and the user's Done ticks
// and the calendar events hidden from Home are kept there, never in the workspace's file.
//
// A place with no sign-in made for other programs can be checked for the user once they have
// signed in on its own page, in a window the app's side opens (consentSheet): what that way
// reads, what it never does and what to weigh are said from its declaration, and nothing opens
// until the box is ticked. This page is never handed the sign-in's address or anything typed there.
window.noir = window.noir || {};
window.noir.connections = (() => {
  const store = window.noir.store;
  const due = window.noir.due;
  const { el, button, icon, field, input, textarea, select, choices, dialog, confirm, toast, count } = window.noir.kit;
  const app = () => window.noir.app;
  const api = () => store.api();

  let told = null;  // what the app's side last said: every connection as declared and as it stands, and what is due
  let asked = false;  // asked once, when the window first draws
  let reading = false;  // the places are being read again, asked for from here
  let later = false;  // whether what is due after the next seven days is unfolded
  const opened = new Set();  // the sections whose calendar events are unfolded, by panel and section
  let gradesTold = null;  // the posted grades this window has already said, by the thing's id: each is said once, when it comes

  function take(listing) {
    if (!listing || !Array.isArray(listing.connections)) return;
    // A sign-in at the place itself ends in the user's browser, so this page hears of it later: said once, when it has come back.
    // Only when that sign-in is what connected it: a wait given up on, with a pasted list still connected, said "is connected".
    const waited = new Map((told ? told.connections : []).filter((one) => one.state.signing && one.state.signing.waiting).map((one) => [one.key, one.state]));
    told = listing;
    // A grade first seen posted at a check made while the window is open is said at once, wherever the user is: once each,
    // and never for what was already there when the window opened.
    // One sentence for however many came at once: a course's worth of scores put up together was a toast for each.
    const posted = due.grades(listing.due.items, listing.due.undated, Date.now());
    // Known by every id its row stands for, and by its name with the moment it was first seen: a row that becomes another
    // place's, comes apart, or whose course is renamed has another id and is the same grade, which was said again.
    const known = (one) => [one.id, ...(one.merged || []), `${one.title}@${one.posted}`];
    const fresh = gradesTold ? posted.filter((one) => !known(one).some((key) => gradesTold.has(key))) : [];
    if (fresh.length) toast(due.gradeNews(fresh, [], Date.now()).text);
    gradesTold = new Set([...(gradesTold || []), ...posted.flatMap(known)]);
    for (const one of listing.connections) {
      const was = waited.get(one.key);
      if (was && one.state.connected && !one.state.signing && !one.state.error && one.state.way === was.signing.way
        && (!was.connected || was.way !== one.state.way || was.since !== one.state.since || was.error)) toast(`${one.name} is connected.`);
    }
    app().render();
  }

  async function ensure() {
    // What is kept is shown at once, and the places are read again behind it.
    if (asked || !api() || !api().connections) return;
    asked = true;
    take(await api().connections());
    if (told && told.due.sources.length) check();
  }

  async function check(place = "") {
    // Every place read again; or one, pressed for by the user: then that place, if it is otherwise left alone
    // (it wants a sign-in, or turned Noir away), is tried once. Reading them all is nobody asking about that one.
    if (reading || !api()) return;
    reading = true;
    app().render();
    try { take(await (typeof place === "string" && place ? api().check_connections(true, place) : api().check_connections())); } finally { reading = false; app().render(); }
  }

  const fact = (label, value) => el("div", "fact", el("span", "fact-label", label), el("span", "fact-value", value));

  // ------------------------------------------------------------ setting one up

  function setUp(one) {
    // The form is the connection's own declaration: its ways in, what each must be told and
    // where the user finds it, what it reads and what leaves the computer.
    let way = one.state.connected ? one.state.way : one.ways[0].key;
    let inputs = {};
    let busy = false;
    const fields = el("div", "conn-fields");
    const said = el("p", "part-quiet");
    said.hidden = true;
    const go = (chosen) => (chosen.consent ? "Continue" : chosen.signs_in ? `Sign in to ${one.name}` : "Connect");
    let shown = null;
    const copied = (label, value) => {
      // What the user types at the place while making what this setting asks for: copied from here, so no letter is got wrong.
      const copy = button("btn small", "Copy", async () => {
        try { await navigator.clipboard.writeText(value); toast("Copied."); } catch (error) { toast("It couldn't be copied. Select the text and copy it."); }
      }, `Copy “${value}”`);
      return el("div", "fact conn-copy", el("span", "fact-label", label), el("span", "fact-value", value), copy);
    };
    const draw = () => {
      const chosen = one.ways.find((each) => each.key === way);
      inputs = {};
      fields.replaceChildren(...chosen.settings.flatMap((setting) => {
        const secret = setting.kind === "secret";
        const node = input(!secret && one.state.way === way ? one.state.shown[setting.slot] || "" : "", setting.placeholder);
        if (secret) { node.type = "password"; node.autocomplete = "off"; }
        inputs[setting.slot] = node;
        // What must be made at the place first is said above the setting that needs it, with the values to type there.
        const first = setting.before ? el("div", "conn-make", el("p", "part-quiet", setting.before), ...(setting.copy || []).map(([label, value]) => copied(label, value))) : null;
        return [first, field(setting.label, node, setting.where)].filter(Boolean);
      }), el("div", "conn-told", fact("Noir reads", chosen.reads), fact("Leaves this computer", one.leaves)), chosen.note ? el("p", "part-quiet", chosen.note) : null);
      const press = shown && shown.pane.querySelector(".dialog-foot .btn.primary");
      if (press) press.textContent = go(chosen);
    };
    const picker = one.ways.length > 1 ? choices(one.ways.map((each) => [each.key, each.label, each.about]), way, { onChange: (next) => { way = next; said.hidden = true; draw(); } }) : null;
    draw();
    shown = dialog({
      title: `Connect ${one.name}`,
      body: [picker ? el("div", "field", el("span", "field-label", "How to connect"), picker) : null, fields, said].filter(Boolean),
      actions: [{ label: "Cancel" }, {
        label: go(one.ways.find((each) => each.key === way)), kind: "primary", async run() {
          if (busy) return false;
          const chosen = one.ways.find((each) => each.key === way);
          // A way that says something of itself first says it on its own sheet, where the user agrees before anything is set up.
          if (chosen.consent) { consentSheet(one, chosen); return undefined; }  // its sheet opens, and this form closes under it
          busy = true;
          said.className = "part-quiet";
          said.textContent = `Asking ${one.name}…`;
          said.hidden = false;
          // What was typed is handed over once and kept nowhere on this side.
          const done = await api().connect(one.key, way, Object.fromEntries(Object.entries(inputs).map(([slot, node]) => [slot, node.value])));
          busy = false;
          if (!done || !done.ok) {
            said.className = "part-quiet bad";
            said.textContent = (done && done.why) || "That didn't work.";
            return false;
          }
          take(done.listing);
          // A sign-in at the place itself is now open in the browser: the card waits for it, and says when it has come back.
          if (done.waiting) toast(done.opened === false ? `Your browser didn't open. Press Open the sign-in again on ${one.name}'s card.` : `Sign in to ${one.name} in your browser. Noir carries on by itself.`);
          else toast(`${one.name} is connected: ${done.found}.`);
        },
      }],
    });
  }

  async function signIn(one) {
    // The place's own sign-in, opened again: the one being waited for, or a new one with what is kept. In the browser, or, for a
    // way whose sign-in is in a window the app's side opens, that window brought forward.
    const done = await api().sign_in_place(one.key);
    if (!done || !done.ok) return toast((done && done.why) || "That didn't work.");
    take(done.listing);
    if (done.window) return toast(`Sign in on ${one.name}'s own page, in the window that opened.`);
    toast(done.opened === false ? "Your browser didn't open." : `Sign in to ${one.name} in your browser.`);
  }

  function consentSheet(one, way) {
    // What a way says of itself before it opens anything, from its declaration: what it reads, how the sign-in is made, what it never
    // does and what to weigh. Nothing opens until the box is ticked; the app's side holds to that too.
    const consent = way.consent;
    const tick = el("input", "");
    Object.assign(tick, { type: "checkbox", checked: false });
    const inputs = {};
    const fields = way.settings.map((setting) => {
      const node = input(one.state.connected && one.state.way === way.key ? one.state.shown[setting.slot] || setting.usual || "" : setting.usual || "", setting.placeholder);
      inputs[setting.slot] = node;
      return field(setting.label, node, setting.where);
    });
    const said = el("p", "part-quiet bad");
    said.hidden = true;
    let busy = false;
    // Connected until now by lists the user pasted: this way takes their place, which is said before it does.
    const lists = one.state.connected && one.state.pasted ? one.state.lists : [];
    const takes = lists.length ? el("p", "part-quiet", `This takes the place of ${lists.length === 1 ? `the list you pasted for ${lists[0].course}` : `the ${lists.length} lists you pasted`}. `
      + `A Done tick stays with its assignment where ${one.name} lists it under the same name and due date.`) : null;
    dialog({
      title: consent.title,
      body: [el("div", "conn-told first", ...consent.told.map(([label, text]) => fact(label, text))), el("p", "conn-weigh", icon("warn", 14), el("span", "", consent.warning)),
        takes, ...fields, el("label", "check-line", tick, el("span", "", consent.agree)), said],
      actions: [{ label: "Cancel" }, {
        label: consent.go, kind: "primary", async run() {
          if (busy) return false;
          if (!tick.checked) { said.textContent = "Tick the box first: nothing opens until you have."; said.hidden = false; return false; }
          busy = true;
          const done = await api().connect(one.key, way.key, { ...Object.fromEntries(Object.entries(inputs).map(([slot, node]) => [slot, node.value])), agreed: true });
          busy = false;
          if (!done || !done.ok) { said.textContent = (done && done.why) || "That didn't work."; said.hidden = false; return false; }
          take(done.listing);
          toast(done.waiting ? `Sign in on ${one.name}'s own page, in the window that opened.` : done.found ? `${one.name} is connected: ${done.found}.` : `${one.name}: the steps for your browser are on its card.`);
        },
      }],
    });
  }

  function signing(one) {
    // A sign-in that is waited for, or why the last one came to nothing: on the card, so it is there however the form was closed.
    const state = one.state.signing;
    if (!state) return [];
    if (!state.waiting) return [el("p", "part-quiet bad", state.why || "That sign-in didn't work.")];
    if (state.window) {
      // The place's own page is in a window of its own: this card waits, and can bring that window forward or give up on it.
      const way = one.ways.find((each) => each.key === state.way);
      const waiting = (way && way.consent && way.consent.waiting) || `Sign in on ${one.name}'s own page, in the window that opened.`;
      return [el("p", "notice", `${waiting} ${one.state.connected ? "What is connected stays as it is until you have." : "Nothing is kept until you have."}`),
        el("div", "settings-actions", button("btn", "Show the sign-in window", () => signIn(one)), button("btn", "Stop waiting", async () => take(await api().stop_connecting(one.key))))];
    }
    // Until the browser has come back nothing is kept, and a place that was connected before stays exactly as it was.
    return [el("p", "notice", `Waiting for you to sign in to ${one.name} in your browser. ${one.state.connected ? "What is connected stays as it is until you have." : "Nothing is kept until you have."}`),
      el("div", "settings-actions", button("btn", "Open the sign-in again", () => signIn(one)), button("btn", "Stop waiting", async () => take(await api().stop_connecting(one.key))))];
  }

  // ------------------------------------------------------------ a place read from a pasted list

  const pasted = (one) => one.ways.length > 0 && one.ways.every((way) => way.pasted);
  const pasteWay = (one) => one.ways.find((way) => way.pasted);
  // A place with a pasted way and another beside it: the user chooses, and each way is said on the card.
  const both = (one) => Boolean(pasteWay(one)) && !pasted(one);

  // How a way is started from the card: a pasted list by its sheet, a way that says something first by that, any other by the form.
  const startLabel = (one, way) => (way.pasted ? `Paste ${one.pastes.what}` : way.signs_in ? `Sign in to ${one.name}` : `Connect ${one.name}`);
  const start = (one, way) => (way.pasted ? pasteSheet(one) : way.consent ? consentSheet(one, way) : setUp(one));

  function courseChoices(one) {
    // The courses another place already names, once each however it writes them, so a pasted list joins the course it is: the
    // place's own name for it, and which place.
    const seen = new Map();
    for (const item of (told && told.due.items) || []) {
      const from = courseOf(item);
      const key = store.courseKey(item.course);
      if (from !== one.key && item.course && !seen.has(key)) seen.set(key, [item.course, from]);
    }
    return [...seen.values()].sort((a, b) => a[0].localeCompare(b[0]));
  }

  function pasteSheet(one, list = null) {
    // One course's list, pasted: read on the app's side as it is pasted, and shown before anything is kept. `list` is the course's
    // list pasted before, for Paste again.
    const known = courseChoices(one);
    const other = "\u0000other";
    const course = list ? list.course : "";
    const same = (name) => known.find(([each]) => store.courseKey(each) === store.courseKey(name));
    const has = new Set((one.state.lists || []).map((each) => store.courseKey(each.course)));
    // Pasted again, a list opens on its own course, one no other place names included: it opened on the first course another place named,
    // and Add them put the list there. A new list opens on the first course with none yet: on one that had a list, Add them took its place.
    const start = list ? (same(course) ? same(course)[0] : other) : (known.find(([name]) => !has.has(store.courseKey(name))) || [other])[0];
    const picked = select([...known.map(([name]) => [name, name]), [other, "Another course"]], start);
    const named = input(start === other ? course : "", "The course's name");
    const box = textarea("", one.pastes.placeholder, 6);
    const said = el("div", "paste-found");
    const why = el("p", "part-quiet bad");
    why.hidden = true;
    let asked = 0;
    let found = null;
    // Under its own name, a list pasted again keeps the place it joined before, though that place no longer names the course.
    const kept = () => (list && store.courseKey(named.value) === store.courseKey(list.course) ? list.of || "" : "");
    const chosen = () => (picked.value === other ? { course: named.value.trim(), of: kept() } : { course: picked.value, of: (known.find(([name]) => name === picked.value) || [])[1] || "" });
    const show = () => { named.hidden = picked.value !== other; };
    const look = async () => {
      // Each paste or change is read again; an answer to an earlier one that comes back late is passed over.
      const mine = ++asked;
      const { course: name, of } = chosen();
      why.hidden = true;
      if (!box.value.trim() || !name) { found = null; said.replaceChildren(); return; }
      const got = await api().paste_list(one.key, name, box.value, of, false);
      if (mine !== asked) return;
      found = got && got.ok ? got : null;
      if (!found) { said.replaceChildren(); why.textContent = (got && got.why) || "That didn't work."; why.hidden = false; return; }
      said.replaceChildren(...readOut(found));
    };
    picked.addEventListener("change", () => { show(); look(); });
    named.addEventListener("input", look);
    box.addEventListener("input", look);
    show();
    dialog({
      title: `Add from ${one.name}`,
      wide: true,
      body: [el("p", "part-quiet", pasteWay(one).note), el("p", "", one.pastes.how), field("Which course is this?", el("div", "paste-course", picked, named)),
        field("The list", box), said, why, el("p", "part-quiet", one.pastes.stale)],
      actions: [{ label: "Cancel" }, {
        label: "Add them", kind: "primary", async run() {
          const { course: name, of } = chosen();
          const done = await api().paste_list(one.key, name, box.value, of, true);
          if (!done || !done.ok) { why.textContent = (done && done.why) || "That didn't work."; why.hidden = false; return false; }
          take(done.listing);
          toast(`Added ${count(done.found, "assignment", "assignments")} for ${name}.`);
        },
      }],
    });
  }

  function readOut(found) {
    // What a paste was read as, before anything is kept: each assignment and when it is due, what is
    // listed already (shown once), what another place lists on another day (shown twice), and what had no date.
    const now = Date.now();
    const lines = [el("p", "", `Found ${count(found.found, "assignment", "assignments")} with a due date.`)];
    // Said before the rest: Add them takes the place of the course's list before, and of the ticks on what the new one doesn't hold.
    const was = found.replaces;
    if (was) lines.push(el("p", "", `Add them takes the place of ${was.course}'s list${was.when ? `, pasted ${due.at(was.when, now)}` : ""}, with ${count(was.count, "assignment", "assignments")}.`));
    // Connected another way until now: a pasted list takes that way's place, said before it does.
    if (found.ends) lines.push(el("p", "", `Add them ends “${found.ends}”: Noir forgets the sign-in it kept and stops checking. What is listed is then only what you paste.`));
    lines.push(el("ul", "paste-items", ...found.items.map((item) => el("li", "", `${item.title} · ${due.when(item, now)}`))));
    const names = (list) => list.map((one) => one.title).join(", ");
    if (found.matched.length) lines.push(el("p", "", `${found.matched.length === 1 ? "1 is" : `${found.matched.length} are`} already on ${found.matched[0].name} (${names(found.matched)}), so ${found.matched.length === 1 ? "it's" : "they're"} shown once.`));
    for (const one of found.differ) lines.push(el("p", "", `${one.title} is also on ${one.name}, due ${due.dated(one)}: both are shown, since the dates don't agree.`));
    if (found.old) lines.push(el("p", "part-quiet", `${count(found.old, "was", "were")} due more than ${found.back} days ago, so ${found.old === 1 ? "it isn't" : "they aren't"} listed.`));
    if (found.unread) lines.push(el("p", "part-quiet", `${count(found.unread, "line had", "lines had")} no due date and ${found.unread === 1 ? "was" : "were"} left out: ${found.left.join(", ")}${found.unread > found.left.length ? ", …" : ""}.`));
    return lines;
  }

  function pastedCard(one) {
    const state = one.state;
    const lists = state.lists || [];
    const way = pasteWay(one);
    const now = Date.now();
    const others = one.ways.filter((each) => !each.pasted);
    const waits = Boolean(state.signing && state.signing.waiting);
    return el("div", "panel settings conn", el("div", "panel-head", el("h2", "", one.name), el("span", `status ${waits ? "wait" : state.connected ? "go" : "off"}`, waits ? "Waiting for your sign-in" : state.connected ? count(lists.length, "course added", "courses added") : "Nothing added")),
      el("p", "part-quiet", one.about), fact("Noir reads", way.reads), fact("Leaves this computer", one.leaves), el("p", "part-quiet", way.note),
      ...lists.map((list) => el("div", "fact conn-list", el("span", "fact-label", list.course), el("span", "fact-value", `${count(list.count, "assignment", "assignments")} · pasted ${due.at(list.when, now)}`),
        el("span", "row-actions", button("btn small", "Paste again", () => pasteSheet(one, list)), button("btn small", "Remove", async () => {
          if (await confirm({ title: `Remove ${list.course}'s list?`, text: `What was pasted for ${list.course} is no longer listed. Nothing changes at ${one.name}.`, yes: "Remove", danger: true })) take(await api().remove_list(one.key, list.course));
        })))),
      lists.length ? el("p", "part-quiet", one.pastes.stale) : null,
      el("div", "settings-actions", button(`btn${lists.length ? "" : " primary"}`, `Paste ${one.pastes.what}`, () => pasteSheet(one))),
      // The other way in is still the user's to choose: said under the lists, with what it does.
      ...signing(one),
      ...(waits ? [] : others.flatMap((each) => [el("p", "part-quiet", `${each.label}: ${each.about}`), el("div", "settings-actions", button("btn", startLabel(one, each), () => start(one, each)))])));
  }

  function wayBlock(one, way, first) {
    return el("div", "conn-way", el("div", "conn-way-name", way.label), el("p", "part-quiet", way.about), way.note ? el("p", "part-quiet", way.note) : null,
      el("div", "settings-actions", button(`btn${first ? " primary" : ""}`, startLabel(one, way), () => start(one, way))));
  }

  function courseLines(one) {
    // The place's own courses, each with how much it holds and which of the user's courses it is: one another place names the same
    // way goes with it by itself; any other is asked about, and the answer is kept on the app's side.
    const courses = one.state.courses || [];
    const options = courseChoices(one);
    const own = "\u0000own", ask = "\u0000ask";
    return courses.map((course) => {
      const goes = course.goes;
      const said = [count(course.count, "assignment", "assignments"), course.unread ? "couldn't be read this time" : "", course.left ? `${course.left} with no due date` : ""].filter(Boolean).join(" · ");
      let choice = null;
      if (options.length || (goes && goes.course)) {
        const match = goes && goes.course ? (options.find(([name]) => store.courseKey(name) === store.courseKey(goes.course)) || [goes.course])[0] : "";
        const names = options.map(([name]) => name);
        const picked = select([...(goes ? [] : [[ask, "Which of your courses is this?"]]), ...(match && !names.includes(match) ? [[match, match]] : []), ...names.map((name) => [name, name]), [own, "A course of its own"]],
          goes ? match || own : ask);
        picked.title = `Which of your courses ${course.name} is`;
        picked.addEventListener("change", async () => {
          if (picked.value === ask) return;
          const to = picked.value === own ? ["", ""] : options.find(([name]) => name === picked.value) || [picked.value, ""];
          const done = await api().match_course(one.key, course.id, to[0], to[1]);
          if (done && done.listing) take(done.listing);
        });
        choice = el("span", "row-actions conn-goes", goes ? el("span", "part-quiet", "goes with") : null, picked);
      }
      return el("div", "fact conn-list", el("span", "fact-label", course.name), el("span", "fact-value", said), choice);
    });
  }

  function checkedCard(one) {
    // Connected by a way that is checked for the user: when it was last looked at and when it will be again, each of its courses,
    // and, when the place no longer takes the sign-in or turned Noir away, that what is listed is from the last good check.
    const state = one.state, now = Date.now();
    const way = one.ways.find((each) => each.key === state.way);
    const waits = Boolean(state.signing && state.signing.waiting);
    const where = (way ? way.settings : []).filter((setting) => setting.kind === "address").map((setting) => state.shown[setting.slot]).filter(Boolean).join(", ");
    const status = waits ? ["wait", "Waiting for your sign-in"] : state.out ? ["wait", "Needs your sign-in"] : state.stopped ? ["wait", "Stopped"] : state.error ? ["wait", "Couldn't be read"] : ["go", "Checking for you"];
    const next = state.checked && state.every && !state.error ? Date.parse(state.checked) + state.every * 1000 : 0;
    const courses = state.courses || [];
    const read = fact("Last checked", state.checked
      ? [due.at(state.checked, now), next > now ? `next check about ${due.clock(next)}` : "", `${count(courses.length, "course", "courses")}, ${count(state.count, "assignment", "assignments")}`].filter(Boolean).join(" · ") : "Not yet");
    const again = button("btn", reading ? "Checking…" : "Check now", () => check(one.key));
    again.disabled = reading;
    const paste = pasteWay(one);
    return el("div", "panel settings conn", el("div", "panel-head", el("h2", "", one.name), el("span", `status ${status[0]}`, status[1])),
      fact("Connected by", where ? `${state.label} · ${where}` : state.label), fact("Noir reads", state.reads), fact("Leaves this computer", one.leaves), read,
      state.error ? el("p", "part-quiet bad", state.checked ? `${state.error} What is listed is from the last good check, ${due.at(state.checked, now)}.` : state.error) : null,
      ...courseLines(one), ...signing(one),
      el("div", "settings-actions", state.out ? null : again, state.out && !waits ? button("btn primary", "Sign in again", () => signIn(one)) : null,
        paste ? button("btn", "Paste a list instead", () => pasteSheet(one)) : null,
        button("btn danger-quiet", "Sign out", async () => {
          if (await confirm({ title: `Sign out of ${one.name}?`, text: `Noir forgets the sign-in it kept and stops checking, and what it read is no longer listed. Nothing changes at ${one.name}.`, yes: "Sign out", danger: true })) take(await api().disconnect(one.key));
        })));
  }

  function bothCard(one) {
    // A place with a pasted way and another beside it. Nothing connected: each way, with what it does, and the choice is the user's.
    const state = one.state;
    if (state.connected) return state.pasted ? pastedCard(one) : checkedCard(one);
    const waits = Boolean(state.signing && state.signing.waiting);
    const ways = [...one.ways.filter((way) => !way.pasted), pasteWay(one)];
    return el("div", "panel settings conn", el("div", "panel-head", el("h2", "", one.name), el("span", `status ${waits ? "wait" : "off"}`, waits ? "Waiting for your sign-in" : "Not connected")),
      el("p", "part-quiet", one.about), fact("Leaves this computer", one.leaves), ...signing(one),
      waits ? null : el("div", "conn-ways", ...ways.map((way, at) => wayBlock(one, way, at === 0))));
  }

  // ------------------------------------------------------------ the page

  function helperCard(one) {
    // Connected by a helper in the user's own browser: whether it is there, how each site it reads stands, and, until it has
    // read, the steps to add it. Every word about the browser is the app's side's: this page names none.
    const state = one.state, helper = state.helper, now = Date.now();
    const sites = helper.sites || [];
    const read = Boolean(state.checked && sites.some((site) => site.state === "read")) || sites.some((site) => site.state === "read");
    const needs = sites.find((site) => ["signed_out", "stopped", "not_it"].includes(site.state));
    const status = !helper.here ? ["wait", "Not on this computer yet"] : needs ? ["wait", "Needs you"] : helper.there && sites.length ? ["go", "Reading through your browser"]
      : helper.there ? ["wait", "Waiting for you to allow a site"] : read ? ["wait", "Your browser is closed"] : ["wait", "Waiting for the helper"];
    const copy = button("btn small", "Copy", async () => {
      try { await navigator.clipboard.writeText(helper.folder); toast("Copied."); } catch (error) { toast("It couldn't be copied. Select the text and copy it."); }
    }, "Copy the folder's place");
    const steps = !read || helper.old ? el("div", "conn-steps",
      el("p", "", helper.old ? `The helper in your browser is an older one (${helper.version}). Load it again from its folder: on your browser's extensions page, press the reload arrow on it.`
        : "Add the helper to your browser, once:"),
      helper.old ? null : el("ol", "", ...helper.steps.map((step) => el("li", "", step))),
      el("div", "fact conn-copy", el("span", "fact-label", "The helper's folder"), el("span", "fact-value", helper.folder), copy,
        api().show_helper ? button("btn small", "Show it", () => api().show_helper(), "Open that folder") : null)) : null;
    const heard = helper.there ? `In your browser now${helper.version ? `, version ${helper.version}` : ""}${helper.paused ? ", paused" : ""}` : helper.seen ? `Last heard from ${due.at(helper.seen, now)}. It reads while your browser is open.` : "Not heard from yet";
    const again = button("btn", reading ? "Asking…" : "Read now", async () => {
      if (reading) return;
      reading = true; app().render();
      try { take(await api().read_place_now(one.key)); toast(helper.there ? "Asked the helper to read now." : "It will read when your browser is open."); } finally { reading = false; app().render(); }
    });
    again.disabled = reading;
    return el("div", "panel settings conn", el("div", "panel-head", el("h2", "", one.name), el("span", `status ${status[0]}`, status[1])),
      fact("Connected by", state.label), fact("Noir reads", state.reads), fact("Leaves this computer", one.leaves), fact("The helper", heard),
      ...sites.map((site) => fact(site.host, [site.says, site.at ? due.at(site.at, now) : "", site.why].filter(Boolean).join(" · "))),
      fact("Last read", state.checked ? `${due.at(state.checked, now)} · ${count(state.count, "piece of work", "pieces of work")}` : "Not yet"),
      state.error ? el("p", `part-quiet${read ? " bad" : ""}`, state.error) : null, steps,
      el("div", "settings-actions", again, button("btn", "Change", () => setUp(one)), button("btn danger-quiet", "Disconnect", async () => {
        if (await confirm({ title: `Disconnect ${one.name}?`, text: "Noir forgets what the helper read, and browsers are no longer told of it. The helper itself stays in your browser, with nobody to hand anything to, until you remove it there.", yes: "Disconnect", danger: true })) take(await api().disconnect(one.key));
      })));
  }

  function card(one) {
    if (one.state.connected && one.state.helper) return helperCard(one);
    if (pasted(one)) return pastedCard(one);
    if (both(one)) return bothCard(one);
    const state = one.state;
    const waits = Boolean(state.signing && state.signing.waiting);
    if (!state.connected) {
      return el("div", "panel settings conn", el("div", "panel-head", el("h2", "", one.name), el("span", `status ${waits ? "wait" : "off"}`, waits ? "Waiting for your sign-in" : "Not connected")),
        el("p", "part-quiet", one.about), fact("Leaves this computer", one.leaves), ...signing(one),
        waits ? null : el("div", "settings-actions", button("btn primary", `Connect ${one.name}`, () => setUp(one))));
    }
    // Where it is connected to is said by its address alone: what else was typed is in the form.
    const way = one.ways.find((each) => each.key === state.way);
    const where = (way ? way.settings : []).filter((setting) => setting.kind === "address").map((setting) => state.shown[setting.slot]).filter(Boolean).join(", ");
    const again = button("btn", reading ? "Reading…" : "Read again", () => check());
    again.disabled = reading;
    // A place with no dates is asked only when the user asks, so it has no last reading and nothing to read again.
    const read = state.due ? fact("Last read", state.checked ? `${due.at(state.checked, Date.now())} · ${count(state.count, "thing with a date", "things with a date")}` : "Not yet")
      : state.since ? fact("Connected", due.at(state.since, Date.now())) : null;
    const gives = state.gives && one.gives ? fact("For a task", `${one.gives.what}: add them with “From ${one.name}” when you give an agent work.`) : null;
    const out = state.out;  // the place no longer takes the sign-in: signing in again is all that is wrong
    return el("div", "panel settings conn", el("div", "panel-head", el("h2", "", one.name), el("span", `status ${state.error || waits ? "wait" : "go"}`, waits ? "Waiting for your sign-in" : out ? "Needs your sign-in" : state.error ? "Couldn't be read" : "Connected")),
      fact("Connected by", where ? `${state.label} · ${where}` : state.label), fact("Noir reads", state.reads), fact("Leaves this computer", one.leaves), read, gives,
      state.error ? el("p", "part-quiet bad", state.error) : null, ...signing(one),
      el("div", "settings-actions", state.due ? again : null, out && !waits ? button("btn primary", "Sign in again", () => signIn(one)) : null, button("btn", "Change", () => setUp(one)), button("btn danger-quiet", "Disconnect", async () => {
        if (await confirm({ title: `Disconnect ${one.name}?`, text: "Noir forgets what it was given for it, and what it read from it is no longer listed. Nothing changes at the place itself.", yes: "Disconnect", danger: true })) take(await api().disconnect(one.key));
      })));
  }

  function page() {
    ensure();
    window.noir.models.ensure();  // asked at the same time, so both halves of the page arrive together
    const head = el("header", "page-head", el("div", "page-title", el("h1", "", "Connections"), el("p", "", "How Noir reaches the places your work lives, and what your agents run on. They are Noir's own: no agent holds a key or a sign-in.")));
    if (!store.inApp()) return [head, el("div", "empty", el("p", "", "Not running inside the app, so there is nothing to connect to."))];
    if (!told) return [head, el("p", "notice", "Looking at what is connected…")];
    // Two kinds of connection, both Noir's own: the places the work lives, and what the agents run on (models.js).
    return [head, el("div", "conn-group", el("h2", "", "Where your work lives")), told.note ? el("p", "notice", icon("warn", 14), told.note) : null, ...told.connections.map(card),
      ...window.noir.models.cards()];
  }

  // ------------------------------------------------------------ what is due

  // On Home, the calendar events hidden from it are left out; a course's Space lists all of its own.
  const forHome = () => (told ? told.due.items.filter((item) => !item.hidden) : []);
  const sorted = () => (told && told.due.sources.length ? due.groups(forHome(), Date.now()) : null);
  const placeName = (key) => ((told && told.connections.find((one) => one.key === key)) || {}).name || "";
  // A pasted list joins the course another place names, while that place is connected: once it is gone, the course is the list's own.
  const courseOf = (item) => {
    const of = item.of && told && told.connections.find((one) => one.key === item.of);
    return of && of.state && of.state.connected ? item.of : item.source;
  };

  async function tick(item) {
    const done = await api().mark_done(item.id, !item.ticked);
    if (done && done.listing) take(done.listing);
  }

  async function sortAs(item, sort) {
    // The user's own word for what sort of thing it is; with none, its name decides again. Kept in Noir only.
    const done = await api().sort_thing(item.id, sort);
    if (done && done.listing) take(done.listing);
    if (done && !done.ok && done.why) toast(done.why);
  }

  // Done is the user's own word, for a thing the place can't say was handed in, or said so only as it was when its list was pasted,
  // or says is not handed in by its own list alone (`ticks`: it can't know of what was handed in on paper). Nothing at the place knows of it.
  const tickable = (item) => Boolean(item.due) && !due.isEvent(item) && (item.ticked || !item.state || (Boolean(item.pasted || item.ticks) && !due.settled(item)));

  function whereOf(item) {
    // Where it is listed, for a thing a place beside the course site has to do with: one row for a thing both list, and otherwise its own
    // place's name, on that place's thing and on each of two rows of one name that the places date differently, so the two can be told apart.
    const pastedFrom = new Set(told.due.sources.filter((one) => one.pasted || one.beside).map((one) => one.key));
    return item.also && item.also.length ? [placeName(item.source), ...item.also].join(" · ") : pastedFrom.has(item.source) || item.twin ? placeName(item.source) : "";
  }

  function gradeTag(item, now) {
    // A grade the place says was posted: marked while it is news, quiet after. Its score, where the place shows one, is beside it.
    return item.graded ? el("span", `due-tag ${due.grades([item], [], now).length ? "new" : "from"}`, "Grade posted") : null;
  }

  // What Noir has made of a thing, in two words: a draft being written, one ready to read, one the user checked.
  function noirWord(item) {
    const task = store.draftsOf(item).find((one) => one.status !== "cancelled");
    if (!task) return "";
    return store.runOf(task.id) ? "Being drafted" : store.inReview(task.id) ? "Draft ready" : task.status === "completed" ? "Draft checked" : "";
  }

  // The thing, open on the Assignments page: its instructions, its draft and the questions asked about it are there.
  const openThing = (item) => { window.noir.coursework.open(item.id); app().go("coursework"); };

  function row(item, now, inCourse = false) {
    const mark = due.tag(item, now);
    const over = due.settled(item) || (due.passed(item, now) && !mark);
    // Its course leads to the course's Space, where there is one; in that Space it is said already.
    const space = !inCourse && item.course ? store.spaceFor(courseOf(item), item.course) : null;
    const course = space ? button("btn-link due-course", item.course, () => app().go(`space/${space.id}`), `Open the Space ${space.name}`) : inCourse ? "" : item.course;
    const twin = item.twin ? `also on ${item.twin.name}, due ${due.dated(item.twin)}` : "";
    const copied = item.pasted ? `as pasted ${due.at(item.pasted, now)}` : "";
    // Listed for the first time since yesterday, by a place that is checked for the user: what was just posted is what gets forgotten.
    const fresh = due.isNew(item, now);
    // Each part of the line under the name is a cell of its own, so a wide window lays them out as a table's columns (when,
    // what, course). Read in a row, the words are what they were.
    const cells = [[course, "due-course"], [due.when(item, now), "due-when"], [twin, "due-more"], [copied, "due-more"], [fresh ? `first seen ${due.seen(item.first, now)}` : "", "due-more"]].filter(([one]) => one);
    const made = noirWord(item);
    const where = whereOf(item);
    // What sort of thing it is, where it is not plain work to hand in: an exam is told from that at a glance.
    const sort = due.sortWord(item) ? el("span", "due-tag sort", due.sortWord(item)) : null;
    const box = tickable(item) ? button(`due-tick${item.ticked ? " on" : ""}`, item.ticked ? icon("check", 12) : "", () => tick(item), item.ticked ? "Take the Done tick off" : "Mark it done, in Noir only") : null;
    if (box) box.setAttribute("aria-pressed", String(Boolean(item.ticked)));
    // Where it opens: at its own place, else, for a row of two places whose own gave no link (a calendar's entry), at the other.
    const way = item.link ? { source: item.source, link: item.link } : (item.links || [])[0] || null;
    const from = where ? el("span", "due-tag from", where) : null;
    if (from) from.setAttribute("data-place", "1");  // which places list it: a wide Home leaves that to the Assignments page
    const status = [gradeTag(item, now), item.graded && item.score ? el("span", "due-tag score", item.score) : null,
      mark && !(item.graded && mark.key === "ok") ? el("span", `due-tag${mark.key ? ` ${mark.key}` : ""}`, mark.words) : null, from,
      made ? el("span", `due-tag noir${made === "Draft ready" ? " ready" : ""}`, made) : null].filter(Boolean);
    const node = el("div", `due-row${over ? " done" : ""}${box ? " ticks" : ""}${due.isEvent(item) ? "" : " link"}`, box,
      el("div", "due-what", el("div", "due-title", el("span", "", item.title), fresh ? el("span", "due-tag new", "New") : null, sort),
        el("div", "due-sub", ...cells.flatMap(([one, cls], at) => [at ? el("span", "due-sep", " · ") : null, el("span", cls, one)]).filter(Boolean)),
        // Where it stands, apart from what it is: its grade and score, the place's own word for it, where it is listed, and what Noir has made of it.
        status.length ? el("div", "due-status", ...status) : null),
      el("span", "row-actions",
        over ? null : button("btn small", "Start on it", () => window.noir.courses.startOn(item), "Give an agent this, with its course and when it is due written in"),
        way ? button("btn small", "Open", () => api().open_link(way.link), way.source === item.source ? "Open it where it is, in your browser" : `Open it in ${placeName(way.source)}, in your browser`) : null));
    // A press on the row itself (not on one of its buttons) opens the thing on the Assignments page.
    if (!due.isEvent(item)) node.addEventListener("click", (event) => { if (!event.target || !event.target.closest || !event.target.closest("button")) openThing(item); });
    return node;
  }

  function series(rule, choice) {
    return async () => { const done = await api().choose_series(rule.source, rule.course, rule.title, choice); if (done && done.listing) take(done.listing); };
  }

  function offers() {
    // A calendar event of one name that comes again and again: offered for hiding from Home, never hidden unasked.
    return (told.due.repeats || []).map((rule) => el("div", "due-offer", icon("refresh", 14),
      el("div", "due-what", el("div", "", `“${rule.title}”${rule.course ? ` in ${rule.course}` : ""} is on your list ${rule.count} times. It looks like something that repeats.`),
        // Its course's Space is said to list it only where there is one: before a Space is made, Show again is the way back.
        el("div", "due-sub", `Hidden in Noir only: ${rule.name} keeps it, and ${rule.course && store.spaceFor(rule.source, rule.course) ? `${rule.course}'s Space still lists it` : "you can show it again"}.`)),
      el("span", "row-actions", button("btn small", "Hide it from Home", series(rule, "hide")), button("btn small", "Keep it", series(rule, "keep")))));
  }

  function hiddenLines() {
    return (told.due.hidden || []).map((rule) => el("div", "due-hidden", el("span", "", `Hidden from Home: ${rule.title}${rule.course ? `, ${rule.course}` : ""}${rule.count ? ` (${rule.count})` : ""}`),
      button("btn small", "Show again", series(rule, "show"))));
  }

  function week(now = Date.now()) {
    // The week in code's words, once: Home's headline says its first line, and the Due panel under it the rest.
    ensure();
    if (!sorted()) return null;
    const cantTell = told.due.sources.filter((one) => !one.states).map((one) => `${one.name}'s ${one.way.toLowerCase()}`);
    return due.summary(forHome(), now, cantTell, Object.fromEntries(told.connections.map((one) => [one.key, one.name])), told.due.undated || []);
  }

  function duePanel(course = null) {
    // On Home, once a place that knows what is due is connected; and at the top of a course's Space, with that course's things only.
    ensure();
    const every = sorted();
    if (!every) return null;
    // A course's things from whichever place lists them, however each writes the course: by place, a row both places list left
    // the Space of a course whose list was pasted first.
    const mine = (item) => store.courseKey(item.course) === store.courseKey(course.name);
    const now = Date.now();
    const all = course ? due.groups(told.due.items.filter(mine), now) : every;
    if (course && !Object.values(all).some((one) => Array.isArray(one) && one.length)) return null;  // nothing of this course is dated: no panel
    // A course's panel speaks of its own places only: a list pasted for a course had another place's "dates only" said of it.
    const its = course ? new Set(told.due.items.filter(mine).flatMap((item) => [item.source, ...(item.merged || []).map((id) => id.split(":")[0])])) : null;
    const sources = told.due.sources.filter((one) => !its || its.has(one.key));
    const readFrom = sources.filter((one) => !one.pasted);
    const read = readFrom.map((one) => one.checked).filter(Boolean).sort()[0];
    const errors = sources.filter((one) => one.error);
    const again = button("icon-btn", icon("refresh", 14), () => check(), "Read again");
    again.disabled = reading;
    const panelKey = course ? `course:${course.name}` : "home";
    const section = (key, label, items) => {
      // What is to hand in, row by row; a section's calendar events folded into one line under it.
      const events = items.filter(due.isEvent);
      const rest = items.filter((item) => !due.isEvent(item));
      if (!items.length) return [];
      const open = opened.has(`${panelKey}:${key}`);
      const fold = events.length ? button("btn-link due-events", [icon(open ? "down" : "right", 12), count(events.length, "calendar event", "calendar events")], () => {
        open ? opened.delete(`${panelKey}:${key}`) : opened.add(`${panelKey}:${key}`); app().render();
      }, open ? "Fold them away" : "Show them") : null;
      return [el("div", "due-group", label), ...rest.map((item) => row(item, now, Boolean(course))), fold, ...(open ? events.map((item) => row(item, now, Boolean(course))) : [])];
    };
    const shown = all.overdue.length + all.today.length + all.week.length;
    const cantTell = sources.filter((one) => !one.states).map((one) => `${one.name}'s ${one.way.toLowerCase()}`);
    // A pasted place's time, in a course's panel, is when that course's own list was pasted: the place's last paste was another course's.
    // On Home it is the newest list's still there: the place's last paste may be of a list since removed (the third review).
    const pastedAt = (source) => {
      const lists = ((told.connections.find((one) => one.key === source.key) || {}).state || {}).lists || [];
      const its = course ? lists.filter((list) => store.courseKey(list.course) === store.courseKey(course.name)) : lists;
      const newest = its.map((list) => list.when).filter(Boolean).sort().pop();
      return newest || source.checked;
    };
    const where = [readFrom.length ? `${readFrom.map((one) => one.name).join(", ")} · ${reading ? "reading…" : read ? `read ${due.at(read, now)}` : "not read yet"}` : "",
      ...sources.filter((one) => one.pasted).map((one) => `${one.name} pasted ${due.at(pastedAt(one), now)}`)].filter(Boolean).join(" · ");
    const pastedHere = sources.some((one) => one.pasted);
    const nothing = all.later.length ? `Nothing in the next ${due.WEEK_DAYS} days.` : read ? "Nothing with a date in the next four weeks."
      : readFrom.length && pastedHere ? `Nothing on the lists you pasted is still to come, and ${readFrom.map((one) => one.name).join(" and ")} hasn't been read yet.`
        : readFrom.length ? "Nothing has been read yet." : "Nothing on the lists you pasted is still to come.";
    return el("div", "panel due", el("div", "panel-head", el("h2", "", course ? `Due in ${course.name}` : "Due"), all.todo ? el("span", "badge", `${all.todo} to do`) : null,
        el("span", "due-source", where), readFrom.length ? again : null),
      // A place that wants a sign-in again, or stopped being checked, says so here too, with the way on: left on the Connections page alone, nobody
      // would see that the checking had stopped.
      ...errors.map((one) => el("p", "part-quiet bad", read ? `${one.error} This is what was read ${due.at(one.checked || read, now)}.` : one.error,
        one.out ? button("btn small", "Sign in again", () => signIn(told.connections.find((each) => each.key === one.key)))
          : one.stopped ? button("btn small", "Check now", () => check(one.key)) : null)),
      // On Home the week is said above the list, by the headline (pages.js): here are the things themselves.
      ...(course ? [] : offers()),
      ...section("overdue", "Overdue", all.overdue), ...section("today", "Today", all.today), ...section("week", `Next ${due.WEEK_DAYS} days`, all.week),
      ...(later ? section("later", "Later", all.later) : []),
      shown ? null : el("div", "empty", el("p", "", nothing)),
      all.later.length ? button("btn-link due-more", later ? "Show less" : shown ? `and ${all.later.length} more after that` : `${count(all.later.length, "thing", "things")} after that`, () => { later = !later; app().render(); }) : null,
      ...(course ? [] : hiddenLines()),
      course && cantTell.length ? el("p", "part-quiet", `${cantTell.join(" and ")} gives dates only: Noir can't tell what you have handed in.`) : null,
      told.note ? el("p", "part-quiet", told.note) : null,
      course ? null : window.noir.courses.line(),
      course ? null : button("btn-link due-all", ["All assignments, and your questions about each", icon("right", 12)], () => { window.noir.coursework.show("all"); app().go("coursework"); }));
  }

  // ------------------------------------------------------------ Home's side: what is new, and where the user stands

  const SCORES_SHOWN = 4;  // the newest scores shown under "Where you stand"; every one is beside its assignment

  function newsRows(now) {
    // The grades first seen posted since the start of yesterday, then what a checked place listed for the first time since
    // then. Each leads to the thing on the Assignments page. Only what a place told: nothing here is worked out.
    const line = (item, words, sub) => button("news-row", [el("span", "news-what", words), el("span", "news-sub", sub.filter(Boolean).join(" \u00b7 "))], () => openThing(item), "Open it on the Assignments page");
    const graded = due.grades(told.due.items.filter((item) => !item.hidden), told.due.undated || [], now);
    const fresh = forHome().filter((item) => due.isNew(item, now));
    return [...graded.map((item) => line(item, `Grade posted: ${item.title}`, [item.course, item.score, `seen ${due.seen(item.posted, now)}`])),
      ...fresh.map((item) => line(item, `${item.title} was posted`, [item.course, whereOf(item) || placeName(item.source), `due ${due.when(item, now)}`]))];
  }

  function standing(now = Date.now()) {
    // Where the user stands: each course's own sum, from a place that tells it; and the scores places show beside graded
    // work, the newest first. Where a course site can't tell a standing, that is said, so an empty list is not read as "no grades".
    const stands = (told.due.standing || []).slice().sort((a, b) => a.course.localeCompare(b.course));
    const read = stands.map((one) => one.checked).filter(Boolean).sort()[0];
    const from = [...new Set(stands.map((one) => one.name).filter(Boolean))].join(", ");
    const scored = [...told.due.items, ...(told.due.undated || [])].filter((item) => item.graded && item.score && !item.hidden)
      .sort((a, b) => (Date.parse(b.posted || "") || 0) - (Date.parse(a.posted || "") || 0) || String(b.due).localeCompare(String(a.due)) || String(a.title).localeCompare(String(b.title)));
    const cant = told.due.sources.filter((one) => !one.beside && !stands.some((each) => each.source === one.key)).map((one) => `${one.name}'s ${one.way.toLowerCase()}`);
    return { stands, read, from, scored, cant };
  }

  function homeSide() {
    // Beside Home's list: "New since yesterday", only when something is, and "Where you stand".
    if (!told || !told.due.sources.length) return null;
    const now = Date.now();
    const news = newsRows(now);
    const at = standing(now);
    const label = (words, more = null) => el("p", "side-label", el("span", "", words), more);
    const scores = at.scored.slice(0, SCORES_SHOWN).map((item) => button("stand-row score", [el("span", "stand-course", item.title, el("i", "", item.course)), el("b", "stand-score", item.score)], () => openThing(item), "Open it on the Assignments page"));
    const stand = el("section", "home-stand", label("Where you stand"),
      ...at.stands.map((one) => el("div", "stand-row", el("span", "stand-course", one.course), el("b", "stand-score", one.score ? `${one.score}%` : ""), el("span", "stand-grade", one.grade))),
      at.stands.length ? el("p", "side-fine", `by each course's own sum${at.from ? ` \u00b7 from ${at.from}` : ""}${at.read ? ` ${due.at(at.read, now)}` : ""}`) : null,
      at.cant.length ? el("p", "side-fine", `${at.cant.join(" and ")} ${at.cant.length === 1 ? "doesn't" : "don't"} tell Noir your grade in a course.`) : null,
      scores.length ? label(at.stands.length ? "Latest scores" : "Scores so far") : null, ...scores,
      at.scored.length > SCORES_SHOWN ? el("p", "side-fine", `and ${at.scored.length - SCORES_SHOWN} more, each beside its assignment`) : null,
      !at.stands.length && !scores.length && !at.cant.length ? el("p", "side-fine", "No grade has been read yet.") : null);
    return el("aside", "home-side", news.length ? el("section", "home-news", label("New since yesterday"), ...news) : null, stand);
  }

  function dueCount() {
    // On Operations: how much is to do in the next seven days, and the way to the list.
    ensure();
    const all = sorted();
    if (!all) return null;
    return button(`count link${all.overdue.length ? " asking" : ""}`, [icon("due", 12), `${all.todo} due`], () => app().go("home"), `To do in the next ${due.WEEK_DAYS} days, with what is overdue. The list is on Home.`);
  }

  return { page, duePanel, week, dueCount, homeSide, standing, noirWord, heard: take, told: () => told, courseOf, tick, tickable, sortAs, whereOf, placeName, gradeTag, check, reading: () => reading };
})();
