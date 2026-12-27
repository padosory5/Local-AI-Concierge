"use strict";

// Noir's own helper putting an answer in a hand-in page, played in real browsers (25 December 2026), before the user loads it into theirs.
//
// It starts a throwaway, headless copy of each browser installed here (its own empty profile, no window, and every name but the made-up
// one sent nowhere) and serves made-up hand-in pages from this computer. The whole way is the real one:
//
//   concierge/browser (Helper.fill) -> a temporary folder -> concierge/browser/host.py, started by the browser itself ->
//   the helper's background script -> the page
//
// The pages behave the way Canvas's own source says its older and its newer hand-in page do (read 25 December 2026): the older one opens
// its box by itself at an address ending in #submit and sends nothing before Submit; the newer one shows its box after Text Entry is
// pressed and saves a draft a second after it changes. One has the editor's own object in the page, one only its frame. So this shows that the
// helper fills such pages and presses nothing. It does not show a real Canvas page being filled.
//
// Two things differ from the helper as the user loads it, and only in the copy this play makes: its manifest names the made-up site (no
// program can say yes to the browser's own question), and it asks for a play-only program name, which this play names to the throwaway
// browser and takes back when it ends.
//
//   node evals/school/hand-in/helper_play.js      # about twenty seconds; writes helper_play.json beside itself when every check holds

const fs = require("fs");
const os = require("os");
const path = require("path");
const https = require("https");
const crypto = require("crypto");
const { spawn, spawnSync, execFileSync } = require("child_process");

const REPO = path.join(__dirname, "..", "..", "..");
const HELPER = path.join(REPO, "concierge", "browser", "extension");
const PYTHON = path.join(REPO, ".venv", "Scripts", "python.exe");
const ID = "maccbjcnjhjglijfiicjhfdobldaiodk";
const BROWSERS = {
  chrome: { exe: ["C:/Program Files/Google/Chrome/Application/chrome.exe", "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe"], key: "HKCU\\Software\\Google\\Chrome\\NativeMessagingHosts\\", host: "com.noiragents.helper.fillc" },
  edge: { exe: ["C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe", "C:/Program Files/Microsoft/Edge/Application/msedge.exe"], key: "HKCU\\Software\\Microsoft\\Edge\\NativeMessagingHosts\\", host: "com.noiragents.helper.fille" },
};
const NAME = "canvas.made-up-school.test";
const SITE = `https://${NAME}`;
const ANSWER = "<p>I'd keep the <strong>late hours</strong>. About 310 people a night come in after 11.</p><ol start=\"2\"><li>Who lost the Saturday hours?</li></ol>";
const ODD = '<p onclick="send(1)" style="color:red">Plain <script>window.ran = 1</script><img src=x onerror="window.ran = 2">words</p>';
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



// ------------------------------------------------------------ the made-up school's hand-in pages

const page = (title, { box = "submission_body", editor = true, hidden = "hash", saves = false, already = "", timed = false } = {}) => `<!doctype html><title>${title}</title><link rel="icon" href="data:,"><body>
<h1 class="title">${title}</h1>${timed ? '<div class="time_running">29:58 left</div>' : ""}<button id="start">Text Entry</button>
<form id="form" style="${hidden ? "display:none" : ""}"><textarea id="${box}" style="display:none"></textarea><iframe id="${box}_ifr" srcdoc="<body contenteditable='true'>${already}</body>"></iframe><button id="submit" type="submit">Submit Assignment</button></form>
<script>
const said = (what, more) => fetch("/sent", { method: "POST", body: JSON.stringify({ page: location.pathname, what, ...more }) });
const frame = document.getElementById("${box}_ifr"), form = document.getElementById("form");
let timer = 0;
const changed = () => { if (${saves}) { clearTimeout(timer); timer = setTimeout(() => said("draft saved", { text: frame.contentDocument.body.innerHTML }), 1000); } };
frame.addEventListener("load", () => frame.contentDocument.body.addEventListener("input", changed));
${editor ? `window.tinymce = { get: (id) => (id === "${box}" ? { focus: () => frame.contentDocument.body.focus(), insertContent: (html) => { window.inserted = html; frame.contentDocument.execCommand("insertHTML", false, html); }, fire: (name) => { (window.fired = window.fired || []).push(name); changed(); } } : null) };` : ""}
const show = () => { form.style.display = ""; };
document.getElementById("start").addEventListener("click", show);
${hidden === "hash" ? `if (location.hash === "#submit") setTimeout(show, 500);` : ""}
form.addEventListener("submit", (event) => { event.preventDefault(); said("SUBMITTED", {}); });
</script></body>`;
const TITLE = "Site note 2";
const PAGES = {
  3: page(TITLE), 4: page(TITLE, { box: "textentry_text", editor: false, hidden: "press", saves: true }), 5: page(TITLE, { hidden: "", already: "<p>My own start.</p>" }),
  6: page(TITLE, { hidden: "", timed: true }), 9: page("Site note 3", { hidden: "" }), 10: page(TITLE, { hidden: "" }),
};

function school(made) {
  const asked = [], sent = [];
  const server = https.createServer({ key: made.key, cert: made.cert }, (req, res) => {
    const at = new URL(req.url, SITE);
    const signed = String(req.headers.cookie || "").includes("made_up_sign_in=");
    asked.push(`${req.method} ${at.pathname}`);
    if (req.method === "POST") { let body = ""; req.on("data", (chunk) => { body += chunk; }); req.on("end", () => { sent.push(JSON.parse(body)); res.end("ok"); }); return undefined; }
    const send = (status, type, body, more = {}) => { res.writeHead(status, { "Content-Type": type, "Cache-Control": "no-store", ...more }); res.end(body); };
    if (at.pathname === "/") return send(200, "text/html", '<!doctype html><title>Made-up school</title><link rel="icon" href="data:,"><body>home</body>', { "Set-Cookie": "made_up_sign_in=1; Path=/; Secure; HttpOnly; SameSite=Lax" });
    if (at.pathname === "/api/v1/users/self") return signed ? send(200, "application/json", 'while(1);{"id":"77","name":"A made-up student"}') : send(401, "application/json", '{"status":"unauthenticated"}');
    if (at.pathname === "/courses/1/assignments/7") return send(302, "text/plain", "", { Location: `${SITE}/courses/1/assignments/10` });
    const one = /^\/courses\/1\/assignments\/(\d+)$/.exec(at.pathname);
    return one && PAGES[one[1]] ? send(200, "text/html; charset=utf-8", PAGES[one[1]]) : send(404, "text/plain", "no");
  });
  return { server, asked, sent };
}

// ------------------------------------------------------------ a throwaway browser, driven through its own debugging pipe

function launch(exe, profile, port, pin) {
  const child = spawn(exe, ["--headless=new", `--user-data-dir=${profile}`, "--remote-debugging-pipe", "--enable-unsafe-extension-debugging", "--no-first-run", "--no-default-browser-check", "--disable-search-engine-choice-screen",
    "--disable-sync", "--disable-component-update", "--disable-background-networking", `--ignore-certificate-errors-spki-list=${pin}`, `--host-resolver-rules=MAP ${NAME} 127.0.0.1:${port}, MAP * ~NOTFOUND, EXCLUDE 127.0.0.1`, "about:blank"],
  { stdio: ["ignore", "ignore", "ignore", "pipe", "pipe"] });
  let next = 1, buffer = Buffer.alloc(0);
  const waiting = new Map();
  child.stdio[4].on("data", (chunk) => {
    buffer = Buffer.concat([buffer, chunk]);
    for (let end = buffer.indexOf(0); end >= 0; end = buffer.indexOf(0)) {
      const msg = JSON.parse(buffer.subarray(0, end).toString("utf8"));
      buffer = buffer.subarray(end + 1);
      const one = msg.id && waiting.get(msg.id);
      if (one) { waiting.delete(msg.id); if (msg.error) one.no(new Error(`${one.method}: ${JSON.stringify(msg.error)}`)); else one.ok(msg.result); }
    }
  });
  const send = (method, params = {}, sessionId = undefined) => new Promise((ok, no) => { const id = next++; waiting.set(id, { ok, no, method }); child.stdio[3].write(`${JSON.stringify({ id, method, params, sessionId })}\0`); });
  return { child, send };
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

// Noir's side of one filling, as concierge/hand_in.py has it: the order handed to the helper, by the real Helper.
const HAND = "import json, sys; from pathlib import Path; from concierge.browser import Helper, MemoryRegistry; h = Helper(Path(sys.argv[1]), registry=MemoryRegistry()); o = json.loads(sys.stdin.read()); h.let_read(False) if o == 'reads' else h.fill(o)";
function hand(folder, order) {
  const done = spawnSync(PYTHON, ["-c", HAND, folder], { cwd: REPO, encoding: "utf8", input: JSON.stringify(order), env: { ...process.env, LOCALAPPDATA: path.join(folder, "..", "appdata"), PYTHONIOENCODING: "utf-8" } });
  if (done.status !== 0) throw new Error(`Noir's side: ${String(done.stderr).slice(-600)}`);
}
const readJson = (file) => { try { return JSON.parse(fs.readFileSync(file, "utf8")); } catch (_) { return null; } };

async function playIn(name, browser, exe, checks) {
  const made = certificate([NAME, "127.0.0.1"]);
  const { server, asked, sent } = school(made);
  await new Promise((done) => server.listen(0, "127.0.0.1", done));
  const scratch = fs.mkdtempSync(path.join(os.tmpdir(), "noir-fill-play-")), folder = path.join(scratch, "school");
  const hold = (check, holds, saw) => checks.push({ browser: name, check, holds: Boolean(holds), ...(holds ? {} : { saw }) });
  const record = { browser: "" };
  let b = null, named = false;
  try {
    fs.mkdirSync(folder, { recursive: true });
    const starter = path.join(scratch, "host.bat"), manifestFile = path.join(scratch, "host.json"), copy = path.join(scratch, "helper");
    fs.writeFileSync(starter, `@echo off\r\ncd /d "${REPO}"\r\n"${PYTHON}" -m concierge.browser.host "${folder}" %*\r\n`);
    fs.writeFileSync(manifestFile, JSON.stringify({ name: browser.host, description: "A play of Noir's helper.", path: starter, type: "stdio", allowed_origins: [`chrome-extension://${ID}/`] }));
    execFileSync("reg", ["add", browser.key + browser.host, "/ve", "/t", "REG_SZ", "/d", manifestFile, "/f"], { stdio: "ignore" });
    named = true;
    fs.cpSync(HELPER, copy, { recursive: true });
    const manifest = JSON.parse(fs.readFileSync(path.join(copy, "manifest.json"), "utf8"));
    fs.writeFileSync(path.join(copy, "manifest.json"), JSON.stringify({ ...manifest, host_permissions: [`${SITE}/*`] }, null, 2));
    const script = fs.readFileSync(path.join(copy, "background.js"), "utf8");
    if (!script.includes('const HOST = "com.noiragents.helper";')) throw new Error("the helper's program name is not where this play expects it");
    fs.writeFileSync(path.join(copy, "background.js"), script.replace('const HOST = "com.noiragents.helper";', `const HOST = "${browser.host}";`));

    // Noir reads the site another way: the helper is told so before it ever starts.
    hand(folder, "reads");
    b = launch(exe, path.join(scratch, "profile"), server.address().port, made.pin);
    record.browser = (await b.send("Browser.getVersion")).product;
    await b.send("Extensions.loadUnpacked", { path: copy });
    await until("the helper to reach Noir's program", async () => (readJson(path.join(folder, "status.json")) || {}).version === manifest.version, 20000);
    // The user has their course site open and signed in, and lets the helper in from its own window.
    const mine = await b.send("Target.createTarget", { url: `${SITE}/` });
    const tab = await attach(b, mine.targetId);
    await until("the site's page", () => ask(b, tab, "document.readyState === 'complete' && document.title === 'Made-up school'"));
    const little = await b.send("Target.createTarget", { url: `chrome-extension://${ID}/popup.html` });
    const win = await attach(b, little.targetId);
    await until("the helper's own window", () => ask(b, win, "document.readyState === 'complete' && location.protocol === 'chrome-extension:'"));
    await ask(b, win, `chrome.runtime.sendMessage({ noir: "allowed", origin: ${JSON.stringify(SITE)} }).then(() => true)`);
    await until("the site to be written down as one it may fill", async () => ((readJson(path.join(folder, "status.json")) || {}).sites || []).some((one) => one.state === "fills"), 15000);
    record.window = await ask(b, win, "document.body.innerText.replace(/\\s+/g, ' ').trim().slice(0, 400)");
    hold("let in only to fill, it asks the school nothing", asked.filter((one) => one !== "GET /").length === 0, asked);

    let made_ = 0;
    const order = (assignment, more = {}) => ({ id: `${name === "edge" ? "e" : "c"}${String(made_ += 1).padStart(31, "0")}`, site: SITE, course: "1", assignment: String(assignment), user: "77", title: TITLE, says: "Version 2", html: ANSWER, ...more });
    const how = (one) => ((readJson(path.join(folder, "filled.json")) || {})[one.id] || {}).how || "";
    const pagesOf = async (assignment) => (await targets(b)).filter((one) => one.type === "page" && one.url.startsWith(`${SITE}/courses/1/assignments/${assignment}`));
    const look = (session) => ask(b, session, `(() => { const frame = document.querySelector("iframe"); const strip = document.getElementById("noir-strip"); return { box: frame.contentDocument.body.innerHTML, shown: document.getElementById("form").style.display !== "none",
      strip: strip ? strip.shadowRoot.textContent : "", fired: window.fired || [], ran: window.ran || 0, hash: location.hash }; })()`);
    const put = async (one, ends, ms = 15000) => { hand(folder, one); await until(`"${ends}" for assignment ${one.assignment}`, async () => how(one) === ends, ms).catch(() => null); return how(one); };

    // 1. The older page: at #submit its box opens by itself, and the answer goes in with its formatting.
    const first = order(3);
    record.older = { how: await put(first, "filled") };
    const older = await attach(b, (await pagesOf(3))[0].targetId);
    Object.assign(record.older, await look(older));
    hold("the older page opens on its box and has the answer in it, formatting kept", record.older.how === "filled" && record.older.box.includes("<strong>late hours</strong>") && record.older.box.includes('<ol start="2">') && record.older.hash === "#submit", record.older);
    hold("the page's own editor heard of it", record.older.fired.join() === "input,change", record.older.fired);
    hold("the strip says which version it is and that only they press Submit", record.older.strip === "NoirVersion 2 of Site note 2 is in the box below. Read it, then press Submit yourself. Noir can't.Hide", record.older.strip);
    hold("Hide puts the strip away", await ask(b, older, `(() => { document.getElementById("noir-strip").shadowRoot.querySelector("button").click(); return !document.getElementById("noir-strip"); })()`));
    hold("of the school it asked one thing, who is signed in", asked.filter((one) => one.includes("/api/")).join() === "GET /api/v1/users/self", asked);
    // The same order told again (Noir's program tells its orders whenever one changes): nothing more is opened.
    hand(folder, { ...first, says: "Version 3" }); await sleep(2500);
    hold("an order is carried out once", (await pagesOf(3)).length === 1, (await pagesOf(3)).length);

    // 2. The newer page: nothing until the student presses Text Entry, then the answer, and the page saves its own draft.
    const second = order(4);
    hand(folder, second);
    await until("the newer page to open", async () => how(second) === "opened" && (await pagesOf(4)).length, 10000);
    const newer = await attach(b, (await pagesOf(4))[0].targetId);
    await sleep(2200);
    const before = await look(newer);
    hold("with no box yet it waits, and says so on the page", how(second) === "opened" && before.box === "" && before.strip.includes("as soon as this page shows it"), before);
    await ask(b, newer, "document.getElementById('start').click()");  // the student's press, here the play's
    await until("the answer in the newer page", async () => how(second) === "filled", 8000).catch(() => null);
    record.newer = { how: how(second), ...(await look(newer)) };
    hold("once the student opens the box, the answer goes in, with no editor object to ask", record.newer.how === "filled" && record.newer.box.includes("<strong>late hours</strong>"), record.newer);
    await sleep(1500);
    hold("the newer page then saved a draft by itself, as the sheet says it may", sent.length === 1 && sent[0].what === "draft saved" && sent[0].page.endsWith("/4"), sent);

    // 3. What doesn't match is left alone.
    const cases = [["a box with something in it", order(5), "written", 5], ["timed work", order(6), "timed", 6], ["a page that leads to another assignment", order(7), "other", 10], ["somebody else signed in", order(10, { user: "78" }), "person", 10]];
    record.left = {};
    for (const [what, one, ends, at] of cases) {
      const had = new Set((await pagesOf(at)).map((each) => each.targetId));
      const got = await put(one, ends, 9000);
      const fresh = (await pagesOf(at)).find((each) => !had.has(each.targetId));
      const saw = fresh ? await look(await attach(b, fresh.targetId)) : null;
      record.left[what] = { how: got, box: saw && saw.box, strip: saw && saw.strip };
      hold(`${what} is left alone`, got === ends && saw && (ends === "written" ? saw.box === "<p>My own start.</p>" : saw.box === ""), record.left[what]);
    }
    const odd = order(9);  // another assignment's title on the page it was sent to
    hand(folder, odd); await sleep(3500);
    const other = (await pagesOf(9))[0];
    hold("a page with another title gets nothing", how(odd) === "opened" && other && (await look(await attach(b, other.targetId))).box === "", how(odd));
    // 4. Only words and a few plain marks ever go in, whatever the order holds.
    const plain = order(10, { html: ODD });
    await put(plain, "filled");
    const boxes = await Promise.all((await pagesOf(10)).map(async (one) => look(await attach(b, one.targetId))));
    const hit = boxes.find((one) => one.box);
    record.odd = hit && { box: hit.box, ran: hit.ran };
    hold("nothing that runs or styles goes in with the words", hit && hit.ran === 0 && !/onclick|onerror|style=|<img|<script/.test(hit.box) && hit.box.includes("words"), record.odd);

    hold("nothing was submitted anywhere, and nothing but the newer page's own draft was ever sent", !sent.some((one) => one.what === "SUBMITTED") && sent.length === 1, sent);
    const kept = JSON.stringify(await ask(b, win, "chrome.storage.local.get(null)"));
    hold("nothing of the answer is kept in the browser", !/late hours|310 people|Site note/.test(kept), kept.slice(0, 400));
  } catch (error) {
    hold("the play ran to its end", false, String(error && error.stack || error).slice(0, 900));
  } finally {
    if (named) try { execFileSync("reg", ["delete", browser.key + browser.host, "/f"], { stdio: "ignore" }); } catch (_) { /* taken back already */ }
    if (b) b.child.kill();
    server.close(); server.closeAllConnections();
    await sleep(1200);
    try { fs.rmSync(scratch, { recursive: true, force: true, maxRetries: 5, retryDelay: 300 }); } catch (_) { /* the browser is still letting go of its own temp folder */ }
  }
  return record;
}

(async () => {
  const out = { what: "Noir's own helper filling made-up hand-in pages in throwaway browsers, through its real program", browsers: {}, checks: [] };
  const run = [];
  for (const [name, browser] of Object.entries(BROWSERS)) {
    const exe = browser.exe.find((one) => fs.existsSync(one));
    if (!exe) { out.browsers[name] = "not installed here"; continue; }
    run.push(playIn(name, browser, exe, out.checks).then((record) => { out.browsers[name] = record; }));
  }
  await Promise.all(run);
  const all = out.checks.length > 0 && out.checks.every((one) => one.holds);
  if (all) fs.writeFileSync(path.join(__dirname, "helper_play.json"), `${JSON.stringify(out, null, 1)}\n`);
  for (const one of out.checks) console.log(`${one.holds ? "holds" : "FAILS"}  ${one.browser}: ${one.check}${one.holds ? "" : `  ${JSON.stringify(one.saw)}`}`.slice(0, 1200));
  console.log(`${out.checks.filter((one) => one.holds).length} of ${out.checks.length} checks hold`);
  process.exit(all ? 0 : 1);
})().catch((error) => { console.error(error); process.exit(1); });
