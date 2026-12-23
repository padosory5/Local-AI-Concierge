"use strict";

// Noir's helper. It reads the user's courses on a school site they allowed, with the sign-in this browser already
// has, and hands what it read to Noir on this computer, by the browser's own channel to one named program
// (native messaging). Nothing is sent anywhere else, and nothing of a course is kept in the browser.
//
// What it may ask a site is fixed here, in LISTS: a few of the site's own list addresses, every one a GET on that
// same site. Noir can't hand it an address. Noir can ask for two things only: "read now", and "fetch this file of
// this course", both as numbers; the address a file is at is then asked of the site itself.
//
// It never asks for one assignment by itself (the site counts that as the student opening it), never posts,
// never opens a tab, never signs in, and never gets past a check for a person: a site that turns it away is left
// alone until the user presses Read now in the helper's own window.

const HOST = "com.noiragents.helper";
const VERSION = chrome.runtime.getManifest().version;
const KIND = "canvas";
const EVERY_MS = 30 * 60 * 1000; // a full look about every half hour, while the browser is open
const SLOW_MS = 60 * 60 * 1000; // after a site asks for fewer requests
const PAUSE_MS = 400; // between two requests: one at a time, never a burst
const TIMEOUT_MS = 30 * 1000;
const RELINK_MS = 30 * 1000; // after the line to Noir is lost, how long before it is tried again
const PER_PAGE = 50;
const MOST_PAGES = 10;
const MOST_COURSES = 20;
const MOST_FILE_BYTES = 20 * 1024 * 1024;
const MOST_TEXT = 400 * 1000; // one page's own words, as markup
const GUARD = /^\s*while\(1\);/; // Canvas puts this in front of what it answers a signed-in browser
const A_NUMBER = /^\d{1,24}$/;
const PERSON_CHECK = /captcha|are you a (?:human|robot)|verify (?:that )?you(?:'| a)re (?:a )?human|unusual traffic|cf-challenge|challenge-platform/i;
const SLOWED = /rate limit exceeded/i;
// Where Canvas keeps the files of its courses. Asked for together with the site, on the user's press, so that a
// file an assignment links to can be read. Nothing else is ever fetched from them.
const FILE_STORES = ["https://*.inscloudgate.net/*", "https://*.canvas-user-content.com/*"];
const LISTS = {
  self: () => "/api/v1/users/self",
  courses: () => `/api/v1/courses?enrollment_state=active&include[]=term&include[]=total_scores&include[]=syllabus_body&per_page=${PER_PAGE}`,
  groups: (course) => `/api/v1/courses/${course}/assignment_groups?include[]=assignments&include[]=submission&per_page=${PER_PAGE}`,
  modules: (course) => `/api/v1/courses/${course}/modules?include[]=items&per_page=${PER_PAGE}`,
  file: (course, file) => `/api/v1/courses/${course}/files/${file}`,
};
const STOPS = ["signed_out", "stopped", "slow", "unreached"]; // what ends a reading where it is

let port = null;
let linked = false; // whether Noir's program answered
let unlinked = ""; // why not, in the browser's words
let lost = 0; // when the line was last lost
let orders = { read: 0, files: [] };
let line = Promise.resolve(); // one thing at a time: a reading, or a file
const under = new Set(); // what is in the line already

const now = () => new Date().toISOString();
const wait = (ms) => new Promise((done) => setTimeout(done, ms));
const text = (value, most = 300) => (typeof value === "string" ? value.slice(0, most) : "");
const number = (value) => (typeof value === "number" && isFinite(value) ? value : null);
const ident = (value) => (A_NUMBER.test(String(value)) ? String(value) : "");

/** Whether this is one secure site's address and nothing more. */
function secure(origin) {
  let site = null;
  try { site = new URL(String(origin)); } catch (_) { site = null; }
  return !!site && site.protocol === "https:" && site.origin === origin;
}

// ---- what is kept in the browser: which sites the user allowed and how each stands. Nothing of a course.

async function kept() {
  const held = await chrome.storage.local.get(["sites", "paused", "ordered", "asked"]);
  return { sites: held.sites && typeof held.sites === "object" ? held.sites : {}, paused: held.paused === true, ordered: Number(held.ordered) || 0, asked: text(held.asked, 300) };
}

async function note(origin, change) {
  const { sites } = await kept();
  if (change === null) delete sites[origin];
  else sites[origin] = { kind: KIND, state: "waiting", at: "", why: "", read: 0, tried: 0, next: 0, ...(sites[origin] || {}), ...change };
  await chrome.storage.local.set({ sites });
  await say("status");
}

async function allowed(origin) {
  try { return secure(origin) && (await chrome.permissions.contains({ origins: [origin + "/*"] })) === true; } catch (_) { return false; }
}

// ---- the line to Noir

function drop(mine) {
  if (port !== mine) return;
  port = null; linked = false; lost = Date.now();
}

/** The line to Noir's program, opened when there is none. Where Noir isn't set up the browser closes it at once, so a
line just lost is not tried again straight away: the program would be started over and over. */
function link() {
  if (port) return port;
  if (lost && Date.now() - lost < RELINK_MS) return null;
  let mine = null;
  try {
    mine = chrome.runtime.connectNative(HOST);
  } catch (error) {
    linked = false; lost = Date.now(); unlinked = String((error && error.message) || error);
    return null;
  }
  port = mine;
  mine.onMessage.addListener((message) => { if (port !== mine) return; linked = true; unlinked = ""; heard(message); });
  mine.onDisconnect.addListener(() => {
    unlinked = (chrome.runtime.lastError && chrome.runtime.lastError.message) || "";
    drop(mine);
  });
  // Hello goes down this line only. Noir's program answers it with Noir's orders, and that answer is what says Noir is there.
  standing("hello").then((hello) => { try { mine.postMessage(hello); } catch (_) { drop(mine); } });
  return mine;
}

function send(message) {
  const to = port || link();
  if (!to) return false;
  try { to.postMessage(message); return true; } catch (_) { drop(to); return false; }
}

async function standing(type) {
  const { sites, paused } = await kept();
  return { type, version: VERSION, paused, sites: Object.entries(sites).map(([site, one]) => ({ site, kind: one.kind, state: one.state, at: one.at, why: one.why })) };
}

async function say(type) {
  return send(await standing(type));
}

function heard(message) {
  if (!message || typeof message !== "object" || message.type !== "orders") return;
  const files = Array.isArray(message.files) ? message.files : [];
  orders = { read: Number(message.read) || 0, files: files.filter((one) => one && secure(one.site) && ident(one.course) && ident(one.file)).slice(0, 20) };
  work();
}

// ---- asking a site

/** One GET of one of the site's own list addresses. Says how it went in a word, and hands over what came. */
async function ask(origin, path) {
  await wait(PAUSE_MS);
  const stop = new AbortController();
  const timer = setTimeout(() => stop.abort(), TIMEOUT_MS);
  let answer = null, body = "";
  try {
    // "manual": an answer that points somewhere else (the sign-in page) is not followed.
    answer = await fetch(origin + path, { method: "GET", credentials: "include", redirect: "manual", cache: "no-store", headers: { Accept: "application/json+canvas-string-ids, application/json" }, signal: stop.signal });
    body = await answer.text();
  } catch (_) {
    return { how: "unreached" };
  } finally {
    clearTimeout(timer);
  }
  if (answer.type === "opaqueredirect" || answer.status === 401 || (answer.status >= 300 && answer.status < 400)) return { how: "signed_out" };
  if (answer.status === 429 || (answer.status === 403 && SLOWED.test(body))) return { how: "slow" };
  if (PERSON_CHECK.test(body.slice(0, 20000)) && !/^\s*(?:while\(1\);)?\s*[[{]/.test(body)) return { how: "stopped", why: "It asked to prove a person is there." };
  if (answer.status === 403) return { how: "refused" };
  if (answer.status === 404) return { how: "gone" };
  if (answer.status !== 200) return { how: answer.status >= 500 ? "unreached" : "not_it" };
  let data = null;
  try { data = JSON.parse(body.replace(GUARD, "")); } catch (_) { return { how: "not_it" }; }
  if (data === null || typeof data !== "object") return { how: "not_it" };
  return { how: "ok", data, next: following(origin, answer.headers.get("Link") || "") };
}

/** The next page of a list, only when the site names one of its own list addresses for it. */
function following(origin, header) {
  const found = /<([^>]+)>\s*;\s*rel="next"/.exec(header);
  if (!found) return "";
  let next = null;
  try { next = new URL(found[1], origin); } catch (_) { return ""; }
  return next.origin === origin && next.pathname.startsWith("/api/v1/") ? next.pathname + next.search : "";
}

/** A whole list, page by page. */
async function listed(origin, path) {
  const rows = [];
  let next = path;
  for (let page = 0; next && page < MOST_PAGES; page += 1) {
    const got = await ask(origin, next);
    if (got.how !== "ok") return { how: got.how, why: got.why || "", rows };
    if (!Array.isArray(got.data)) return { how: "not_it", rows };
    rows.push(...got.data);
    next = got.next;
  }
  return { how: "ok", rows, more: Boolean(next) };
}

// ---- what is handed to Noir of each thing: named fields only

function workOf(row) {
  const handed = row.submission && typeof row.submission === "object" ? row.submission : null;
  const types = Array.isArray(row.submission_types) ? row.submission_types.map((one) => text(one, 40)).slice(0, 10) : [];
  const tool = row.external_tool_tag_attributes && typeof row.external_tool_tag_attributes === "object" ? text(row.external_tool_tag_attributes.url, 500) : "";
  return {
    id: ident(row.id), name: text(row.name), description: text(row.description, MOST_TEXT), due_at: text(row.due_at, 40), points_possible: number(row.points_possible),
    submission_types: types, html_url: text(row.html_url, 500), allowed_attempts: number(row.allowed_attempts), locked_for_user: row.locked_for_user === true,
    lock_explanation: text(row.lock_explanation, 1000), quiz: row.is_quiz_assignment === true || types.includes("online_quiz"), tool,
    rubric: Array.isArray(row.rubric) ? row.rubric.slice(0, 30).map((one) => ({ description: text(one && one.description), points: number(one && one.points) })) : [],
    submission: handed ? { workflow_state: text(handed.workflow_state, 40), score: number(handed.score), submitted_at: text(handed.submitted_at, 40), missing: handed.missing === true, late: handed.late === true, excused: handed.excused === true } : null,
  };
}

function courseOf(row) {
  const mine = Array.isArray(row.enrollments) ? row.enrollments.slice(0, 5).map((one) => ({ type: text(one && one.type, 40), computed_current_score: number(one && one.computed_current_score), computed_current_grade: text(one && one.computed_current_grade, 20) })) : [];
  return { id: ident(row.id), name: text(row.name), code: text(row.course_code), term: text(row.term && row.term.name), syllabus: text(row.syllabus_body, MOST_TEXT), enrollments: mine, weighted: row.apply_assignment_group_weights === true };
}

// ---- a reading: every course, its work and its materials

async function read(origin) {
  if (!(await allowed(origin))) { await note(origin, null); return; }
  const { sites } = await kept();
  if (!sites[origin]) return;
  await note(origin, { state: "reading", why: "" });
  const end = (state, why = "", more = {}) => note(origin, { state, why, at: now(), tried: Date.now(), ...more });
  const stops = (how, why) => {
    if (how === "slow") return end("slow", "", { next: Date.now() + SLOW_MS });
    return end(how, why || "");
  };
  // The line to Noir went in the middle: nothing of this reading is kept anywhere, so the site is read again when Noir is back.
  const unsent = () => note(origin, { state: "waiting", why: "", at: now(), tried: 0 });
  const who = await ask(origin, LISTS.self());
  if (who.how !== "ok") return STOPS.includes(who.how) ? stops(who.how, who.why) : end("not_it");
  if (Array.isArray(who.data) || !ident(who.data.id)) return end("not_it");
  const courses = await listed(origin, LISTS.courses());
  if (courses.how !== "ok") return STOPS.includes(courses.how) ? stops(courses.how, courses.why) : end("not_it");
  const report = [{ list: "courses", count: courses.rows.length, more: courses.more === true }];
  const mine = courses.rows.filter((row) => row && typeof row === "object" && ident(row.id) && !row.access_restricted_by_date).slice(0, MOST_COURSES);
  for (const row of mine) {
    const course = { ...courseOf(row), groups: [], modules: [], trouble: {} };
    const groups = await listed(origin, LISTS.groups(course.id));
    if (STOPS.includes(groups.how)) return stops(groups.how, groups.why);
    if (groups.how === "ok") {
      course.groups = groups.rows.filter((one) => one && typeof one === "object").map((one) => ({
        id: ident(one.id), name: text(one.name), weight: number(one.group_weight),
        assignments: (Array.isArray(one.assignments) ? one.assignments : []).filter((work) => work && typeof work === "object" && ident(work.id)).map(workOf),
      }));
    } else course.trouble.groups = groups.how;
    const modules = await listed(origin, LISTS.modules(course.id));
    if (STOPS.includes(modules.how)) return stops(modules.how, modules.why);
    if (modules.how === "ok") {
      course.modules = modules.rows.filter((one) => one && typeof one === "object").slice(0, 200).map((one) => ({
        name: text(one.name), items: (Array.isArray(one.items) ? one.items : []).slice(0, 200).map((item) => ({ title: text(item && item.title), type: text(item && item.type, 40), html_url: text(item && item.html_url, 500), external_url: text(item && item.external_url, 500) })),
      }));
    } else course.trouble.modules = modules.how;
    report.push({ course: course.id, groups: groups.how, work: course.groups.reduce((sum, one) => sum + one.assignments.length, 0), modules: modules.how });
    // A course none of whose lists could be read is not handed over: Noir then keeps what it read of it before.
    if ((groups.how === "ok" || modules.how === "ok") && !send({ type: "course", site: origin, course })) return unsent();
  }
  if (!send({ type: "read", site: origin, kind: KIND, listed: mine.map((row) => ident(row.id)), report })) return unsent();
  return end("read", "", { read: Date.now(), next: 0 });
}

// ---- one file an assignment links to, on Noir's order

async function file(order) {
  const { site, course, file: which } = order;
  const failed = (why) => send({ type: "file", site, course, file: which, failed: why });
  const { sites } = await kept();
  if (!sites[site] || !(await allowed(site))) return; // not a site the user allowed: nothing is asked, and nothing is said
  if (sites[site].state !== "read") return; // it waits until the site has been read: signed out, turned away or slowed, nothing is asked
  const about = await ask(site, LISTS.file(ident(course), ident(which)));
  if (about.how !== "ok") {
    if (STOPS.includes(about.how)) { await note(site, { state: about.how, why: about.why || "", at: now(), tried: Date.now(), ...(about.how === "slow" ? { next: Date.now() + SLOW_MS } : {}) }); return; }
    return failed(about.how === "gone" ? "The site no longer has this file." : about.how === "refused" ? "The site doesn't let you open this file." : "The site didn't say where this file is.");
  }
  const said = about.data;
  if (said.locked_for_user === true) return failed("The file is locked for now.");
  if (number(said.size) !== null && said.size > MOST_FILE_BYTES) return failed("It is too big for Noir to keep.");
  let where = null;
  try { where = new URL(String(said.url || ""), site); } catch (_) { where = null; }
  if (!where || where.protocol !== "https:") return failed("The site didn't say where this file is.");
  await wait(PAUSE_MS);
  let bytes = null;
  try {
    const answer = await fetch(where.href, { method: "GET", credentials: "include", cache: "no-store" });
    if (!answer.ok) return failed("The file couldn't be fetched from where the site keeps it.");
    bytes = new Uint8Array(await answer.arrayBuffer());
  } catch (_) {
    return failed("The file is kept somewhere the helper isn't let read. Open it in your browser and attach it in Noir instead.");
  }
  if (!bytes.length) return failed("It came with nothing in it.");
  if (bytes.length > MOST_FILE_BYTES) return failed("It is too big for Noir to keep.");
  let binary = "";
  for (let at = 0; at < bytes.length; at += 0x8000) binary += String.fromCharCode.apply(null, bytes.subarray(at, at + 0x8000));
  send({ type: "file", site, course, file: which, name: text(said.display_name || said.filename, 200), mime: text(said["content-type"], 100), data: btoa(binary) });
}

// ---- what there is to do, one thing at a time

function queue(key, job) {
  if (under.has(key)) return;
  under.add(key);
  line = line.then(job).catch(() => {}).then(() => { under.delete(key); });
}

async function work(pressed = "") {
  // Nothing is read with nobody to hand it to: what is read is kept nowhere in the browser.
  if (!linked) { link(); return; }
  const { sites, paused, ordered } = await kept();
  const asked = orders.read > ordered;
  if (asked) await chrome.storage.local.set({ ordered: orders.read });
  for (const [origin, one] of Object.entries(sites)) {
    if (origin === pressed) { queue("read " + origin, () => read(origin)); continue; } // the user's own press reads whatever the site last said
    if (paused || one.state === "stopped") continue;
    if (one.next && Date.now() < one.next) continue;
    // A site is tried again half an hour after it was last tried, however that went: signed out, that is one question.
    // One left "reading" by a browser that put this script to sleep in the middle is read again.
    const due = Date.now() - (one.tried || 0) >= EVERY_MS;
    if (asked || due || one.state === "waiting" || one.state === "reading") queue("read " + origin, () => read(origin));
  }
  if (paused) return;
  for (const order of orders.files) queue(`file ${order.site} ${order.course}/${order.file}`, () => file(order));
}

// ---- when it wakes

chrome.alarms.create("look", { periodInMinutes: 1 });
chrome.alarms.onAlarm.addListener(() => { work(); });
chrome.runtime.onStartup.addListener(() => { link(); });
chrome.runtime.onInstalled.addListener(() => { link(); });

// The browser's own question was answered yes for a site the user pressed "Let Noir read this site" on. The little
// window that asked may be gone by now (a browser may close it when it asks), so the yes is heard here.
chrome.permissions.onAdded.addListener(async (added) => {
  const { asked } = await kept();
  if (!asked || !(added.origins || []).includes(asked + "/*")) return; // a site set by hand in the browser's settings is not one the helper was asked to read
  await chrome.storage.local.remove("asked");
  await note(asked, { state: "waiting", why: "", at: now() });
  work(asked);
});
chrome.permissions.onRemoved.addListener(async (removed) => {
  const { sites } = await kept();
  for (const origin of Object.keys(sites)) if ((removed.origins || []).includes(origin + "/*")) await note(origin, null);
});

// The helper's own little window. Never a web page, and never anything inside one.
chrome.runtime.onMessage.addListener((message, sender, respond) => {
  if (!message || typeof message.noir !== "string") return false;
  const own = sender.id === chrome.runtime.id && String(sender.url || "").startsWith(chrome.runtime.getURL("popup.html"));
  if (!own) return false;
  (async () => {
    const origin = String(message.origin || "");
    if (message.noir === "asking" && secure(origin)) await chrome.storage.local.set({ asked: origin });
    if (message.noir === "allowed" && secure(origin) && (await allowed(origin))) {
      await chrome.storage.local.remove("asked");
      const { sites } = await kept();
      if (!sites[origin]) { await note(origin, { state: "waiting", why: "", at: now() }); work(origin); }
    }
    if (message.noir === "read" && secure(origin)) await work(origin);
    if (message.noir === "forget" && secure(origin)) {
      try { await chrome.permissions.remove({ origins: [origin + "/*"] }); } catch (_) { /* it is forgotten here all the same */ }
      await note(origin, null);
    }
    if (message.noir === "pause") { await chrome.storage.local.set({ paused: message.on === true }); await say("status"); if (message.on !== true) work(); }
    link();
    const { sites, paused } = await kept();
    return { version: VERSION, linked, unlinked, paused, sites, stores: FILE_STORES };
  })().then(respond, () => respond({ version: VERSION, linked: false, unlinked: "", paused: false, sites: {}, stores: FILE_STORES }));
  return true; // the answer comes later
});

link(); // Noir's answer to hello brings its orders, and the work starts from there
