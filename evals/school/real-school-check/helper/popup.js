"use strict";

// Noir check: the little window. It does three things, each only on the user's own press: puts probe.js into the tab
// they are looking at and runs it there; shows what came back as a few plain lines; and saves the report as a file.
// A fourth, also on a press, asks the browser to let this helper reach that one site and has background.js ask it
// one question. Nothing here reads a page, a cookie or an address of its own, and nothing is kept once it closes.

const $ = (id) => document.getElementById(id);
const probe = globalThis.noirCheck; // probe.js is loaded here for its words and the file's name only; it is never run in this window

const NOT_THIS_PAGE = "This page can't be checked. Open your school's Canvas in a tab, sign in the way you always do, then press the Noir check button there.";
const NO_TAB = "No tab was found to check. Open your school's Canvas in a tab and press the Noir check button there.";
const NOT_SECURE = "Reading in the background can only be checked on a site with a secure (https) address.";
const NOT_ASKED = "Your browser wouldn't ask about this site, so the background check wasn't made.";
const GIVEN_BACK = "The permission is given back. Nothing was asked.";
const SITES = { canvas: "Canvas", gradescope: "Gradescope", panopto: "Panopto" };
// Said before anything is read, from the tab's address alone. Gradescope or Panopto opened from inside a Canvas page
// is still a Canvas tab: the check would read Canvas, and the user would think the other site had been checked.
const LOOKS = {
  canvas: "This tab is on Canvas, so Canvas is what gets checked. Gradescope or Panopto showing inside a Canvas page doesn't count: open it in a tab of its own to check it.",
  gradescope: "This tab is on Gradescope, so Gradescope is what gets checked.",
  panopto: "This tab is on Panopto, so Panopto is what gets checked.",
  other: "By its address this tab is not Gradescope or Panopto. If it is your school's Canvas, go ahead. If Gradescope or Panopto is showing inside a Canvas page, open it in a tab of its own first.",
};

let tab = null; // the tab this check is for
let origin = ""; // that tab's site, held only while this window is open, for the background question; it is never put in the report
let report = null;
let held = false; // the browser already lets this helper reach the tab's site: a yes from a press whose question was never asked
let unsaved = false; // an answer about reading in the background came after the report was last saved

function show(name) {
  ["before", "working", "after"].forEach((id) => { $(id).hidden = id !== name; });
  $("trouble").hidden = true;
}

function trouble(text) {
  $("trouble").textContent = text;
  $("trouble").hidden = false;
}

/** The tab to check: the one in front, or for a play in a real browser the one named in this window's own address. */
async function findTab() {
  const asked = new URLSearchParams(location.search).get("tab");
  if (asked && /^\d+$/.test(asked)) return chrome.tabs.get(Number(asked));
  const found = await chrome.tabs.query({ active: true, currentWindow: true });
  return found[0] || null;
}

/** Which browser this is, as one fixed word. It answers a question Noir's plan asks, and is not read from any site. */
function browserName() {
  const brands = ((navigator.userAgentData && navigator.userAgentData.brands) || []).map((one) => String(one.brand || "").toLowerCase());
  if (navigator.brave || brands.some((brand) => brand.includes("brave"))) return "brave";
  if (brands.some((brand) => brand.includes("edge"))) return "edge";
  if (brands.some((brand) => brand.includes("opera"))) return "opera";
  if (brands.some((brand) => brand.includes("chrome"))) return "chrome";
  if (brands.some((brand) => brand.includes("chromium"))) return "chromium";
  return "other";
}

/** Which of the three sites the tab is on, by its address alone. Nothing of the page is read for it. */
function siteOf(address) {
  try { return probe.site({ location: new URL(address) }); } catch (_) { return "other"; }
}

function draw() {
  $("lines").replaceChildren(...probe.lines(report).map((one) => {
    const item = document.createElement("li");
    item.className = one.mark;
    item.textContent = one.text;
    return item;
  }));
  $("raw").textContent = JSON.stringify(report, null, 2);
  const alone = report.part === "background"; // only the answer to a press that was finished after this window had closed once
  const nothing = report.requests.length === 0;
  const signedIn = report.site === "canvas" && !!report.canvas && !!report.canvas.self;
  $("alone").hidden = !alone;
  $("elsewhere").hidden = !(report.site === "other" && nothing);
  $("save").hidden = nothing && !alone;
  $("background").hidden = $("about-background").hidden = !signedIn;
  $("background").disabled = !!report.background;
  $("save-again").hidden = !(unsaved && !alone);
  $("saved").hidden = true;
  show("after");
}

/** Put the probe into the tab and run it there. `as` is "canvas" only when the user said so themselves. */
async function check(as) {
  $("reading").textContent = `Reading ${SITES[siteOf(tab.url || origin)] || "this site"}. This takes a few seconds. Keep this little window open until it is done.`;
  show("working");
  let found = null;
  try {
    // Two steps, both in the extension's own corner of the page: the file defines noirCheck, the function calls it.
    // The browser waits for the promise run() returns and hands its report back here.
    await chrome.scripting.executeScript({ target: { tabId: tab.id }, files: ["probe.js"] });
    const frames = await chrome.scripting.executeScript({ target: { tabId: tab.id }, func: (options) => globalThis.noirCheck.run(options), args: [{ as: as || "" }] });
    found = frames && frames[0] ? frames[0].result : null;
    if (!origin) {
      const asked = await chrome.scripting.executeScript({ target: { tabId: tab.id }, func: () => location.origin });
      origin = asked && asked[0] && typeof asked[0].result === "string" ? asked[0].result : "";
      await look();
    }
  } catch (_) {
    found = null; // the browser's own words name the page's address, so they are not shown or kept
  }
  if (!found || !Array.isArray(found.requests)) {
    show("before");
    trouble(NOT_THIS_PAGE);
    return;
  }
  report = found;
  report.browser = browserName();
  unsaved = false;
  draw();
}

function save() {
  const name = probe.fileName(report);
  const address = URL.createObjectURL(new Blob([JSON.stringify(report, null, 2) + "\n"], { type: "application/json" }));
  const link = document.createElement("a");
  link.href = address;
  link.download = name;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(address), 60000); // the browser needs it until the file is written
  unsaved = false;
  $("save-again").hidden = true;
  $("name").textContent = name;
  $("saved").hidden = false;
}

/** Whether the browser already lets this helper reach the tab's site. Some browsers close this little window when
they ask their own question, and then a yes stands with nothing asked. Opened again, the window offers to finish it
or to give it back; left alone, the background script gives it back within a few minutes. */
async function look() {
  try { held = origin.startsWith("https:") && (await chrome.permissions.contains({ origins: [origin + "/*"] })) === true; } catch (_) { held = false; }
  $("unfinished").hidden = !held;
}

/** Whether Noir could read with the tab closed: one question to this one site, from the helper's own background. */
function background() {
  if (!origin.startsWith("https:")) {
    trouble(NOT_SECURE);
    return;
  }
  const wanted = { origins: [origin + "/*"] };
  $("background").disabled = $("finish").disabled = true;
  // Nothing may be waited for before this call: the browser only asks its own question from inside the press itself.
  chrome.permissions.request(wanted).then(async (allowed) => {
    let told = { asked: false, allowed: false };
    if (allowed) {
      let answer = null;
      try { answer = await chrome.runtime.sendMessage({ noirCheck: "background", origin }); } catch (_) { answer = null; }
      // The background script gives the permission back itself, straight after its question. Should it not answer
      // at all, it can't have: the permission was for this one question, so it is given back here.
      if (answer && typeof answer === "object") told = Object.assign({ allowed: true }, answer);
      else told = { asked: false, allowed: true, worked: false };
      if (told.permission_given_back !== true) {
        try { told.permission_given_back = (await chrome.permissions.remove(wanted)) === true; } catch (_) { told.permission_given_back = false; }
      }
      told.allowed_before = held; // the yes was given before this window opened, so the browser asked nothing this time
    }
    // Finished from the first screen, after the window had closed once: the answer is a small report of its own.
    if (!report) report = { check: probe.name, version: probe.version, part: "background", site: "canvas", outcome: "", requests: [], browser: browserName() };
    report.background = told;
    unsaved = true;
    await look();
    $("finish").disabled = false;
    draw();
  }, () => {
    $("background").disabled = $("finish").disabled = false;
    trouble(NOT_ASKED);
  });
}

/** A yes that was left standing, handed back with nothing asked. */
async function giveBack() {
  try { await chrome.permissions.remove({ origins: [origin + "/*"] }); } catch (_) { /* one the browser won't take back is shown as still standing */ }
  await look();
  if (!held) trouble(GIVEN_BACK);
}

async function start() {
  $("check").addEventListener("click", () => check(""));
  $("again").addEventListener("click", () => check(report && report.recognised_by === "you" ? "canvas" : ""));
  $("anyway").addEventListener("click", () => check("canvas"));
  $("save").addEventListener("click", save);
  $("background").addEventListener("click", background);
  $("finish").addEventListener("click", background);
  $("give-back").addEventListener("click", giveBack);
  try { tab = await findTab(); } catch (_) { tab = null; }
  if (!tab || typeof tab.id !== "number") {
    trouble(NO_TAB);
    return;
  }
  try { origin = tab.url ? new URL(tab.url).origin : ""; } catch (_) { origin = ""; }
  if (tab.url) {
    $("looks").textContent = LOOKS[siteOf(tab.url)] || LOOKS.other;
    $("looks").hidden = false;
  }
  await look();
  $("check").disabled = false;
}

start();
