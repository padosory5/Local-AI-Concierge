"use strict";
// The Assignments page's list, the same made-up courses in each still.
const course = (name, grade, says, open, about, ...rows) => el("div", "", el("div", "cw-course-head", el("div", "cw-course-row", el("button", "cw-fold cw-course-fold", icon(rows.length ? "down" : "right", 12), el("span", "cw-course", name)), el("span", "cw-grade", grade)),
  el("div", "cw-course-line", el("span", "cw-course-says", says), el("button", `btn-link cw-about${about ? " on" : ""}`, "About"))), rows.length ? el("div", "cw-course-body", el("button", "cw-fold cw-group todo", icon("down", 10), el("span", "cw-group-name", "To do"), el("span", "cw-group-n", String(rows.length))), ...rows) : null);
const row = (name, when, made = "", on = false) => el("button", `cw-row${on ? " on" : ""}`, el("span", "cw-name", el("span", "cw-title", name), made ? el("span", "cw-made", made) : null, el("span", "cw-when", when)));
const list = (on, about = "") => el("div", "cw-list", el("div", "cw-filters", ...["All", "To hand in", "Exams", "Grades"].map((one, at) => button(`cw-chip${at ? "" : " on"}`, one, no))),
  course("CIVE 310", "88.4%", "1 to do \u00b7 next Sun 23:59", false, false, row("Problem set 2", "Sun 23:59", "Draft", on === "Problem set 2")),
  course("ENGL 110", "93.0%", "1 to do \u00b7 next Tue 23:59", false, false, row("Essay 1 outline", "19 Jan")),
  course("MATH 240", "91.2%", "Nothing to do", false, false),
  course("URBS 205", "96.1%", "1 to do \u00b7 next Sun 23:59", false, false, row("Site note 2", "Sun 23:59", "Checked", on === "Site note 2")));
const page = (...nodes) => show(el("div", "page coursework", el("header", "page-head", el("div", "page-title", el("h1", "", "Assignments")), el("div", "cw-source", el("span", "due-source", "Canvas, Gradescope \u00b7 read 14:05"))), el("div", "cw", ...nodes)));
const asks = (hint, ...more) => el("aside", "cw-ask", el("div", "cw-head", "Your questions"), el("div", "ask-line", Object.assign(el("input", "input"), { placeholder: hint }), button("btn small", "Ask", no)), ...more);
const headed = (title, crumb, stand, ...more) => el("div", "cw-top", el("div", "cw-top-what", el("h2", "", title), el("div", "due-sub", el("span", "cw-crumb", crumb), stand ? el("span", "cw-stand", stand) : null), ...more));
const quote = (words, from) => [el("q", "", words), el("small", "", from)];
const part = (whose, tag, ...body) => el("div", "cw-part", el("div", "cw-part-k", el("span", "cw-part-name", whose), tag), el("div", "cw-part-body", ...body));
const prose = (text) => el("div", "prose", el("p", "", text));
const NOTE = "At 23:30 on a Tuesday about 40 people were still in the main library, most of them alone with a laptop. Two told me home isn't quiet. The night bus stops outside, and that is why they can stay.";
const LINE = "I used Claude Sonnet 5.5, through Noir, for a first draft of this. I rewrote the note and kept its last sentence.";
// The assignment as it stands behind a sheet: a checked draft, with the way to hand it in beside the ways there already are.
const note = () => page(list("Site note 2"), el("div", "cw-detail", headed("Site note 2", "URBS 205 \u00b7 Canvas", "Due Sun 17 Jan, 23:59 \u00b7 Not handed in"), el("div", "cw-acts", button("btn small primary", "Hand it in", no), button("btn small", "Open in Canvas", no)),
  el("div", "cw-tabs", button("cw-tab cw-head", "What it asks", no), button("cw-tab cw-head on", "The draft", no)),
  el("div", "cw-body", el("div", "cw-main", el("div", "cw-ver", el("b", "", "Version 2"), el("span", "", "\u00b7 you changed version 1 \u00b7 checked")), el("div", "cw-sheet", part("The note", el("span", "cw-sure yours", "Yours"), prose(NOTE)), part("How I used AI", el("span", "cw-sure yours", "Yours"), prose(LINE)))), asks("Ask about this assignment"))));
const sheet = (title, body, ...foot) => over(el("div", "dialog wide", el("div", "dialog-head", el("h2", "", title), button("icon-btn", icon("close"), no)), el("div", "dialog-body", ...body), el("div", "dialog-foot", ...foot)));
const good = (words) => el("div", "hin-good", icon("check", 14), el("span", "", words));
const way = (name, on = false) => { const one = el("button", "hin-way", name); one.setAttribute("aria-pressed", String(on)); return one; };
