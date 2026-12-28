"use strict";

// Plays courses' own websites on the page, for tests/test_workspace_sites.py: Home's line and the one yes, what was found and is looked at once, how each
// site stands, a thing only a website lists, and an assignment whose questions are there. The stand-ins (the kit, the document, the app's side) are
// workspace_rules.js's own, up to where its plays begin; every listing here was made by the real Connections, one for each stage (PLAY.stages).
const fs = require("fs");
const path = require("path");
const shared = fs.readFileSync(path.join(__dirname, "workspace_rules.js"), "utf8").split("const hear = ")[0].replace('"use strict";', "").replace("vm.createContext({ window,", "vm.createContext({ Date, window,");  // the page goes by the stopped clock too
if (!shared.includes("createContext({ Date,")) throw new Error("the page's clock isn't stopped");
const { words, find, has, buttons, copy, open, PLAY } = new Function("require", "process", "__dirname", `${shared}\nreturn { words, find, has, buttons, copy, open, PLAY };`)(require, process, __dirname);

async function stage(name, more = {}) {
  // The window at one stage of the made-up student's websites. `calls`: what the page asked of the app's side; `then`: the stage its next call leads to.
  const w = await open({ listing: PLAY.stages[name].listing, now: null, ...more });
  w.calls = [];
  w.then = null;
  w.links = [];
  Object.assign(w.store.api(), {
    course_sites: async (what, told) => { w.calls.push([what, copy(told || null)]); return w.no ? { ok: false, why: w.no } : { ok: true, listing: PLAY.stages[w.then || name].listing }; },
    course_whole: async (sources, course) => copy(PLAY.stages[w.then || name].sheets[course] || { ok: false, why: "" }),
    thing_asks: async (told) => copy(PLAY.asks[told.ids[0]] || { ok: false, why: "" }), open_link: async (link) => { w.links.push(link); return true; },
    disconnect: async (key) => { w.calls.push(["disconnect", key]); return PLAY.stages.before.listing; },
  });
  for (const one of w.noir.courses.missing()) w.noir.courses.make(one, "");
  await w.settle();
  w.go = async (route) => { w.noir.app.go(route); await w.settle(); };
  w.course = async (course) => { w.noir.coursework.toCourse({ name: course, of: "canvas" }); await w.settle(); await w.settle(); };
  w.thing_ = async (title) => { const item = w.noir.connections.told().due.items.find((one) => one.title === title); w.noir.app.noticed(item.id); await w.settle(); await w.settle(); return item; };
  w.hit = async (label, within = w.content(), nth = 0) => { const one = buttons(within).filter((each) => words(each) === label)[nth]; if (!one) throw new Error(`no "${label}": ${buttons(within).map(words)}`); await one.run({ stopPropagation() {}, target: one }); await w.settle(); };
  w.all = (name_) => find(w.content(), has(name_)).map(words);
  return w;
}

const said = (w) => ({ say: w.all("h-say")[0], week: w.all("h-week")[0], needs: find(find(w.content(), has("needs")), has("need")).map(words), offers: w.all("cw-offer"), news: w.all("news-row"), rows: Object.fromEntries(find(w.content(), has("due-row")).map((one) => [words(find(one, has("due-title"))[0].kids[0]), w ? find(one, has("due-tag")).map(words) : []])) });

async function main() {
  const out = {};
  {
    const w = await stage("before");
    await w.go(`space/${w.store.spaceFor("canvas", "CIVE 310").id}`);
    out.space = { due: w.all("due-row").length, offers: w.all("cw-offer") };  // a course's own panel offers nothing of other courses
    await w.go("home");
    out.before = said(w);
    await w.hit("Choose what Noir may read");
    const sheet = w.rec.dialogs[0].spec;
    out.sheet = { title: sheet.title, words: words(sheet.body), rows: find(sheet.body, has("web-row")).map(words), actions: sheet.actions.map((one) => one.label), ticked: find(sheet.body, (one) => one.type === "checkbox").map((one) => one.checked) };
    const boxes = find(sheet.body, (one) => one.type === "checkbox");
    boxes.forEach((one) => { one.checked = false; });
    out.none = { closed: await sheet.actions[1].run(), calls: w.calls.length, toast: w.rec.toasts[w.rec.toasts.length - 1] };
    boxes[0].checked = true;
    w.then = "read";
    out.yes = { closed: await sheet.actions[1].run(), calls: copy(w.calls) };
    await w.settle();
    out.afterYes = said(w);
    await w.hit("Look");
    await w.settle();
    out.looked = { route: w.noir.app.route(), head: w.all("cw-head")[0], found: w.all("web-find") };
  }
  {
    const w = await stage("before");
    await w.go("home");
    await w.hit("Choose what Noir may read");
    await w.rec.dialogs[0].spec.actions[0].run();
    out.notNow = copy(w.calls);
  }
  {
    const w = await stage("later");
    await w.go("home");
    out.later = said(w).offers;
    await w.course("CIVE 310");
    out.laterUses = w.all("web-site");
    await w.hit("Let Noir read it");
    out.laterYes = copy(w.calls);
    await w.course("URBS 205");
    out.shut = w.all("web-site");
    out.named = find(w.content(), has("cw-file")).map(words).map((one) => (one.match(/www\.webassign\.net|piazza\.com/) || [])[0]).filter(Boolean);  // each site it uses, once
    await w.course("ENGL 110");
    out.bare = w.all("part-quiet").filter((one) => /website of its own/.test(one));
    await w.hit("Add its address");
    const sheet = w.rec.dialogs[w.rec.dialogs.length - 1].spec;
    find(sheet.body, (one) => one.tag === "input")[0].value = "essays.college.example";
    w.no = "That isn't a web address Noir can read.";
    out.added = { closed: await sheet.actions[1].run(), call: w.calls[w.calls.length - 1], toast: w.rec.toasts[w.rec.toasts.length - 1] };
  }
  {
    // The same course once it is over: nothing on a website of its is still to come, so none is asked for.
    PLAY.stages.ended = copy(PLAY.stages.later); PLAY.stages.ended.sheets["ENGL 110"].over = true;
    const w = await stage("ended");
    await w.course("ENGL 110");
    out.ended = { asked: w.all("part-quiet").filter((one) => /website of its own/.test(one)).length, title: words(find(w.content(), (one) => one.tag === "h2")[0]) };
  }
  {
    const w = await stage("read");
    await w.course("MATH 240");
    out.found = { heads: w.all("cw-head"), said: find(w.content(), has("web-found")).map((one) => words(one.kids[0])), rows: w.all("web-find"), differs: w.all("web-differs"), sites: w.all("web-site"), syllabus: w.all("cw-syllabus").map((one) => one.slice(0, 60)), parts: w.all("cw-gpart-name") };
    const box = find(w.content(), (one) => one.type === "checkbox")[1];
    box.checked = false;
    box.listeners.change();
    w.noir.app.render();
    out.kept = find(w.content(), (one) => one.type === "checkbox").map((one) => one.checked);  // a tick taken off stays off when the page is drawn again
    await w.hit("Add them");
    out.addThem = copy(w.calls);
    await w.hit("Use Sat 16 Jan");
    await w.hit("Not these");
    await w.hit("Read it now");
    w.rec.answers.push(false);
    await w.hit("Stop reading it");
    const before = w.calls.length;
    await w.hit("Stop reading it");
    out.calls = { rest: copy(w.calls.slice(1)), refused: before, asked: w.rec.confirms[w.rec.confirms.length - 1].title };
  }
  {
    const w = await stage("listed");
    await w.go("home");
    out.listed = said(w);
    await w.thing_("Problem set 3");
    out.own = { crumb: w.all("cw-crumb")[0], acts: buttons(find(w.content(), has("cw-acts"))[0]).map(words), tabs: w.all("cw-tab"), from: w.all("web-from"), questions: w.all("cw-qa").length, said: w.all("part-quiet").filter((one) => /The page says/.test(one)) };
    await w.hit("Open that page");
    out.ownLinks = copy(w.links);
    out.canDraft = Object.fromEntries(["Problem set 2", "Problem set 3", "Problem set 4", "Midterm 1"].map((title) => [title, w.noir.coursework.canDraft(w.noir.connections.told().due.items.find((one) => one.title === title))]));
    // Drafted from there: what its own page asks is brought into the course's Space as a file, and goes to the Writer.
    w.store.api().thing_material = async (idents) => { w.brought = copy(idents); return copy(PLAY.brought); };
    await w.hit("Answer them");
    await w.settle();
    const brief = w.kept.briefs[w.kept.briefs.length - 1];
    w.store.api().hand_in = async () => null;
    const run = w.kept.briefs[w.kept.briefs.length - 1].run, item = w.noir.connections.told().due.items.find((one) => one.title === "Problem set 3");
    for (const event of PLAY.events) w.store.heard({ ...copy(event), run });
    await w.settle();
    w.store.approve(w.store.all("tasks").find((one) => one.draft).id);
    await w.settle();
    // Checked, it is theirs: a website takes nothing, so there is no way to hand it in from here. The same thing at a place that does would have one.
    out.handing = [w.noir.handing.can(item, null), w.noir.handing.can({ ...item, source: "canvas" }, null)];
    out.drafted = { asked: w.brought, brief: brief && brief.resources.map((one) => [one.name, one.kind, one.allowed]), questions: brief && brief.draft.questions, confirm: w.rec.confirms.length };
    await w.thing_("Worksheet 2");
    out.twoDates = w.all("part-quiet").filter((one) => /website/.test(one));
    await w.hit("Use that one");
    out.useSite = copy(w.calls);
    await w.go("coursework");
    await w.course("MATH 240");
    out.apart = { heads: w.all("cw-head"), differs: w.all("web-differs"), found: w.all("web-find") };
    await w.thing_("Problem set 2");
    out.canvas = { from: w.all("web-from"), questions: w.all("cw-qa").length, tabs: w.all("cw-tab"), quiet: w.all("part-quiet").filter((one) => /Answers come/.test(one)) };
    await w.go("connections");
    out.card = { heads: find(w.content(), (one) => one.tag === "h2").map(words), sites: w.all("web-of") };
    await w.hit("Stop reading them all");
    out.stopAll = copy(w.calls[w.calls.length - 1]);
  }
  {
    const w = await stage("used", { hidden: [] });
    await w.thing_("Worksheet 2");
    out.used = w.all("part-quiet").filter((one) => /website/.test(one));
    await w.course("MATH 240");
    out.usedPage = w.all("web-differs");
  }
  {
    const w = await stage("moved");
    await w.go("home");
    out.moved = said(w);
  }
  for (const name of ["signin", "waits", "gone", "dropped"]) {
    const w = await stage(name);
    await w.course("MATH 240");
    out[name] = { sites: w.all("web-site"), need: find(w.content(), has("web-site")).map((one) => find(one, has("need")).length), acts: buttons(find(w.content(), has("web-site"))[0]).map(words) };
    if (name === "gone") { await w.hit("Read new.college.example"); out.follow = copy(w.calls); }
    if (name === "dropped") { await w.hit("Show its dates"); out.again = copy(w.calls); }
  }
  {
    const w = await stage("before");
    PLAY.asks["canvas:assignment:31"] = PLAY.unread;
    await w.thing_("Problem set 2");
    await w.hit("What it asks").catch(() => {});
    out.beside = w.all("cw-offer");
    await w.hit("Let Noir read it");
    out.besideYes = copy(w.calls);
  }
  process.stdout.write(JSON.stringify(out));
}

main().catch((error) => { console.error(error); process.exit(1); });
