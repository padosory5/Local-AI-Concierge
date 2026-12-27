"use strict";

// The helper played in real browsers, end to end (23 December 2026), before the user loads it into their own.
//
// It starts a throwaway, headless copy of each browser installed here (its own empty profile, no window, and every
// name but the made-up ones sent nowhere), serves a made-up Canvas and a made-up file store from this computer, and
// lets the helper read it the way it would read a school:
//
//   the browser -> the helper's background script -> the browser's own channel to one named program ->
//   concierge/browser/host.py -> a temporary folder -> Noir's own reader (concierge/connections/canvas_whole.py)
//
// Two things differ from the helper as the user loads it, and only in the copy this play makes:
//   - its manifest names the made-up sites, because no program can say yes to the browser's own permission question;
//   - it asks for a play-only program name, which this play names to the browsers and takes back when it ends, so
//     nothing of the user's own Noir is named or touched. The program started is the real one.
//
// What it shows is how real browsers behave with the helper as built: that the channel to Noir works, that the
// sign-in the browser has goes with each question, what is asked and in what order, and that what arrives is what
// Noir's reader shows as questions. It says nothing about a real school's answers.
//
//   node evals/school/terms/browser_play.js      # writes browser_play.json beside itself
//
// This is the play of 23 December 2026's course reader, with what the same day's second build added: the school's
// courses are of terms, one that it still lists as open is of a term long over, it lists two more that are over by its
// own word, and one course shows each score and no total.

const fs = require("fs");
const os = require("os");
const path = require("path");
const https = require("https");
const crypto = require("crypto");
const { spawn, spawnSync, execFileSync } = require("child_process");

const REPO = path.join(__dirname, "..", "..", "..");
const HELPER = path.join(REPO, "concierge", "browser", "extension");
const PYTHON = path.join(REPO, ".venv", "Scripts", "python.exe");
const OUT = path.join(__dirname, "browser_play.json");
const PLAY_HOST = "com.noiragents.helper.play";
const BROWSERS = {
  chrome: { exe: ["C:/Program Files/Google/Chrome/Application/chrome.exe", "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe"], key: "HKCU\\Software\\Google\\Chrome\\NativeMessagingHosts\\" + PLAY_HOST },
  edge: { exe: ["C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe", "C:/Program Files/Microsoft/Edge/Application/msedge.exe"], key: "HKCU\\Software\\Microsoft\\Edge\\NativeMessagingHosts\\" + PLAY_HOST },
};
// Made-up names, sent to this computer by a rule the throwaway browser is started with. Nothing of these is real.
const NAMES = { canvas: "canvas.made-up-school.test", store: "cluster.inscloudgate.net" };
const SITE = "https://" + NAMES.canvas;
const COOKIE = "made_up_sign_in";
const HANDOUT = "Lab 3 handout\r\n\r\nQuestion 1. State your hypothesis about osmosis in the potato cores.\r\nQuestion 2. Plot mass change against concentration.\r\nQuestion 3. Where does the line cross zero, and what does that mean?\r\n";
const sleep = (ms) => new Promise((done) => setTimeout(done, ms));

// ------------------------------------------------------------ a certificate for the made-up names, made here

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


// ------------------------------------------------------------ the made-up Canvas and its file store, told apart by the name asked for

const soon = (days) => new Date(Date.now() + days * 86400e3).toISOString().replace(/\.\d+Z$/, "Z");
// The term in progress, and one long over. Their dates are counted from today, so the play holds on any day.
const NOW_TERM = { id: 3, name: "Autumn term (made up)", start_at: soon(-80), end_at: soon(10) };
const OLD_TERM = { id: 1, name: "Spring term (made up)", start_at: soon(-270), end_at: soon(-190) };
const COURSES = [
  { id: "1", name: "Introductory Biology", course_code: "BIO 201", term: NOW_TERM, apply_assignment_group_weights: true, uuid: "NOT-HANDED-ON",
    syllabus_body: "<h3>BIO 201</h3><p>Labs on Thursday. <strong>No late quizzes.</strong></p>", enrollments: [{ type: "student", computed_current_score: 91.4, computed_current_grade: "A-", user_id: "NOT-HANDED-ON" }] },
  // It shows each score and no total, and keeps no weights at the site: its syllabus lists the parts with their shares.
  { id: "2", name: "Calculus II", course_code: "MATH 240", term: NOW_TERM, apply_assignment_group_weights: false, hide_final_grades: true,
    syllabus_body: "<p>Problem sets are due on Tuesdays.</p><ul><li>Problem sets: 40%</li><li>Exams: 60%</li></ul>", enrollments: [{ type: "student", computed_current_score: null, computed_current_grade: null }] },
  // Of a term long over, and still listed as open: none of its work is to be asked for.
  { id: "5", name: "General Chemistry", course_code: "CHEM 142", term: OLD_TERM, syllabus_body: "<p>AN-OLD-SYLLABUS</p>", enrollments: [{ type: "student", computed_current_score: 86.2, computed_final_score: 85.0, computed_final_grade: "B" }] }];
// Over by the school's own word.
const FINISHED = [
  { id: "6", name: "Mechanics", course_code: "PHYS 151", term: OLD_TERM, enrollments: [{ type: "student", computed_final_score: 91.0, computed_final_grade: "A-" }] },
  { id: "5", name: "General Chemistry", course_code: "CHEM 142", term: OLD_TERM, enrollments: [] }];
const work = (course, id, name, description, more) => Object.assign({ id: String(id), name, description, due_at: soon(3), points_possible: 20, submission_types: ["online_upload"],
  html_url: `${SITE}/courses/${course}/assignments/${id}`, allowed_attempts: -1, locked_for_user: false, secret_token: "NOT-HANDED-ON", submission: { workflow_state: "unsubmitted", score: null, missing: false, late: false, excused: false } }, more || {});
const GROUPS = {
  1: [{ id: "11", name: "Labs", group_weight: 30, assignments: [
    work(1, 3, "Lab report 3", `<p>Answer the questions in the handout: <a class="instructure_file_link" href="${SITE}/courses/1/files/5?wrap=1">Lab 3 handout.txt</a>.</p>`),
    work(1, 4, "Quiz 6", "<p>Covers lectures 14 to 16.</p>", { submission_types: ["online_quiz"], is_quiz_assignment: true })] }],
  2: [{ id: "21", name: "Problem sets", group_weight: 0, assignments: [
    work(2, 9, "Problem set 9", "<p>Answer <strong>every</strong> question and show your working.</p><ol><li>Find the derivative of x<sup>3</sup> sin x.</li><li>A tank holds 500 m<sup>3</sup> and drains at 12 m<sup>3</sup> an hour. How long until it holds 140 m<sup>3</sup>?</li>"
      + "<li>Explain why the chain rule is needed for composite functions.</li></ol>"),
    work(2, 8, "Problem set 8", "<p>Graded.</p>", { due_at: soon(-6), submission: { workflow_state: "graded", score: 19, submitted_at: soon(-7), missing: false, late: false, excused: false } })] }] };
const MODULES = { 1: [{ name: "Week 8", items: [{ title: "Lab 3 handout", type: "File", html_url: `${SITE}/courses/1/modules/items/2` }] }], 2: [] };
const PAGE = '<!doctype html><html><head><title>Made-up Canvas</title><link rel="icon" href="data:,"></head><body><div id="application">A made-up dashboard</div></body></html>';

/** The made-up school. It answers by the name it was asked under, and writes down every question with how it came. */
function school(made) {
  const asked = [];
  const server = https.createServer({ key: made.key, cert: made.cert }, (req, res) => {
    const at = new URL(req.url, "https://x");
    const host = String(req.headers.host || "").split(":")[0];
    const site = Object.keys(NAMES).find((key) => NAMES[key] === host) || "another name";
    const signedIn = String(req.headers.cookie || "").includes(COOKIE + "=");
    asked.push({ site, method: req.method, path: at.pathname, query: at.search, sign_in: signedIn, from: req.headers["sec-fetch-site"] || "", agent: /Chrome\//.test(String(req.headers["user-agent"] || "")) });
    const send = (status, type, body, more) => { res.writeHead(status, Object.assign({ "Content-Type": type, "Cache-Control": "no-store" }, more || {})); res.end(body); };
    const data = (status, body) => send(status, "application/json; charset=utf-8", (status === 200 ? "while(1);" : "") + JSON.stringify(body));
    const p = at.pathname;
    if (req.method !== "GET") return send(405, "text/plain", "only GET is answered");
    if (site === "store") return p === "/files/5/handout.txt" && at.searchParams.get("token") === "made-up" ? send(200, "text/plain", HANDOUT) : send(403, "text/plain", "no");
    if (site !== "canvas") return send(404, "text/plain", "no");
    if (p === "/") return send(200, "text/html; charset=utf-8", PAGE, { "Set-Cookie": `${COOKIE}=1; Path=/; Secure; HttpOnly; SameSite=Lax` });
    if (p === "/files/5/download") return signedIn ? send(302, "text/plain", "", { Location: `https://${NAMES.store}/files/5/handout.txt?token=made-up` }) : send(302, "text/plain", "", { Location: `${SITE}/login` });
    if (!p.startsWith("/api/v1/")) return send(404, "text/html", "<html><body>no</body></html>");
    if (!signedIn) return data(401, { status: "unauthenticated", errors: [{ message: "user authorization required" }] });
    if (p === "/api/v1/users/self") return data(200, { id: "77", name: "A made-up student" });
    if (p === "/api/v1/courses") return data(200, at.searchParams.get("enrollment_state") === "completed" ? FINISHED : COURSES);
    const list = /^\/api\/v1\/courses\/(\d)\/(assignment_groups|modules)$/.exec(p);
    if (list) return data(200, (list[2] === "modules" ? MODULES : GROUPS)[list[1]] || []);
    if (p === "/api/v1/courses/1/files/5") return data(200, { id: "5", display_name: "Lab 3 handout.txt", filename: "lab3.txt", "content-type": "text/plain", size: HANDOUT.length, locked_for_user: false, url: `${SITE}/files/5/download?download_frd=1&verifier=made-up` });
    return data(404, { errors: [{ message: "not found" }] });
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

/** Open a made-up site in a tab of its own and wait until its page is there. */
async function openTab(b, address) {
  const tab = await b.send("Target.createTarget", { url: address, forTab: true });
  const page = await until("the tab's page", async () => (await targets(b)).find((one) => one.type === "page" && one.url.startsWith(address)));
  const session = await attach(b, page.targetId);
  await until("the page to load", () => ask(b, session, "document.readyState === 'complete'"));
  await b.send("Target.activateTarget", { targetId: page.targetId });
  return { tab: tab.targetId, page: page.targetId, session };
}


const MAY_ASK = /^\/api\/v1\/(?:users\/self|courses|courses\/\d+\/assignment_groups|courses\/\d+\/modules|courses\/\d+\/files\/\d+)$/;
const READS = `
import json, sys
from datetime import datetime, timezone
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
from concierge.browser import Helper, MemoryRegistry
from concierge.connections import canvas_whole
helper = Helper(Path(sys.argv[1]), registry=MemoryRegistry())
status = helper.status()
reading, files = helper.handed("canvas")
now = datetime.now(timezone.utc)
told = canvas_whole.items_of(reading, now)
set9 = canvas_whole.asks(reading, "canvas:assignment:9", files)
lab = canvas_whole.asks(reading, "canvas:assignment:3", files)
print(json.dumps({"there": status["there"], "version": status["version"], "sites": [[one["host"], one["state"]] for one in status["sites"]],
  "courses": [[one.get("code"), one.get("term"), one.get("weighted"), one.get("skipped", ""), len(one.get("groups") or []), one.get("syllabus", "")[:20]] for one in reading["courses"]], "raw": json.dumps(reading),
  "items": [[one["title"], one["course"], one["state"], one.get("score", "")] for one in told["items"] + told["loose"]],
  "standing": [[one["course"], one["score"], one["grade"], "sum" if one.get("sum") else "final" if one.get("final") else ""] for one in told["standing"]],
  "terms": told["terms"], "sheet": {key: canvas_whole.course_sheet(reading, "MATH 240", None, files).get(key) for key in ("shares", "shares_from", "hides")},
  "worth": set9.get("worth"), "group": set9.get("group"),
  "set9": {"found": set9["found"], "questions": [[one["label"], canvas_whole.markup.text_of(one["blocks"])] for one in set9["questions"]]},
  "lab": {"found": lab["found"], "from": lab.get("from"), "files": [[one.get("name"), one.get("state")] for one in lab["files"]], "questions": [[one["label"], canvas_whole.markup.text_of(one["blocks"])] for one in lab["questions"]]},
  "kept": sorted(str(Path(one["path"]).name) for one in files.values() if one.get("path"))}))
`;

function noirReads(folder) {
  const done = spawnSync(PYTHON, ["-c", READS, folder], { cwd: REPO, encoding: "utf8", env: Object.assign({}, process.env, { LOCALAPPDATA: path.join(folder, "..", "appdata"), PYTHONIOENCODING: "utf-8" }) });
  if (done.status !== 0) throw new Error("Noir's reader: " + String(done.stderr).slice(-600));
  return JSON.parse(done.stdout);
}

const readJson = (file) => { try { return JSON.parse(fs.readFileSync(file, "utf8")); } catch (_) { return null; } };

async function playIn(name, browser, exe, checks) {
  const made = certificate(Object.values(NAMES).concat("127.0.0.1"));
  const { server, asked } = school(made);
  await new Promise((ok, no) => { server.once("error", no); server.listen(443, "127.0.0.1", ok); });
  const scratch = fs.mkdtempSync(path.join(os.tmpdir(), "noir-helper-play-"));
  const folder = path.join(scratch, "school");
  const record = { browser: "" };
  const hold = (what, yes, saw) => checks.push(Object.assign({ browser: name, check: what, holds: !!yes }, saw !== undefined ? { saw } : {}));
  let b = null, named = false;
  try {
    // The real program, named to this browser under a play-only name, the way Noir's own set-up names it.
    fs.mkdirSync(folder, { recursive: true });
    const starter = path.join(scratch, "host.bat");
    fs.writeFileSync(starter, `@echo off\r\ncd /d "${REPO}"\r\n"${PYTHON}" -m concierge.browser.host "${folder}" %*\r\n`);
    const manifestFile = path.join(scratch, "host.json");
    const id = "maccbjcnjhjglijfiicjhfdobldaiodk";
    fs.writeFileSync(manifestFile, JSON.stringify({ name: PLAY_HOST, description: "A play of Noir's helper.", path: starter, type: "stdio", allowed_origins: [`chrome-extension://${id}/`] }));
    execFileSync("reg", ["add", browser.key, "/ve", "/t", "REG_SZ", "/d", manifestFile, "/f"], { stdio: "ignore" });
    named = true;
    // The helper as it is, but for the two things said at the top.
    const copy = path.join(scratch, "helper");
    fs.cpSync(HELPER, copy, { recursive: true });
    const manifest = JSON.parse(fs.readFileSync(path.join(copy, "manifest.json"), "utf8"));
    manifest.host_permissions = [`${SITE}/*`, "https://*.inscloudgate.net/*"];
    fs.writeFileSync(path.join(copy, "manifest.json"), JSON.stringify(manifest, null, 2));
    const script = fs.readFileSync(path.join(copy, "background.js"), "utf8");
    if (!script.includes('const HOST = "com.noiragents.helper";')) throw new Error("the helper's program name is not where this play expects it");
    fs.writeFileSync(path.join(copy, "background.js"), script.replace('const HOST = "com.noiragents.helper";', `const HOST = "${PLAY_HOST}";`));

    b = launch(exe, path.join(scratch, "profile"), 443, made.pin);
    record.browser = (await b.send("Browser.getVersion")).product;
    const loaded = await b.send("Extensions.loadUnpacked", { path: copy });
    hold("the helper loads, and its identity is the one Noir's program answers to", loaded.id === id, loaded.id);

    // 1. The line to Noir: the browser starts the real program for the helper, which says it is there.
    const status = await until("the helper to reach Noir's program", async () => readJson(path.join(folder, "status.json")), 20000).catch(() => null);
    hold("the browser starts Noir's program for the helper, and the helper says hello through it", status && status.version === manifest.version && Array.isArray(status.sites) && status.sites.length === 0, status);
    hold("before any site is allowed, nothing is asked of the school", asked.length === 0, asked.length);

    // 2. The user opens Canvas and signs in (the made-up page sets a sign-in as a site does), then allows the site in the
    //    helper's own window. The browser's question can't be answered by a program, so the copy's manifest stands for the yes.
    const tab = await openTab(b, SITE + "/");
    asked.length = 0;
    const little = await b.send("Target.createTarget", { url: `chrome-extension://${id}/popup.html` });
    const win = await attach(b, little.targetId);
    await until("the helper's own window", () => ask(b, win, "document.readyState === 'complete' && location.protocol === 'chrome-extension:' && !!document.getElementById('noir')"));
    await until("the window to say Noir is there", () => ask(b, win, "document.getElementById('noir').textContent.startsWith('Connected to Noir')"), 10000).catch(() => null);
    record.window_says = await ask(b, win, "document.getElementById('noir').textContent");
    hold("the helper's own window says it is connected to Noir", record.window_says.startsWith("Connected to Noir"), record.window_says);
    await ask(b, win, `chrome.runtime.sendMessage({ noir: "allowed", origin: ${JSON.stringify(SITE)} }).then(() => true)`);
    const where = path.join(folder, "sites", NAMES.canvas, "read.json");
    const reading = await until("the reading to arrive in Noir's folder", async () => readJson(where), 30000).catch(() => null);
    await sleep(500);
    record.asked_for_a_reading = asked.map((one) => `${one.method} ${one.path} sign-in=${one.sign_in ? "came" : "missing"} from=${one.from}`);
    hold("a reading arrives whole in Noir's folder", reading && reading.site === SITE && reading.kind === "canvas" && reading.courses.length === 4, reading && reading.courses.length);
    hold("the courses that are over are asked for once, as one list, and nothing of their work is asked for",
      asked.filter((one) => one.path === "/api/v1/courses").map((one) => new URLSearchParams(one.query).get("enrollment_state")).join(",") === "active,completed"
      && !asked.some((one) => /^\/api\/v1\/courses\/[56]\//.test(one.path)) && !asked.filter((one) => one.path === "/api/v1/courses")[1].query.includes("syllabus_body"), asked.map((one) => one.path + one.query));
    hold("it asked who is signed in, then the courses, then each course's work and materials, one after another",
      JSON.stringify(asked.map((one) => one.path)) === JSON.stringify(["/api/v1/users/self", "/api/v1/courses", "/api/v1/courses", "/api/v1/courses/1/assignment_groups", "/api/v1/courses/1/modules", "/api/v1/courses/2/assignment_groups", "/api/v1/courses/2/modules"]), asked.map((one) => one.path));
    hold("every question was a GET of one of the site's own lists, with the sign-in the browser already had", asked.length > 0 && asked.every((one) => one.site === "canvas" && one.method === "GET" && MAY_ASK.test(one.path) && one.sign_in), record.asked_for_a_reading);
    hold("no assignment was asked for by itself", !asked.some((one) => /\/assignments\/\d+/.test(one.path)));
    hold("only named fields were handed on, and nothing of a course is kept in the browser", reading && !JSON.stringify(reading).includes("NOT-HANDED-ON")
      && !/Biology|Problem set|derivative/.test(JSON.stringify(await ask(b, win, "chrome.storage.local.get(null)"))));

    // 3. Noir's own reader, on what arrived.
    let noir = noirReads(folder);
    record.noir_first = Object.assign({}, noir, { raw: undefined });
    hold("Noir says the helper is there and the site read", noir.there === true && noir.sites.length === 1 && noir.sites[0][0] === NAMES.canvas && noir.sites[0][1] === "read", noir.sites);
    hold("Noir lists the work with where each stands, and the user's standing in each course",
      noir.items.some((one) => one[0] === "Problem set 9" && one[1] === "MATH 240") && noir.items.some((one) => one[0] === "Problem set 8" && one[3] === "19 / 20") && noir.standing[0][1] === "91.4" && noir.standing[0][2] === "A-", { items: noir.items, standing: noir.standing });
    // What the second build of 23 December added, through a real browser.
    const by = Object.fromEntries(noir.courses.map((one) => [one[0], one]));
    hold("the courses of the term that is over arrive by name, term and grade alone", by["CHEM 142"] && by["CHEM 142"][3] === "past" && by["CHEM 142"][4] === 0 && by["CHEM 142"][5] === "" && by["PHYS 151"] && by["PHYS 151"][3] === "past"
      && by["BIO 201"][3] === "" && by["BIO 201"][4] === 1 && !noir.raw.includes("AN-OLD-SYLLABUS"), noir.courses);
    hold("each course says its term with the term's dates", noir.terms.length === 2 && noir.terms.every((one) => one.name && one.start && one.end), noir.terms);
    const stood = Object.fromEntries(noir.standing.map((one) => [one[0], one]));
    hold("where the site shows no total, Noir's sum of the scores it shows is said as Noir's; a course that is over shows its final grade",
      stood["MATH 240"] && stood["MATH 240"][1] === "95.0" && stood["MATH 240"][3] === "sum" && stood["CHEM 142"][1] === "85.0" && stood["CHEM 142"][3] === "final" && stood["PHYS 151"][2] === "A-" && stood["BIO 201"][3] === "", noir.standing);
    hold("the syllabus's own shares are read and used where the site keeps none", noir.sheet.hides === true && JSON.stringify(noir.sheet.shares) === JSON.stringify([{ name: "Problem sets", weight: "40" }, { name: "Exams", weight: "60" }])
      && noir.sheet.shares_from === "the syllabus" && noir.group.by === "syllabus" && noir.group.weight === "40" && /by the syllabus's shares$/.test(noir.worth), { sheet: noir.sheet, group: noir.group, worth: noir.worth });
    hold("an assignment's own numbered questions come out as its questions", noir.set9.found === "list" && noir.set9.questions.length === 3 && noir.set9.questions[0][0] === "1" && noir.set9.questions[1][1].includes("500 m3"), noir.set9);
    hold("a linked file is not fetched by itself: Noir shows it as waiting", noir.lab.files.length === 1 && noir.lab.files[0][1] === "waiting" && noir.kept.length === 0, noir.lab.files);

    // 4. Noir orders the linked file, by its course and number.
    asked.length = 0;
    fs.writeFileSync(path.join(folder, "orders.json"), JSON.stringify({ read: 0, files: [{ site: SITE, course: "1", file: "5" }] }));
    const index = await until("the file to arrive", async () => { const got = readJson(path.join(folder, "sites", NAMES.canvas, "files.json")); return got && got["1/5"] ? got : null; }, 30000).catch(() => null);
    await sleep(300);
    record.asked_for_a_file = asked.map((one) => `${one.site} ${one.method} ${one.path} sign-in=${one.sign_in ? "came" : "missing"}`);
    const kept = index && index["1/5"] && index["1/5"].path ? path.join(folder, "sites", NAMES.canvas, index["1/5"].path) : "";
    hold("the file is asked of the site by its number, fetched from where the site says it is, and kept in Noir's folder", kept && fs.readFileSync(kept, "utf8") === HANDOUT
      && JSON.stringify(asked.map((one) => `${one.site} ${one.path}`)) === JSON.stringify(["canvas /api/v1/courses/1/files/5", "canvas /files/5/download", "store /files/5/handout.txt"]), { index, asked: record.asked_for_a_file });
    noir = noirReads(folder);
    record.noir_with_the_file = Object.assign({}, noir, { raw: undefined });
    hold("with the file there, its questions are the assignment's questions", noir.lab.questions.length === 3 && noir.lab.questions[0][1].includes("hypothesis") && noir.lab.files[0][1] === "read", noir.lab);

    // 5. Signed out: one question, and Noir is told so.
    await b.send("Storage.clearCookies", {}).catch(() => b.send("Network.clearBrowserCookies", {}, tab.session));
    asked.length = 0;
    fs.writeFileSync(path.join(folder, "orders.json"), JSON.stringify({ read: 1, files: [] }));
    const out = await until("the helper to find it is signed out", async () => { const got = readJson(path.join(folder, "status.json")); return got && got.sites[0] && got.sites[0].state === "signed_out" ? got : null; }, 20000).catch(() => null);
    await sleep(300);
    record.asked_signed_out = asked.map((one) => `${one.method} ${one.path} sign-in=${one.sign_in ? "came" : "missing"}`);
    hold("signed out, Noir's order to read is one question, and the helper tells Noir it needs the sign-in", out && asked.length === 1 && asked[0].path === "/api/v1/users/self" && !asked[0].sign_in, record.asked_signed_out);
    hold("what was read before stays in Noir's folder", (readJson(where) || { courses: [] }).courses.length === 4);
    await b.send("Target.closeTarget", { targetId: little.targetId }).catch(() => {});
  } catch (error) {
    record.stopped = String(error && error.message ? error.message : error);
    hold("the play ran to its end", false, record.stopped);
  } finally {
    if (b) b.child.kill();
    server.close();
    if (named) { try { execFileSync("reg", ["delete", browser.key, "/f"], { stdio: "ignore" }); } catch (_) { record.left_named = browser.key; } }
    await sleep(1200);
    try { fs.rmSync(scratch, { recursive: true, force: true, maxRetries: 5, retryDelay: 300 }); } catch (_) { /* a browser still letting go of its folder; it is in the temp folder */ }
  }
  return record;
}

(async () => {
  const checks = [];
  const out = { what: "Noir's helper played in real, throwaway browsers against a made-up Canvas on this computer, through the real program to Noir's own reader", node: process.version, browsers: {}, not_shown: [
    "a real school's answers, and a real school's file store: only the user's own browser shows those",
    "a yes to the browser's own permission question: no program can give one, so the copy's manifest names the made-up sites",
    "the user's own Noir and browser: the program was named under a play-only name, taken back when the play ended",
    "a PDF: the made-up linked file is plain text",
    "Brave, and any browser not installed here",
  ] };
  for (const [name, browser] of Object.entries(BROWSERS)) {
    const exe = browser.exe.find((one) => fs.existsSync(one));
    if (!exe) { out.browsers[name] = { browser: "not installed here" }; continue; }
    try {
      out.browsers[name] = await playIn(name, browser, exe, checks);
    } catch (error) {
      out.browsers[name] = { stopped: String(error && error.message ? error.message : error) };
      checks.push({ browser: name, check: "the play ran to its end", holds: false, saw: out.browsers[name].stopped });
    }
  }
  out.checks = checks;
  out.all_hold = checks.length > 0 && checks.every((one) => one.holds);
  if (out.all_hold) fs.writeFileSync(OUT, JSON.stringify(out, null, 1) + "\n");
  checks.forEach((one) => console.log(`${one.holds ? "holds" : "FAILS"}  ${one.browser}: ${one.check}${one.holds || one.saw === undefined ? "" : "  (" + JSON.stringify(one.saw).slice(0, 700) + ")"}`));
  console.log(out.all_hold ? `\nAll ${checks.length} hold.` : "\nNot all hold: nothing was written.");
  process.exit(out.all_hold ? 0 : 1);
})();
