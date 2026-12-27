"use strict";

// A play of the Noir check in real browsers, before the user runs it on their own school.
//
// It starts a throwaway, headless copy of each browser installed here (its own empty profile folder, no window, and
// every name but the made-up ones sent nowhere), serves a made-up Canvas, Gradescope and Panopto from this computer,
// and then does what the README tells the user to do:
//
//   1. The helper exactly as it is in `helper/`: loaded the way "Load unpacked" loads it, its toolbar button pressed
//      on a tab (which is what gives it the tab), "Check this site" pressed with the mouse, the report read from the
//      little window, and "Save the report" pressed. On Canvas the background button is pressed too, with nobody
//      there to answer the browser's own question, to see that nothing is asked and nothing is left standing.
//   2. A copy whose manifest names the made-up Canvas, because no program can say yes to the browser's own
//      question: the background question is asked for real, and the made-up school writes down whether the sign-in
//      came with it.
//
// What it shows is how the BROWSER behaves with the helper as built. It says nothing about a real school's answers:
// that is what the user's own run is for. Run it with `node evals/school/real-school-check/play.js`; it writes
// play.json beside itself and ends with a failure when any check does not hold.

const fs = require("fs");
const os = require("os");
const path = require("path");
const https = require("https");
const crypto = require("crypto");
const { spawn } = require("child_process");

const HELPER = path.join(__dirname, "helper");
const OUT = path.join(__dirname, "play.json");
const BROWSERS = {
  edge: ["C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe", "C:/Program Files/Microsoft/Edge/Application/msedge.exe"],
  chrome: ["C:/Program Files/Google/Chrome/Application/chrome.exe", "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe"],
};
// Made-up names, sent to this computer by a rule the throwaway browser is started with. Nothing of these is real.
const NAMES = { canvas: "canvas.made-up-school.test", gradescope: "made-up.gradescope.com", panopto: "made-up.hosted.panopto.com" };
const MARKS = /SECRET|made-up|41777|42777|a7770000|127\.0\.0\.1/; // nothing a report may hold
const COOKIE = "made_up_sign_in";
const sleep = (ms) => new Promise((done) => setTimeout(done, ms));

// ------------------------------------------------------------ a certificate for the made-up school, made here

function der(tag, ...parts) {
  const body = Buffer.concat(parts), n = body.length;
  const head = n < 128 ? [n] : n < 256 ? [0x81, n] : [0x82, n >> 8, n & 255];
  return Buffer.concat([Buffer.from([tag, ...head]), body]);
}
const seq = (...parts) => der(0x30, ...parts);
function oid(dotted) {
  const n = dotted.split(".").map(Number), bytes = [n[0] * 40 + n[1]];
  for (let v of n.slice(2)) { const part = [v & 0x7f]; while ((v = Math.floor(v / 128))) part.unshift((v & 0x7f) | 0x80); bytes.push(...part); }
  return der(0x06, Buffer.from(bytes));
}
const whole = (bytes) => der(0x02, bytes[0] & 0x80 ? Buffer.concat([Buffer.from([0]), bytes]) : bytes);
const when = (date) => der(0x17, Buffer.from(date.toISOString().replace(/[-:T]/g, "").slice(2, 14) + "Z"));

/** One key pair and one small certificate for these names, good for two days. The browser is told to take it by its
key alone, so nothing is added to any list of trusted certificates. */
function certificate(names) {
  const { publicKey, privateKey } = crypto.generateKeyPairSync("ec", { namedCurve: "prime256v1" });
  const spki = publicKey.export({ type: "spki", format: "der" });
  const signedWith = seq(oid("1.2.840.10045.4.3.2"));
  const name = seq(der(0x31, seq(oid("2.5.4.3"), der(0x0c, Buffer.from("noir check play")))));
  const serial = crypto.randomBytes(8); serial[0] = (serial[0] & 0x7f) | 0x01;
  const alt = seq(...names.map((one) => (/^\d+(\.\d+){3}$/.test(one) ? der(0x87, Buffer.from(one.split(".").map(Number))) : der(0x82, Buffer.from(one)))));
  const body = seq(der(0xa0, whole(Buffer.from([2]))), whole(serial), signedWith, name, seq(when(new Date(Date.now() - 3600e3)), when(new Date(Date.now() + 48 * 3600e3))), name, spki,
    der(0xa3, seq(seq(oid("2.5.29.17"), der(0x04, alt)))));
  const made = seq(body, signedWith, der(0x03, Buffer.from([0]), crypto.sign("sha256", body, privateKey)));
  return { key: privateKey.export({ type: "pkcs8", format: "pem" }), cert: "-----BEGIN CERTIFICATE-----\n" + made.toString("base64").replace(/(.{64})/g, "$1\n").trim() + "\n-----END CERTIFICATE-----\n",
    pin: crypto.createHash("sha256").update(spki).digest("base64") };
}

// ------------------------------------------------------------ the made-up school: three sites, told apart by the name asked for

const WHEN = "2777-12-25T07:59:00Z";
const guid = (n) => `a7770000-0000-4000-8000-00000000${String(1000 + n)}`;
const SELF = { id: "17771", name: "SECRET Student", sortable_name: "Student, SECRET", short_name: "SECRET", avatar_url: "https://made-up.example/SECRET.png", effective_locale: "en",
  permissions: { can_update_name: false } };
const course = (id) => ({ id: String(id), name: "SECRET Biology", course_code: "SECRET 201", workflow_state: "available", syllabus_body: '<p>SECRET syllabus <a href="/courses/41777/files/61777/download">SECRET</a></p>',
  grading_standard_id: null, apply_assignment_group_weights: true, hide_final_grades: false, grading_scheme: [["SECRET A", 0.94], ["SECRET B", 0.84]],
  term: { id: "8777", name: "SECRET Fall", start_at: "2777-09-25T00:00:00Z", end_at: WHEN },
  enrollments: [{ type: "student", role: "StudentEnrollment", enrollment_state: "active", computed_current_score: 91.777, computed_current_grade: "SECRET A-" }] });
const GROUPS = [{ id: "31777", name: "SECRET Labs", position: 1, group_weight: 40, rules: { drop_lowest: 1 }, assignments: [
  { id: "51777", name: "SECRET Lab report", description: "<p>SECRET what to hand in</p>", submission_types: ["online_upload"], grading_type: "points", points_possible: 10, due_at: WHEN, allowed_attempts: -1,
    locked_for_user: false, rubric: [{ id: "SECRET" }], submission: { workflow_state: "graded", score: 8.777, late: false, missing: false } },
  { id: "52777", name: "SECRET Problem set", description: null, submission_types: ["external_tool"], external_tool_tag_attributes: { url: "https://www.gradescope.com/auth/lti/callback", content_id: "77" },
    grading_type: "points", points_possible: 5, due_at: null, allowed_attempts: 1, locked_for_user: true, submission: { workflow_state: "unsubmitted", score: null } }] }];
const MODULES = [{ id: "71777", name: "SECRET Week 1", state: "started", items: [{ id: "1", title: "SECRET video", type: "ExternalUrl", external_url: "https://www.youtube.com/watch?v=SECRET" },
  { id: "2", title: "SECRET slides", type: "File" }, { id: "3", title: "SECRET recordings", type: "ExternalTool", external_url: "https://made-up.hosted.panopto.com/Panopto/LTI", content_id: "78" }] }];
const TABS = [{ id: "home", label: "SECRET Home", type: "internal" }, { id: "grades", label: "SECRET Grades", type: "internal" }, { id: "context_external_tool_77", label: "SECRET Hand-ins", type: "external" },
  { id: "context_external_tool_78", label: "SECRET Class recordings", type: "external" }];
const PAGES = [{ page_id: "81777", url: "secret-page", title: "SECRET Reading guide", body: "<p>SECRET words of a page</p>", published: true }];
const FILES = [{ id: "61777", display_name: "SECRET slides.pdf", "content-type": "application/pdf", mime_class: "pdf", url: "https://made-up.example/files/61777/download?verifier=SECRET", locked_for_user: false }];
const ANNOUNCEMENTS = [{ id: "95777", title: "SECRET Midterm room", message: "<p>SECRET</p>", posted_at: WHEN, context_code: "course_41777" }];
const PLANNER = [{ plannable_id: "51777", plannable_type: "assignment", plannable_date: WHEN, submissions: { submitted: false, graded: false }, plannable: { title: "SECRET Lab report" } },
  { plannable_id: "91777", plannable_type: "quiz", plannable_date: WHEN, submissions: false, plannable: { title: "SECRET Quiz" } }];
const CANVAS_PAGE = '<!doctype html><html><head><title>SECRET Dashboard</title><link rel="icon" href="data:,"></head><body><div id="application" class="ic-app"><header class="ic-app-header">SECRET School</header></div></body></html>';

const box = (id, count) => `<a class="courseBox" href="/courses/${id}"><h3 class="courseBox--shortname">SECRET 201</h3><div class="courseBox--name">SECRET Biology</div><div class="courseBox--assignments">${count}</div></a>`;
const ACCOUNT = '<!doctype html><html><head><title>SECRET Your Courses</title><link rel="icon" href="data:,"></head><body><nav><a href="/logout">SECRET Log Out</a></nav><div id="account-show">'
  + `<h1 class="pageHeading">SECRET Your Courses</h1><div class="courseList"><div class="courseList--term">SECRET Fall 2777</div><div class="courseList--coursesForTerm">${box(41777, "3 assignments")}${box(42777, "0 assignments")}</div></div>`
  + "</div></body></html>";
const stamped = (kind) => `<time class="submissionTimeChart--${kind}" datetime="2777-12-22 23:59:00 -0800">SECRET Dec 22</time>`;
const row = (head, status) => `<tr role="row"><th scope="row" class="table--primaryLink">${head}</th><td class="submissionStatus"><div class="submissionStatus--text">${status}</div></td>`
  + `<td><div class="submissionTimeChart">${stamped("releaseDate")}${stamped("dueDate")}</div></td></tr>`;
const COURSE_PAGE = '<!doctype html><html><head><title>SECRET Course</title><link rel="icon" href="data:,"></head><body><nav><a href="/logout">SECRET Log Out</a></nav>'
  + '<table id="assignments-student-table"><thead><tr><th>Name</th><th>Status</th><th>Released</th><th>Due (PST)</th></tr></thead><tbody>'
  + row("SECRET Lab report", "No Submission") + row('<a href="/courses/41777/assignments/5777/submissions/900777">SECRET Field notes</a>', "Submitted")
  + row('<a href="/courses/41777/assignments/6777/submissions/901777">SECRET Quiz</a>', "8.777 / 10.777") + "</tbody></table></body></html>";
const LOGIN = '<!doctype html><html><body><form action="/login" method="post"><input type="password" name="session[password]"></form>SECRET Log in</body></html>';

const lecture = (n) => ({ Id: guid(n), Name: "SECRET Lecture 9", StartTime: WHEN, Duration: 3000.777, FolderDetails: { Id: guid(900), Name: "SECRET BIO 201" },
  Urls: { ViewerUrl: `https://made-up.hosted.panopto.com/Panopto/Pages/Viewer.aspx?id=${guid(n)}`, CaptionDownloadUrl: null } });
const SRT = "1\r\n00:00:01,000 --> 00:00:04,000\r\nSECRET Good morning, this is lecture 9.\r\n\r\n" + "2\r\n00:00:04,000 --> 00:00:09,000\r\nSECRET words of the lecture.\r\n\r\n".repeat(8);
const LECTURE_PAGE = '<!doctype html><html><head><title>SECRET Lecture 9</title><link rel="icon" href="data:,"></head><body><div id="viewer">SECRET</div></body></html>';

/** The made-up school. It answers by the name it was asked under, and writes down every question with how it came. */
function school(made) {
  const asked = [];
  const server = https.createServer({ key: made.key, cert: made.cert }, (req, res) => {
    const at = new URL(req.url, "https://x");
    const host = String(req.headers.host || "").split(":")[0];
    const site = Object.keys(NAMES).find((key) => NAMES[key] === host) || "another name";
    const signedIn = String(req.headers.cookie || "").includes(COOKIE + "=");
    asked.push({ site, method: req.method, path: at.pathname, sign_in: signedIn, from: req.headers["sec-fetch-site"] || "", mode: req.headers["sec-fetch-mode"] || "", origin: !!req.headers.origin,
      referer: !!req.headers.referer, accept: String(req.headers.accept || "") });
    const send = (status, type, body, more) => { res.writeHead(status, Object.assign({ "Content-Type": type, "Cache-Control": "no-store" }, more || {})); res.end(body); };
    const data = (status, body, more) => send(status, "application/json; charset=utf-8", (status === 200 ? "while(1);" : "") + JSON.stringify(body), Object.assign({ "X-Rate-Limit-Remaining": "699.9", "X-Request-Cost": "0.05" }, more || {}));
    // The page a tab is opened on: this is where the made-up sign-in is set, as a site's own sign-in sets one.
    const page = (markup) => send(200, "text/html; charset=utf-8", markup, { "Set-Cookie": `${COOKIE}=1; Path=/; Secure; HttpOnly; SameSite=Lax` });
    const p = at.pathname;
    if (req.method !== "GET") return send(405, "text/plain", "SECRET only GET is answered");
    if (site === "canvas") {
      if (p === "/courses/41777" || p === "/") return page(CANVAS_PAGE);
      if (!p.startsWith("/api/v1/")) return send(404, "text/html", "<html><body>SECRET no</body></html>");
      if (!signedIn) return data(401, { status: "unauthenticated", errors: [{ message: "SECRET user authorization required" }] }, { "WWW-Authenticate": 'Bearer realm="canvas-lms"' });
      if (p === "/api/v1/users/self") return data(200, SELF);
      if (p === "/api/v1/courses") return data(200, at.searchParams.get("enrollment_state") === "active" ? [course(41777), course(42777)] : []);
      if (/\/assignment_groups$/.test(p)) return data(200, GROUPS);
      if (/\/grading_standards$/.test(p)) return data(200, []);
      if (/\/modules$/.test(p)) return data(200, MODULES);
      if (/\/tabs$/.test(p)) return data(200, TABS);
      if (/\/pages$/.test(p)) return data(200, PAGES);
      if (/\/files$/.test(p)) return p.includes("42777") ? data(403, { status: "unauthorized", errors: [{ message: "SECRET not allowed" }] }) : data(200, FILES);
      if (/\/quizzes$/.test(p)) return data(200, []);
      if (p === "/api/v1/announcements") return data(200, ANNOUNCEMENTS);
      if (p === "/api/v1/planner/items") return data(200, PLANNER);
      return data(404, { errors: [{ message: "SECRET The specified resource does not exist." }] });
    }
    if (site === "gradescope") {
      if (p === "/") return page(ACCOUNT);
      if (!signedIn) return send(200, "text/html; charset=utf-8", LOGIN);
      if (p === "/account") return send(200, "text/html; charset=utf-8", ACCOUNT);
      if (p === "/courses/41777") return send(200, "text/html; charset=utf-8", COURSE_PAGE);
      return send(404, "text/html", "<html><body>SECRET gone</body></html>");
    }
    if (site === "panopto") {
      if (p === "/Panopto/Pages/Viewer.aspx") return page(LECTURE_PAGE);
      if (!signedIn) return send(401, "application/json", JSON.stringify({ Message: "SECRET Authorization has been denied for this request." }));
      if (p === "/Panopto/api/v1/users/me/sessions/viewed") return send(200, "application/json", JSON.stringify({ Results: [lecture(1), lecture(2)] }));
      if (p === `/Panopto/api/v1/folders/${guid(900)}/sessions`) return send(200, "application/json", JSON.stringify({ Results: [lecture(1), lecture(2), lecture(3)] }));
      if (p === "/Panopto/Pages/Transcription/GenerateSRT.ashx") return send(200, "text/plain; charset=utf-8", SRT);
      return send(404, "text/html", "<html><body>SECRET gone</body></html>");
    }
    return send(404, "text/plain", "SECRET no such site");
  });
  return { server, asked };
}

// ------------------------------------------------------------ a throwaway browser, driven through its own debugging pipe

/** Start one browser with an empty profile of its own and no window. It can reach the made-up names on this computer
and nothing else: every other name is sent nowhere. */
function launch(exe, profile, port, pin) {
  const rules = Object.values(NAMES).map((name) => `MAP ${name} 127.0.0.1`).concat("MAP * ~NOTFOUND", "EXCLUDE 127.0.0.1").join(", ");
  const args = ["--headless=new", `--user-data-dir=${profile}`, "--remote-debugging-pipe", "--enable-unsafe-extension-debugging", "--no-first-run", "--no-default-browser-check",
    "--disable-search-engine-choice-screen", "--disable-sync", "--disable-component-update", "--disable-background-networking", `--ignore-certificate-errors-spki-list=${pin}`, `--host-resolver-rules=${rules}`, "about:blank"];
  const child = spawn(exe, args, { stdio: ["ignore", "ignore", "ignore", "pipe", "pipe"] });
  const out = child.stdio[3], inp = child.stdio[4];
  let next = 1, buffer = Buffer.alloc(0);
  const waiting = new Map(), events = [];
  inp.on("data", (chunk) => {
    buffer = Buffer.concat([buffer, chunk]);
    for (;;) {
      const end = buffer.indexOf(0);
      if (end < 0) break;
      const msg = JSON.parse(buffer.subarray(0, end).toString("utf8"));
      buffer = buffer.subarray(end + 1);
      if (msg.id && waiting.has(msg.id)) {
        const one = waiting.get(msg.id); waiting.delete(msg.id);
        if (msg.error) one.no(new Error(one.method + ": " + JSON.stringify(msg.error))); else one.ok(msg.result);
      } else events.push(msg);
    }
  });
  const send = (method, params, sessionId) => {
    const id = next++;
    const msg = { id, method, params: params || {} };
    if (sessionId) msg.sessionId = sessionId;
    out.write(JSON.stringify(msg) + "\0");
    return new Promise((ok, no) => waiting.set(id, { ok, no, method }));
  };
  return { child, send, events, port };
}

async function until(what, test, ms) {
  const end = Date.now() + (ms || 15000);
  for (;;) {
    const got = await test();
    if (got) return got;
    if (Date.now() > end) throw new Error("waited too long for " + what);
    await sleep(150);
  }
}

/** Run a line of script in a page and hand back what it gave. */
async function ask(b, session, expression) {
  const got = await Promise.race([b.send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true }, session), sleep(8000).then(() => null)]);
  if (!got) throw new Error("no answer from the page for: " + expression.slice(0, 60));
  if (got.exceptionDetails) throw new Error("the page threw: " + JSON.stringify(got.exceptionDetails.exception ? got.exceptionDetails.exception.description : got.exceptionDetails.text));
  return got.result.value;
}

const attach = async (b, targetId) => (await b.send("Target.attachToTarget", { targetId, flatten: true })).sessionId;
const targets = async (b) => (await b.send("Target.getTargets", { filter: [{}] })).targetInfos;

/** Press a button of the little window with the mouse, as a person would: a press is what the browser counts as the
user's own act. */
async function press(b, session, id) {
  const at = await ask(b, session, `(() => { const b = document.getElementById(${JSON.stringify(id)}); b.scrollIntoView({ block: "center" }); const r = b.getBoundingClientRect();
    return { x: r.x + r.width / 2, y: r.y + r.height / 2, hidden: b.hidden || !r.width, disabled: b.disabled }; })()`);
  if (at.hidden || at.disabled) throw new Error(`the button "${id}" can't be pressed: ${JSON.stringify(at)}`);
  for (const type of ["mousePressed", "mouseReleased"]) await b.send("Input.dispatchMouseEvent", { type, x: at.x, y: at.y, button: "left", clickCount: 1 }, session);
}

const START = { canvas: "/courses/41777", gradescope: "/", panopto: `/Panopto/Pages/Viewer.aspx?id=${guid(5)}` };
const startOf = (site, port) => `https://${NAMES[site]}:${port}${START[site]}`;

/** Open a made-up site in a tab of its own and wait until its page is there. */
async function openTab(b, address) {
  const tab = await b.send("Target.createTarget", { url: address, forTab: true });
  const page = await until("the tab's page", async () => (await targets(b)).find((one) => one.type === "page" && one.url.startsWith(address)));
  const session = await attach(b, page.targetId);
  await until("the page to load", () => ask(b, session, "document.readyState === 'complete'"));
  await b.send("Target.activateTarget", { targetId: page.targetId });
  return { tab: tab.targetId, page: page.targetId, session };
}

/** What the little window shows once a check has ended. */
async function shown(b, session) {
  await until("the check to end", () => ask(b, session, "!document.getElementById('after').hidden || !document.getElementById('trouble').hidden"), 45000);
  const raw = await ask(b, session, "document.getElementById('raw').textContent");
  return {
    trouble: await ask(b, session, "document.getElementById('trouble').hidden ? '' : document.getElementById('trouble').textContent"),
    lines: await ask(b, session, "Array.from(document.querySelectorAll('#lines li')).map((li) => (li.className ? li.className + ': ' : '') + li.textContent)"),
    report: raw ? JSON.parse(raw) : null,
  };
}

/** Press Save the report and read the file the browser wrote. */
async function saved(b, session, folder) {
  b.events.length = 0;
  await press(b, session, "save");
  const began = await until("the save to begin", async () => b.events.find((one) => one.method === "Browser.downloadWillBegin"), 10000);
  await until("the save to end", async () => b.events.find((one) => one.method === "Browser.downloadProgress" && one.params.state === "completed"), 10000);
  const name = began.params.suggestedFilename;
  const file = fs.readdirSync(folder).map((one) => path.join(folder, one)).sort((a, c) => fs.statSync(c).mtimeMs - fs.statSync(a).mtimeMs)[0];
  const text = fs.readFileSync(file, "utf8");
  return { name, text, said: await ask(b, session, "document.getElementById('saved').hidden ? '' : document.getElementById('saved').textContent") };
}

const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
// A page that was only just made says "complete" of its first, empty document, before the helper's own page is in it.
const HELPERS_PAGE = "document.readyState === 'complete' && location.protocol === 'chrome-extension:' && !!document.getElementById('check')";
const READY = HELPERS_PAGE + " && !document.getElementById('check').disabled";

// ------------------------------------------------------------ one browser, both parts

async function playIn(name, exe, checks) {
  const made = certificate(Object.values(NAMES).concat("127.0.0.1"));
  const { server, asked } = school(made);
  await new Promise((ok) => server.listen(0, "127.0.0.1", ok));
  const port = server.address().port;
  const scratch = fs.mkdtempSync(path.join(os.tmpdir(), "noir-check-play-"));
  const record = { browser: "", as_it_is: {}, with_the_site_named: {} };
  const hold = (what, yes, more) => checks.push(Object.assign({ browser: name, check: what, holds: !!yes }, more ? { saw: more } : {}));
  const most = require(path.join(HELPER, "probe.js")) && globalThis.noirCheck.MOST;
  let b = null;

  // -------- 1. the helper exactly as it is
  try {
    const downloads = path.join(scratch, "saved-1");
    fs.mkdirSync(downloads);
    b = launch(exe, path.join(scratch, "profile-1"), port, made.pin);
    record.browser = (await b.send("Browser.getVersion")).product;
    await b.send("Browser.setDownloadBehavior", { behavior: "allow", downloadPath: downloads, eventsEnabled: true });
    const { id } = await b.send("Extensions.loadUnpacked", { path: HELPER });
    hold("the helper loads as it is, the way Load unpacked loads it", /^[a-p]{32}$/.test(String(id)));

    for (const site of ["canvas", "gradescope", "panopto"]) {
      const out = (record.as_it_is[site] = {});
      const tab = await openTab(b, startOf(site, port));
      asked.length = 0; // from here on, only what the helper asks
      // The toolbar button, pressed on this tab. This is what gives the helper the tab, and nothing else does.
      const before = (await targets(b)).map((one) => one.targetId); // a little window just closed may still be listed for a moment
      await b.send("Extensions.triggerAction", { id, targetId: tab.tab });
      const little = await until("the little window", async () => (await targets(b)).find((one) => one.type === "page" && !before.includes(one.targetId) && one.url.startsWith(`chrome-extension://${id}/popup.html`)), 8000);
      const win = await attach(b, little.targetId);
      await until("Check this site to be ready", () => ask(b, win, READY));
      if (site === "canvas") {
        const manifest = await ask(b, win, "(() => { const m = chrome.runtime.getManifest(); return { permissions: m.permissions, host: m.host_permissions || [], optional: m.optional_host_permissions || [] }; })()");
        hold("the browser reads the helper as asking for the tab in front and nothing else", same(manifest, { permissions: ["activeTab", "scripting"], host: [], optional: ["https://*/*"] }), manifest);
      }
      out.first_screen = await ask(b, win, "document.getElementById('looks').hidden ? '' : document.getElementById('looks').textContent");
      hold(`${site}: before anything is read, the little window says which site it takes the tab for`, out.first_screen.startsWith(`This tab is on ${site[0].toUpperCase()}${site.slice(1)}`), out.first_screen.slice(0, 50));
      hold(`${site}: nothing is asked of the site before Check this site is pressed`, asked.length === 0, asked.length);

      await press(b, win, "check");
      const got = await shown(b, win);
      out.lines = got.lines;
      out.report = got.report;
      out.asked = asked.map((one) => `${one.method} ${one.path} sign-in=${one.sign_in ? "came" : "missing"} from=${one.from} mode=${one.mode}`);
      const mine = asked.filter((one) => one.site === site);
      hold(`${site}: the check ran from the real little window and ended as read`, !got.trouble && got.report && got.report.outcome === "read" && got.report.site === site, got.trouble || (got.report && got.report.outcome));
      hold(`${site}: every question was a GET to that site, from its own page, with the sign-in the page already had`,
        mine.length > 0 && mine.length === asked.length && asked.every((one) => one.method === "GET" && one.sign_in && one.from === "same-origin" && one.mode === "same-origin" && !one.origin), asked.length);
      hold(`${site}: no more questions than its ceiling`, asked.length <= most[site] && got.report && got.report.requests.length === asked.length, `${asked.length} of ${most[site]}`);
      hold(`${site}: the report holds nothing of what was read`, got.report && !MARKS.test(JSON.stringify(got.report)) && !MARKS.test(got.lines.join("\n")));
      hold(`${site}: the page's own scripts never see the helper`, (await ask(b, tab.session, "typeof globalThis.noirCheck")) === "undefined");

      const file = await saved(b, win, downloads);
      out.saved_as = file.name;
      hold(`${site}: Save the report writes the report that was shown, under its own name`, file.name === `noir-check-${site}.json` && same(JSON.parse(file.text), got.report) && !MARKS.test(file.text) && file.said.includes(file.name), file.name);

      if (site === "canvas") {
        // The background button, with nobody there to answer the browser's own question.
        asked.length = 0;
        await press(b, win, "background");
        await sleep(4000);
        const still = (await targets(b)).some((one) => one.targetId === little.targetId);
        out.background_press = { little_window_still_open: still, school_asked: asked.length };
        if (still) out.background_press.says = await ask(b, win, "document.getElementById('trouble').hidden ? '' : document.getElementById('trouble').textContent");
        hold("canvas: with nobody to say yes to the browser's question, the background asks the school nothing", asked.length === 0, asked.length);
      }
      await b.send("Target.closeTarget", { targetId: little.targetId }).catch(() => {});
      await b.send("Target.closeTarget", { targetId: tab.page }).catch(() => {});
    }

    // Nothing the helper is let reach may be left standing once it is done.
    const again = await b.send("Target.createTarget", { url: `chrome-extension://${id}/popup.html` });
    const page = await attach(b, again.targetId);
    await until("the helper's page", () => ask(b, page, HELPERS_PAGE));
    const standing = await ask(b, page, "chrome.permissions.getAll().then((all) => all.origins || [])");
    record.as_it_is.left_standing = standing;
    hold("when it is done the helper is let reach no site at all", Array.isArray(standing) && standing.length === 0, standing);
  } catch (error) {
    record.as_it_is.stopped = String(error && error.message ? error.message : error);
    hold("the play of the helper as it is ran to its end", false, record.as_it_is.stopped);
  } finally {
    if (b) b.child.kill();
    b = null;
  }

  // -------- 2. a copy whose manifest names the made-up Canvas: the background question, asked for real
  try {
    const copy = path.join(scratch, "helper-with-the-site-named");
    fs.cpSync(HELPER, copy, { recursive: true });
    const manifest = JSON.parse(fs.readFileSync(path.join(copy, "manifest.json"), "utf8"));
    manifest.host_permissions = [`https://${NAMES.canvas}/*`];
    fs.writeFileSync(path.join(copy, "manifest.json"), JSON.stringify(manifest, null, 2));
    b = launch(exe, path.join(scratch, "profile-2"), port, made.pin);
    const { id } = await b.send("Extensions.loadUnpacked", { path: copy });
    const tab = await openTab(b, startOf("canvas", port));
    // The helper's own page, to learn the tab's number: with the site named in the manifest it may be told the address.
    const finder = await b.send("Target.createTarget", { url: `chrome-extension://${id}/popup.html` });
    const finderS = await attach(b, finder.targetId);
    await until("the helper's page", () => ask(b, finderS, HELPERS_PAGE));
    const number = await ask(b, finderS, `chrome.tabs.query({}).then((all) => (all.find((one) => String(one.url || "").startsWith(${JSON.stringify(`https://${NAMES.canvas}`)})) || {}).id)`);
    await b.send("Target.closeTarget", { targetId: finder.targetId });
    if (typeof number !== "number") throw new Error("the tab's number was not found");
    const little = await b.send("Target.createTarget", { url: `chrome-extension://${id}/popup.html?tab=${number}` });
    const win = await attach(b, little.targetId);
    await until("Check this site to be ready", () => ask(b, win, READY));
    await press(b, win, "check");
    const first = await shown(b, win);
    asked.length = 0;
    await press(b, win, "background");
    await until("the background's answer", () => ask(b, win, "/Reading in the background/.test(document.getElementById('lines').textContent) || !document.getElementById('trouble').hidden"), 20000);
    const got = await shown(b, win);
    const back = (got.report && got.report.background) || null;
    record.with_the_site_named = { first_outcome: first.report && first.report.outcome, background: back, asked: asked.map((one) => `${one.method} ${one.path} sign-in=${one.sign_in ? "came" : "missing"} from=${one.from} origin=${one.origin ? "sent" : "none"} referer=${one.referer ? "sent" : "none"}`),
      line: got.lines.find((one) => one.includes("Reading in the background")) || "" };
    hold("the background's one question reaches the school with the sign-in, and the helper says it worked",
      asked.length === 1 && asked[0].method === "GET" && asked[0].path === "/api/v1/users/self" && asked[0].sign_in && back && back.worked === true && back.status === 200 && back.signed_in === true, record.with_the_site_named.asked);
    hold("the background's answer holds nothing of what was read", back && !MARKS.test(JSON.stringify(back)));
  } catch (error) {
    record.with_the_site_named.stopped = String(error && error.message ? error.message : error);
    hold("the play of the background question ran to its end", false, record.with_the_site_named.stopped);
  } finally {
    if (b) b.child.kill();
    server.close();
    await sleep(800);
    try { fs.rmSync(scratch, { recursive: true, force: true, maxRetries: 5, retryDelay: 300 }); } catch (_) { /* a browser still letting go of its folder; it is in the temp folder */ }
  }
  return record;
}

(async () => {
  const checks = [];
  const out = { what: "the Noir check played in real, throwaway browsers against a made-up school on this computer", node: process.version, browsers: {}, not_shown: [
    "a real school's answers: only the user's own run shows those",
    "a yes to the browser's own permission question: no program can give one, so the background question was asked from a copy whose manifest names the made-up site",
    "Brave, and any browser not installed here",
  ] };
  for (const [name, places] of Object.entries(BROWSERS)) {
    const exe = places.find((one) => fs.existsSync(one));
    if (!exe) { out.browsers[name] = { browser: "not installed here" }; continue; }
    try {
      out.browsers[name] = await playIn(name, exe, checks);
    } catch (error) {
      out.browsers[name] = Object.assign(out.browsers[name] || {}, { stopped: String(error && error.message ? error.message : error) });
      checks.push({ browser: name, check: "the play ran to its end", holds: false, saw: String(error && error.message ? error.message : error) });
    }
  }
  out.checks = checks;
  out.all_hold = checks.length > 0 && checks.every((one) => one.holds);
  fs.writeFileSync(OUT, JSON.stringify(out, null, 1) + "\n");
  checks.forEach((one) => console.log(`${one.holds ? "holds" : "FAILS"}  ${one.browser}: ${one.check}${one.holds || one.saw === undefined ? "" : "  (" + JSON.stringify(one.saw) + ")"}`));
  console.log(out.all_hold ? `\nAll ${checks.length} hold.` : "\nNot all hold.");
  process.exit(out.all_hold ? 0 : 1);
})();
