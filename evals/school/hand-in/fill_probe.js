"use strict";

// Can a browser helper put an answer into a hand-in page and leave Submit to the student? (25 December 2026, before "Hand it in" is designed.)
//
// A throwaway, headless copy of each browser installed here loads a small helper of its own (not Noir's: that one only reads) and fills
// made-up hand-in pages served from this computer. Nothing can reach any real site.
//
// The two pages behave the way Canvas's own source says its older and its newer page do (read 25 December 2026):
//   older: a rich box in a frame; nothing is sent before Submit. ui/features/submit_assignment, app/views/assignments
//   newer: one second after the box stops changing, a draft is saved; a chosen file is uploaded at once. TextEntry.jsx, FileUpload.jsx
// So this shows what a browser lets a helper do, and what such pages then send by themselves. It does not show a real Canvas page being filled.
//
//   node evals/school/hand-in/fill_probe.js      # about ten seconds; writes fill_probe.json beside itself when every check holds

const fs = require("fs");
const os = require("os");
const path = require("path");
const http = require("http");
const { spawn } = require("child_process");

const BROWSERS = {
  chrome: ["C:/Program Files/Google/Chrome/Application/chrome.exe", "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe"],
  edge: ["C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe", "C:/Program Files/Microsoft/Edge/Application/msedge.exe"],
};
const sleep = (ms) => new Promise((done) => setTimeout(done, ms));
const ANSWER = "<p>I'd keep the <strong>late hours</strong>. About 310 people a night come in after 11.</p><p>Who lost the Saturday hours?</p>";

const page = (kind, { title = "Discussion 2", user = "41", already = "", timed = false } = {}) => `<!doctype html><title>${title}</title><body data-user="${user}">
<h1>${title}</h1>${timed ? '<div class="timer">Time left: 29:58</div>' : ""}<iframe id="submission_body_ifr" srcdoc="<body contenteditable='true'>${already}</body>"></iframe><input type="file" id="file"><button id="submit">Submit Assignment</button><script>
const send = (what, more) => fetch("/sent", { method: "POST", body: JSON.stringify({ page: location.pathname, what, ...more }) });
const frame = document.getElementById("submission_body_ifr");
frame.addEventListener("load", () => { let timer; frame.contentDocument.body.addEventListener("input", () => { if (${kind === "newer"}) { clearTimeout(timer); timer = setTimeout(() => send("draft saved", { text: frame.contentDocument.body.innerHTML }), 1000); } }); document.body.dataset.ready = "1"; });
document.getElementById("file").addEventListener("change", (event) => { if (${kind === "newer"}) send("file uploaded", { name: event.target.files[0].name, size: event.target.files[0].size }); });
document.getElementById("submit").addEventListener("click", () => send("SUBMITTED", { text: frame.contentDocument.body.innerHTML, files: [...document.getElementById("file").files].map((one) => one.name) }));
</script></body>`;
const PAGES = { "/older": page("older"), "/newer": page("newer"), "/written": page("older", { already: "<p>My own start.</p>" }), "/other": page("older", { title: "Discussion 3" }), "/someone": page("older", { user: "77" }), "/timed": page("older", { timed: true }) };

// The probe's helper: opens the page itself, and fills it once, only where everything it was told matches. It has no word for pressing anything.
const HELPER = {
  "manifest.json": JSON.stringify({ manifest_version: 3, name: "Fill probe", version: "0.0.1", background: { service_worker: "back.js" }, permissions: ["scripting"], host_permissions: ["http://127.0.0.1/*"] }),
  "back.js": `
function put(told) {
  const frame = document.getElementById("submission_body_ifr"), body = frame && frame.contentDocument && frame.contentDocument.body, file = document.getElementById("file");
  if (document.querySelector("h1").textContent !== told.title) return "another assignment";
  if (document.body.dataset.user !== told.user) return "another person signed in";
  if (document.querySelector(".timer")) return "it is timed";
  if (body.textContent.trim()) return "something is written there already";
  body.focus();
  frame.contentDocument.execCommand("insertHTML", false, told.html);  // as if it had been pasted: the page's own editor hears of it
  const held = new DataTransfer();
  held.items.add(new File([Uint8Array.from(atob(told.file.data), (one) => one.charCodeAt(0))], told.file.name, { type: "application/pdf" }));
  file.files = held.files;
  file.dispatchEvent(new Event("change", { bubbles: true }));
  return "filled";
}
globalThis.fill = async (address, told) => {
  const tab = await chrome.tabs.create({ url: address });
  for (let turn = 0; turn < 60; turn += 1) {
    await new Promise((done) => setTimeout(done, 100));
    const [ready] = await chrome.scripting.executeScript({ target: { tabId: tab.id }, func: () => document.body && document.body.dataset.ready === "1" }).catch(() => [{}]);
    if (ready && ready.result) break;
  }
  const [said] = await chrome.scripting.executeScript({ target: { tabId: tab.id }, func: put, args: [told] });
  return said.result;
};`,
};

function launch(exe, profile) {
  const child = spawn(exe, ["--headless=new", `--user-data-dir=${profile}`, "--remote-debugging-pipe", "--enable-unsafe-extension-debugging", "--no-first-run", "--no-default-browser-check", "--disable-search-engine-choice-screen",
    "--disable-sync", "--disable-component-update", "--disable-background-networking", "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1", "about:blank"], { stdio: ["ignore", "ignore", "ignore", "pipe", "pipe"] });
  let next = 1, buffer = Buffer.alloc(0);
  const waiting = new Map();
  child.stdio[4].on("data", (chunk) => {
    buffer = Buffer.concat([buffer, chunk]);
    for (let end = buffer.indexOf(0); end >= 0; end = buffer.indexOf(0)) {
      const said = JSON.parse(buffer.subarray(0, end).toString("utf8"));
      buffer = buffer.subarray(end + 1);
      const one = said.id && waiting.get(said.id);
      if (one) { waiting.delete(said.id); if (said.error) one.no(new Error(`${one.method}: ${JSON.stringify(said.error)}`)); else one.ok(said.result); }
    }
  });
  const send = (method, params = {}, sessionId = undefined) => new Promise((ok, no) => { const id = next++; waiting.set(id, { ok, no, method }); child.stdio[3].write(`${JSON.stringify({ id, method, params, sessionId })}\0`); });
  return { child, send };
}

async function playIn(exe, port, sent) {
  const scratch = fs.mkdtempSync(path.join(os.tmpdir(), "noir-fill-"));
  const helper = path.join(scratch, "helper");
  fs.mkdirSync(helper);
  for (const [name, text] of Object.entries(HELPER)) fs.writeFileSync(path.join(helper, name), text);
  const b = launch(exe, path.join(scratch, "profile"));
  try {
    const version = (await b.send("Browser.getVersion")).product;
    const { id } = await b.send("Extensions.loadUnpacked", { path: helper });
    let worker;
    for (let turn = 0; turn < 60 && !worker; turn += 1) { worker = (await b.send("Target.getTargets", { filter: [{}] })).targetInfos.find((one) => one.type === "service_worker" && one.url.includes(id)); await sleep(100); }
    const { sessionId } = await b.send("Target.attachToTarget", { targetId: worker.targetId, flatten: true });
    const told = { title: "Discussion 2", user: "41", html: ANSWER, file: { name: "Discussion 2.pdf", data: Buffer.from("%PDF-1.4 made up").toString("base64") } };
    const fill = async (where) => (await b.send("Runtime.evaluate", { expression: `fill(${JSON.stringify(`http://127.0.0.1:${port}${where}`)}, ${JSON.stringify(told)})`, awaitPromise: true, returnByValue: true }, sessionId)).result.value;
    const said = {};
    for (const where of Object.keys(PAGES)) said[where] = await fill(where);
    await sleep(1600);  // the newer page saves its draft after a second
    return { browser: version, said, sent: sent.splice(0) };
  } finally {
    b.child.kill();
    await sleep(700);
    try { fs.rmSync(scratch, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }); } catch (_) { /* the browser is still letting go of its own temp folder */ }
  }
}

(async () => {
  const sent = [];
  const server = http.createServer((ask, answer) => {
    if (ask.method === "POST") { let body = ""; ask.on("data", (chunk) => { body += chunk; }); ask.on("end", () => { sent.push(JSON.parse(body)); answer.end("ok"); }); return; }
    answer.setHeader("Content-Type", "text/html; charset=utf-8");
    answer.end(PAGES[ask.url] || "");
  });
  await new Promise((done) => server.listen(0, "127.0.0.1", done));
  const out = { what: "A helper of the probe's own filling made-up hand-in pages in throwaway browsers", browsers: {}, checks: [] };
  const hold = (browser, check, holds, saw) => out.checks.push({ browser, check, holds: Boolean(holds), ...(holds ? {} : { saw }) });
  for (const [name, places] of Object.entries(BROWSERS)) {  // one after the other: they share the made-up school's record
    const exe = places.find((one) => fs.existsSync(one));
    if (!exe) { out.browsers[name] = "not installed here"; continue; }
    const got = out.browsers[name] = await playIn(exe, server.address().port, sent);
    const from = (where) => got.sent.filter((one) => one.page === where);
    hold(name, "both pages were filled", got.said["/older"] === "filled" && got.said["/newer"] === "filled", got.said);
    hold(name, "the older page sent nothing by itself", from("/older").length === 0, from("/older"));
    hold(name, "the newer page saved a draft with its bold kept, and uploaded the file, by itself", from("/newer").map((one) => one.what).sort().join() === "draft saved,file uploaded" && from("/newer").some((one) => (one.text || "").includes("<strong>late hours</strong>")), from("/newer"));
    hold(name, "nothing was submitted anywhere", !got.sent.some((one) => one.what === "SUBMITTED"), got.sent);
    hold(name, "a box with something in it, another assignment, another person's page and timed work were left alone",
      got.said["/written"] === "something is written there already" && got.said["/other"] === "another assignment" && got.said["/someone"] === "another person signed in" && got.said["/timed"] === "it is timed" && !got.sent.some((one) => !["/newer"].includes(one.page)), got.said);
  }
  server.close();
  const all = out.checks.length > 0 && out.checks.every((one) => one.holds);
  if (all) fs.writeFileSync(path.join(__dirname, "fill_probe.json"), `${JSON.stringify(out, null, 1)}\n`);
  for (const one of out.checks) console.log(`${one.holds ? "holds" : "FAILS"}  ${one.browser}: ${one.check}${one.holds ? "" : `  ${JSON.stringify(one.saw).slice(0, 600)}`}`);
  process.exit(all ? 0 : 1);
})().catch((error) => { console.error(error); process.exit(1); });
