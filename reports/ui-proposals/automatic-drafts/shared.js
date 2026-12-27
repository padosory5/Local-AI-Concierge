"use strict";
// What both stills share: the app's own stylesheet and parts (kit.js), with made-up content. Nothing here is a working page.
const { el, button, icon, field, input } = noir.kit;
const fact = (label, value) => el("div", "fact", el("span", "fact-label", label), el("span", "fact-value", value));
const copied = (label, value) => el("div", "fact conn-copy", el("span", "fact-label", label), el("span", "fact-value", value), button("btn small", "Copy", () => {}));
function side(on) {
  document.getElementById("sidebar").replaceChildren(el("div", "brand", "Noir"), el("nav", "nav", ...[["home", "Home"], ["coursework", "Assignments"], ["operations", "Workflow"], ["spaces", "Workspace"], ["settings", "Settings"]]
    .map(([key, label]) => button(`nav-item${on === key ? " on" : ""}`, [icon({ operations: "workflows" }[key] || key), el("span", "", label)], () => {}))));
}
