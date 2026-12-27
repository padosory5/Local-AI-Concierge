"use strict";

// Noir check: the one question asked from the background. Noir's real helper would have to read a school's site
// with no tab open, from here, so the check has to find out whether a site answers a question that comes from here
// as it answers its own pages. The popup asks the browser for permission for that one site, on the user's press.
// This then asks the site who is signed in, once, and says only how the answer looked: its status, whether data
// came, how long it took. Nothing of the answer is kept, and nothing else is ever asked.
//
// The permission is given back here, straight after the question, and not by the popup: the popup may be gone by
// then. Some browsers close it when they ask their own question, and the yes that follows would be left standing
// with nobody to hand it back. So this script also hears of every site the helper is let reach, and gives back
// whatever still stands a few minutes later. In that time the popup, opened again, offers to finish the question.
// Nothing waits here, not an answer and not the name of a site: an answer goes to the popup that asked for it, or
// nowhere.

const QUESTION = "/api/v1/users/self";
const GUARD = /^\s*while\(1\);/; // Canvas puts this in front of what it answers a signed-in browser
const STAND_MS = 5 * 60 * 1000; // how long a yes may stand with its question not yet asked; then it is given back
const AWAKE_MS = 20 * 1000; // the browser puts an idle background script to sleep after half a minute
const UNEXPECTED = "something unexpected";

let until = 0; // when whatever the helper is let reach is given back
let pulse = null;
const under = new Map(); // a site -> the question under way for it, so that one yes is one question; empty once it is answered

/** Whether this is one secure site's address and nothing more: no path, no sign-in, no other way of writing it. */
function secure(origin) {
  let site = null;
  try { site = new URL(String(origin)); } catch (_) { site = null; }
  return !!site && site.protocol === "https:" && site.origin === origin;
}

async function giveBack(pattern) {
  try { return (await chrome.permissions.remove({ origins: [pattern] })) === true; } catch (_) { return false; }
}

/** Every site the helper is let reach just now. */
async function standing() {
  try { return (await chrome.permissions.getAll()).origins || []; } catch (_) { return []; }
}

/** Give back every site the helper is let reach. It never keeps one. */
async function sweep() {
  for (const pattern of await standing()) await giveBack(pattern);
}

/** A yes stands: watch it, and give it back when its time is up. The watching itself keeps this script awake, since
a timer alone is lost when the browser puts the script to sleep. It stops once nothing stands. */
function watch() {
  until = Date.now() + STAND_MS;
  if (pulse) return;
  pulse = setInterval(async () => {
    const held = await standing(); // asking the browser this also counts as not idle
    if (held.length && (under.size || Date.now() < until)) return;
    clearInterval(pulse);
    pulse = null;
    if (held.length) await sweep();
  }, AWAKE_MS);
}

async function ask(origin) {
  if (!secure(origin)) return { asked: false, why: "not a secure site's address" };
  // Only a site the user has said yes to, in the browser's own question.
  if (!(await chrome.permissions.contains({ origins: [origin + "/*"] }))) return { asked: false, why: "not allowed for this site" };
  const began = performance.now();
  const spent = () => Math.round(performance.now() - began);
  let answer, text;
  try {
    // "manual": an answer that points somewhere else is not followed, so this stays one question to one site.
    answer = await fetch(origin + QUESTION, { method: "GET", credentials: "include", redirect: "manual", cache: "no-store", headers: { Accept: "application/json" } });
    text = await answer.text();
  } catch (_) {
    return { asked: true, answered: false, worked: false, ms: spent() };
  }
  let data = false, named = false;
  try {
    const got = JSON.parse(text.replace(GUARD, ""));
    data = got !== null && typeof got === "object";
    named = data && !Array.isArray(got) && "id" in got; // someone is signed in: the answer says who, and that is all that is noted
  } catch (_) {
    data = false;
  }
  return {
    asked: true, answered: true, status: answer.status, sent_elsewhere: answer.type === "opaqueredirect", data, guard: GUARD.test(text), signed_in: named,
    ms: spent(), worked: answer.status === 200 && named,
  };
}

/** Ask the one question, and give the permission back whatever came of it, whether or not the popup is still there
to hear the answer. A second call for the same site while the first is under way is answered by the same question. */
function once(origin) {
  if (!under.has(origin)) {
    under.set(origin, (async () => {
      let told = null;
      try { told = await ask(origin); } catch (_) { told = null; }
      if (!told) told = { asked: false, why: UNEXPECTED };
      if (told.asked || told.why === UNEXPECTED) told.permission_given_back = await giveBack(origin + "/*");
      under.delete(origin);
      return told;
    })());
  }
  return under.get(origin);
}

// A site the helper is let reach: by a yes to the popup's press, or set by hand in the browser's own settings.
chrome.permissions.onAdded.addListener(() => { watch(); });
// Nothing is under way when the browser starts, so nothing should stand: a yes left over from a browser that was
// closed at the wrong moment is given back.
chrome.runtime.onStartup.addListener(() => { sweep(); });
chrome.runtime.onInstalled.addListener(() => { sweep(); });
// The browser may put this script to sleep in the middle of a watch, and the watch is lost with it. So whenever the
// script starts and finds a site still standing, it watches again: a yes is never left for good.
standing().then((held) => { if (held.length) watch(); });

chrome.runtime.onMessage.addListener((message, sender, respond) => {
  if (!message || message.noirCheck !== "background") return false;
  // Only this helper's own little window may ask: never a web page, and never the probe inside one.
  const own = sender.id === chrome.runtime.id && String(sender.url || "").startsWith(chrome.runtime.getURL("popup.html"));
  if (!own) return false;
  once(String(message.origin || "")).then(respond, () => respond({ asked: false, why: UNEXPECTED }));
  return true; // the answer comes later
});
