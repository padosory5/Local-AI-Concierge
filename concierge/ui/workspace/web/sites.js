"use strict";

// The websites courses keep outside their course site: which there are and the one yes to reading them (sheet), what was
// read there that no other place lists, to be looked at once before any of it is on a list (section), and how each site stands
// (uses, card). Which site is a course's, what is asked of one and what its pages say is the app's side's
// (concierge/connections/websites.py and course_sites.py): this page is told it with every listing, and names no site, place or
// course of its own.
window.noir = window.noir || {};
window.noir.sites = (() => {
  const store = window.noir.store;
  const due = window.noir.due;
  const { el, button, icon, dialog, confirm, input, toast, count } = window.noir.kit;
  const app = () => window.noir.app;
  const api = () => store.api();
  const places = () => window.noir.connections;
  const told = () => { const all = places().told(); return (all && all.sites) || null; };
  const names = (all) => (all.length < 3 ? all.join(" and ") : `${all.slice(0, -1).join(", ")} and ${all[all.length - 1]}`);
  const same = (one, other) => store.courseKey(one) === store.courseKey(other);

  const picked = {};  // of the things found on a site and not answered for yet, the ones the user took the tick off, by site

  async function act(what, more = {}) {
    // Everything here is one call: the app's side does it, and hands back how all of it stands then.
    const done = await api().course_sites(what, more);
    if (done && done.listing) places().heard(done.listing);
    if (done && !done.ok && done.why) toast(done.why);
    return done;
  }

  // The user's yes is to a site by name, and nothing is asked of one before it.
  const read = (keys, shown) => act("agree", { keys, shown });

  // A thing only its course's own website lists: no other place has a row for it.
  const alone = (item) => { const all = told(); return Boolean(all && item && item.source === all.place); };

  // ------------------------------------------------------------ the one yes

  function sheet() {
    const all = told();
    if (!all || !all.offered.length) return;
    const shown = all.offered;
    const boxes = new Map(shown.map((one) => [one.key, Object.assign(el("input", ""), { type: "checkbox", checked: true })]));
    const keys = shown.map((one) => one.key);
    const courses = [...new Set(shown.map((one) => one.course))];
    const line = (one, node, why) => el("label", `web-row${node ? "" : " off"}`, node || el("span", ""), el("b", "", one.course), el("span", "host", one.host), el("small", "", why));
    dialog({
      title: all.consent.title, wide: true, note: "You can turn any of them off on the course's page.",
      body: [el("p", "", `${["", "One", "Two", "Three", "Four", "Five"][courses.length] || courses.length} of your courses ${courses.length === 1 ? "keeps" : "keep"} work on a website of ${courses.length === 1 ? "its" : "their"} own. Noir can read those pages the way your browser opens them.`),
        el("div", "web-list", ...shown.map((one) => line(one, boxes.get(one.key), one.how))),
        ...(all.shut.length ? [el("p", "web-head", "These want a sign-in of their own, or keep programs out, so Noir leaves them to you:"), el("div", "web-list", ...all.shut.map((one) => line(one, null, one.what)))] : []),
        el("div", "web-facts", ...all.consent.told.map(([label, text]) => el("p", "", el("b", "", `${label} `), text)))],
      actions: [{ label: "Not now", run: () => { read([], keys); } }, { label: all.consent.go, kind: "primary", async run() {
        const yes = keys.filter((key) => boxes.get(key).checked);
        if (!yes.length) { toast("Tick at least one website, or press Not now."); return false; }
        const done = await read(yes, keys);
        if (done && done.ok) toast(`Noir is reading ${yes.length === 1 ? "it" : "them"} now. What it finds shows on the course's page.`);
        return undefined;
      } }],
    });
  }

  function offer() {
    // On Home, until it is answered: that some courses keep work on a website of their own, and the way to say which Noir may read.
    const all = told();
    const fresh = all ? all.offered.filter((one) => !one.later) : [];
    if (!fresh.length) return null;
    const courses = [...new Set(fresh.map((one) => one.course))];
    return el("div", "cw-offer", el("p", "part-quiet", `${names(courses)} ${courses.length === 1 ? "keeps work on a website of its own" : "keep work on websites of their own"}, which Noir hasn't read.`),
      button("btn small", "Choose what Noir may read", sheet, "Which websites, and what is read there, is said first; nothing is asked of any until you agree"));
  }

  // ------------------------------------------------------------ what was found, looked at once

  const waiting = () => { const all = told(); return all ? all.sites.filter((one) => !one.dates && one.things.length) : []; };
  const day = (when) => due.dated({ due: when, day: true });

  function needs() {
    return waiting().map((one) => el("div", "row attention need", el("span", "need-dot"), el("div", "row-two",
      el("span", "row-words", `${one.course}: look over what its website lists`),
      el("span", "row-why", `${count(one.things.length, "thing", "things")} ${places().placeName(one.of) || "your course site"} doesn't list. Check them once, and they go on your list.`)),
      button("btn small primary", "Look", () => window.noir.coursework.toCourse({ name: one.course, of: one.of }))));
  }

  function differs(site) {
    // One thing the course site and the website give two days: the course site's stands until the user says otherwise.
    return site.differs.map((one) => el("div", "web-differs", el("span", "", el("b", "", one.title), ` is due ${day(one.own)} on ${one.place} and ${day(one.due)} on the website. Noir shows ${one.used ? day(one.due) : day(one.own)}.`),
      button("btn small", `Use ${day(one.used ? one.own : one.due)}`, () => act("date", { id: one.id, use: !one.used }))));
  }

  function found(site) {
    const off = picked[site.key] || (picked[site.key] = new Set());
    const other = places().placeName(site.of) || "Your course site";
    const rows = site.things.map((one) => {
      const box = Object.assign(el("input", ""), { type: "checkbox", checked: !off.has(one.id) });
      box.addEventListener("change", () => { if (box.checked) off.delete(one.id); else off.add(one.id); });
      return el("label", "web-find", box, el("b", "", one.title), el("span", "when", day(one.due)), el("q", "", one.line));
    });
    return el("div", "web-found", el("p", "", el("b", "", `${count(site.things.length, "thing", "things")} ${other} doesn't list.`), ` Noir read ${site.things.length === 1 ? "it" : "them"} off ${site.host}. Check ${site.things.length === 1 ? "it" : "them"} once, since a page can be read wrong. There may be more that Noir couldn't read.`),
      el("div", "", ...rows, ...differs(site)),
      el("div", "web-acts", el("small", "", "After this, new ones go on your list by themselves and say New."), button("btn small", "Not these", () => act("dates", { key: site.key })),
        button("btn small primary", site.things.length === 1 ? "Add it" : "Add them", () => act("dates", { key: site.key, ids: site.things.map((one) => one.id).filter((id) => !off.has(id)) }))));
  }

  function section(course) {
    // On a course's page: what its website lists that nothing else does, until it is answered for; and after that, only the days the two give differently.
    const all = told();
    const mine = all ? all.sites.filter((one) => same(one.course, course.name)) : [];
    const other = mine.length ? places().placeName(mine[0].of) || "your course site" : "";
    const open = mine.filter((one) => !one.dates && one.things.length);
    if (open.length) return [el("div", "cw-head", `On its website, not on ${other}`), ...open.map(found)];
    // Once they went by the website's day, that is said on the thing itself and nothing is left to settle here.
    const apart = mine.map((one) => ({ ...one, differs: one.differs.filter((each) => !each.used) })).filter((one) => one.dates !== "no" && one.differs.length);
    return apart.length ? [el("div", "cw-head", "Two dates for one thing"), ...apart.flatMap(differs)] : [];
  }

  // ------------------------------------------------------------ how each site stands

  function stands(site) {
    if (site.busy) return "being read now";
    if (!site.state) return "waiting its turn to be read";
    if (site.state !== "read") return site.says;
    const dates = site.stale ? "its dates look like another term's, so none is used" : site.dates === "yes" ? `${count(site.listed, "thing", "things")} of it on your lists` : site.dates === "no" ? "its dates aren't on your lists" : "";
    return [`read ${due.at(site.checked, Date.now())}`, count(site.pages, "page", "pages"), dates].filter(Boolean).join(", ");
  }

  async function stop(site) {
    if (await confirm({ title: `Stop reading ${site.host}?`, text: `What Noir read there goes, and what only it listed for ${site.course} leaves your lists. A PDF Noir fetched there stays on this computer, since your work may use it. Nothing changes at the website.`, yes: "Stop reading it", danger: true })) await act("stop", { key: site.key });
  }

  function row(site) {
    const again = button("btn small", "Read it now", () => act("read", { key: site.key }));
    again.disabled = site.busy;
    return el("div", "cw-file web-site", icon("note", 14), el("span", "cw-file-name", site.host), el("span", `block-meta${site.state && site.state !== "read" && !site.busy ? " need" : ""}`, stands(site)),
      el("span", "web-do", site.state === "moved" ? button("btn small", `Read ${site.to}`, () => act("follow", { key: site.key })) : again,
        site.dates === "no" && site.state === "read" ? button("btn small", "Show its dates", () => act("again", { key: site.key })) : null,
        button("btn small", "Open", () => api().open_link(site.url), "Open it in your browser"), button("btn small", "Stop reading it", () => stop(site))));
  }

  function offered(one) {
    return el("div", "cw-file web-site", icon("note", 14), el("span", "cw-file-name", one.host), el("span", "block-meta", `${one.how}; Noir hasn't read it`),
      el("span", "web-do", button("btn small", "Let Noir read it", () => read([one.key], []), "Its public pages, plainly asked for, about once a day"), button("btn small", "Open", () => api().open_link(one.url), "Open it in your browser")));
  }

  function add(course) {
    // A website the course site doesn't lead to: the user types its address, which is their yes to it.
    const box = input("", "https://");
    dialog({ title: `The website of ${course.name}`, body: [el("p", "part-quiet", "The address of the course's own page, as your browser shows it. Noir reads only what it shows anyone: no name and no sign-in goes with it."), box],
      actions: [{ label: "Cancel" }, { label: "Read it", kind: "primary", async run() { const done = await act("add", { course: course.name, link: box.value }); return Boolean(done && done.ok); } }] });
  }

  function uses(course, over = false) {
    // Among what a course uses: its own websites, the ones that could be read, and the ones left to the user. Of a course that is
    // over no address is asked for: nothing on it is still to come.
    const all = told();
    if (!all || !store.inApp() || !api().course_sites) return { rows: [], hosts: new Set() };
    const mine = all.sites.filter((one) => same(one.course, course.name)), more = all.offered.filter((one) => same(one.course, course.name)), shut = all.shut.filter((one) => same(one.course, course.name));
    const rows = [...mine.map(row), ...more.map(offered),
      ...shut.map((one) => el("div", "cw-file web-site", icon("note", 14), el("span", "cw-file-name", one.host), el("span", "block-meta", `${one.what}: it wants a sign-in of its own, so Noir leaves it to you`),
        el("span", "web-do", button("btn small", "Open", () => api().open_link(`https://${one.host}/`), "Open it in your browser")))),
      mine.length || more.length || over ? null : el("p", "part-quiet", "Does it have a website of its own? ", button("btn-link", "Add its address", () => add(course)))];
    return { rows: rows.filter(Boolean), hosts: new Set([...mine, ...more, ...shut].map((one) => one.host)) };
  }

  function card() {
    // On the Connections page: every website Noir reads, and the one press that ends all of it.
    const all = told();
    if (!all || (!all.sites.length && !all.offered.length)) return null;
    const on = all.sites.length > 0;
    return el("div", "panel settings conn", el("div", "panel-head", el("h2", "", "Course websites"), el("span", `status ${on ? "go" : "off"}`, on ? `Reading ${all.sites.length}` : "None read")),
      el("p", "part-quiet", "The websites your courses keep outside your course site: their schedules, problem sets and syllabuses. Only what each shows anyone, about once a day."),
      ...all.sites.map((site) => el("div", "web-of", el("b", "", site.course), row(site))), ...all.offered.map((one) => el("div", "web-of", el("b", "", one.course), offered(one))),
      on ? el("div", "settings-actions", button("btn danger-quiet", "Stop reading them all", async () => {
        if (await confirm({ title: "Stop reading your courses' websites?", text: "What Noir read there goes, and what only they listed leaves your lists. PDFs Noir fetched there stay on this computer, since your work may use them. Nothing changes at any website.", yes: "Stop reading them", danger: true })) places().heard(await api().disconnect(all.place));
      })) : null);
  }

  // ------------------------------------------------------------ on one thing

  function news(now) {
    // A date a course's website changed since yesterday, for a thing only it lists.
    const all = places().told();
    const since = (item) => due.isNew({ ...item, first: item.moved }, now);
    return (all ? all.due.items : []).filter((item) => alone(item) && item.moved && item.was && since(item)).map((item) => button("news-row", [el("span", "news-what", `${item.title} moved to ${due.dated(item)}`),
      el("span", "news-sub", `${item.course} · its website said ${day(item.was)} before`)], () => { window.noir.coursework.open(item.id); app().go("coursework"); }, "Open it on the Assignments page"));
  }

  function dates(item) {
    // On the open thing: the page's own words, where only a website lists it, since they are read by code and can be read wrong; and where its
    // course's website gives another day than its own place, which of the two this row goes by.
    if (alone(item)) return item.unsure ? el("p", "part-quiet", `Its course's website still names it, but Noir can't tell its day from there any more. It said ${due.dated(item)} before: check there.`)
      : item.said ? el("p", "part-quiet", `The page says: “${item.said}”`) : null;
    if (item.site_dated) return el("p", "part-quiet", `${places().placeName(item.source)} gives it no date. Its course's website says: “${item.said}”`);
    if (!item.site_due) return null;
    const other = places().placeName(item.source);
    return item.own_due ? el("p", "part-quiet", `This goes by the course's website. ${other} says ${due.dated(item.own_due)}. `, button("btn-link", `Use ${other}'s`, () => act("date", { id: item.id, use: false })))
      : el("p", "part-quiet", `Its course's website says ${due.dated(item.site_due)}. `, button("btn-link", "Use that one", () => act("date", { id: item.id, use: true })));
  }

  function beside(asks) {
    // Where what a thing asks is on its course's own website and isn't here: why, and the way on.
    const at = asks && asks.at_site;
    if (!at) return null;
    if (at.state === "offered") return el("div", "cw-offer", el("p", "part-quiet", `Its instructions lead to ${at.host}, a website Noir hasn't been allowed to read.`), button("btn small", "Let Noir read it", () => read([at.key], []), "Its public pages, plainly asked for, about once a day"));
    return el("p", "part-quiet", at.state === "failed" ? `Its instructions lead to a page at ${at.host} that Noir couldn't read. It will try again.` : `Its instructions lead to a page at ${at.host} that Noir hasn't read yet.`);
  }

  function from(item, read) {
    // Where the questions shown are from, when that is the course's own website.
    return read && read.brings && read.at_url ? el("p", "part-quiet web-from", alone(item) ? `From ${read.at_host}${read.read ? `, read ${due.at(read.read, Date.now())}` : ""}. ` : `${read.place} only leads to ${read.found ? "these questions" : "this"}: ${read.found ? "they are" : "it is"} from ${read.at_host}, the course's own website. `,
      button("btn-link", "Open that page", () => api().open_link(read.at_url), "Open it in your browser")) : null;
  }

  return { told, sheet, offer, needs, section, uses, card, news, dates, beside, from, alone };
})();
