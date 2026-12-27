"use strict";

// Plays what an agent runs on (models.js, with the real store.js, forms.js, blocks.js, review.js and
// connections.js) with no page, and prints what was drawn, asked and kept as JSON for
// tests/test_workspace_models.py. What the page is told is the real thing: the plans' listings are
// made by the engine's own Plans, and a run's events by the engine's own Runtime, in that test, and
// handed over as a file.
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const WEB = process.env.NOIR_WEB || path.join(__dirname, "..", "concierge", "ui", "workspace", "web");
const read = (name) => new vm.Script(fs.readFileSync(path.join(WEB, name), "utf8"), { filename: name });
const DATA = ["store.js", "starter.js", "reading.js", "due.js"].map(read);
const PAGES = ["blocks.js", "forms.js", "review.js", "models.js", "connections.js", "rules.js", "handing.js", "lectures.js", "sites.js"].map(read);
const TOLD = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));

// ------------------------------------------------------------ a page made of plain objects

const flat = (kids) => kids.flat(Infinity).filter((kid) => kid !== null && kid !== undefined && kid !== false && kid !== "");
class Fake {
  constructor(tag, cls, kids) {
    Object.assign(this, { tag, cls: cls || "", kids, dataset: {}, style: {}, attrs: {}, title: "", disabled: false, hidden: false, listeners: {} });
    this.classList = { add: (name) => { this.cls += ` ${name}`; }, remove() {}, toggle() {}, contains: (name) => this.cls.split(" ").includes(name) };
  }
  set className(next) { this.cls = next; }
  get className() { return this.cls; }
  set textContent(text) { this.kids = [String(text)]; }
  get textContent() { return words(this); }
  setAttribute(key, value) { this.attrs[key] = value; }
  addEventListener(type, run) { this.listeners[type] = run; }
  append(...more) { this.kids.push(...flat(more)); }
  replaceChildren(...kids) { this.kids = flat(kids); }
  focus() {}
  setSelectionRange() {}
}
const words = (node) => (typeof node === "string" || typeof node === "number" ? String(node) : node instanceof Fake ? node.kids.map(words).join(" ") : "");
const find = (node, test, out = []) => {
  if (!(node instanceof Fake)) return out;
  if (test(node)) out.push(node);
  node.kids.forEach((kid) => find(kid, test, out));
  return out;
};
const root = (nodes) => new Fake("root", "", flat([nodes]));
const has = (name) => (node) => node.cls.split(" ").includes(name);
const buttons = (node) => find(node, (one) => one.tag === "button");
const press = (node, label) => {
  const one = buttons(node).find((each) => words(each) === label);
  if (!one) throw new Error(`no button "${label}" among ${JSON.stringify(buttons(node).map(words))}`);
  return one.run();
};

function kit(rec) {
  const el = (tag, cls = "", ...kids) => new Fake(tag, cls, flat(kids));
  const plain = (tag) => () => new Fake(tag, "", []);
  const boxed = (tag) => (value = "") => Object.assign(new Fake(tag, "", []), { value });
  return {
    el, button: (cls, label, run, title = "") => Object.assign(new Fake("button", cls, flat([label])), { run, title }),
    icon: plain("icon"), glyph: plain("glyph"), avatar: plain("avatar"), resourceIcon: plain("icon"), since: plain("since"),
    seconds: (n) => `${n} s`, time: () => "a time", day: () => "a day", ago: () => "a while ago", count: (n, one, many) => `${n} ${n === 1 ? one : many}`,
    status: (kind, key) => new Fake("span", `status ${key}`, [key]), toast: (text) => rec.toasts.push(text),
    dialog: (asked) => { rec.dialogs.push(asked); return { close() {}, pane: {} }; },
    confirm: async (asked) => { rec.confirms.push(asked); return rec.yes; },
    input: boxed("input"), textarea: boxed("textarea"), select: (options, value = "") => Object.assign(new Fake("select", "", []), { value }),
    field: (label, control, hint) => Object.assign(new Fake("field", "field", flat([control])), { label, control, hint: hint || "" }),
    choices: (options, value, { many = false, onChange } = {}) => {
      const box = Object.assign(new Fake("choices", "choices", []), { options, value: many ? [...value] : value, onChange });
      box.set = (next) => { box.value = next; };
      box.pick = (next) => { box.value = next; if (onChange) onChange(next); };
      return box;
    },
    menu() {}, draggable: (node) => node, droppable: (node) => node, sync() {}, wear: () => ({}),
  };
}

// ------------------------------------------------------------ a window

const settle = async () => { for (let turn = 0; turn < 6; turn += 1) await new Promise((done) => setImmediate(done)); };
const copy = (value) => JSON.parse(JSON.stringify(value === undefined ? null : value));

async function open({ listing = "on", text = "", inApp = true } = {}) {
  const rec = { calls: [], toasts: [], dialogs: [], confirms: [], renders: 0, yes: true, briefs: [], kept: text, listing: copy(TOLD.listings[listing]), next: {}, focus: null };
  const told = (name) => (name in rec.next ? rec.next[name] : null);
  const api = {
    load: async () => ({ text: rec.kept, kept: true }), save: async (next) => { rec.kept = next; return true; }, samples: async () => "C:/Noir/samples",
    runtime: async () => ({ connected: true, why: "", model: "the built-in model" }),
    start: async (brief) => { rec.briefs.push(copy(brief)); return told("start") || { ok: true, way: "text" }; },
    answer() {}, stop() {}, pick: async () => "",
    connections: async () => copy(TOLD.connections), check_connections: async () => copy(TOLD.connections),
    models: async (fresh) => { rec.calls.push(["models", Boolean(fresh)]); if (fresh && told("fresh")) rec.listing = copy(TOLD.listings[told("fresh")]); return copy(rec.listing); },
    use_plan: async (plan, on) => { rec.calls.push(["use_plan", plan, on]); rec.listing = copy(TOLD.listings[on ? "on" : "off"]); return copy(rec.listing); },
    sign_in_plan: async (plan) => { rec.calls.push(["sign_in_plan", plan]); return told("sign_in") || { ok: true, why: "" }; },
    get_plan: async (plan) => { rec.calls.push(["get_plan", plan]); return { ok: true, why: "" }; },
  };
  const window = { noir: { cast: { pick: () => null } }, ...(inApp ? { pywebview: { api } } : {}), addEventListener: (type, run) => { if (type === "focus") { const before = rec.focus; rec.focus = () => { if (before) before(); return run(); }; } } };
  const context = vm.createContext({ window, crypto: globalThis.crypto, setTimeout: (run) => { run(); return 1; }, clearTimeout() {}, setInterval() {}, console, URL, requestAnimationFrame() {}, navigator: {} });
  for (const script of DATA) script.runInContext(context);
  window.noir.kit = kit(rec);
  window.noir.app = { render() { rec.renders += 1; }, go() {}, select() {}, selected: () => null, review() {}, route: () => "" };
  window.noir.pages = { runs() {} };
  window.noir.brief = { open() {}, isOpen: () => false };
  window.noir.inspector = {};
  for (const script of PAGES) script.runInContext(context);
  await window.noir.store.start();
  await settle();
  return { rec, ...window.noir };
}

// ------------------------------------------------------------ what was drawn, as plain facts

const facts = (node) => Object.fromEntries(find(node, has("fact")).map((fact) => fact.kids.map(words)));
function cardsOf(nodes) {
  const all = root(nodes);
  return {
    groups: find(all, has("conn-group")).map((group) => words(find(group, (one) => one.tag === "h2")[0])),
    notices: find(all, has("notice")).map(words),
    cards: find(all, has("conn")).map((card) => ({ name: words(find(card, (one) => one.tag === "h2")[0]), status: find(card, has("status")).map((one) => [one.cls, words(one)])[0],
      facts: facts(card), quiet: find(card, has("part-quiet")).map(words), buttons: buttons(card).map((one) => [words(one), one.disabled ? "off" : "on"]) })),
  };
}
const card = (noir, name) => find(root(noir.connections.page()), has("conn")).find((one) => words(find(one, (each) => each.tag === "h2")[0]) === name);

function formOf(asked) {
  const all = root(asked.body);
  const runs = find(all, (one) => one.tag === "field").find((field) => field.label === "Runs on");
  const picker = find(runs, (one) => one.tag === "choices")[0];
  return { title: asked.title, labels: find(all, (one) => one.tag === "field").map((field) => field.label), options: picker.options, value: picker.value, says: words(find(runs, has("field-hint"))[0]), picker };
}
const about = (one) => ({ model: one.model, on: one.on === undefined ? "none" : one.on });

// ------------------------------------------------------------ the plays

async function pages() {
  // The Connections page for each state a plan can be in, as the engine's own Plans says it.
  const out = {};
  for (const name of Object.keys(TOLD.listings)) {
    const noir = await open({ listing: name });
    const first = cardsOf(noir.connections.page());
    await settle();
    out[name] = { first: { notices: first.notices, cards: first.cards.map((one) => one.name) }, ...cardsOf(noir.connections.page()), calls: noir.rec.calls };
  }
  const outside = await open({ inApp: false });
  out.outside = cardsOf(outside.connections.page());
  return out;
}

async function signingIn() {
  const noir = await open({ listing: "signed_out" });
  noir.connections.page();
  await settle();
  const name = TOLD.listings.signed_out.plans[0].name;
  const out = {};
  noir.rec.next.sign_in = { ok: false, why: "Codex isn't installed yet." };
  await press(card(noir, name), "Sign in");
  await settle();
  out.refused = { toasts: [...noir.rec.toasts], calls: copy(noir.rec.calls) };
  delete noir.rec.next.sign_in;
  noir.rec.toasts.length = 0;
  await press(card(noir, name), "Sign in");
  await settle();
  out.opened = { toasts: [...noir.rec.toasts], calls: copy(noir.rec.calls), status: cardsOf(noir.connections.page()).cards.find((one) => one.name === name).status };
  // The user comes back to the window from the sign-in: the apps are asked again, once.
  noir.rec.next.fresh = "off";
  noir.rec.focus();
  await settle();
  noir.rec.focus();
  await settle();
  out.back = { calls: copy(noir.rec.calls), card: cardsOf(noir.connections.page()).cards.find((one) => one.name === name) };
  // Switched on: asked about first, with what would leave; nothing changes for any agent by it.
  noir.rec.yes = false;
  await press(card(noir, name), "Use it for agents");
  await settle();
  out.declined = { asked: copy(noir.rec.confirms), calls: noir.rec.calls.filter((call) => call[0] === "use_plan") };
  noir.rec.yes = true;
  await press(card(noir, name), "Use it for agents");
  await settle();
  out.used = { calls: noir.rec.calls.filter((call) => call[0] === "use_plan"), card: cardsOf(noir.connections.page()).cards.find((one) => one.name === name), agents: noir.store.all("agents").map(about) };
  await press(card(noir, name), "Look again");
  await settle();
  out.looked = noir.rec.calls[noir.rec.calls.length - 1];
  return out;
}

async function form() {
  const out = {};
  // A new agent, with the form opened before the plans are known.
  let noir = await open({ listing: "on" });
  noir.forms.agent(null);
  let asked = noir.rec.dialogs[0];
  out.before = (({ options, value, says, labels }) => ({ options, value, says, labels }))(formOf(asked));
  await settle();
  out.known = (({ options, value, says }) => ({ options, value, says }))(formOf(asked));
  const key = TOLD.key;
  formOf(asked).picker.pick(key);
  out.chosen = formOf(asked).says;
  find(root(asked.body), (one) => one.tag === "input")[0].value = "Reader";
  asked.actions[1].run();
  const made = noir.store.all("agents").find((one) => one.name === "Reader");
  out.made = about(made);
  out.label = noir.store.runsOn(made).label;
  // Opened again: what it runs on is what is picked. Set back to this computer, who the plan's model was goes too.
  noir.forms.agent(made);
  await settle();
  asked = noir.rec.dialogs[1];
  out.again = formOf(asked).value;
  formOf(asked).picker.pick("local");
  out.backToLocal = formOf(asked).says;
  asked.actions[1].run();
  out.local = about(noir.store.agent(made.id));
  out.kept = JSON.parse(noir.rec.kept).agents.find((one) => one.name === "Reader").on === undefined;

  // The plan is switched off: only this computer is offered to a new agent, and the way to a plan is said.
  noir = await open({ listing: "off" });
  noir.forms.agent(null);
  await settle();
  out.off = (({ options, says }) => ({ options, says }))(formOf(noir.rec.dialogs[0]));
  // An agent set to the plan earlier keeps what it was set to, said as it is; saving the form changes nothing unasked.
  const writer = noir.starter.agentOf("writer");
  noir.store.updateAgent(writer.id, { model: key, on: copy(TOLD.on) });
  noir.forms.agent(noir.store.agent(writer.id));
  await settle();
  asked = noir.rec.dialogs[1];
  out.stale = (({ options, value, says }) => ({ options, value, says }))(formOf(asked));
  asked.actions[1].run();
  out.staleSaved = about(noir.store.agent(writer.id));
  return out;
}

async function running() {
  const out = {};
  const noir = await open({ listing: "on" });
  const { store } = noir;
  const key = TOLD.key;
  const writer = noir.starter.agentOf("writer");
  const task = noir.starter.taskOf("writer");
  out.runsOn = { local: store.runsOn(writer), auto: store.runsOn({ model: "auto" }), nobody: store.runsOn(null), bare: store.runsOn({ model: key }) };
  store.updateAgent(writer.id, { model: key, on: copy(TOLD.on) });
  out.runsOn.plan = store.runsOn(store.agent(writer.id));
  out.leaves = [noir.models.leaves(store.agent(writer.id)), noir.models.leaves(noir.starter.agentOf("scout"))];
  out.startRow = words(noir.blocks.startRow(store.task(task.id)));
  out.start = buttons(noir.blocks.startRow(store.task(task.id))).map((one) => [words(one).trim(), one.disabled ? "off" : "on"]);
  // Started: the brief says what the agent runs on, and holds nothing of a plan but that.
  await store.startTask(task.id);
  const brief = noir.rec.briefs[0];
  out.brief = brief.agent;
  for (const event of TOLD.events.finished) store.heard({ ...event, run: brief.run });
  await settle();
  const run = store.runsOf(task.id)[0];
  out.run = { state: run.state, model: run.model, plan: run.plan };
  out.review = words(root(noir.review.page(task.id)));
  // The plan's card is drawn again after a run it wrote: what it used today is asked for again, once.
  const before = noir.rec.calls.length;
  noir.connections.page();
  await settle();
  noir.connections.page();
  await settle();
  out.askedAfterARun = noir.rec.calls.slice(before);
  // Saved and opened again: all of it is there.
  const again = await open({ listing: "on", text: noir.rec.kept });
  out.reopened = { agent: about(again.starter.agentOf("writer")), plan: again.store.runsOf(task.id)[0].plan, label: again.store.runsOn(again.starter.agentOf("writer")).label };
  out.kept = noir.rec.kept;
  // A workspace saved while "auto" was offered: it reads as this computer, and starts as that.
  const older = JSON.parse(noir.rec.kept);
  older.agents.forEach((one) => { one.model = "auto"; delete one.on; });
  const old = await open({ listing: "on", text: JSON.stringify(older) });
  const theirs = old.starter.taskOf("analyst");  // the Writer's own task waits for review, so another agent's is started
  out.auto = { runsOn: old.store.runsOn(old.starter.agentOf("analyst")), startRow: words(old.blocks.startRow(old.store.task(theirs.id))).trim() };
  await old.store.startTask(theirs.id);
  out.auto.brief = old.rec.briefs[0].agent.model;
  return out;
}

async function failing() {
  // The plan would not answer: the task failed with its reason, and this computer is offered as the person's own choice.
  const out = {};
  const noir = await open({ listing: "on" });
  const { store } = noir;
  const writer = noir.starter.agentOf("writer");
  const task = noir.starter.taskOf("writer");
  store.updateAgent(writer.id, { model: TOLD.key, on: copy(TOLD.on) });
  await store.startTask(task.id);
  for (const event of TOLD.events.failed) store.heard({ ...event, run: noir.rec.briefs[0].run });
  await settle();
  const run = store.runsOf(task.id)[0];
  out.run = { state: run.state, cause: run.cause, said: run.said, error: run.error };
  const row = () => noir.blocks.startRow(store.task(task.id));
  out.offered = buttons(row()).map(words);
  noir.rec.yes = false;
  await press(row(), "Run it on this computer");
  await settle();
  out.declined = { asked: copy(noir.rec.confirms), agent: about(store.agent(writer.id)), briefs: noir.rec.briefs.length };
  noir.rec.yes = true;
  await press(row(), "Run it on this computer");
  await settle();
  out.taken = { agent: about(store.agent(writer.id)), briefs: noir.rec.briefs.map((brief) => brief.agent.model) };
  // A failure that is not the plan's offers nothing of the kind.
  const other = await open({ listing: "on" });
  const theirs = other.starter.taskOf("writer");
  other.store.updateAgent(other.starter.agentOf("writer").id, { model: TOLD.key, on: copy(TOLD.on) });
  await other.store.startTask(theirs.id);
  for (const event of TOLD.events.failed) other.store.heard({ ...event, cause: "nothing_written", run: other.rec.briefs[0].run });
  await settle();
  out.otherFailure = buttons(other.blocks.startRow(other.store.task(theirs.id))).map(words);
  return out;
}

async function stopping() {
  const noir = await open({ listing: "on" });
  const writer = noir.starter.agentOf("writer");
  noir.store.updateAgent(writer.id, { model: TOLD.key, on: copy(TOLD.on) });
  noir.connections.page();
  await settle();
  const name = TOLD.listings.on.plans[0].name;
  const before = cardsOf(noir.connections.page()).cards;
  // A no changes nothing.
  noir.rec.yes = false;
  await press(card(noir, name), "Stop using it");
  await settle();
  const declined = { calls: noir.rec.calls.filter((call) => call[0] === "use_plan"), status: cardsOf(noir.connections.page()).cards.find((one) => one.name === name).status };
  noir.rec.confirms.length = 0;
  noir.rec.yes = true;
  await press(card(noir, name), "Stop using it");
  await settle();
  return { declined, before: before.map((one) => [one.name, one.facts["Used by"]]), asked: copy(noir.rec.confirms), calls: noir.rec.calls.filter((call) => call[0] === "use_plan"),
    after: cardsOf(noir.connections.page()).cards.find((one) => one.name === name).status, agent: about(noir.store.agent(writer.id)),
    startRow: words(noir.blocks.startRow(noir.store.task(noir.starter.taskOf("writer").id))).trim(),
    start: buttons(noir.blocks.startRow(noir.store.task(noir.starter.taskOf("writer").id))).map((one) => [words(one).trim(), one.disabled ? "off" : "on", one.title]) };
}

(async () => {
  const out = { pages: await pages(), signingIn: await signingIn(), form: await form(), running: await running(), failing: await failing(), stopping: await stopping() };
  process.stdout.write(JSON.stringify(out));
})().catch((error) => { process.stderr.write(String(error && error.stack || error)); process.exit(1); });
