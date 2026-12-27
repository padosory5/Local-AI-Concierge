"use strict";
// What the stills share: the app's own stylesheet and parts (kit.js), with made-up content. Nothing here is a working page.
const { el, button, icon } = noir.kit;
const no = () => {};
const root = "../../../concierge/ui/workspace/web/";
function side(on) {
  document.getElementById("sidebar").replaceChildren(el("div", "brand", "Noir"), el("nav", "nav", ...[["home", "Home"], ["coursework", "Assignments"], ["operations", "Workflow"], ["spaces", "Workspace"], ["settings", "Settings"]]
    .map(([key, label]) => button(`nav-item${on === key ? " on" : ""}`, [icon({ operations: "workflows" }[key] || key), el("span", "", label)], no))));
}
const box = (on, off = false) => { const node = el("input", ""); Object.assign(node, { type: "checkbox", checked: on, disabled: off }); return node; };
const set = (title, ...body) => el("section", "set", el("h2", "", title), el("div", "set-body", ...body));
const tabs = () => el("nav", "tabs", ...["Settings", "Agents", "Skills", "History", "Connections"].map((one, at) => el("button", `tab${at ? "" : " on"}`, one)));
const show = (...nodes) => document.getElementById("content").append(...nodes);
const over = (node) => { const layer = document.getElementById("layer"); layer.hidden = false; layer.append(node); };
