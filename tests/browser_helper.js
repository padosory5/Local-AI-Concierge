"use strict";

// The helper's background script, played with no browser: a stand-in for the browser's own calls (storage,
// permissions, alarms, the line to Noir) and a made-up Canvas that answers fetch. Each play is a list of steps;
// what the helper asked the site, what it handed to Noir and how it says each site stands are written out.
//
//   node tests/browser_helper.js <plays.json>     # prints one JSON object, a result for each play

const fs = require("fs");
const path = require("path");
const vm = require("vm");

const SCRIPT = fs.readFileSync(path.join(process.env.NOIR_HELPER || path.join(__dirname, "..", "concierge", "browser", "extension"), "background.js"), "utf8");
const SITE = "https://canvas.school.test";
const ID = "maccbjcnjhjglijfiicjhfdobldaiodk";

function canvas(made) {
  // A made-up Canvas: its lists, as Canvas answers a signed-in browser. `made.how` changes how it answers.
  const asked = [];
  const json = (data, more = {}) => ({ status: 200, type: "basic", ok: true, headers: new Map(Object.entries(more.headers || {})), body: (made.guard === false ? "" : "while(1);") + JSON.stringify(data) });
  const plain = (status, body = "", type = "basic") => ({ status, type, ok: status >= 200 && status < 300, headers: new Map(), body });
  const answer = (url, options) => {
    const at = new URL(url);
    asked.push({ method: (options && options.method) || "GET", url, credentials: options && options.credentials, redirect: (options && options.redirect) || "follow", body: options && options.body ? "has a body" : "" });
    if (at.origin !== SITE) {
      if (made.stores && made.stores[at.origin + at.pathname] !== undefined) { const bytes = Buffer.from(made.stores[at.origin + at.pathname], "latin1"); return { status: 200, ok: true, type: "cors", headers: new Map(), bytes }; }
      throw new TypeError("Failed to fetch");
    }
    const where = at.pathname + at.search;
    if (made.down) throw new TypeError("Failed to fetch");
    if (made.how === "signed_out") return made.redirects ? plain(0, "", "opaqueredirect") : plain(401, JSON.stringify({ status: "unauthenticated" }));
    if (made.how === "person") return plain(403, "<html><title>Just a moment</title><div id='cf-challenge'>Verify you are human</div></html>");
    if (made.how === "slow") return plain(403, "403 Forbidden (Rate Limit Exceeded)");
    if (made.how === "other") return plain(200, "<html><body>A site that is not Canvas</body></html>");
    if (at.pathname === "/api/v1/users/self") return json({ id: "77", name: "A made-up student" });
    if (at.pathname === "/api/v1/courses") {
      const page = Number(at.searchParams.get("page") || 1), per = made.per || 50;
      const rows = made.courses.slice((page - 1) * per, page * per);
      const more = made.courses.length > page * per;
      const next = made.nextElsewhere ? "https://elsewhere.test/api/v1/courses?page=2" : `${SITE}/api/v1/courses?enrollment_state=active&page=${page + 1}&per_page=${per}`;
      return json(rows, { headers: more ? { Link: `<${next}>; rel="next"` } : {} });
    }
    const course = /^\/api\/v1\/courses\/(\d+)\/(assignment_groups|modules)$/.exec(at.pathname);
    if (course) {
      const one = made.lists[course[1]] || {};
      const list = one[course[2]];
      if (list === "refused") return plain(403, JSON.stringify({ status: "unauthorized" }));
      if (list === undefined) return plain(404, "{}");
      return json(list);
    }
    const file = /^\/api\/v1\/courses\/(\d+)\/files\/(\d+)$/.exec(at.pathname);
    if (file) {
      const one = (made.files || {})[`${file[1]}/${file[2]}`];
      return one ? json(one) : plain(404, "{}");
    }
    const download = /^\/files\/(\d+)\/download$/.exec(at.pathname);
    if (download && made.downloads && made.downloads[download[1]] !== undefined) return { status: 200, ok: true, type: "basic", headers: new Map(), bytes: Buffer.from(made.downloads[download[1]], "latin1") };
    return plain(404, where);
  };
  return { asked, answer };
}

async function play(steps) {
  const made = { courses: [], lists: {}, ...steps.canvas };
  const site = canvas(made);
  const store = { ...(steps.kept || {}) };
  const allowed = new Set(steps.allowed || []);
  const toNoir = [];
  const listeners = { message: [], disconnect: [], alarm: [], added: [], removed: [], runtime: [], startup: [], installed: [] };
  const timers = [];
  let clock = Date.parse("2026-12-23T09:00:00Z");
  let connects = 0;
  const hostThere = steps.host !== false;
  let gone = false; // the line to Noir, lost in the middle
  const port = {
    postMessage: (message) => {
      if (!hostThere || gone) throw new Error("Attempting to use a disconnected port object");
      toNoir.push(JSON.parse(JSON.stringify(message)));
      // Noir's program answers hello with Noir's orders, as concierge/browser/host.py does.
      if (message.type === "hello") Promise.resolve().then(() => listeners.message.forEach((heard) => heard({ type: "orders", read: (steps.first && steps.first.read) || 0, files: (steps.first && steps.first.files) || [] })));
    },
    onMessage: { addListener: (heard) => listeners.message.push(heard) },
    onDisconnect: { addListener: (heard) => listeners.disconnect.push(heard) },
  };
  const chrome = {
    runtime: {
      id: ID, lastError: null,
      getManifest: () => ({ version: "0.2.0" }),
      getURL: (name) => `chrome-extension://${ID}/${name}`,
      connectNative: (name) => { connects += 1; if (name !== "com.noiragents.helper") throw new Error("another program was named: " + name); return port; },
      onMessage: { addListener: (heard) => listeners.runtime.push(heard) },
      onStartup: { addListener: (heard) => listeners.startup.push(heard) },
      onInstalled: { addListener: (heard) => listeners.installed.push(heard) },
    },
    storage: { local: {
      get: async (keys) => Object.fromEntries(keys.filter((key) => key in store).map((key) => [key, JSON.parse(JSON.stringify(store[key]))])),
      set: async (change) => { Object.assign(store, JSON.parse(JSON.stringify(change))); },
      remove: async (key) => { delete store[key]; },
    } },
    permissions: {
      contains: async ({ origins }) => origins.every((one) => allowed.has(one)),
      remove: async ({ origins }) => { origins.forEach((one) => allowed.delete(one)); return true; },
      onAdded: { addListener: (heard) => listeners.added.push(heard) },
      onRemoved: { addListener: (heard) => listeners.removed.push(heard) },
    },
    alarms: { create: () => {}, onAlarm: { addListener: (heard) => listeners.alarm.push(heard) } },
  };
  class Clock extends Date {
    constructor(...given) { super(...(given.length ? given : [clock])); }
    static now() { return clock; }
  }
  const sandbox = {
    chrome, URL, AbortController, console, Uint8Array, JSON, Promise, Map, Set, Object, Array, String, Number, Boolean, isFinite, RegExp, Error, TypeError,
    Date: Clock,
    setTimeout: (run) => { timers.push(run); Promise.resolve().then(run); return timers.length; }, // no real waiting: a pause is over at once
    clearTimeout: () => {},
    btoa: (binary) => Buffer.from(binary, "latin1").toString("base64"),
    fetch: async (url, options) => {
      if (steps.loseAt && site.asked.filter((row) => !row.mark).length + 1 === steps.loseAt) gone = true;
      const got = site.answer(String(url), options);
      return { status: got.status, type: got.type, ok: got.ok, headers: { get: (name) => got.headers.get(name) || null }, text: async () => got.body || "", arrayBuffer: async () => { const bytes = got.bytes || Buffer.alloc(0); return bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength); } };
    },
  };
  vm.createContext(sandbox);
  vm.runInContext(SCRIPT, sandbox, { filename: "background.js" });
  const settle = async () => { for (let turn = 0; turn < 400; turn += 1) await new Promise((done) => setImmediate(done)); };
  const fromPopup = (message, sender) => new Promise((done) => {
    const from = sender || { id: ID, url: `chrome-extension://${ID}/popup.html` };
    const taken = listeners.runtime.map((heard) => heard(message, from, done));
    if (!taken.some((one) => one === true)) done("not answered");
  });
  await settle();
  const out = { answers: [] };
  for (const step of steps.steps || []) {
    if (step.orders) listeners.message.forEach((heard) => heard({ type: "orders", read: step.orders.read || 0, files: step.orders.files || [] }));
    if (step.fromNoir) listeners.message.forEach((heard) => heard(step.fromNoir));
    if (step.popup) out.answers.push(await fromPopup(step.popup, step.sender));
    if (step.allow) { step.allow.forEach((one) => allowed.add(one)); for (const heard of listeners.added) await heard({ origins: step.allow }); }
    if (step.takeBack) { step.takeBack.forEach((one) => allowed.delete(one)); for (const heard of listeners.removed) await heard({ origins: step.takeBack }); }
    if (step.minutes) clock += step.minutes * 60 * 1000;
    if (step.lose) { gone = true; }
    if (step.back) { gone = false; }
    if (step.alarm) listeners.alarm.forEach((heard) => heard({ name: "look" }));
    if (step.canvas) Object.assign(made, step.canvas);
    if (step.mark) { site.asked.push({ mark: step.mark }); toNoir.push({ mark: step.mark }); }
    await settle();
  }
  return { asked: site.asked, toNoir, kept: store, allowed: [...allowed], connects, answers: out.answers };
}

(async () => {
  const plays = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
  const told = {};
  for (const [name, steps] of Object.entries(plays)) told[name] = await play(steps);
  process.stdout.write(JSON.stringify(told));
})().catch((error) => { process.stderr.write(String(error && error.stack || error)); process.exit(1); });
