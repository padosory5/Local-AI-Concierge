"use strict";

// The helper's own little window: which site this tab is on, whether Noir may read it, and how each allowed site
// stands. A site is allowed only by the user's press here, which makes the browser ask its own question.

const SAYS = {
  waiting: "Allowed. Reading it now.", reading: "Reading now.", read: "Read",
  signed_out: "You're signed out there. Sign in on the site, then press Read now.",
  not_it: "This site didn't answer the way Canvas does, so nothing was read.",
  stopped: "The site turned the helper away, so it stopped. It asks nothing more until you press Read now.",
  slow: "The site asked for fewer requests. The helper waits an hour before it reads again.",
  unreached: "The site couldn't be reached. It is tried again in half an hour.",
};
SAYS.fills = "Allowed. When you press for it in Noir, your answer goes into a hand-in page here. Nothing is read, and only you press Submit.";
const NEEDS = ["signed_out", "not_it", "stopped"];

const el = (tag, name, ...inside) => {
  const node = document.createElement(tag);
  if (name) node.className = name;
  node.append(...inside.filter((one) => one !== null && one !== undefined));
  return node;
};
const button = (name, label, run) => {
  const node = el("button", name, label);
  node.type = "button";
  node.addEventListener("click", run);
  return node;
};
const tell = (message) => chrome.runtime.sendMessage(message);
const when = (stamp) => {
  const at = new Date(stamp);
  return stamp && !isNaN(at) ? at.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", hour12: false }) : "";
};

let origin = ""; // the site this tab is on, when it is a secure one

function siteCard(site, one, here) {
  const says = el("span", `says${NEEDS.includes(one.state) ? " need" : ""}`, [SAYS[one.state] || one.state, one.state === "read" && one.at ? `at ${when(one.at)}.` : "", one.why].filter(Boolean).join(" "));
  return el("div", "site", el("b", "", here ? `This tab: ${new URL(site).host}` : new URL(site).host), says,
    el("div", "row", one.state === "fills" ? null : button("", "Read now", async () => draw(await tell({ noir: "read", origin: site }))),
      button("", one.state === "fills" ? "Don't let Noir in here" : "Stop reading this site", async () => draw(await tell({ noir: "forget", origin: site })))));
}

function offer(stores, reads) {
  const host = new URL(origin).host;
  const press = button("main", reads ? "Let Noir read this site" : "Let Noir into this site", async () => {
    press.disabled = true;
    tell({ noir: "asking", origin }); // noted first: the browser may close this window when it asks its own question
    let yes = false;
    try { yes = await chrome.permissions.request({ origins: [origin + "/*", ...stores] }); } catch (_) { yes = false; }
    draw(await tell({ noir: yes ? "allowed" : "state", origin }));
  });
  return el("div", "site", el("b", "", `This tab: ${host}`),
    el("span", "says", !reads ? "If this is your school's Canvas and you're signed in, the helper can put your answers in its hand-in pages when you press for it in Noir. It reads nothing here. Your browser will ask you itself." : "If this is your school's Canvas and you're signed in, the helper can read your courses here. Your browser will ask you itself, and names Canvas's file stores too, so a file an assignment links to can be read."), el("div", "row", press));
}

function draw(told) {
  if (!told) return;
  document.getElementById("version").textContent = told.version;
  const noir = document.getElementById("noir");
  noir.className = `line${told.linked ? "" : " off"}`;
  noir.textContent = told.linked ? "Connected to Noir on this computer."
    : "Noir isn't set up on this computer yet. In Noir, open Settings, then Connections, and connect your course site through your browser.";
  const sites = told.sites || {};
  const tab = document.getElementById("tab");
  tab.replaceChildren(origin && sites[origin] ? siteCard(origin, sites[origin], true) : origin ? offer(told.stores || [], told.reads !== false)
    : el("div", "site", el("span", "says", "Open your school's Canvas in this tab, sign in, and press the helper's button again.")));
  document.getElementById("others").replaceChildren(...Object.entries(sites).filter(([site]) => site !== origin).map(([site, one]) => siteCard(site, one, false)));
  document.getElementById("paused").checked = told.paused === true;
}

document.getElementById("paused").addEventListener("change", async (event) => draw(await tell({ noir: "pause", on: event.target.checked })));

(async () => {
  try {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    const at = new URL(tab.url);
    origin = at.protocol === "https:" ? at.origin : "";
  } catch (_) {
    origin = "";
  }
  draw(await tell({ noir: "state" }));
  // While it is open, how things stand is asked again, so a reading under way is seen to end.
  setInterval(async () => draw(await tell({ noir: "state" })), 1500);
})();
