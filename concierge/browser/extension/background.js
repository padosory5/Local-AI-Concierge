"use strict";

// Noir's helper. It reads the user's courses on a school site they allowed, with the sign-in this browser already
// has, and hands what it read to Noir on this computer, by the browser's own channel to one named program
// (native messaging). Nothing is sent anywhere else, and nothing of a course is kept in the browser.
//
// What it may ask a site is fixed here, in LISTS: a few of the site's own list addresses, every one a GET on that
// same site. Noir can't hand it an address. Noir can ask for these things only: "read now", "look at this course
// again", and "fetch this file of this course", all as numbers; the address a file is at is then asked of the site itself.
//
// It never asks for one assignment by itself (the site counts that as the student opening it), never posts,
// never signs in, and never gets past a check for a person: a site that turns it away is left alone until the user
// presses Read now in the helper's own window.
//
// Since 25 December 2026 it can do one thing that is more than reading, and only once the user switched it on in Noir:
// when they press "Open the hand-in page" there, it opens that assignment's page in a tab and puts their answer in its
// box, once (`put`). Only where everything matches: that assignment, that person signed in, an empty box, no timer.
// There is no code here that presses anything on a page, Submit least of all: that is always the user.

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
const MOST_COURSES = 20; // read whole at one reading
const MOST_PAST = 80; // courses of terms that are over, handed on by name, term and grade only
const MOST_FILE_BYTES = 20 * 1024 * 1024;
const MOST_TEXT = 400 * 1000; // one page's own words, as markup
const MOST_TYPED = 40 * 1000; // of one answer or post the user typed there, as markup
const MOST_POSTS = 6; // of their posts in one discussion
const MOST_TABS = 60; // the lines of a course's own menu
const MOST_WIKI = 40; // a course's own pages handed on with their words
const MOST_WIKI_TEXT = 300 * 1000; // of all of a course's pages together
const WIKI_TEXT = 60 * 1000; // of one of them
const LATELY_MS = 45 * 24 * 60 * 60 * 1000; // how long after a course ends it is still read whole: its last grades are posted then
const GUARD = /^\s*while\(1\);/; // Canvas puts this in front of what it answers a signed-in browser
const A_NUMBER = /^\d{1,24}$/;
const PERSON_CHECK = /captcha|are you a (?:human|robot)|verify (?:that )?you(?:'| a)re (?:a )?human|unusual traffic|cf-challenge|challenge-platform/i;
const SLOWED = /rate limit exceeded/i;
// Where Canvas keeps the files of its courses. Asked for together with the site, on the user's press, so that a
// file an assignment links to can be read. Nothing else is ever fetched from them.
const BOX_LOOK_MS = 700; // between two looks at a hand-in page for its box
const BOX_LOOKS = 260; // about three minutes: the user may have to press Start Assignment first
const MOST_ANSWER = 120 * 1000; // characters of an answer
const AN_ORDER = /^[0-9a-f]{32}$/;
// What the strip across a hand-in page says. What the user wrote is never in it.
const STRIP = {
  opened: "Your answer goes in the box as soon as this page shows it. Press Start Assignment or Text Entry if you see it.",
  filled: "{version} of {title} is in the box below. Read it, then press Submit yourself. Noir can't.",
  written: "Something is written in the box already, so Noir left it alone. Your answer is copied: press Ctrl V where you want it.",
  person: "Someone else is signed in here than in Noir, so Noir puts nothing in.",
  timed: "This page has a timer on it. Noir puts nothing into timed work.",
  no_box: "Noir found no box here to put your answer in. It is copied: click in the box and press Ctrl V.",
  failed: "Your answer didn't go into the box. It is copied: click in the box and press Ctrl V.",
};
const FILE_STORES = ["https://*.inscloudgate.net/*", "https://*.canvas-user-content.com/*"];
const LISTS = {
  self: () => "/api/v1/users/self",
  courses: () => `/api/v1/courses?enrollment_state=active&include[]=term&include[]=total_scores&include[]=syllabus_body&per_page=${PER_PAGE}`,
  // The courses that are over, by the site's own word: one list. One that ended lately is still read whole; of the rest only
  // the name, the term and the final grade are handed on, and nothing of their work is asked.
  finished: () => `/api/v1/courses?enrollment_state=completed&include[]=term&include[]=total_scores&include[]=syllabus_body&per_page=${PER_PAGE}`,
  groups: (course) => `/api/v1/courses/${course}/assignment_groups?include[]=assignments&include[]=submission&per_page=${PER_PAGE}`,
  modules: (course) => `/api/v1/courses/${course}/modules?include[]=items&per_page=${PER_PAGE}`,
  // The course's own menu (its side tabs: which other sites it sends students to), and its own pages with their words.
  tabs: (course) => `/api/v1/courses/${course}/tabs?per_page=${PER_PAGE}`,
  pages: (course) => `/api/v1/courses/${course}/pages?include[]=body&per_page=${PER_PAGE}`,
  file: (course, file) => `/api/v1/courses/${course}/files/${file}`,
};
const STOPS = ["signed_out", "stopped", "slow", "unreached"]; // what ends a reading where it is

let port = null;
let linked = false; // whether Noir's program answered
let unlinked = ""; // why not, in the browser's words
let lost = 0; // when the line was last lost
let orders = { read: 0, files: [], typed: false, reads: true, looks: [], fill: null };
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

/** Whether an order of Noir's is taken up for the first time. Each is carried out once, also when the browser put this script to sleep in between. */
async function first(id) {
  const held = await chrome.storage.local.get(["taken"]);
  const taken = Array.isArray(held.taken) ? held.taken : [];
  if (taken.includes(id)) return false;
  await chrome.storage.local.set({ taken: [...taken, id].slice(-40) });
  return true;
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
  orders = { read: Number(message.read) || 0, files: files.filter((one) => one && secure(one.site) && ident(one.course) && ident(one.file)).slice(0, 20), typed: message.typed === true,
    // Where Noir reads the site another way, the helper reads nothing: it is there to put answers in when the user presses for it.
    reads: message.reads !== false,
    looks: (Array.isArray(message.looks) ? message.looks : []).filter((one) => one && AN_ORDER.test(String(one.id)) && secure(one.site) && ident(one.course)).slice(0, 20),
    fill: message.fill && typeof message.fill === "object" ? message.fill : null };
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
async function listed(origin, path, most = MOST_PAGES) {
  const rows = [];
  let next = path;
  for (let page = 0; next && page < most; page += 1) {
    const got = await ask(origin, next);
    if (got.how !== "ok") return { how: got.how, why: got.why || "", rows };
    if (!Array.isArray(got.data)) return { how: "not_it", rows };
    rows.push(...got.data);
    next = got.next;
  }
  return { how: "ok", rows, more: Boolean(next) };
}

// ---- what is handed to Noir of each thing: named fields only

/** What the user typed there as this piece of work: their answer in the site's own box, or their own posts in its discussion. The list of
 *  assignments carries both already, so nothing more is asked of the site. Never a quiz's answers, and never a post of anyone else's. */
function typedOf(handed) {
  if (handed.submission_type === "online_text_entry") return [text(handed.body, MOST_TYPED)].filter((one) => one.trim());
  const mine = ident(handed.user_id);
  if (handed.submission_type !== "discussion_topic" || !mine || !Array.isArray(handed.discussion_entries)) return [];
  return handed.discussion_entries.filter((one) => one && typeof one === "object" && ident(one.user_id) === mine).slice(0, MOST_POSTS).map((one) => text(one.message, MOST_TYPED)).filter((one) => one.trim());
}

function workOf(row) {
  const handed = row.submission && typeof row.submission === "object" ? row.submission : null;
  const types = Array.isArray(row.submission_types) ? row.submission_types.map((one) => text(one, 40)).slice(0, 10) : [];
  // Only where Noir says the user agreed to that too (`orders.typed`): without it, what they typed is dropped here as it always was.
  const typed = handed && orders.typed ? typedOf(handed) : [];
  const tool = row.external_tool_tag_attributes && typeof row.external_tool_tag_attributes === "object" ? text(row.external_tool_tag_attributes.url, 500) : "";
  return {
    id: ident(row.id), name: text(row.name), description: text(row.description, MOST_TEXT), due_at: text(row.due_at, 40), points_possible: number(row.points_possible),
    submission_types: types, html_url: text(row.html_url, 500), allowed_attempts: number(row.allowed_attempts), locked_for_user: row.locked_for_user === true,
    lock_explanation: text(row.lock_explanation, 1000), quiz: row.is_quiz_assignment === true || types.includes("online_quiz"), tool,
    rubric: Array.isArray(row.rubric) ? row.rubric.slice(0, 30).map((one) => ({ description: text(one && one.description), points: number(one && one.points) })) : [],
    omit: row.omit_from_final_grade === true, grading_type: text(row.grading_type, 40),
    // How it is handed in: until when, the kinds of file it takes, and whether one hands it in for a group.
    lock_at: text(row.lock_at, 40), extensions: Array.isArray(row.allowed_extensions) ? row.allowed_extensions.map((one) => text(one, 12)).slice(0, 20) : [], group: Boolean(ident(row.group_category_id)),
    submission: handed ? { workflow_state: text(handed.workflow_state, 40), score: number(handed.score), submitted_at: text(handed.submitted_at, 40), missing: handed.missing === true, late: handed.late === true, excused: handed.excused === true, attempt: number(handed.attempt), extra: number(handed.extra_attempts), ...(typed.length ? { typed } : {}) } : null,
  };
}

/** When a course runs: its term's dates where the term has any, else the course's own. */
function span(row) {
  const term = row && row.term && typeof row.term === "object" ? row.term : {};
  const at = (value) => { const when = Date.parse(typeof value === "string" ? value : ""); return isNaN(when) ? null : when; };
  const termed = Boolean(term.start_at || term.end_at);
  return { start: at(termed ? term.start_at : row.start_at), end: at(termed ? term.end_at : row.end_at) };
}

/** Which courses are read whole: every one that is not over, and those of the newest term that has begun (between two
 *  terms that is the one just ended). The work of a course of a term long over is never asked for. */
function live(rows, at) {
  const spans = rows.map(span);
  const begun = spans.filter((one) => one.start !== null && one.start <= at).map((one) => one.start);
  const newest = begun.length ? Math.max(...begun) : null;
  return rows.map((row, index) => spans[index].end === null || spans[index].end >= at || (newest !== null && spans[index].start === newest));
}

/** The rules a part of the grade keeps (its lowest scores dropped), as numbers only. */
function rulesOf(rules) {
  if (!rules || typeof rules !== "object") return {};
  const count = (value) => (Number.isInteger(value) && value > 0 && value < 50 ? value : 0);
  return { drop_lowest: count(rules.drop_lowest), drop_highest: count(rules.drop_highest), never_drop: (Array.isArray(rules.never_drop) ? rules.never_drop : []).map(ident).filter(Boolean).slice(0, 50) };
}

function courseOf(row, skipped = "", over = false) {
  const term = row.term && typeof row.term === "object" ? row.term : {};
  const mine = Array.isArray(row.enrollments) ? row.enrollments.slice(0, 5).map((one) => ({ type: text(one && one.type, 40), computed_current_score: number(one && one.computed_current_score), computed_current_grade: text(one && one.computed_current_grade, 20), computed_final_score: number(one && one.computed_final_score), computed_final_grade: text(one && one.computed_final_grade, 20) })) : [];
  return { id: ident(row.id), name: text(row.name), code: text(row.course_code), term: text(term.name, 60), term_start: text(term.start_at, 40), term_end: text(term.end_at, 40), start: text(row.start_at, 40), end: text(row.end_at, 40),
    syllabus: skipped ? "" : text(row.syllabus_body, MOST_TEXT), enrollments: mine, weighted: row.apply_assignment_group_weights === true, hides_total: row.hide_final_grades === true, ...(skipped ? { skipped } : {}), ...(over ? { over: true } : {}) };
}

/** A course's own menu, as the site lists it: each line's name, whether it is the site's own or leads to another site, and whether it is hidden. */
function tabsOf(rows) {
  return rows.filter((one) => one && typeof one === "object").slice(0, MOST_TABS).map((one) => ({ id: text(one.id, 80), label: text(one.label, 120), type: text(one.type, 20), html_url: text(one.html_url, 500), hidden: one.hidden === true }));
}

/** A course's own pages, its front page first: each one's title and its words, as much as there is room for. */
function wikiOf(rows) {
  let room = MOST_WIKI_TEXT;
  const pages = rows.filter((one) => one && typeof one === "object");
  return [...pages.filter((one) => one.front_page === true), ...pages.filter((one) => one.front_page !== true)].slice(0, MOST_WIKI).map((one) => {
    const body = text(one.body, Math.min(WIKI_TEXT, room));
    room -= body.length;
    return { title: text(one.title, 200), url: text(one.url, 200), front: one.front_page === true, body };
  });
}

/** The parts of a course's grade with the work in each, as the site lists them. */
const groupsOf = (rows) => rows.filter((one) => one && typeof one === "object").map((one) => ({
  id: ident(one.id), name: text(one.name), weight: number(one.group_weight), rules: rulesOf(one.rules),
  assignments: (Array.isArray(one.assignments) ? one.assignments : []).filter((work) => work && typeof work === "object" && ident(work.id)).map(workOf),
}));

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
  const open = courses.rows.filter((row) => row && typeof row === "object" && ident(row.id) && !row.access_restricted_by_date);
  const at = Date.now();
  // A course that ended lately is still read whole: its last grades are posted after it ends, and the site calls it over the day its term closes.
  const lately = (row) => { const end = span(row).end; return end !== null && end < at && end >= at - LATELY_MS; };
  const whole = live(open, at).map((yes, index) => yes || lately(open[index]));
  const mine = open.filter((row, index) => whole[index]).map((row) => [row, false]);
  // A course the site still lists as open though its term is long over: handed on by its name, term and grade, and none of its work is asked for.
  const over = open.filter((row, index) => !whole[index]);
  // The courses that are over, by the site's own word: one more list.
  const finished = await listed(origin, LISTS.finished());
  if (STOPS.includes(finished.how)) return stops(finished.how, finished.why);
  report.push({ list: "finished", how: finished.how, count: finished.rows.length });
  // Shut to the student by its dates: it says neither its name nor its grade any more. What was read of it before is kept, and nothing is handed over in its place.
  const shut = courses.rows.filter((row) => row && typeof row === "object" && ident(row.id) && row.access_restricted_by_date).map((row) => ident(row.id));
  const known = new Set([...open.map((row) => ident(row.id)), ...shut]);
  for (const row of finished.rows) {
    if (!row || typeof row !== "object" || !ident(row.id) || known.has(ident(row.id))) continue;
    known.add(ident(row.id));
    if (row.access_restricted_by_date) shut.push(ident(row.id)); else if (lately(row)) mine.push([row, true]); else over.push(row);
  }
  // More than are read at one reading: first those of a term that is running, then those that have a term at all. An organisation's or a training's shell has none.
  const rank = ([row]) => { const { start, end } = span(row); return end === null ? 2 : (start || 0) <= at && end >= at ? 0 : 1; };
  const first = new Set(mine.map((one, nth) => [rank(one), nth]).sort((one, other) => one[0] - other[0] || one[1] - other[1]).slice(0, MOST_COURSES).map(([, nth]) => nth));
  const read = mine.filter((one, nth) => first.has(nth));
  const left = mine.filter((one, nth) => !first.has(nth)).map(([row]) => text(row.name, 80) || text(row.course_code, 80));
  const past = over.slice(0, MOST_PAST);
  for (const row of past) if (!send({ type: "course", site: origin, course: { ...courseOf(row, "past"), groups: [], modules: [], trouble: {} } })) return unsent();
  for (const [row, ended] of read) {
    const course = { ...courseOf(row, "", ended), groups: [], modules: [], tabs: [], pages: [], trouble: {} };
    const groups = await listed(origin, LISTS.groups(course.id));
    if (STOPS.includes(groups.how)) return stops(groups.how, groups.why);
    if (groups.how === "ok") course.groups = groupsOf(groups.rows); else course.trouble.groups = groups.how;
    const modules = await listed(origin, LISTS.modules(course.id));
    if (STOPS.includes(modules.how)) return stops(modules.how, modules.why);
    if (modules.how === "ok") {
      course.modules = modules.rows.filter((one) => one && typeof one === "object").slice(0, 200).map((one) => ({
        name: text(one.name), items: (Array.isArray(one.items) ? one.items : []).slice(0, 200).map((item) => ({ title: text(item && item.title), type: text(item && item.type, 40), html_url: text(item && item.html_url, 500), external_url: text(item && item.external_url, 500),
          // Which of the course's files a line of its materials is, so a syllabus kept there can be read as one linked from its own page is.
          file: item && item.type === "File" ? ident(item.content_id) : "" })),
      }));
    } else course.trouble.modules = modules.how;
    const tabs = await listed(origin, LISTS.tabs(course.id), 1);
    if (STOPS.includes(tabs.how)) return stops(tabs.how, tabs.why);
    if (tabs.how === "ok") course.tabs = tabsOf(tabs.rows); else course.trouble.tabs = tabs.how;
    const pages = await listed(origin, LISTS.pages(course.id), 2);
    if (STOPS.includes(pages.how)) return stops(pages.how, pages.why);
    if (pages.how === "ok") course.pages = wikiOf(pages.rows); else course.trouble.pages = pages.how;
    report.push({ course: course.id, groups: groups.how, work: course.groups.reduce((sum, one) => sum + one.assignments.length, 0), modules: modules.how, tabs: tabs.how, pages: pages.how });
    // A course none of whose lists could be read is not handed over: Noir then keeps what it read of it before.
    if ((groups.how === "ok" || modules.how === "ok") && !send({ type: "course", site: origin, course })) return unsent();
  }
  if (!send({ type: "read", site: origin, kind: KIND, listed: [...[...read.map(([row]) => row), ...past].map((row) => ident(row.id)), ...shut], report, me: ident(who.data.id), ...(finished.how === "ok" ? {} : { partly: true }) })) return unsent();
  return end("read", leftOut(left), { read: Date.now(), next: 0 });
}

/** What is said of the courses a reading had no room for. */
function leftOut(names) {
  if (!names.length) return "";
  return `It reads ${MOST_COURSES} courses at most. Not read: ${names.slice(0, 3).join(", ")}${names.length > 3 ? ` and ${names.length - 3} more` : ""}`;
}

// ---- one course's work again, between two readings: after the user opened a hand-in page there

async function look(order) {
  const { id, site, course } = order;
  const { sites } = await kept();
  if (!sites[site] || sites[site].state !== "read" || !(await allowed(site)) || !(await first(id))) return;
  const who = await ask(site, LISTS.self());
  if (who.how === "ok" && (Array.isArray(who.data) || !ident(who.data.id))) return;
  const groups = who.how === "ok" ? await listed(site, LISTS.groups(ident(course))) : who;
  if (STOPS.includes(groups.how)) { await note(site, { state: groups.how, why: groups.why || "", at: now(), tried: Date.now(), ...(groups.how === "slow" ? { next: Date.now() + SLOW_MS } : {}) }); return; }
  if (groups.how === "ok") send({ type: "look", site, course: ident(course), me: ident(who.data.id), groups: groupsOf(groups.rows) });
}

// ---- the user's answer in a hand-in page's box, on their press in Noir

/** Runs inside the page, in the page's own world, since its editor is the page's: says "wait" while there is no box yet, "filled",
or why it was left alone. It reads the page's headings and whether the box is empty, and changes nothing but that box. */
function putIn(told) {
  const words = (value) => String(value || "").replace(/\s+/g, " ").trim().toLowerCase();
  if (document.readyState === "loading") return "wait";
  const names = [...document.querySelectorAll("h1, h2")].map((one) => words(one.textContent)).concat(words(document.title));
  if (!names.some((one) => one.includes(words(told.title)))) return "wait";
  if (document.querySelector(".time_running, .timer, [data-testid='timer']")) return "timed";
  // The two boxes there are: the older hand-in page's and the newer one's, each an editor in a frame of its own.
  const id = ["submission_body", "textentry_text"].find((one) => { const frame = document.getElementById(one + "_ifr"); return frame && frame.getClientRects().length > 0; });
  const frame = id && document.getElementById(id + "_ifr");
  const body = frame && frame.contentDocument && frame.contentDocument.body;
  if (!body || !body.isContentEditable) return "wait";
  if (words(body.textContent) || body.querySelector("img, iframe, video, audio, table, hr")) return "written";
  // Only the marks an answer of Noir's has, and none of their settings: the words are what goes in.
  const inert = new DOMParser().parseFromString(told.html, "text/html");
  const MARKS = ["P", "STRONG", "EM", "CODE", "PRE", "UL", "OL", "LI", "TABLE", "TBODY", "TR", "TD", "BR"];
  for (const one of [...inert.body.querySelectorAll("*")]) {
    if (!MARKS.includes(one.tagName)) { one.replaceWith(inert.createTextNode(one.textContent)); continue; }
    for (const name of one.getAttributeNames()) if (!(one.tagName === "OL" && name === "start")) one.removeAttribute(name);
  }
  const clean = inert.body.innerHTML;
  const editor = window.tinymce && typeof window.tinymce.get === "function" ? window.tinymce.get(id) : null;
  if (editor) { editor.focus(); editor.insertContent(clean); for (const name of ["input", "change"]) if (typeof editor.fire === "function") editor.fire(name); }
  else { body.focus(); frame.contentDocument.execCommand("insertHTML", false, clean); }
  return words(body.textContent) ? "filled" : "failed";
}

/** Runs inside the page, apart from it: the strip across its top that says what Noir did there, with a way to put it away. */
function strip(says) {
  let host = document.getElementById("noir-strip");
  if (!host) {
    host = document.createElement("div");
    host.id = "noir-strip";
    host.attachShadow({ mode: "open" });
    document.body.prepend(host);
  }
  const bar = document.createElement("div");
  bar.setAttribute("role", "status");
  bar.style.cssText = "display:flex;align-items:center;gap:20px;padding:12px 24px;background:#0e0e10;color:#eceaf0;font:14.5px/1.5 'Segoe UI',system-ui,sans-serif";
  const name = document.createElement("b"), text = document.createElement("span"), hide = document.createElement("button");
  name.textContent = "Noir"; name.style.cssText = "font:22px/1 Georgia,serif;font-weight:400";
  text.textContent = says; text.style.flex = "1";
  hide.textContent = "Hide"; hide.type = "button"; hide.style.cssText = "padding:5px 14px;border:1px solid #3a3a42;border-radius:9px;background:none;color:inherit;font:inherit;font-size:13px;cursor:pointer";
  hide.addEventListener("click", () => host.remove());
  bar.append(name, text, hide);
  host.shadowRoot.replaceChildren(bar);
}

async function put(order) {
  const id = String(order.id), site = String(order.site), course = ident(order.course), assignment = ident(order.assignment), user = ident(order.user);
  const html = typeof order.html === "string" ? order.html : "", title = text(order.title, 300);
  const { sites, paused } = await kept();
  // Not a site the user let the helper into, or an order that is not whole: nothing is opened, and Noir opens the page by itself.
  if (paused || !AN_ORDER.test(id) || !secure(site) || !sites[site] || !(await allowed(site)) || !course || !assignment || !user || !title.trim() || !html || html.length > MOST_ANSWER) return;
  if (!(await first(id))) return;
  const path = `/courses/${course}/assignments/${assignment}`;
  const tab = await chrome.tabs.create({ url: `${site}${path}#submit`, active: true });
  try { await chrome.windows.update(tab.windowId, { focused: true }); } catch (_) { /* the page is open all the same */ }
  const tell = (how) => send({ type: "filled", id, how });
  tell("opened");
  const show = async (how) => {
    const says = (STRIP[how] || "").replace("{version}", text(order.says, 40) || "Your answer").replace("{title}", title);
    if (says) try { await chrome.scripting.executeScript({ target: { tabId: tab.id }, func: strip, args: [says] }); } catch (_) { /* a page that can't be written on says nothing */ }
  };
  const end = async (how) => { tell(how); await show(how); };
  const who = await ask(site, LISTS.self());
  if (who.how === "signed_out") return tell("signed_out");
  if (who.how !== "ok" || Array.isArray(who.data) || !ident(who.data.id)) return end("no_box");
  if (ident(who.data.id) !== user) return end("person");
  let said = false;
  for (let looked = 0; looked < BOX_LOOKS; looked += 1) {
    await wait(BOX_LOOK_MS);
    let at = null;
    try { at = await chrome.tabs.get(tab.id); } catch (_) { return tell("no_box"); } // the user closed it
    if (at.status !== "complete") continue;
    let there = null;
    try { there = new URL(at.url || ""); } catch (_) { there = null; }
    if (!there || there.origin !== site || there.pathname.replace(/\/$/, "") !== path) return tell("other"); // they went somewhere else in it
    let got = null;
    try { [got] = await chrome.scripting.executeScript({ target: { tabId: tab.id }, world: "MAIN", func: putIn, args: [{ title, html }] }); } catch (_) { got = null; }
    const how = got && got.result;
    if (how && how !== "wait") return end(how);
    if (!said) { said = true; await show("opened"); }
  }
  return end("no_box");
}

// ---- one file an assignment links to, on Noir's order

const ELSEWHERE = "The file is kept somewhere the helper isn't let read. Open it in your browser and attach it in Noir instead.";

/** Whether a file is where it may be read from: the site itself, or one of the two stores Canvas keeps files in. */
function keeps(site, where) {
  return where.protocol === "https:" && (where.origin === site || FILE_STORES.some((one) => where.hostname.endsWith(one.slice("https://*".length, -"/*".length))));
}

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
  if (!keeps(site, where)) return failed(ELSEWHERE);
  await wait(PAUSE_MS);
  let bytes = null;
  try {
    const answer = await fetch(where.href, { method: "GET", credentials: "include", cache: "no-store" });
    let from = null;
    try { from = new URL(answer.url || where.href); } catch (_) { from = null; }
    if (!from || !keeps(site, from)) return failed(ELSEWHERE); // it was sent on to somewhere else
    if (!answer.ok) return failed("The file couldn't be fetched from where the site keeps it.");
    bytes = new Uint8Array(await answer.arrayBuffer());
  } catch (_) {
    return failed(ELSEWHERE);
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
  // The user pressed for this one in Noir and is waiting: it goes beside whatever else is under way.
  if (orders.fill) { const fill = orders.fill; orders.fill = null; put(fill).catch(() => {}); }
  const { sites, paused, ordered } = await kept();
  if (!orders.reads) {
    for (const [origin, one] of Object.entries(sites)) if (one.state !== "fills") await note(origin, { state: "fills", why: "", at: now() });
    return;
  }
  const asked = orders.read > ordered;
  if (asked) await chrome.storage.local.set({ ordered: orders.read });
  for (const [origin, one] of Object.entries(sites)) {
    if (origin === pressed) { queue("read " + origin, () => read(origin)); continue; } // the user's own press reads whatever the site last said
    if (paused || one.state === "stopped") continue;
    if (one.next && Date.now() < one.next) continue;
    // A site is tried again half an hour after it was last tried, however that went: signed out, that is one question.
    // One left "reading" by a browser that put this script to sleep in the middle is read again.
    const due = Date.now() - (one.tried || 0) >= EVERY_MS;
    if (asked || due || ["waiting", "reading", "fills"].includes(one.state)) queue("read " + origin, () => read(origin));
  }
  if (paused) return;
  for (const order of orders.looks) queue(`look ${order.id}`, () => look(order));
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
    return { version: VERSION, linked, unlinked, paused, sites, reads: orders.reads, stores: orders.reads ? FILE_STORES : [] };
  })().then(respond, () => respond({ version: VERSION, linked: false, unlinked: "", paused: false, sites: {}, stores: FILE_STORES }));
  return true; // the answer comes later
});

link(); // Noir's answer to hello brings its orders, and the work starts from there
