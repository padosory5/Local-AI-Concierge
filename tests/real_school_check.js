"use strict";

// Plays the real-school check's probe (evals/school/real-school-check/helper/probe.js) with no browser and no network,
// against a made-up Canvas, Gradescope and Panopto, and prints every report as JSON for tests/test_real_school_check.py.
// Its background script (background.js) is played too, against a stand-in for the browser that holds what the helper
// is let reach and writes down every question the script asks.
//
// Everything in the made-up answers that a report must never hold carries a marker: every free string has "SECRET" in
// it (a host has it in small letters, as hosts are written), and every id, score and other number has 777 in it. The few
// values that carry none are ones a shape is worked out from: words on the probe's own lists, and the types of files,
// which are listed in PLAIN. So the test can say flatly that no marker is anywhere in a report.
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const HELPER = process.env.NOIR_CHECK || path.join(__dirname, "..", "evals", "school", "real-school-check", "helper");
const box = { URL, setTimeout, console };
vm.createContext(box);
vm.runInContext(fs.readFileSync(path.join(HELPER, "probe.js"), "utf8"), box, { filename: "probe.js" });
const check = box.noirCheck;

// ------------------------------------------------------------ a page made of plain objects, with the selectors the probe uses

const VOID = new Set(["area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"]);
const decode = (text) => text.replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&amp;/g, "&");

function compound(text) {
  const out = { tag: "", id: "", classes: [], attrs: [] };
  let rest = text;
  const tag = /^([a-zA-Z][\w-]*|\*)/.exec(rest);
  if (tag) { out.tag = tag[1] === "*" ? "" : tag[1].toUpperCase(); rest = rest.slice(tag[0].length); }
  while (rest) {
    let found;
    if ((found = /^#([\w-]+)/.exec(rest))) out.id = found[1];
    else if ((found = /^\.([\w-]+)/.exec(rest))) out.classes.push(found[1]);
    else if ((found = /^\[([\w-]+)(?:([\^$*]?=)["']?([^"'\]]*)["']?)?\]/.exec(rest))) out.attrs.push({ name: found[1], how: found[2] || "", value: found[3] || "" });
    else throw new Error(`a selector this stand-in page doesn't know: ${text}`);
    rest = rest.slice(found[0].length);
  }
  return out;
}
const compile = (selector) => selector.split(",").map((one) => one.trim().split(/\s+/).map(compound));

class El {
  constructor(tag, attrs, parent) { Object.assign(this, { tagName: tag.toUpperCase(), attrs, kids: [], parent }); }
  getAttribute(name) { return Object.prototype.hasOwnProperty.call(this.attrs, name) ? this.attrs[name] : null; }
  get textContent() { return this.kids.map((kid) => (typeof kid === "string" ? kid : kid.textContent)).join(""); }
  get children() { return this.kids.filter((kid) => typeof kid !== "string"); }
  is(part) {
    if (part.tag && part.tag !== this.tagName) return false;
    if (part.id && this.getAttribute("id") !== part.id) return false;
    const classes = String(this.getAttribute("class") || "").split(/\s+/);
    if (!part.classes.every((name) => classes.includes(name))) return false;
    return part.attrs.every(({ name, how, value }) => {
      const has = this.getAttribute(name);
      if (has === null) return false;
      return how === "" || (how === "=" && has === value) || (how === "^=" && has.startsWith(value)) || (how === "$=" && has.endsWith(value)) || (how === "*=" && has.includes(value));
    });
  }
  matches(parts) {
    if (!this.is(parts[parts.length - 1])) return false;
    let up = this.parent;
    for (let at = parts.length - 2; at >= 0; at -= 1) {
      while (up && !(up instanceof El && up.tagName !== "#DOCUMENT" && up.is(parts[at]))) up = up.parent;
      if (!up) return false;
      up = up.parent;
    }
    return true;
  }
  querySelectorAll(selector) {
    const wanted = compile(selector), out = [];
    const walk = (node) => node.kids.forEach((kid) => {
      if (typeof kid === "string") return;
      if (wanted.some((parts) => kid.matches(parts))) out.push(kid);
      walk(kid);
    });
    walk(this);
    return out;
  }
  querySelector(selector) { return this.querySelectorAll(selector)[0] || null; }
}

function parse(markup) {
  const doc = new El("#document", {}, null);
  let at = doc, found;
  const token = /<!--[\s\S]*?-->|<!doctype[^>]*>|<\/([a-zA-Z][\w:-]*)\s*>|<([a-zA-Z][\w:-]*)((?:"[^"]*"|'[^']*'|[^>"'])*)>|([^<]+)/gi;
  while ((found = token.exec(markup))) {
    const [, close, open, rest, text] = found;
    if (text !== undefined) at.kids.push(decode(text));
    else if (close) {
      let up = at;
      while (up && up.tagName !== close.toUpperCase()) up = up.parent;
      if (up && up.parent) at = up.parent;
    } else if (open) {
      const attrs = {};
      String(rest || "").replace(/([^\s=/]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'>]+)))?/g, (_, name, a, b, c) => { attrs[name.toLowerCase()] = decode(a !== undefined ? a : b !== undefined ? b : c || ""); return ""; });
      const el = new El(open, attrs, at);
      at.kids.push(el);
      const name = open.toLowerCase();
      if (name === "script" || name === "style") {
        const end = markup.toLowerCase().indexOf(`</${name}`, token.lastIndex);
        const stop = end < 0 ? markup.length : end;
        el.kids.push(markup.slice(token.lastIndex, stop));
        token.lastIndex = stop;
        at = el;
      } else if (!VOID.has(name) && !/\/\s*$/.test(rest || "")) at = el;
    }
  }
  return doc;
}

/** The page the check is pressed on: where it is, and what is on it. */
function pageAt(address, markup, base) {
  const at = new URL(address);
  return Object.assign(parse(markup || "<html><body><p>SECRET page</p></body></html>"), { location: { origin: at.origin, hostname: at.hostname, pathname: at.pathname, protocol: at.protocol, search: at.search }, baseURI: base || address });
}

// ------------------------------------------------------------ a made-up site: it answers, and writes down everything it is asked

const JSON_TYPE = "application/json; charset=utf-8";
const answer = (status, body, more = {}) => ({ status, body, ...more });
const NOT_FOUND = answer(404, { errors: [{ message: "SECRET The specified resource does not exist." }] });

function siteOf(origin, routes) {
  const asked = [];
  let open = 0, most = 0;
  const fetch = async (address, init = {}) => {
    asked.push({ address: String(address), method: init.method === undefined ? "(none given)" : init.method, credentials: init.credentials, mode: init.mode, redirect: init.redirect,
      body: init.body !== undefined, headers: Object.keys(init.headers || {}), accept: (init.headers || {}).Accept });
    open += 1;
    most = Math.max(most, open);
    await new Promise((done) => setImmediate(done));
    open -= 1;
    const at = new URL(address, origin);
    let route = routes[at.pathname];
    if (typeof route === "function") route = route(asked.length, at, init);
    if (route === "fails") throw new TypeError(`SECRET Failed to fetch ${at.href}`);
    route = route || NOT_FOUND;
    const data = typeof route.body !== "string";
    const text = (route.guard ? "while(1);" : "") + (data ? JSON.stringify(route.body) : route.body);
    const headers = { "content-type": data ? JSON_TYPE : "text/html; charset=utf-8", "x-rate-limit-remaining": "677.777", "x-request-cost": "0.0777", ...(route.headers || {}) };
    return { status: route.status, ok: route.status >= 200 && route.status < 300, redirected: !!route.redirected, url: route.url || at.href, type: "basic",
      headers: { get: (name) => (name.toLowerCase() in headers ? headers[name.toLowerCase()] : null) }, text: async () => text };
  };
  return { fetch, asked, most: () => most };
}

// ------------------------------------------------------------ the made-up Canvas

const CANVAS = "https://canvas.secret-school.test";
const LEARN = "https://learn.secret-school.test"; // a Canvas told only by what is on its page
const NEWS = "https://news.secret-site.test";
const WHEN = "SECRET-2777-12-25T07:59:00Z";
// "internal" and "external" are Canvas's own words for a tab, which the probe compares and never writes down.
const PLAIN = ["application/pdf", "application/vnd.openxmlformats-officedocument.presentationml.presentation", "image/png", "ppt", "text/csv", "internal", "external"];
const long = (n) => `<p>SECRET ${"words of a syllabus ".repeat(Math.ceil(n / 20))}</p>`.slice(0, n);

const SELF = { id: 17771, name: "SECRET Student", sortable_name: "Student, SECRET", short_name: "SECRET", avatar_url: `${CANVAS}/images/SECRET.png`, created_at: WHEN, locale: null,
  effective_locale: "SECRET-en", permissions: { can_update_name: false }, "SECRET odd key": "SECRET value", a_field_name_far_too_long_to_be_one_of_canvas_own_names_SECRET: 1777, "777": "SECRET" };

const enrolment = (more) => ({ type: "SECRET-student", role: "SECRET-StudentEnrollment", user_id: 17771, enrollment_state: "SECRET-active", ...more });
// A text with links in it: two to files of this site, one to a page of it, two to outside sites, and two that are no link to anywhere.
const LINKS = `<p><a href="/courses/1777/files/61777/download?wrap=1">SECRET slides</a> <a href="${CANVAS}/courses/1777/files/62777">SECRET notes</a> <a href="/courses/1777/pages/secret-page-777">SECRET page</a>`
  + ' <a href="https://www.youtube.com/watch?v=SECRET777">SECRET video</a> <a href="https://blog.secret-professor.test/post-777">SECRET blog</a> <a href="mailto:SECRET@secret-school.test">SECRET</a> <a name="SECRET-777">SECRET</a></p>';
const SCHEME = [{ name: "SECRET A", value: 0.9777 }, { name: "SECRET B", value: 0.8777 }];
const COURSES = [
  { id: 1777, name: "SECRET Biology", course_code: "SECRET 201", workflow_state: "available", syllabus_body: long(3000) + LINKS, grading_standard_id: 5777, apply_assignment_group_weights: true,
    grading_scheme: SCHEME, hide_final_grades: false, time_zone: "SECRET/Zone", term: { id: 9777, name: "SECRET Winter", start_at: WHEN, end_at: WHEN },
    enrollments: [enrolment({ type: "student", computed_current_score: 87.777, computed_final_score: 80.777, computed_current_grade: "SECRET B+", computed_final_grade: "SECRET B" })],
    calendar: { ics: `${CANVAS}/feeds/calendars/course_SECRET.ics` } },
  { id: 2777, name: "SECRET Maths", course_code: "SECRET 240", workflow_state: "available", syllabus_body: "", grading_standard_id: null, apply_assignment_group_weights: false,
    grading_scheme: null, hide_final_grades: true, term: { id: 9777, name: "SECRET Winter", start_at: WHEN, end_at: WHEN },
    enrollments: [enrolment({ computed_current_score: null, computed_final_score: null })] },
  { id: 3777, name: "SECRET English", course_code: "SECRET 110", workflow_state: "SECRET-state", syllabus_body: null, grading_standard_id: null, apply_assignment_group_weights: false,
    enrollments: [enrolment({})] },
  { id: 4777, access_restricted_by_date: true },
];

const handed = (state, score) => ({ id: 21777, assignment_id: 11777, user_id: 17771, workflow_state: state, score, grade: score === null ? null : "SECRET 9.777", submitted_at: WHEN, attempt: 1777, late: false, missing: false });
const work = (id, more) => ({ id, name: "SECRET Problem set", html_url: `${CANVAS}/courses/1777/assignments/${id}`, due_at: WHEN, points_possible: 10.777, position: 1777, ...more });
const GROUPS = [
  { id: 31777, name: "SECRET Homework", position: 1777, group_weight: 30.777, rules: { drop_lowest: 1777 }, assignments: [
    work(11777, { description: "<p>SECRET " + "x".repeat(60) + ' <a href="https://docs.google.com/document/d/SECRET777/edit">SECRET doc</a></p>', grading_type: "points", submission_types: ["online_upload", "online_text_entry"], allowed_attempts: -1, locked_for_user: false,
      rubric: [{ id: "SECRET_criterion", points: 5.777, description: "SECRET criterion", ratings: [{ id: "SECRET_rating", points: 5.777, description: "SECRET full marks" }] }],
      submission: handed("graded", 9.777) }),
    work(12777, { description: null, due_at: null, grading_type: "percent", submission_types: ["external_tool"], allowed_attempts: 1, locked_for_user: true, lock_explanation: "SECRET locked until later",
      external_tool_tag_attributes: { url: "https://www.gradescope.com/auth/lti/SECRET", new_tab: true, resource_link_id: "SECRET-777", content_id: 8777 }, submission: handed("unsubmitted", null) }),
    work(13777, { description: long(2500), grading_type: "letter_grade", submission_types: ["online_quiz"], allowed_attempts: 3, quiz_id: 14777, submission: handed("submitted", null) }),
  ] },
  { id: 32777, name: "SECRET Labs", position: 2777, group_weight: 0, rules: {}, assignments: [
    work(15777, { description: "<p>SECRET open the tool and do the lab there</p>", grading_type: "SECRET_grading", submission_types: ["external_tool", "SECRET_new_type"], allowed_attempts: null, points_possible: null,
      external_tool_tag_attributes: { url: "https://lti.secret-vendor.test/launch/SECRET", new_tab: false } }),
    work(17777, { submission_types: ["external_tool"], is_quiz_lti_assignment: true, external_tool_tag_attributes: { url: "https://secret-school.quiz-secret.test/lti/launch", content_id: 2777 } }),
    work(16777, { description: "", grading_type: "pass_fail", submission_types: ["on_paper"], submission: { id: 22777, workflow_state: "SECRET_state", late: true, missing: true } }),
  ] },
  { id: 33777, name: "SECRET Exams", position: 3777, group_weight: 70.777 },
];

const item = (type, more) => ({ id: 41777, title: "SECRET item", position: 1777, indent: 7770, type, module_id: 51777, html_url: `${CANVAS}/courses/1777/modules/items/41777`, ...more });
const MODULES = [
  { id: 51777, name: "SECRET Week 1", position: 1777, state: "SECRET-unlocked", items_count: 7770, unlock_at: null, items: [
    item("File", { url: `${CANVAS}/api/v1/courses/1777/files/61777`, content_id: 61777 }),
    item("Page", { page_url: "secret-page-777" }),
    item("Assignment", { content_id: 11777 }),
    item("SubHeader", {}),
    item("ExternalUrl", { external_url: "https://www.youtube.com/watch?v=SECRET777" }),
    item("ExternalUrl", { external_url: "https://docs.google.com/document/d/SECRET777/edit" }),
    item("ExternalUrl", { title: "SECRET Zoom in on the campus map: mastering APA", external_url: "https://blog.secret-professor.test/post-777" }),
    item("ExternalTool", { external_url: "https://secret-school.hosted.panopto.com/Panopto/LTI/SECRET", content_id: 9777 }),
    item("ExternalTool", { title: "SECRET Zoom room" }),
    item("SECRET_type", {}),
  ] },
  { id: 52777, name: "SECRET Week 2", position: 2777, state: "SECRET-locked", items_count: 2777, unlock_at: WHEN, items: [] },
  { id: 53777, name: "SECRET Week 3", position: 3777, state: "SECRET_state", items_count: 1777, items_url: `${CANVAS}/api/v1/courses/1777/modules/53777/items` },
];

const tab = (id, more) => ({ id, html_url: `/courses/1777/${id}`, full_url: `${CANVAS}/courses/1777/${id}`, position: 1777, visibility: "SECRET-public", label: "SECRET tab", type: "internal", ...more });
const TABS = [tab("home"), tab("syllabus"), tab("modules"), tab("assignments"), tab("grades"), tab("people"), tab("SECRET_own_tab"),
  tab("context_external_tool_8777", { type: "external", label: "SECRET Homework site", url: `${CANVAS}/api/v1/courses/1777/external_tools/sessionless_launch?id=8777` }),
  tab("context_external_tool_9777", { type: "external", label: "SECRET Lecture Tool", hidden: true }),
  tab("context_external_tool_10777", { type: "external", label: "SECRET Piazza" }), tab("context_external_tool_11777", { type: "external", label: "SECRET Zooming in" })];

const file = (id, type, more) => ({ id, uuid: "SECRET-uuid-777", folder_id: 71777, display_name: "SECRET notes.pdf", filename: "SECRET_notes.pdf", "content-type": type, url: `${CANVAS}/files/${id}/download?download_frd=1&verifier=SECRET777`,
  size: 1777777, created_at: WHEN, updated_at: WHEN, locked_for_user: false, mime_class: "SECRET-class", ...more });
const FILES = [file(61777, "application/pdf", { mime_class: "pdf" }), file(62777, "application/vnd.openxmlformats-officedocument.presentationml.presentation", { mime_class: "ppt" }),
  file(63777, "image/png", { mime_class: "image", url: "", locked_for_user: true }), file(64777, "SECRET/type"), file(65777, "text/csv")];

const PAGES = [1, 2, 3].map((n) => ({ page_id: n * 100000 + 80777, url: `secret-page-777-${n}`, title: "SECRET Reading guide", created_at: WHEN, updated_at: WHEN, published: true, front_page: false,
  ...(n < 3 ? { body: "<p>SECRET words of the page</p>" } : {}) }));
const QUIZZES = [1, 2].map((n) => ({ id: n * 100000 + 90777, title: "SECRET Quiz", html_url: `${CANVAS}/courses/1777/quizzes/${n * 100000 + 90777}`, quiz_type: "SECRET-assignment", time_limit: 1777, question_count: 2777, due_at: WHEN }));
const STANDARDS = [{ id: 5777, title: "SECRET Letter scale", context_type: "SECRET-Course", context_id: 1777, grading_scheme: [{ name: "SECRET A", value: 0.9777 }, { name: "SECRET B", value: 0.8777 }] }];
const ANNOUNCEMENTS = [1, 2, 3].map((n) => ({ id: n * 100000 + 95777, title: "SECRET Midterm room", message: "<p>SECRET The midterm is in room 777.</p>", posted_at: WHEN, context_code: n < 3 ? "course_1777" : "course_2777",
  html_url: `${CANVAS}/courses/1777/discussion_topics/${n * 100000 + 95777}` }));
const plan = (type, more) => ({ context_type: "SECRET-Course", course_id: 1777, plannable_id: 11777, planner_override: null, plannable_type: type, new_activity: false, submissions: false, plannable_date: WHEN,
  plannable: { id: 11777, title: "SECRET Problem set", due_at: WHEN, points_possible: 10.777 }, html_url: "/courses/1777/assignments/11777", context_name: "SECRET Biology", ...more });
const PLANNER = [plan("assignment", { submissions: { submitted: false, excused: false, graded: false, late: false, missing: false, needs_grading: false, has_feedback: false } }), plan("assignment"), plan("quiz"),
  plan("calendar_event"), plan("SECRET_type")];

const refusal = (word) => ({ status: word, errors: [{ message: "SECRET user not authorized to perform that action" }] });
const course = (id) => `/api/v1/courses/${id}`;
const canvasRoutes = (more = {}) => ({
  "/api/v1/users/self": answer(200, SELF, { guard: true }),
  "/api/v1/courses": answer(200, COURSES, { guard: true, headers: { link: `<${CANVAS}/api/v1/courses?page=2777&per_page=50>; rel="next", <${CANVAS}/api/v1/courses?page=1777&per_page=50>; rel="first"` } }),
  [`${course(1777)}/assignment_groups`]: answer(200, GROUPS),
  [`${course(1777)}/grading_standards`]: answer(200, STANDARDS),
  [`${course(1777)}/modules`]: answer(200, MODULES),
  [`${course(1777)}/tabs`]: answer(200, TABS),
  [`${course(1777)}/pages`]: answer(200, PAGES),
  [`${course(1777)}/files`]: answer(200, FILES),
  [`${course(1777)}/quizzes`]: answer(200, QUIZZES),
  // The second course keeps most things from a student, each in its own way.
  [`${course(2777)}/assignment_groups`]: answer(200, [{ id: 34777, name: "SECRET Everything", position: 1777, group_weight: 0, rules: {}, assignments: [] }]),
  [`${course(2777)}/grading_standards`]: answer(401, refusal("unauthorized")),
  [`${course(2777)}/modules`]: answer(200, []),
  [`${course(2777)}/tabs`]: answer(200, [tab("home"), tab("grades")]),
  [`${course(2777)}/pages`]: NOT_FOUND,
  [`${course(2777)}/files`]: answer(403, refusal("unauthorized")),
  [`${course(2777)}/quizzes`]: answer(200, []),
  "/api/v1/announcements": answer(200, ANNOUNCEMENTS),
  "/api/v1/planner/items": answer(200, PLANNER),
  ...more,
});
const SIGN_IN = '<!doctype html><html><head><title>SECRET Log in</title></head><body class="ic-Login-Body"><div class="ic-Login"><form action="/login/canvas" method="post">'
  + '<input type="text" name="pseudonym_session[unique_id]"><input type="password" name="pseudonym_session[password]"></form></div></body></html>';
const PERSON = "<!doctype html><html><head><title>Just a moment...</title></head><body>SECRET Verify you are human to go on.</body></html>";
const CANVAS_PAGE = '<html><body><div id="application" class="ic-app"><header class="ic-app-header">SECRET School</header><h1>SECRET Dashboard</h1></div></body></html>';

// Between two terms: what Canvas counts as finished. Their dates are ones a program can read (the year is the marker),
// since the check takes the course that ended last first.
const ended = (id, month, more) => ({ id, name: "SECRET Chemistry", course_code: "SECRET 130", workflow_state: "available", syllabus_body: long(300), grading_standard_id: null,
  apply_assignment_group_weights: false, grading_scheme: SCHEME, hide_final_grades: false, term: { id: 8777, name: "SECRET Fall", start_at: "2777-01-05T00:00:00Z", end_at: `2777-${month}-25T00:00:00Z` },
  enrollments: [enrolment({ type: "student", computed_current_score: 91.777 })], ...more });
const PAST = [ended(5777, "03"), ended(6777, "06", { enrollments: [enrolment({ type: "ta" })] }), ended(7777, "01"), { id: 8777, access_restricted_by_date: true }];
const SHELL = { id: 3777, name: "SECRET Orientation", course_code: "SECRET 000", workflow_state: "available", syllabus_body: null, enrollments: [enrolment({})] };
/** The answer to "which courses": the current ones, or the finished ones when those are asked for. */
const listsOf = (current, finished) => (n, at) => answer(200, at.searchParams.get("enrollment_state") === "completed" ? finished : current, { guard: true });
/** A course that answers everything, with real work in it. */
const fullCourse = (id) => ({ [`${course(id)}/assignment_groups`]: answer(200, GROUPS), [`${course(id)}/grading_standards`]: answer(200, STANDARDS), [`${course(id)}/modules`]: answer(200, MODULES),
  [`${course(id)}/tabs`]: answer(200, TABS), [`${course(id)}/pages`]: answer(200, PAGES), [`${course(id)}/files`]: answer(200, FILES), [`${course(id)}/quizzes`]: answer(200, QUIZZES) });
// An id longer than a program's numbers hold exactly. Canvas sends it as text only when asked to, as its own pages ask.
const LONG_ID = "107770000000012345";
const longIds = (n, at, init) => answer(200, /canvas-string-ids/.test(String((init.headers || {}).Accept)) ? `[{"id":"${LONG_ID}","term":{"end_at":"SECRET-2777"}}]` : `[{"id":${LONG_ID},"term":{"end_at":"SECRET-2777"}}]`,
  { headers: { "content-type": JSON_TYPE } });
// A site that is not Canvas but answers Canvas's first question with data of its own, whose keys are people's names.
const NOT_CANVAS = { id: 17771, SECRET_jsmith: {}, maria_SECRET_lopez: { role: "SECRET" }, SECRET_Jane_Doe_2777: true };

// ------------------------------------------------------------ the made-up Gradescope

const GRADESCOPE = "https://www.gradescope.com";
const box1 = (id, count) => `<a class="courseBox" href="/courses/${id}"><h3 class="courseBox--shortname">SECRET 201</h3><div class="courseBox--name">SECRET Biology</div>`
  + (count ? `<div class="courseBox--assignments">${count}</div>` : "") + "</a>";
const termOf = (name, boxes) => `<div class="courseList--term">SECRET ${name} 2777</div><div class="courseList--coursesForTerm">${boxes.join("")}</div>`;
const ACCOUNT = '<!doctype html><html><head><title>SECRET Your Courses</title><script>var x = "<a class=\\"courseBox\\" href=\\"/courses/8777\\">SECRET not a box</a>";</script></head><body>'
  + '<nav><a href="/courses/9777">SECRET a course in the menu</a><a href="/logout">SECRET Log Out</a></nav><div id="account-show">'
  + `<h1 class="pageHeading">SECRET Instructor Courses</h1><div class="courseList">${termOf("Fall", [box1(6777, "777 assignments")])}</div>`
  + `<h1 class="pageHeading">SECRET Your Courses</h1><div class="courseList">${termOf("Fall", [box1(1777, "777 assignments"), box1(2777, "")])}`
  + `${termOf("Spring", [box1(3777, "1777 assignments"), '<a class="courseBox" href="/enroll/SECRET">SECRET another link</a>', '<button class="courseBox courseBox--new">SECRET Add a course</button>'])}</div>`
  + "</div></body></html>";
const TAUGHT_ONLY = `<html><body><nav><a href="/logout">SECRET Log Out</a></nav><h1>SECRET Instructor Courses</h1><div class="courseList">${termOf("Fall", [box1(6777, "777 assignments")])}</div></body></html>`;
const LOGIN = '<!doctype html><html><body><form action="/login" method="post"><input type="email" name="session[email]"><input type="password" name="session[password]"></form>SECRET Log in</body></html>';
const stamp = "2777-12-22 23:59:00 -0800";
const times = (...kinds) => '<div class="submissionTimeChart">' + kinds.map((kind) => `<time class="submissionTimeChart--${kind.replace("?", "")}" datetime="${kind.endsWith("?") ? "SECRET soon" : stamp}">SECRET Dec 22</time>`).join("") + "</div>";
const row = (head, status, chart) => `<tr role="row"><th scope="row" class="table--primaryLink">${head}</th><td class="submissionStatus"><div class="submissionStatus--text">${status}</div></td><td>${chart}</td></tr>`;
const COURSE_PAGE = '<!doctype html><html><head><title>SECRET Course</title></head><body><nav><a href="/account">SECRET Courses</a><a href="/logout">SECRET Log Out</a></nav>'
  + '<table id="assignments-student-table"><thead><tr><th>Name</th><th>Status</th><th>Released</th><th>Due (PST)</th><th>SECRET extra</th></tr></thead><tbody>'
  + row("SECRET Lab report", "No Submission", times("releaseDate", "dueDate"))
  + row('<button class="js-submitAssignment" data-assignment-id="2777">SECRET Pre-lab</button>', "No Submission", times("releaseDate", "dueDate", "dueDate"))
  + row('<a href="/courses/1777/assignments/5777/submissions/900777">SECRET Field notes</a>', "Submitted", times("releaseDate", "dueDate"))
  + row('<a href="/courses/1777/assignments/6777/submissions/901777">SECRET Quiz</a>', "8.777 / 10.777", times("releaseDate", "dueDate"))
  + row("SECRET Reading", "No Submission", "")
  + row('<a href="/courses/1777/assignments/7777">SECRET Essay</a>', "Graded", "")
  + row("SECRET Old lab", "SECRET Late", "")
  + row("SECRET Odd one", "SECRET something else", times("dueDate?"))
  + '</tbody></table><div class="dropzonePreview"><table class="dropzonePreview--table"><thead><tr><th>Name</th><th>Size</th></tr></thead><tbody><tr><td>SECRET essay.pdf</td><td>1777 KB</td></tr></tbody></table></div>'
  + "</body></html>";
const NO_LIST = '<html><body><nav><a href="/logout">SECRET Log Out</a></nav><h1>SECRET Dashboard</h1><table><tr><td>SECRET</td></tr></table><time datetime="2777-12-22 23:59:00 -0800">SECRET</time></body></html>';
const gradescopeRoutes = (more = {}) => ({ "/account": answer(200, ACCOUNT), "/courses/1777": answer(200, COURSE_PAGE), ...more });
const signedIn = (inside) => `<html><body><nav><a href="/logout">SECRET Log Out</a></nav>${inside}</body></html>`;
// The first course is new and says it has nothing in it yet; the second has work.
const EMPTY_FIRST = signedIn(`<h1>SECRET Your Courses</h1><div class="courseList">${termOf("Winter", [box1(2777, "0 assignments"), box1(1777, "777 assignments")])}</div>`);
// The page of courses built another way than this check knows: links to courses, with none of the names it looks for.
const REBUILT = signedIn('<h1>SECRET Your Courses</h1><ul><li><a class="courseCard" href="/courses/2777"><span class="courseCard-title">SECRET 240</span></a></li>'
  + '<li><a class="courseCard" href="/courses/1777"><span class="courseCard-title">SECRET 201</span></a></li></ul>');
// A box Noir's own reader finds, though the page no longer calls it a box: a link to a course that holds the course's short name.
const UNCLASSED = signedIn('<h1>SECRET Your Courses</h1><a href="/courses/1777"><h3 class="courseBox--shortname">SECRET 201</h3><div class="courseBox--assignments">777 assignments</div></a>');
const stamped = (when) => `<div class="submissionTimeChart"><time class="submissionTimeChart--dueDate" datetime="${when}">SECRET Dec 22</time></div>`;
const listOf = (rows) => signedIn('<table id="assignments-student-table"><thead><tr><th>Name</th><th>Status</th><th>Due</th></tr></thead><tbody>' + rows.join("") + "</tbody></table>");
// Due moments written six ways: the ways Noir's own reader takes, and one it can't.
const STAMPS = ["2777-12-22 23:59:00 -0800", "2777-12-22T23:59:00-08:00", "2777-12-22T23:59:00Z", "2777-12-22 23:59:00", "2777-12-22T23:59", "SECRET Dec 22 at 11:59PM"];
const STAMPS_PAGE = listOf(STAMPS.map((when) => row("SECRET Lab", "No Submission", stamped(when))));
// Rows built another way: the name in a plain cell, which Noir's own reader passes over, and one row with no class for where it stands.
const plainRow = (head, status, chart) => `<tr role="row"><td class="table--primaryLink">${head}</td><td class="submissionStatus"><div class="submissionStatus--text">${status}</div></td><td>${chart}</td></tr>`;
const CELLS_PAGE = listOf([plainRow("SECRET Lab report", "No Submission", times("dueDate")), plainRow('<a href="/courses/1777/assignments/5777/submissions/900777">SECRET Field notes</a>', "Submitted", times("dueDate")),
  '<tr><th scope="row">SECRET Reading</th><td>Submitted SECRET</td><td></td></tr>']);
// No list of the name this check knows, but a table named like one, with a row marked as an assignment's.
const RENAMED_LIST = signedIn('<table id="student-assignments"><tbody><tr><th><a href="/courses/1777/assignments/5777">SECRET Lab</a></th><td>No Submission</td></tr><tr><td>SECRET</td><td>SECRET</td></tr></tbody></table>');

// ------------------------------------------------------------ the made-up Panopto

const PANOPTO = "https://secret-school.hosted.panopto.com";
const guid = (n) => `a7770000-0000-4000-8000-00000000${String(1000 + n)}`;
const lecture = (n, caption) => ({ Id: guid(n), Name: "SECRET Lecture 9", Description: "SECRET storage and demand", StartTime: WHEN, Duration: 3000.777, MostRecentViewPosition: 1777.5, Folder: "SECRET folder",
  FolderDetails: { Id: guid(900), Name: "SECRET BIO 201" }, CreatedBy: { Id: guid(800), Username: "SECRET-professor" },
  Urls: { ViewerUrl: `${PANOPTO}/Panopto/Pages/Viewer.aspx?id=${guid(n)}`, EmbedUrl: `${PANOPTO}/Panopto/Pages/Embed.aspx?id=${guid(n)}`, CaptionDownloadUrl: caption } });
const captionAt = (n) => `${PANOPTO}/Panopto/Pages/Transcription/GenerateSRT.ashx?id=${guid(n)}&language=0`;
const VIEWED = { Results: [lecture(1, captionAt(1)), lecture(2, null), lecture(3, captionAt(3))] };
const FOLDER = { Results: [lecture(1, captionAt(1)), lecture(2, null), lecture(3, captionAt(3)), lecture(4, null)] };
const SRT = "1\r\n00:00:01,000 --> 00:00:04,000\r\nSECRET Good morning, this is lecture 777.\r\n\r\n" + "2\r\n00:00:04,000 --> 00:00:09,000\r\nSECRET words of the lecture.\r\n\r\n".repeat(8);
const VIEWED_PATH = "/Panopto/api/v1/users/me/sessions/viewed";
const panoptoRoutes = (more = {}) => ({
  [VIEWED_PATH]: answer(200, VIEWED),
  [`/Panopto/api/v1/folders/${guid(900)}/sessions`]: answer(200, FOLDER),
  "/Panopto/Pages/Transcription/GenerateSRT.ashx": answer(200, SRT, { headers: { "content-type": "text/plain; charset=utf-8" } }),
  ...more,
});
const NAMES_NONE = { Results: [lecture(1, null), lecture(2, null)] }; // the watched list names no captions, as Panopto's is believed to
const FOLDER_NAMES_ONE = { Results: [lecture(1, null), lecture(2, captionAt(2))] };
const FOLDER_PATH = `/Panopto/api/v1/folders/${guid(900)}/sessions`;
const REFUSAL = { Message: "SECRET Authorization has been denied for this request." };
const viewedWith = (caption, folder) => ({ Results: [Object.assign(lecture(1, caption), folder === undefined ? {} : { FolderDetails: { Id: folder, Name: "SECRET" } })] });

// ------------------------------------------------------------ the helper's background script, with a stand-in browser

const SCHOOL = CANVAS; // the one site a press asks the browser about
const MINUTE = 60 * 1000;
const turn = async () => { for (let n = 0; n < 12; n += 1) await new Promise((done) => setImmediate(done)); };

/** A browser that holds what the helper is let reach, tells the helper's background script of every yes, and writes
down every question that script asks. Its clock stands still until `pass()` moves it, which also runs the script's timers. */
function standInBrowser(answerWith, standingAtStart = []) {
  const held = new Set(standingAtStart), fixed = new Set(), heard = { added: [], message: [], startup: [] }, every = new Map(), asked = [], givenBack = [];
  const own = "noir-check-own-id";
  let now = 1000000, ids = 0, ticks = 0;
  const chrome = {
    runtime: { id: own, getURL: (file) => `chrome-extension://${own}/${file}`,
      onMessage: { addListener: (fn) => heard.message.push(fn) }, onStartup: { addListener: (fn) => heard.startup.push(fn) }, onInstalled: { addListener: () => {} } },
    permissions: {
      contains: async ({ origins }) => origins.every((one) => held.has(one)),
      remove: async ({ origins }) => {
        if (origins.some((one) => fixed.has(one))) throw new Error("SECRET You cannot remove required permissions.");
        const had = origins.filter((one) => held.delete(one));
        givenBack.push(...had);
        return had.length > 0;
      },
      getAll: async () => ({ origins: Array.from(held), permissions: ["activeTab", "scripting"] }),
      onAdded: { addListener: (fn) => heard.added.push(fn) },
    },
  };
  const fetch = async (address, init = {}) => {
    asked.push({ address: String(address), method: init.method, credentials: init.credentials, redirect: init.redirect, body: init.body !== undefined, held: held.has(new URL(address).origin + "/*") });
    await new Promise((done) => setImmediate(done));
    const made = answerWith ? answerWith() : { status: 200, text: `while(1);${JSON.stringify(SELF)}` };
    if (made === "fails") throw new TypeError("SECRET Failed to fetch");
    return { status: made.status, type: "basic", text: async () => made.text };
  };
  const world = { chrome, fetch, URL, console, Date: { now: () => now }, performance: { now: () => (ticks += 5) },
    setInterval: (fn, ms) => { every.set((ids += 1), { fn, ms, next: now + ms }); return ids; }, clearInterval: (id) => { every.delete(id); } };
  vm.createContext(world);
  vm.runInContext(fs.readFileSync(path.join(HELPER, "background.js"), "utf8"), world, { filename: "background.js" });
  const popup = { id: own, url: `chrome-extension://${own}/popup.html` };
  return {
    held, fixed, asked, givenBack,
    /** The user says yes in the browser's own question (or sets the site by hand in its settings). */
    async allow(pattern) { held.add(pattern); heard.added.forEach((fn) => fn({ origins: [pattern], permissions: [] })); await turn(); },
    /** A word to the background script, and what it answers; `undefined` when it doesn't answer at all. */
    async say(message, from = popup) {
      let told, answered = false, later = false;
      await new Promise((done) => {
        heard.message.forEach((fn) => { later = fn(message, from, (value) => { told = value; answered = true; done(); }) === true || later; });
        if (!later) done();
      });
      await turn();
      return answered ? told : undefined;
    },
    async startUp() { heard.startup.forEach((fn) => fn()); await turn(); },
    /** Let what the script set going when it was loaded come to rest. */
    settle: turn,
    /** Time goes by, a few seconds at a step, and the script's timers run when they are due. */
    async pass(ms) {
      for (const end = now + ms; now < end;) {
        now = Math.min(end, now + 5000);
        for (const timer of Array.from(every.values())) if (now >= timer.next) { timer.next = now + timer.ms; timer.fn(); await turn(); }
      }
    },
    state() { return { asked: asked.length, held: Array.from(held), givenBack: givenBack.slice(), watching: every.size }; },
  };
}

async function workerPlays() {
  const plays = {}, one = `${SCHOOL}/*`, press = { noirCheck: "background", origin: SCHOOL };
  // The little window stays open: the yes, then the window's word. One question, and the permission is given back at once.
  let b = standInBrowser();
  await b.allow(one);
  plays.stayed = { told: await b.say(press), after: b.state(), question: b.asked[0] };
  await b.pass(6 * MINUTE);
  plays.stayed.end = b.state();
  // The little window closes while the browser asks, and the yes comes after: nothing is asked with nobody there to
  // hear the answer. The yes stands a few minutes, in which the window opened again can finish it.
  b = standInBrowser();
  await b.allow(one);
  await b.pass(4 * MINUTE);
  plays.closed = { standing: b.state(), told: await b.say(press), after: b.state() };
  await b.pass(6 * MINUTE);
  plays.closed.end = b.state();
  // Nobody comes back: the yes is given back by itself, and nothing was ever asked.
  b = standInBrowser();
  await b.allow(one);
  await b.pass(4 * MINUTE);
  plays.left = { standing: b.state() };
  await b.pass(2 * MINUTE);
  plays.left.after = b.state();
  // The same for a site set by hand in the browser's own settings, every site at once included.
  b = standInBrowser();
  await b.allow("https://*/*");
  await b.allow("https://other.secret-site.test/*");
  await b.pass(6 * MINUTE);
  plays.byHand = b.state();
  // Left standing from before (the browser was closed at the wrong moment): given back when the browser starts.
  b = standInBrowser();
  b.held.add(one);
  b.held.add("https://other.secret-site.test/*");
  await b.startUp();
  plays.startup = b.state();
  // The browser put the script to sleep in the middle of a watch and starts it again later: the watch is lost, so a
  // script that starts with a site standing watches it again, and gives it back.
  b = standInBrowser(null, [one]);
  await b.settle();
  plays.woken = { standing: b.state() };
  await b.pass(6 * MINUTE);
  plays.woken.after = b.state();
  // Two words at once are one question.
  b = standInBrowser();
  await b.allow(one);
  const both = await Promise.all([b.say(press), b.say(press)]);
  plays.twice = { same: JSON.stringify(both[0]) === JSON.stringify(both[1]) && both[0].worked === true, after: b.state() };
  // Only the helper's own little window may ask: a web page, another helper, or the probe inside a tab gets no answer and sets nothing off.
  b = standInBrowser();
  b.held.add(one);
  const strangers = [{ id: "noir-check-own-id", url: `${NEWS}/story/777` }, { id: "another-extension-777", url: "chrome-extension://another-extension-777/popup.html" }, { id: "noir-check-own-id", tab: { id: 777 } }];
  plays.strangers = { silent: [], after: null };
  for (const from of strangers) plays.strangers.silent.push((await b.say(press, from)) === undefined);
  plays.strangers.silent.push((await b.say({ noirCheck: "SECRET anything else", origin: SCHOOL })) === undefined);
  plays.strangers.after = b.state();
  // Not allowed, not a secure site, or more than a site: nothing is asked.
  b = standInBrowser();
  plays.unallowed = { told: await b.say(press), after: b.state() };
  b.held.add("http://plain.secret-site.test/*");
  plays.plain = { told: await b.say({ noirCheck: "background", origin: "http://plain.secret-site.test" }), asked: b.asked.length };
  plays.more = { told: await b.say({ noirCheck: "background", origin: `${SCHOOL}/api/v1/courses` }), asked: b.asked.length };
  // A permission the helper can't give back (a play in a real browser, whose own copy of the manifest names its stand-in site): the question is still asked, and that is said.
  b = standInBrowser();
  b.held.add(one);
  b.fixed.add(one);
  plays.fixed = { told: await b.say(press), after: b.state() };
  // What came of the question, in each way it can go. The permission is given back every time.
  plays.answers = {};
  for (const [name, made] of Object.entries({ signed_out: { status: 401, text: JSON.stringify(refusal("unauthenticated")) }, page: { status: 200, text: SIGN_IN }, fails: "fails", list: { status: 200, text: "[]" } })) {
    b = standInBrowser(() => made);
    await b.allow(one);
    plays.answers[name] = { told: await b.say(press), held: b.state().held };
  }
  return plays;
}

// ------------------------------------------------------------ the plays

const out = { scenarios: {}, answers: [], plain: PLAIN, hosts: [CANVAS, LEARN, NEWS, GRADESCOPE, PANOPTO].map((one) => new URL(one).hostname).concat("secret-vendor", "secret-professor") };
let ticks = 0;
const clock = () => (ticks += 5); // every question takes five made-up milliseconds, so a time in a report is never a marker

async function play(name, page, routes, options = {}) {
  const made = siteOf(page.location.origin, routes);
  const report = await check.run({ fetch: made.fetch, document: page, parse, now: clock, today: Date.UTC(2026, 11, 22), pause: 0, ...options });
  out.scenarios[name] = { report, asked: made.asked, most: made.most(), lines: check.lines(report), file: check.fileName(report) };
  Object.values(routes).forEach((route) => { if (route && typeof route === "object" && typeof route.body !== "string") out.answers.push(route.body); });
  return report;
}

(async () => {
  const onCanvas = () => pageAt(`${CANVAS}/courses/1777`);

  // Canvas, read whole; then every way a check stops or passes something by.
  await play("canvas", onCanvas(), canvasRoutes());
  await play("canvas_by_page", pageAt(`${LEARN}/`, CANVAS_PAGE), { "/api/v1/users/self": answer(200, SELF), "/api/v1/courses": answer(200, []), "/api/v1/planner/items": answer(200, []) });
  await play("canvas_signed_out", onCanvas(), canvasRoutes({ "/api/v1/users/self": answer(401, refusal("unauthenticated"), { headers: { "www-authenticate": 'Bearer realm="SECRET canvas-lms"' } }) }));
  await play("canvas_sign_in_page", onCanvas(), canvasRoutes({ "/api/v1/users/self": answer(200, SIGN_IN, { redirected: true, url: `${CANVAS}/login/canvas` }) }));
  await play("canvas_signed_out_midway", onCanvas(), canvasRoutes({ [`${course(1777)}/assignment_groups`]: answer(401, refusal("unauthenticated")) }));
  // Signed out in words the check doesn't know: told at the first question by its being the first, and later by the header Canvas sends only to someone signed out.
  await play("canvas_signed_out_other_words", onCanvas(), canvasRoutes({ "/api/v1/users/self": answer(401, refusal("SECRET abgemeldet")) }));
  await play("canvas_signed_out_by_header", onCanvas(), canvasRoutes({ [`${course(1777)}/assignment_groups`]: answer(401, refusal("SECRET abgemeldet"), { headers: { "www-authenticate": 'Bearer realm="SECRET canvas-lms"' } }) }));
  await play("canvas_refused_in_other_words", onCanvas(), canvasRoutes({ [`${course(1777)}/grading_standards`]: answer(401, refusal("SECRET nicht erlaubt")), [`${course(1777)}/files`]: answer(401, refusal("SECRET nicht erlaubt")) }));
  let selves = 0;
  await play("canvas_refused_then_out", onCanvas(), canvasRoutes({ "/api/v1/users/self": () => ((selves += 1) === 1 ? answer(200, SELF) : answer(401, refusal("SECRET abgemeldet"))),
    [`${course(1777)}/grading_standards`]: answer(401, refusal("SECRET nicht erlaubt")) }));
  await play("canvas_slow_down", onCanvas(), canvasRoutes({ "/api/v1/courses": answer(403, "403 Forbidden (Rate Limit Exceeded)\n") }));
  await play("canvas_no_answer", onCanvas(), canvasRoutes({ "/api/v1/users/self": "fails" }));
  await play("canvas_stops_answering", onCanvas(), canvasRoutes({ [`${course(1777)}/modules`]: "fails", [`${course(1777)}/tabs`]: "fails" }));
  await play("canvas_one_failure", onCanvas(), canvasRoutes({ [`${course(1777)}/modules`]: "fails" }));
  await play("canvas_person", onCanvas(), canvasRoutes({ "/api/v1/users/self": answer(403, PERSON) }));
  await play("canvas_hostile_ids", onCanvas(), canvasRoutes({ "/api/v1/courses": answer(200, [{ id: "../../logout?SECRET" }, { id: "1777/../../SECRET" }, { id: "https://evil.secret-site.test/777" }, { id: "//evil.secret-site.test/777" },
    { id: { SECRET: 777 } }, { id: 3777, name: "SECRET the one real course" }]) }));
  await play("canvas_closed_first", onCanvas(), canvasRoutes({ "/api/v1/courses": answer(200, [{ id: 4777, access_restricted_by_date: true }, COURSES[0]]) }));
  await play("canvas_not_a_list", onCanvas(), canvasRoutes({ "/api/v1/courses": answer(200, { SECRET: "SECRET not a list" }) }));

  // Between two terms. Canvas's list of current courses is empty, or holds only a shell with no dates: the finished ones are asked for, once.
  const onDashboard = () => pageAt(`${CANVAS}/`);
  out.answers.push(PAST, SHELL, NOT_CANVAS);
  await play("canvas_between_terms", onDashboard(), canvasRoutes({ "/api/v1/courses": listsOf([], PAST), ...fullCourse(5777), ...fullCourse(6777) }));
  await play("canvas_shells_only", onDashboard(), canvasRoutes({ "/api/v1/courses": listsOf([SHELL], PAST), ...fullCourse(6777) }));
  // The tab is on a course Canvas no longer counts as current: that is the one the user meant.
  await play("canvas_tab_on_a_finished_course", pageAt(`${CANVAS}/courses/5777/assignments`), canvasRoutes({ "/api/v1/courses": listsOf(COURSES, PAST), ...fullCourse(5777) }));
  await play("canvas_no_work", onCanvas(), canvasRoutes({ [`${course(1777)}/assignment_groups`]: answer(200, []) }));
  await play("canvas_long_ids", onDashboard(), canvasRoutes({ "/api/v1/courses": longIds }));

  // A site that is none of the three; the same site when the user says it is Canvas; a page that sends its addresses elsewhere.
  await play("other", pageAt(`${NEWS}/story/777`), canvasRoutes());
  await play("other_said_canvas", pageAt(`${NEWS}/story/777`), { "/api/v1/users/self": answer(404, "<html><body>SECRET Not found</body></html>") }, { as: "canvas" });
  await play("other_said_canvas_answers_data", pageAt(`${NEWS}/story/777`), { "/api/v1/users/self": answer(200, NOT_CANVAS), "/api/v1/courses": answer(200, [{ id: 5777, SECRET_Jane_Doe: true }]) }, { as: "canvas" });
  await play("other_said_gradescope", pageAt(`${NEWS}/story/777`), gradescopeRoutes(), { as: "gradescope" });
  await play("points_away", pageAt(`${CANVAS}/courses/1777`, "", "https://elsewhere.secret-site.test/"), canvasRoutes());

  // Gradescope.
  const onGradescope = () => pageAt(`${GRADESCOPE}/courses/1777`);
  await play("gradescope", onGradescope(), gradescopeRoutes());
  await play("gradescope_signed_out", onGradescope(), gradescopeRoutes({ "/account": answer(200, LOGIN, { redirected: true, url: `${GRADESCOPE}/login` }) }));
  await play("gradescope_sign_in_page", onGradescope(), gradescopeRoutes({ "/account": answer(200, LOGIN) }));
  await play("gradescope_401", onGradescope(), gradescopeRoutes({ "/account": answer(401, "SECRET") }));
  await play("gradescope_person", onGradescope(), gradescopeRoutes({ "/account": answer(200, PERSON) }));
  await play("gradescope_no_list", onGradescope(), gradescopeRoutes({ "/courses/1777": answer(200, NO_LIST) }));
  await play("gradescope_only_taught", onGradescope(), gradescopeRoutes({ "/account": answer(200, TAUGHT_ONLY) }));
  await play("gradescope_course_gone", onGradescope(), gradescopeRoutes({ "/courses/1777": answer(404, "<html><body>SECRET gone</body></html>") }));

  await play("gradescope_first_box_empty", onGradescope(), gradescopeRoutes({ "/account": answer(200, EMPTY_FIRST) }));
  await play("gradescope_rebuilt", onGradescope(), gradescopeRoutes({ "/account": answer(200, REBUILT) }));
  await play("gradescope_rebuilt_from_the_list", pageAt(`${GRADESCOPE}/account`), gradescopeRoutes({ "/account": answer(200, REBUILT), "/courses/2777": answer(200, COURSE_PAGE) }));
  await play("gradescope_unclassed_box", pageAt(`${GRADESCOPE}/account`), gradescopeRoutes({ "/account": answer(200, UNCLASSED) }));
  await play("gradescope_stamps", onGradescope(), gradescopeRoutes({ "/courses/1777": answer(200, STAMPS_PAGE) }));
  await play("gradescope_plain_cells", onGradescope(), gradescopeRoutes({ "/courses/1777": answer(200, CELLS_PAGE) }));
  await play("gradescope_renamed_list", onGradescope(), gradescopeRoutes({ "/courses/1777": answer(200, RENAMED_LIST) }));

  // Panopto.
  const onPanopto = () => pageAt(`${PANOPTO}/Panopto/Pages/Home.aspx`);
  await play("panopto", onPanopto(), panoptoRoutes());
  await play("panopto_by_path", pageAt("https://media.secret-school.test/Panopto/Pages/Home.aspx"), panoptoRoutes({ [VIEWED_PATH]: answer(200, { Results: [] }) }));
  await play("panopto_401", onPanopto(), panoptoRoutes({ [VIEWED_PATH]: answer(401, { Message: "SECRET Authorization has been denied for this request." }) }));
  await play("panopto_sign_in_page", onPanopto(), panoptoRoutes({ [VIEWED_PATH]: answer(200, LOGIN, { redirected: true, url: `${PANOPTO}/Panopto/Pages/Auth/Login.aspx?ReturnUrl=SECRET` }) }));
  await play("panopto_caption_elsewhere", onPanopto(), panoptoRoutes({ [VIEWED_PATH]: answer(200, viewedWith("https://captions.secret-site.test/Panopto/Pages/Transcription/GenerateSRT.ashx?id=777")) }));
  await play("panopto_caption_signs_out", onPanopto(), panoptoRoutes({ [VIEWED_PATH]: answer(200, viewedWith("/Panopto/Pages/Transcription/Logout.aspx?captions=SECRET")) }));
  await play("panopto_caption_unknown", onPanopto(), panoptoRoutes({ [VIEWED_PATH]: answer(200, viewedWith("/Panopto/Pages/SECRET/Download.ashx?id=777")) }));
  await play("panopto_caption_a_page", onPanopto(), panoptoRoutes({ "/Panopto/Pages/Transcription/GenerateSRT.ashx": answer(200, "<!doctype html><html><body>SECRET no captions here</body></html>") }));
  await play("panopto_bare_list", onPanopto(), panoptoRoutes({ [VIEWED_PATH]: answer(200, [Object.assign(lecture(1, null), { FolderDetails: { Id: "../../../Logout.aspx?SECRET", Name: "SECRET" } })]) }));

  // The watched list names no captions: the folder's list may, and failing both there is the address Panopto's own pages use.
  await play("panopto_folder_names_captions", onPanopto(), panoptoRoutes({ [VIEWED_PATH]: answer(200, NAMES_NONE), [FOLDER_PATH]: answer(200, FOLDER_NAMES_ONE) }));
  await play("panopto_usual_address", onPanopto(), panoptoRoutes({ [VIEWED_PATH]: answer(200, NAMES_NONE), [FOLDER_PATH]: answer(200, NAMES_NONE) }));
  await play("panopto_no_ids", onPanopto(), panoptoRoutes({ [VIEWED_PATH]: answer(200, [Object.assign(lecture(1, null), { Id: "SECRET-not-an-id-777", FolderDetails: { Id: "../../../Logout.aspx?SECRET", Name: "SECRET" } })]) }));
  // Panopto refuses its list to a browser's sign-in. With a lecture open in the tab its captions are still asked for, the way the page itself asks.
  const onLecture = (id) => pageAt(`${PANOPTO}/Panopto/Pages/Viewer.aspx?id=${id}&start=777`);
  await play("panopto_403", onPanopto(), panoptoRoutes({ [VIEWED_PATH]: answer(403, REFUSAL) }));
  await play("panopto_401_on_a_lecture", onLecture(guid(5)), panoptoRoutes({ [VIEWED_PATH]: answer(401, REFUSAL) }));
  await play("panopto_403_on_a_lecture", onLecture(guid(5)), panoptoRoutes({ [VIEWED_PATH]: answer(403, REFUSAL) }));
  await play("panopto_401_on_a_lecture_signed_out", onLecture(guid(5)), panoptoRoutes({ [VIEWED_PATH]: answer(401, REFUSAL),
    "/Panopto/Pages/Transcription/GenerateSRT.ashx": answer(200, LOGIN, { redirected: true, url: `${PANOPTO}/Panopto/Pages/Auth/Login.aspx?ReturnUrl=SECRET` }) }));
  await play("panopto_401_on_an_odd_lecture", onLecture("../../Auth/Logout.aspx?SECRET"), panoptoRoutes({ [VIEWED_PATH]: answer(401, REFUSAL) }));

  // The background question's answer, as the popup adds it, and the lines it makes.
  const whole = out.scenarios.canvas.report;
  out.background = {
    worked: check.lines({ ...whole, background: { asked: true, allowed: true, answered: true, status: 200, data: true, signed_in: true, worked: true, ms: 5 } }),
    signed_out: check.lines({ ...whole, background: { asked: true, allowed: true, answered: true, status: 401, data: true, signed_in: false, worked: false, ms: 5 } }),
    refused: check.lines({ ...whole, background: { asked: false, allowed: false } }),
    // Finished from the first screen, after the little window had closed once: a small report of its own.
    alone: check.lines({ check: check.name, version: check.version, part: "background", site: "canvas", outcome: "", requests: [], background: { asked: true, allowed: true, answered: true, status: 200, worked: true, ms: 5 } }),
  };

  // The pure pieces, each on its own.
  const hosts = Object.values(check.TOOL_HOSTS).flat();
  out.pure = {
    buckets: [0, 1, 200, 201, 2000, 2001, 20000, 20001, -5].map(check.bucket),
    lengths: check.lengths(["", null, 7, "SECRET", "x".repeat(201), "x".repeat(30000)]),
    fields: check.fields([{ id: 1777, name: "SECRET", "SECRET key": 1, "content-type": "SECRET", "9starts_with_a_digit": 1, ["x".repeat(41)]: 1, ["y".repeat(40)]: 1 }, { id: 2777 }, null, "SECRET", [1777]]),
    fieldsProto: check.fields([JSON.parse('{"__proto__": {"SECRET": 1}, "constructor": 1777, "toString": "SECRET"}')]),
    tally: check.tally(["online_upload", "online_upload", "none", "SECRET", null, 1777, "ONLINE_UPLOAD"], check.LISTS.submission_types),
    patterns: ["/api/v1/courses/123777/modules?include[]=items", `${CANVAS}/api/v1/courses/1777/files/61777?SECRET=1`, "/courses/1777/SECRET-name", "/Panopto/Pages/Transcription/GenerateSRT.ashx?id=SECRET",
      `/Panopto/api/v1/folders/${guid(900)}/sessions`, "", "/api/v1/users/self#SECRET"].map(check.pattern),
    tools: {
      everyHost: hosts.map((host) => check.toolKind(`https://sub-secret.${host}/SECRET/777`, "")),
      bareHost: hosts.map((host) => check.toolKind(`https://${host}/`, "")),
      lookalike: [check.toolKind("https://evilgradescope.com/SECRET", ""), check.toolKind("https://gradescope.com.secret-site.test/", ""), check.toolKind("https://secret-site.test/?next=gradescope.com", "")],
      byLabel: ["SECRET Gradescope", "SECRET Panopto Recordings", "SECRET Zoom room", "SECRET Ed Discussion", "SECRET Top Hat", "SECRET MyLab and Mastering", "SECRET Office hours", ""].map((label) => check.toolKind("", label)),
      // A word inside another word is not the word, and a title says nothing about a link that has an address of its own.
      insideAWord: ["SECRET Zooming in", "SECRET Mastering APA citations", "SECRET Wileyfox", "SECRET edstemware", "SECRET Tophatter"].map((label) => check.toolKind("", label)),
      titleOfALink: ["SECRET Zoom in on the campus map", "SECRET Mastering APA citations", "SECRET Gradescope guide", "SECRET Top Hat ceremony"].map((title) => check.toolKind("https://blog.secret-professor.test/post-777", title)),
      hostBeatsLabel: check.toolKind("https://www.youtube.com/watch?v=SECRET", "SECRET Zoom recording"),
      notAnAddress: check.toolKind({ SECRET: 1 }, null),
    },
    files: [["application/pdf", ""], ["application/vnd.openxmlformats-officedocument.wordprocessingml.document", ""], ["application/msword", ""], ["application/vnd.openxmlformats-officedocument.presentationml.presentation", ""],
      ["application/vnd.ms-powerpoint", ""], ["application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", ""], ["text/csv", ""], ["image/png", ""], ["video/mp4", ""], ["audio/mpeg", ""], ["text/plain", ""],
      ["", "doc"], ["", "ppt"], ["", "xls"], ["SECRET/type", "SECRET"], [null, undefined]].map(([type, group]) => check.fileKind(type, group)),
    statuses: ["No Submission", "Not submitted", "Submitted", "Submission received", "8.777 / 10.777", "Graded", "Ungraded", "Late", "Submitted (Late)", "SECRET", "", null].map(check.statusKind),
    captions: [SRT, "WEBVTT\n\n00:00:01.000 --> 00:00:04.000\nSECRET", "\uFEFFWEBVTT", "<!doctype html><html>SECRET</html>", "SECRET just words", ""].map((text) => check.captionKind(text, "")).concat(check.captionKind("SECRET", "text/html")),
    sites: [`${CANVAS}/`, "https://secret-school.instructure.com/", "https://instructure.com.secret-site.test/", `${GRADESCOPE}/`, "https://www.gradescope.ca/", "https://notgradescope.com/",
      `${PANOPTO}/`, "https://media.secret-school.test/Panopto/Pages/Home.aspx", `${NEWS}/`].map((address) => check.site(pageAt(address))).concat(check.site(pageAt(`${LEARN}/`, CANVAS_PAGE)), check.site(undefined), check.site({})),
    names: [{ site: "canvas" }, { site: "gradescope" }, { site: "panopto" }, { site: "other" }, { site: "SECRET" }, null, { site: "canvas", part: "background" }].map(check.fileName),
    stamps: STAMPS.concat("", null, "2777-12-22").map(check.stampKind),
    standings: [["No Submission", ""], ["Not submitted yet SECRET", ""], ["Submitted", ""], ["8.777 / 10.777", ""], ["Graded", ""], ["Late Submission", ""], ["SECRET", "/courses/1777/assignments/5777/submissions/900777"],
      ["SECRET Late", ""], ["", ""], ["SECRET was submitted", ""]].map(([text, href]) => check.standing(text, href)),
    links: check.linkShapes([LINKS, "<p>SECRET no links</p>", "", null, 777], { parse, origin: CANVAS }),
    linksUnread: check.linkShapes([LINKS], null),
  };
  out.lists = { LISTS: check.LISTS, FILE_KINDS: check.FILE_KINDS, ATTEMPTS: check.ATTEMPTS, STATUS_KINDS: check.STATUS_KINDS, CAPTION_KINDS: check.CAPTION_KINDS, TOOL_KINDS: check.TOOL_KINDS, TOOL_HOSTS: check.TOOL_HOSTS,
    SITE_HOSTS: check.SITE_HOSTS, TOOL_WORDS: check.TOOL_WORDS, PATH_WORDS: check.PATH_WORDS, OUTCOMES: check.OUTCOMES, VOCABULARY: check.VOCABULARY, BUCKETS: check.BUCKETS, OTHER: check.OTHER, FIELD: check.FIELD.source,
    MOST: check.MOST, COURSES_READ: check.COURSES_READ, STANDINGS: check.STANDINGS, STAMP_KINDS: check.STAMP_KINDS };

  // A second press while a check is under way is answered by that same check: no second set of questions.
  const twice = siteOf(CANVAS, canvasRoutes());
  const options = { fetch: twice.fetch, document: onCanvas(), parse, now: clock, today: Date.UTC(2026, 11, 22), pause: 0 };
  const [first, second] = await Promise.all([check.run(options), check.run(options)]);
  out.twice = { same: first === second, asked: twice.asked.length, most: twice.most() };

  out.worker = await workerPlays();

  process.stdout.write(JSON.stringify(out));
})().catch((error) => { process.stderr.write(String(error && error.stack ? error.stack : error)); process.exit(1); });
