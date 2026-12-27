// How the user writes (25 December 2026): work of theirs they picked, what they keep changing in drafts, and the
// blind choice between two drafts that switches their work on. The app's side reads, decides and keeps all of it
// (concierge/writing.py); this page shows what it says, hands it what the user changed, and puts nothing in a draft
// itself. It names no place, plan or company of its own: those come with what it is told.
window.noir = window.noir || {};
window.noir.writing = (() => {
  const store = window.noir.store;
  const { el, button, icon, input, textarea, dialog, confirm, toast } = window.noir.kit;
  const app = () => window.noir.app;
  const places = () => window.noir.connections;
  const side = (what, told) => (store.api() && store.api().writing ? store.api().writing(what, told) : null);

  let told = null;   // what the app's side last said: the habits, the pieces, and whether drafts follow them
  let asked = false;
  let offered = null;  // the sheet that is open, to be drawn again when a place has been read
  const sent = new Map();  // the changes and requests handed over already, by id, as they stood

  const count = (n, one, many) => `${n} ${n === 1 ? one : many}`;
  const tidy = (words) => String(words || "").trim().replace(/\s+/g, " ");
  const wordsIn = (text) => (tidy(text) ? tidy(text).split(" ").length : 0);

  // ------------------------------------------------------------ what was changed, handed over

  async function learn() {
    // Every change to a draft and every request the app's side has not had yet. It reads them, and says what it makes of them.
    if (!store.api() || !store.api().writing) return;
    asked = true;
    const found = store.draftChanges();
    const mark = (one) => JSON.stringify([one.before, one.after, one.says, one.pasted]);
    const fresh = (rows) => rows.filter((one) => sent.get(one.id) !== mark(one));
    const [changes, notes] = [fresh(found.changes), fresh(found.notes)];
    [...changes, ...notes].forEach((one) => sent.set(one.id, mark(one)));
    take(await side("learn", { changes, notes }));
  }

  function take(got) {
    if (!got || !Array.isArray(got.pieces)) return false;
    told = got;
    app().render();
    return true;
  }

  const ensure = async () => { if (!asked) await learn(); };
  const look = () => { if (!asked) learn(); return told; };

  // Who would write the two drafts, and whose plan and company that is: the first agent that writes on one of the user's plans.
  const writer = () => store.all("agents").find((one) => one.capabilities.includes("text") && store.runsOn(one).plan) || null;
  const company = () => { const who = writer(); return who ? store.runsOn(who).company || "the plan's company" : ""; };
  const plan = () => { const who = writer(); return who ? store.runsOn(who).through || "your plan" : ""; };

  // ------------------------------------------------------------ Settings, and the page

  const have = (now) => [now.pieces.length ? count(now.pieces.length, "thing you wrote", "things you wrote") : "", now.habits.length ? count(now.habits.length, "change you keep making", "changes you keep making") : ""].filter(Boolean).join(" and ");

  function section(set) {
    if (!store.api() || !store.api().writing) return null;
    const now = look();
    if (!now) return set("How you write", el("p", "", "Asking\u2026"));
    if (!now.pieces.length && !now.habits.length) {
      return set("How you write", el("div", "set-row", el("p", "", "Noir doesn't know how you write yet, so drafts sound like the AI."), button("btn primary", "Show Noir how", sheet)),
        el("p", "set-fine", "It learns from work you pick, and from what you change in its drafts."));
    }
    const off = !now.use ? "It is switched off, so drafts don't follow it." : now.pieces.length && !now.on ? "The work you picked isn't used yet." : "";
    return set("How you write", el("div", "set-row", el("p", "", `Noir ${off ? "has" : "goes by"} ${have(now)}.`), button("btn", "See what Noir learned", () => app().go("writing"))),
      off ? el("p", "set-fine", off) : null);
  }

  const act = async (what, more) => { take(await side(what, more)); };

  function habit(one) {
    return el("div", "learn", el("b", "", one.says), button("btn small", "Not me", () => act("refuse", { keys: one.keys }), "Take it off, and never learn it again"), el("small", "", one.why));
  }

  function piece(one) {
    const where = [one.course ? `${one.name}, ${one.course}` : one.name, count(one.words, "word", "words")].join(" \u00b7 ");
    return el("div", "learn", el("q", "", one.starts), button("btn small", "Take it off", () => act("drop", { id: one.id }), "Noir forgets it"), el("small", "", where));
  }

  function notUsed(now) {
    // Why the picked work goes with no draft yet, and the two ways on.
    const why = now.chose === "without" ? "You picked the draft made without these, so Noir leaves them off." : now.chose === "cant" ? "You couldn't tell the two drafts apart, so Noir leaves these off."
      : "Not used yet. First see two drafts, one made with these and one without, and say which sounds like you.";
    return el("div", "own-off", el("p", "part-quiet", why), el("div", "own-add",
      writer() ? button("btn small", now.chose ? "Compare two again" : "Compare two drafts", compare, `Two calls on ${plan()}`) : null, button("btn small", "Use them anyway", () => act("use pieces"))));
  }

  function page() {
    const now = look();
    if (!store.api() || !store.api().writing) return [el("div", "page-head", el("div", "page-title", el("h1", "", "How you write"))), el("p", "notice", "This is kept when Noir runs as the app.")];
    const box = el("input", "");
    Object.assign(box, { type: "checkbox", checked: Boolean(now && now.use) });
    box.addEventListener("change", () => act("use", { on: box.checked }));
    const set = (title, ...body) => el("section", "set", el("h2", "", title), el("div", "set-body", ...body.filter(Boolean)));
    const head = el("div", "page-head", el("div", "page-title", el("h1", "", "How you write"), el("p", "", "Drafts follow this. Take off anything that isn't you.")),
      now ? el("label", "own-add", el("span", "", "Use it in drafts"), box) : null);
    if (!now) return [head, el("p", "part-quiet", "Asking\u2026")];
    const goes = company() ? `These go to ${company()} with each post or essay Noir drafts. Problem sets get only the list above.` : "These go with each post or essay Noir drafts, once an agent of yours writes on one of your plans. Problem sets get only the list above.";
    return [head,
      now.practice ? el("p", "notice", "This is a practice run: nothing here is kept, and the two drafts are made up.") : null,
      set("What you keep changing", now.habits.length ? el("div", "", ...now.habits.map(habit)) : el("p", "", "Nothing yet. Change a draft the same way twice and it shows here."),
        el("p", "set-fine", "Learned the second time you make the same change, and a word counts once in each draft. A corrected number, a fixed typo and pasted text don't count.")),
      set("Your own words", now.pieces.length ? el("div", "", ...now.pieces.map(piece)) : el("p", "", "Nothing yet. Pick a few things you wrote yourself, and drafts will follow them."),
        now.pieces.length && !now.on ? notUsed(now) : null,
        el("div", "set-row", now.pieces.length ? el("p", "set-fine", goes) : el("span", "", ""), button(`btn small${now.pieces.length ? "" : " primary"}`, now.pieces.length ? "Add more" : "Show Noir how", sheet))),
      el("div", "own-foot", el("span", "set-fine", "Kept on this computer. It leaves only with a draft you ask for."),
        now.on && writer() ? button("btn small", "Compare two drafts again", compare, `Two calls on ${plan()}`) : null,
        now.pieces.length || now.habits.length ? button("btn small danger-quiet", "Forget all of it", forget) : null)];
  }

  async function forget() {
    const yes = await confirm({ title: "Forget how you write?", text: "The work you picked and everything Noir learned from your changes are deleted from this computer. Your drafts stay as they are. This can't be undone.", yes: "Forget all of it", danger: true });
    if (yes) act("forget");
  }

  // ------------------------------------------------------------ picking work of their own

  function sheet() {
    // What they typed at a place that says so, files, and pasted text. Nothing is ticked for them: only they know what they wrote alone.
    const rows = [];       // {id} of an offer, or {name, text, from}; `on` while it is ticked
    const body = el("div", "");
    let pasting = false;
    let shown = null;
    let asking = true;
    const use = button("btn primary", "Use these", go);
    const drawn = {};      // the boxes pasted text is typed in, kept through a redraw

    function row(one) {
      const box = el("input", "");
      Object.assign(box, { type: "checkbox", checked: Boolean(one.on) });
      box.addEventListener("change", () => { one.on = box.checked; foot(); });
      return el("label", "own-row", box, el("b", "", one.title || one.name, one.course ? el("span", "", ` ${one.course}`) : null), el("span", "n", count(one.words, "word", "words")), el("p", "", one.starts || tidy(one.text).slice(0, 110)));
    }

    function foot() {
      const n = rows.filter((one) => one.on).length;
      use.textContent = n ? `Use ${n === 1 ? "this one" : `these ${n}`}` : "Use these";
      use.disabled = !n;
    }

    function draw() {
      const from = [...new Set(rows.filter((one) => one.place).map((one) => one.place))];
      const more = (((places() && places().told()) || {}).connections || []).filter((one) => one.state && one.state.grew && one.state.grew.quiet);
      const own = rows.filter((one) => !one.place);
      if (pasting) {
        drawn.name = drawn.name || input("", "What it is, like Reading response 3");
        drawn.text = drawn.text || textarea("", "Paste something you wrote yourself", 7);
      }
      body.replaceChildren(...[
        ...from.map((name) => el("div", "own-block", el("p", "own-group", `You typed these at ${name}`), el("div", "own-rows", ...rows.filter((one) => one.place === name).map(row)))),
        own.length ? el("div", "own-block", el("p", "own-group", "You added these"), el("div", "own-rows", ...own.map(row))) : null,
        !rows.length ? el("p", "part-quiet", asking ? "Looking for what you typed\u2026" : "Add a few things you wrote for class: a post, a response, an essay.") : null,
        ...more.map((one) => el("div", "cw-offer", el("p", "part-quiet", one.state.grew.says), button("btn small", one.state.grew.go, () => places().agree(one)))),
        pasting ? el("div", "own-paste", drawn.name, drawn.text, el("div", "own-add", button("btn small", "Add it", paste), button("btn small", "Cancel", () => { pasting = false; draw(); }))) : null,
        el("div", "own-add", button("btn small", "Add a file", file), pasting ? null : button("btn small", "Paste something", () => { pasting = true; draw(); })),
      ].filter(Boolean));
      foot();
    }

    function paste() {
      const text = drawn.text.value.trim();
      const least = (told || {}).least || 0;
      if (wordsIn(text) < least) return toast(`Noir needs at least ${least} words to see how you write.`);
      rows.push({ name: tidy(drawn.name.value) || "Something you pasted", text, words: wordsIn(text), from: "pasted", on: true });
      delete drawn.name; delete drawn.text;
      pasting = false;
      return draw();
    }

    async function file() {
      const got = await side("file");
      if (!got) return;
      for (const one of got.files || []) rows.push({ ...one, on: true });
      if (got.why) toast(got.why);
      draw();
    }

    async function offers() {
      const got = await side("offers");
      asking = false;
      for (const one of (got && got.offers) || []) {
        // What Noir drafted for them is no sample of how they write alone.
        if (one.had || rows.some((each) => each.id === one.id) || store.draftsOf({ id: one.id, title: one.title, course: one.course }).length) continue;
        rows.push({ ...one, on: false });
      }
      draw();
    }

    async function go() {
      const picked = rows.filter((one) => one.on).map((one) => (one.id ? { id: one.id } : { name: one.name, text: one.text, from: one.from }));
      const got = await side("take", { picked });
      if (!got || !got.ok) return toast((got && got.why) || "That didn't work.");
      take(got);
      shown.close();
      if (got.on || !writer()) { app().go("writing"); return toast(got.on ? "Kept. Drafts follow these too." : "Kept. They go with drafts once an agent of yours writes on one of your plans."); }
      return compare();
    }

    const twice = (told || {}).on ? "" : ` First it drafts one thing twice, so you can say which sounds like you: 2 calls on ${plan()}.`;
    const note = writer() ? `Up to ${(told || {}).sent || 3} of the ones you tick go to ${company()} with each post or essay Noir drafts.${twice}` : "No agent of yours writes on one of your plans yet, so nothing leaves this computer.";
    shown = dialog({
      title: "Which of these did you write yourself?", wide: true, note, closed: () => { offered = null; },
      body: [el("p", "dialog-text", "Noir's drafts will follow the way you wrote these. Leave out anything a friend or an AI helped with."), body],
      actions: [{ label: "Cancel" }, use],
    });
    offered = offers;
    draw();
    offers();
  }

  // A place was read again: what they typed there may be listed now.
  const again = () => { if (offered) offered(); };

  // ------------------------------------------------------------ two drafts, and which one sounds like them

  async function compare() {
    const who = writer();
    if (!who) return toast("No agent writes on one of your plans yet. Set one in Agents.");
    const body = el("div", "", el("p", "part-quiet", `Noir is answering one thing twice at ${company()}, once with the work you picked and once without. It takes about half a minute.`));
    let open = true;
    let waiting = true;
    const cant = button("btn", "Stop", () => (waiting ? shown.close() : pick("")));
    const shown = dialog({ title: "Which one sounds more like you?", wide: true, body: [body], actions: [cant], closed: () => { open = false; if (waiting) side("stop"); } });
    const got = await side("compare", { model: who.model });
    waiting = false;
    if (!open) return undefined;
    if (!got || !got.ok) {
      body.replaceChildren(el("p", "part-quiet bad", (got && got.why) || "The two drafts couldn't be written."));
      cant.textContent = "Close";
      waiting = true;  // nothing to choose between: the button closes
      return undefined;
    }
    async function pick(which) {
      const said = await side("choose", { pair: got.pair, pick: which });
      shown.close();
      if (!said || !said.ok) return toast((said && said.why) || "That didn't work.");
      take(said);
      app().go("writing");
      return toast(said.chose === "with" ? "That's the one with your work. Drafts will follow it." : said.chose === "without" ? "That's the one without your work, so Noir leaves it off." : "Then Noir leaves your work off. You can still switch it on.");
    }
    const one = (name, text, which) => el("div", "", el("p", "own-group", name), el("div", "", ...String(text).split(/\n{2,}/).map((each) => el("p", "", each))), button("btn", "This one sounds like me", () => pick(which)));
    body.replaceChildren(el("p", "dialog-text", `Noir answered ${got.title} twice: once with the work you picked, once without. It won't say which is which until you choose.`),
      el("div", "own-pair", one("First", got.first, "first"), one("Second", got.second, "second")),
      el("p", "part-quiet", `If you pick the one without your work, Noir says so and leaves it off.${got.plan ? ` This took 2 calls on ${got.plan}.` : ""}`));
    cant.textContent = "I can't tell";
    return undefined;
  }

  // ------------------------------------------------------------ on a draft

  function picked(versionId, at) {
    // What this very change taught, said under the part it was made in.
    const now = look();
    if (!now || !now.use) return [];
    return now.habits.filter((one) => one.at === `${versionId}/${at}`).map((one) => el("div", "picked", icon("check", 14), el("span", "", el("b", "", "Noir picked this up: "), `${one.picked}.`),
      button("btn small", "Not me", () => act("refuse", { keys: one.keys }), "Take it off, and never learn it again")));
  }

  function foot(draft) {
    // What a draft was told of how they write, from the draft's own record.
    const voice = draft && draft.voice;
    if (!voice) return null;
    const from = [voice.pieces && voice.pieces.length ? count(voice.pieces.length, "thing you wrote", "things you wrote") : "", voice.habits && voice.habits.length ? count(voice.habits.length, "change you keep making", "changes you keep making") : ""].filter(Boolean).join(" and ");
    return el("p", "part-quiet", `Written to sound like you, from ${from}. `, button("btn-link", "How you write", () => app().go("writing")));
  }

  function goes() {
    // For the question before a draft: what goes along of how they write.
    if (!told || !told.use) return "";
    const most = told.on ? Math.min(told.sent, told.pieces.length) : 0;
    const pieces = most ? `with a post or an essay ${most === 1 ? "one thing" : `up to ${most} things`} you wrote` : "";
    const list = told.habits.length ? "the changes you keep making go along" : "";
    if (!pieces && !list) return "";
    return `So that it sounds like you, ${list && pieces ? `${list}, and ${pieces}` : list || `${pieces} ${most === 1 ? "goes" : "go"} along`}.`;
  }

  return { section, page, sheet, compare, learn, ensure, again, picked, foot, goes, told: () => told };
})();
