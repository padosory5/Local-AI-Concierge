"use strict";

// A course's lectures, from a connected place that keeps them. The app's side finds each course's own folder there on
// the user's one yes, and reads the captions of this term's lectures as they come (concierge/connections, `find` and
// `gather`). Here they are listed on the course's own page, with notes made of one only when the user presses; what was
// put up since yesterday is told on Home; and where several folders fit a course equally well, the user says which.
//
// This page knows no place by name and reads no lecture: what each place is called, and whether it hands lectures over
// at all, is the app's side's word.
window.noir = window.noir || {};
window.noir.lectures = (() => {
  const store = window.noir.store;
  const due = window.noir.due;
  const { el, button, icon, toast, dialog, confirm } = window.noir.kit;
  const app = () => window.noir.app;
  const api = () => store.api();
  const places = () => window.noir.connections;
  const courses = () => window.noir.courses;

  const SHOWN = 5;  // the newest lectures shown; the earlier ones are one line that opens
  const NEWS_SHOWN = 4;  // the new lectures named on Home; the rest are a count
  const kept = {};  // what the app's side lists for each course, by its name: { mark, told }
  const whole = {};  // whether a course's earlier lectures are shown
  let making = "";  // the lecture whose notes are being started: one press, one start

  const count = (n, one, many) => `${n} ${n === 1 ? one : many}`;
  const joined = (all) => (all.length < 3 ? all.join(" and ") : `${all.slice(0, -1).join(", ")} and ${all[all.length - 1]}`);
  const same = (one, other) => store.courseKey(one) === store.courseKey(other);

  const givers = (told) => (told.connections || []).filter((one) => one.state.connected && one.state.gives && one.gives && one.gives.grouped);
  const known = (one) => one.count + one.none + one.left;  // every lecture known of a course: with its words here, with none yet, and still to fetch
  const followOf = (place, course) => (place.state.follows || []).find((one) => same(one.course, course)) || null;
  const lookedOf = (place, course) => (place.state.looked || []).find((one) => same(one.course, course)) || null;

  // ------------------------------------------------------------ into the course's Space

  function settle(told) {
    // The folder a course's lectures are kept in joins that course's Space, once, and the agent that reads documents
    // there may read it: what the user's yes said it would do. Once: taken out of the Space, it is not put back.
    // A Space made later gets it then, whether the app's side found the course's folder or the user chose it.
    if (!store.isReady() || !told) return;
    for (const place of givers(told)) {
      for (const one of place.state.follows || []) {
        if (!one.folder) continue;
        const space = store.all("spaces").find((each) => each.course && same(each.course.name, one.course));
        if (!space || (space.fed || []).includes(place.key)) continue;
        store.quietly(() => { give(space, place, one.course, one.folder); });
      }
    }
  }

  const readerOf = (space) => (store.askers(space.id)[0] ? store.askers(space.id)[0].agent : store.members(space.id).find((one) => one.capabilities.includes("documents")) || null);

  function give(space, place, course, folder) {
    const held = store.resourcesIn(space.id).find((one) => one.kind === "folder" && one.where === folder)
      || store.createResource({ space: space.id, name: `Lectures \u00b7 ${place.name}`, kind: "folder", where: folder, from: { key: place.key, course } });
    const reader = readerOf(space);
    if (reader && !store.access(space.id, reader.id).some((one) => one.id === held.id)) store.grant(held.id, reader.id);
    if (!(space.fed || []).includes(place.key)) store.updateSpace(space.id, { fed: [...(space.fed || []), place.key] });
  }

  // ------------------------------------------------------------ the user's say

  async function look(place, course) {
    const done = await api().gather_course(place.key, course);
    if (done && done.connections) places().heard(done);
  }

  async function stop(place, course) {
    if (!(await confirm({ title: `Stop reading ${course}'s lectures?`, text: `Noir stops looking in ${place.name} for this course. The captions already fetched stay in the Space.`, yes: "Stop" }))) return;
    const done = await api().unfollow_course(place.key, course);
    if (done && done.listing) places().heard(done.listing);
  }

  async function find(place, on) {
    // The one yes for every course, or the end of it.
    if (!on && !(await confirm({ title: `Stop reading lectures from ${place.name}?`, text: `Noir stops finding your courses' folders there and looks for no new lecture. The captions already fetched stay in each course's Space, and ${place.name} stays connected.`, yes: "Stop" }))) return;
    const done = await api().find_lectures(place.key, on);
    if (!done || !done.ok) return toast((done && done.why) || "That didn't work.");
    places().heard(done.listing);
    if (on) toast("Noir is looking for each course's folder. It can take a few minutes.");
  }

  async function choose(place, space, course) {
    // Which of the place's folders are this course's: the ones named for it first. Asked of the place only now.
    const got = await api().place_groups(place.key, course);
    if (!got || !got.ok) return toast((got && got.why) || `${place.name} didn't answer.`);
    const groups = got.groups || [];
    if (!groups.length) return toast(`${place.name} lists nothing to choose from yet.`);
    const key = store.courseKey(course);
    // Ticked to begin with: only a folder named for the course, as whole words ("BIO 201 Fall 2026", "bio201 (last year)").
    // By any letters shared, "BIO 20" ticked "BIO 205 Genetics" and "BIO 201" ticked "BIO 201L Lab section", and one press
    // then fetched another course's lectures into this one's folder. And where the app's side could not tell which of several
    // is the course's, none: that is what is being asked.
    const unsure = ((lookedOf(place, course) || {}).choices || []).length > 1;
    const named = (name) => {
      const raw = String(name || "").split(/\s+/).filter(Boolean);
      const bare = raw.map((word) => word.replace(/^[^\p{L}\p{N}]+|[^\p{L}\p{N}]+$/gu, ""));
      for (let start = 0; start < raw.length; start += 1) {
        for (let end = start + 1; end <= raw.length; end += 1) {
          if ([raw, bare].some((words) => store.courseKey(words.slice(start, end).filter(Boolean).join(" ")) === key)) return true;
        }
      }
      return false;
    };
    const picked = new Map(groups.map((group) => [group.id, !unsure && Boolean(key) && named(group.name)]));
    const rows = el("div", "course-rows", ...groups.map((group) => {
      const tick = el("input", "");
      Object.assign(tick, { type: "checkbox", checked: picked.get(group.id) });
      tick.addEventListener("change", () => { picked.set(group.id, tick.checked); });
      return el("div", "course-row", el("label", "course-name", tick, el("span", "", group.name)), el("span", "course-folder", group.count ? `${count(group.count, "lecture", "lectures")} you've watched` : ""));
    }));
    const reader = space ? readerOf(space) : null;
    const runs = reader ? store.runsOn(reader) : null;
    const who = !space ? `${course} has no Space yet. Once it has one, its lectures go there.`
      : !reader ? "Nobody in this Space reads folders yet, so nothing can be asked about them until an agent that reads documents is added."
        : `${reader.name} may read them in ${space.name}, and nowhere else.${runs.plan ? ` ${reader.name} runs on ${runs.label || runs.name}: what it reads for an answer goes to ${runs.company || "that company"}.` : " It runs on this computer."}`;
    dialog({ title: `${course}'s lectures, from ${place.name}`, wide: true,
      body: [el("p", "", `Tick each ${place.gives.grouped} that is ${course}'s.`), rows, el("p", "part-quiet", place.gives.follows), el("p", "part-quiet", who)],
      actions: [{ label: "Cancel" }, { label: "Read them", kind: "primary", async run() {
        const picks = groups.filter((group) => picked.get(group.id)).map((group) => ({ id: group.id, name: group.name }));
        if (!picks.length) { toast("Tick at least one."); return false; }
        const done = await api().follow_course(place.key, course, picks);
        if (!done || !done.ok) { toast((done && done.why) || "That couldn't be started."); return false; }
        // The folder Noir keeps them in becomes a folder of this Space, once, and only the agent that reads documents here is given it.
        if (space && done.folder) store.quietly(() => give(space, place, course, done.folder));
        if (done.listing) places().heard(done.listing);
        toast(`Noir is fetching ${course}'s lectures. It can take a few minutes.`);
      } }] });
  }

  // ------------------------------------------------------------ notes of one lecture

  async function makeNotes(place, course, one) {
    // Notes are made on the user's press and never by themselves: a task like any other, started from the skill that is for
    // lectures (the user's own before the app's), given to an agent of the course's Space that works on text, with the
    // lecture's own file. It is read whole, a part at a time, and put up for review.
    if (making) return;
    making = one.id;
    app().render();
    try {
      const listed = await api().skills();
      const all = (listed && listed.skills) || [];
      const skill = all.find((each) => each.starts === "lecture" && !each.shipped) || all.find((each) => each.starts === "lecture");
      if (!skill) return toast("There is no skill for making notes of a lecture. Set one on the Skills page.");
      let space = store.spaceFor(course.of, course.name);
      const busy = (each) => each.paused || store.runsBy(each.id).some((run) => !run.ended);
      const writers = (where) => store.members(where.id).filter((each) => each.capabilities.includes("text"));
      const who = space ? writers(space).find((each) => !busy(each)) || writers(space)[0] : courses().crew().writer;
      if (!who) return toast(space ? `Nobody in ${space.name} works on text yet. Add an agent that does.` : "There is no agent that works on text yet. Make one on the Agents page.");
      const runs = store.runsOn(who);
      if (runs.plan && !(await confirm({ title: `Make notes of ${one.name}?`, text: `${who.name} runs on ${runs.label || runs.name}: the lecture's captions, and what to make of them, are sent to ${runs.company || "that company"}, and the notes come back.`, yes: "Make notes" }))) return;
      const got = await api().lecture_material(place.key, course.name, one.id);
      if (!got || !got.ok) return toast((got && got.why) || "That lecture couldn't be read.");
      const made = !space;
      if (made) space = courses().make({ source: course.of, name: course.name }, "");
      const done = await store.notes(space.id, { key: place.key, id: one.id, name: one.name, course: course.name }, got, skill, who.id);
      if (!done.ok) return toast(done.why || "The notes couldn't be started.");
      toast(`${who.name} is making notes of ${one.name}.${made ? ` They go in ${space.name}, a Space made for this course.` : ""}`);
    } finally { making = ""; app().render(); }
  }

  function act(place, course, one, busy, past) {
    // What can be done about one lecture, or why nothing can yet.
    if (one.state === "none") { const says = el("span", "lec-says", "No captions yet"); says.title = one.why || ""; return says; }
    if (one.state !== "read") return el("span", "lec-says", busy ? "Fetching\u2026" : "Not fetched yet");
    const task = store.notesOf(place.key, one.id);
    const run = task && store.runOf(task.id);
    if (run) return button("btn-link lec-says", run.state === "asking" ? "Needs your yes" : "Making notes\u2026", () => { window.noir.ops.show(run.id); app().go("operations"); }, "See it in Workflow");
    const version = task && (store.inReview(task.id) || store.artifactsOf(task.id)[0]);
    if (version) return button(`btn small${version.state === "review" ? " ready" : ""}`, version.state === "incomplete" ? "Read what it got" : "Read the notes", () => app().review(task.id, version.id), version.state === "review" ? "Ready for you to read" : "Open them");
    if (past || window.noir.rules.off(course.name)) return null;
    const make = button("btn small", making === one.id ? "Starting\u2026" : "Make notes", () => makeNotes(place, course, one), task ? "The last try didn't finish. Start again" : "Turn this lecture into study notes. Nothing is made until you press");
    make.disabled = Boolean(making);
    return make;
  }

  // ------------------------------------------------------------ the course's page

  function dayWords(at, now) {
    // The day a lecture was, on this computer's clock: today, yesterday, or its date. A day alone is that day.
    const when = /^\d{4}-\d{2}-\d{2}$/.test(at) ? new Date(`${at}T12:00:00`) : new Date(at);
    if (!at || Number.isNaN(when.getTime())) return "";
    const start = (day) => new Date(day.getFullYear(), day.getMonth(), day.getDate()).getTime();
    const today = new Date(now), gone = Math.round((start(today) - start(when)) / 86400000);
    if (gone === 0) return "Today";
    if (gone === 1) return "Yesterday";
    return when.toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short", ...(when.getFullYear() === today.getFullYear() ? {} : { year: "numeric" }) }).replace(",", "");
  }

  function listed(place, course, follow) {
    // The course's lectures as the app's side has them, asked for again whenever that place's line for the course changed.
    const key = store.courseKey(course.name);
    const mark = JSON.stringify([place.key, follow.count, follow.none, follow.left, follow.checked, follow.busy, follow.groups]);
    const at = `${place.key}:${key}`;
    if (!kept[at] || kept[at].mark !== mark) {
      kept[at] = { mark, told: kept[at] ? kept[at].told : null };
      Promise.resolve(api().course_lectures(course.name)).then((got) => {
        if (!kept[at] || kept[at].mark !== mark) return;
        kept[at].told = (((got && got.places) || []).find((one) => one.key === place.key) || { items: [] }).items;
        app().render();
      }).catch(() => {});
    }
    return kept[at].told;
  }

  function ways(place, course, space) {
    // A course this place has nothing for yet: why, and what the user can do about it.
    const state = place.state, looked = lookedOf(place, course.name);
    const pick = (label) => button("btn small", label, () => choose(place, space, course.name), "Choose which of its folders are this course's");
    if (!state.finds) {
      return place.gives.find && state.finds === false
        ? [el("div", "cw-offer", el("p", "part-quiet", place.gives.finds), el("span", "row-actions", button("btn small", place.gives.find, () => find(place, true)), pick("Only this course")))]
        : [el("div", "lec-top", el("p", "part-quiet", `Noir isn't reading ${course.name}'s lectures from ${place.name}.`), pick(`Read them from ${place.name}`))];
    }
    if (state.finding && !looked) return [el("p", "part-quiet", `Looking for ${course.name}'s folder at ${place.name}\u2026`)];
    if (looked && looked.choices.length) {
      return [el("div", "lec-top", el("p", "part-quiet", looked.choices.length > 1 ? `${place.name} has ${looked.choices.length} folders that could be ${course.name}'s: ${joined(looked.choices)}. Which is it?`
        : `${place.name} has a folder that could be ${course.name}'s: ${looked.choices[0]}. Is it?`), pick("Choose"))];
    }
    if (looked) return [el("div", "lec-top", el("p", "part-quiet", `${place.name} has no folder named for ${course.name} with its term's lectures yet. Noir looks again each time it checks.`), pick("Choose a folder"))];
    return [el("div", "lec-top", el("p", "part-quiet", state.error || state.find_error || `Noir isn't reading ${course.name}'s lectures from ${place.name}.`), pick(`Read them from ${place.name}`))];
  }

  function missing(told, read) {
    // A place that keeps lectures, not connected, that this course's own menu or materials lead to: the way to connect it.
    if (!read) return null;
    return (told.connections || []).find((one) => !one.state.connected && one.gives && one.gives.grouped
      && ((read.menu || []).some((line) => line.place && line.place.key === one.key) || (read.links || []).some((line) => String(line.host || "").split(".").includes(one.key)))) || null;
  }

  function section(course, told, now, read = null, past = false) {
    // The "Lectures" part of a course's page: every lecture of the term with its day, how long it is, and notes on a press.
    const space = store.spaceFor(course.of, course.name);
    const parts = givers(told).map((place) => {
      const follow = followOf(place, course.name);
      if (!follow) return past ? [] : ways(place, course, space);
      const all = listed(place, course, follow);
      const again = button("icon-btn", icon("refresh", 14), () => look(place, course.name), "Look for new lectures now");
      again.disabled = follow.busy;
      const fed = space && store.resourcesIn(space.id).some((one) => one.from && one.from.key === place.key);
      const total = all ? all.length : known(follow);
      const says = [`${count(total, "lecture", "lectures")} from ${place.name}${follow.partly ? ", only the ones you've watched: it won't list the whole folder" : ""}.`,
        !total ? "" : fed ? "Noir uses them when it answers your questions and writes your drafts." : space || past ? "" : `${course.name} has no Space yet: with one, Noir uses them when it answers your questions and writes your drafts.`,
        follow.busy ? "Fetching their captions now." : !follow.checked ? "Not looked yet." : total ? "" : `Looked ${due.at(follow.checked, now)}: nothing has been recorded there this term.`].filter(Boolean).join(" ");
      const open = Boolean(whole[`${place.key}:${course.name}`]);
      const rows = (all || []).slice(0, open ? undefined : SHOWN).map((one) => el("div", "lec", el("span", "lec-when", dayWords(one.at, now)), el("span", "lec-what", one.name), el("span", "lec-long", one.minutes ? `${one.minutes} min` : ""),
        el("span", "lec-do", act(place, course, one, follow.busy, past))));
      for (const [at, row] of rows.entries()) row.title = all[at].name;
      const rest = (all || []).length - SHOWN;
      const more = rest > 0 ? button("cw-fold lec-more", [icon(open ? "down" : "right", 12), el("span", "cw-group-name", count(rest, "earlier lecture", "earlier lectures"))], () => { whole[`${place.key}:${course.name}`] = !open; app().render(); }, open ? "Fold them away" : "Show them") : null;
      if (more) more.setAttribute("aria-expanded", String(open));
      return [el("div", "lec-top", el("p", "part-quiet", says, follow.error ? el("span", "bad", ` ${follow.error}`) : null),
        past ? null : el("span", "row-actions", !space && total ? button("btn small", "Make a Space for it", () => courses().sheet(course.name, course.of)) : null, again, button("btn small", "Stop reading them", () => stop(place, course.name), "Stop looking for this course's lectures. What was fetched stays."))), ...rows, more];
    });
    const absent = past ? null : missing(told, read);
    if (absent) parts.push([el("div", "lec-top", el("p", "part-quiet", `This course's recordings are at ${absent.name}, which isn't connected. Connect it once, and Noir finds each course's lectures by itself.`), button("btn small", `Connect ${absent.name}`, () => places().connect(absent)))]);
    return parts.flat().filter(Boolean);
  }

  function line(space, course, told) {
    // On one assignment's own tab: one line for each place, and the way to the lectures themselves on the course's page.
    const from = givers(told);
    if (!from.length) return [];
    const now = Date.now();
    return [el("div", "cw-head", "What the course has covered"), ...from.flatMap((place) => {
      const follow = followOf(place, course.name);
      if (!follow) return ways(place, course, space);
      const had = [count(known(follow), "lecture", "lectures"), follow.none ? `${follow.none} with no captions yet` : "", follow.left ? `${follow.left} still to fetch` : "", follow.partly ? "only the ones you've watched" : ""].filter(Boolean).join(" \u00b7 ");
      const state = follow.busy ? "Fetching now" : follow.checked ? `Looked ${due.at(follow.checked, now)}` : "Not looked yet";
      return [el("div", "cw-lectures", el("span", "", `${place.name}: ${had}. ${state}.`, follow.error ? el("span", "bad", ` ${follow.error}`) : null),
        el("span", "row-actions", button("btn small", "See the lectures", () => window.noir.coursework.toCourse(course), "Every lecture of this course, on its own page")))];
    })];
  }

  // ------------------------------------------------------------ Home, and the place's own card

  function news(told, now) {
    // The lectures first seen since the start of yesterday, the newest first: whose they are, and whether Noir can read them yet.
    const since = new Date(now);
    since.setHours(0, 0, 0, 0);
    since.setDate(since.getDate() - 1);
    const fresh = givers(told).flatMap((place) => (place.state.follows || []).flatMap((one) => (one.fresh || []).filter((each) => Date.parse(each.seen) >= since.getTime()).map((each) => ({ ...each, course: one.course, place: place.name }))))
      .sort((a, b) => String(b.at).localeCompare(String(a.at)));
    const rows = fresh.slice(0, NEWS_SHOWN).map((one) => button("news-row", [el("span", "news-what", `${one.name} was recorded`), el("span", "news-sub", [one.course, one.place, one.words ? "" : "no captions yet", `seen ${due.seen(one.seen, now)}`].filter(Boolean).join(" \u00b7 "))],
      () => window.noir.coursework.toCourse({ name: one.course }), "Open the course's lectures"));
    return fresh.length > NEWS_SHOWN ? [...rows, el("p", "side-fine", `and ${count(fresh.length - NEWS_SHOWN, "more new lecture", "more new lectures")}`)] : rows;
  }

  // A place whose sign-in is over, while it is reading lectures: nothing new comes until the user signs in again.
  const waiting = (told) => givers(told).filter((one) => one.state.out && (one.state.finds || (one.state.follows || []).length));

  function card(place) {
    // On the Connections page: each course with the folder it was found in, the ones to choose for, and the one yes or its end.
    const state = place.state;
    if (state.finds === undefined || !place.gives || !place.gives.finds) return [];
    const now = Date.now();
    const spaceOf = (name) => store.all("spaces").find((each) => each.course && same(each.course.name, name)) || null;
    const lines = (state.follows || []).map((one) => el("div", "fact conn-list", el("span", "fact-label", one.course),
      el("span", "fact-value", [one.groups.join(", "), one.busy ? "fetching now" : count(known(one), "lecture", "lectures"), one.none ? `${one.none} with no captions yet` : "", one.checked ? `looked ${due.at(one.checked, now)}` : ""].filter(Boolean).join(" \u00b7 "), one.error ? el("span", "bad", ` ${one.error}`) : null),
      el("span", "row-actions", button("btn small", "See them", () => window.noir.coursework.toCourse({ name: one.course })))));
    if (!state.finds) return [...lines, el("div", "cw-offer", el("p", "part-quiet", place.gives.finds), button("btn small", place.gives.find, () => find(place, true)))];
    const open = (state.looked || []).map((one) => el("div", "fact conn-list", el("span", "fact-label", one.course),
      el("span", `fact-value${one.choices.length ? " need" : ""}`, one.choices.length ? `could be ${joined(one.choices)}` : "no folder named for it with its term's lectures yet"),
      state.out ? null : el("span", "row-actions", button("btn small", one.choices.length ? "Choose" : "Choose a folder", () => choose(place, spaceOf(one.course), one.course)))));
    const none = !lines.length && !open.length ? el("p", "part-quiet", state.finding ? "Looking for each course's folder\u2026" : "Noir doesn't know your courses yet. Connect the place your school lists them, and it finds each one's lectures here.") : null;
    // Signed out, the sign-in is the one thing to press; and with no course known there is nothing to look for.
    const again = !lines.length && !open.length ? null : button("btn small", state.finding ? "Looking\u2026" : "Look now", () => look(place, ""));
    if (again) again.disabled = Boolean(state.finding);
    return [el("p", "side-label", el("span", "", "Your courses' lectures")), ...lines, ...open, none, state.find_error && state.find_error !== state.error ? el("p", "part-quiet bad", state.find_error) : null,
      state.out ? null : el("div", "settings-actions", again, button("btn small", "Stop reading lectures", () => find(place, false)))].filter(Boolean);
  }

  return { here: (told) => givers(told).length > 0, section, line, news, card, settle, waiting, choose, SHOWN };
})();
