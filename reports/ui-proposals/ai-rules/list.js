"use strict";
// The Assignments page's list, the same made-up courses in each still.
const course = (name, grade, says, open, about, ...rows) => el("div", "", el("div", "cw-course-head", el("div", "cw-course-row", el("button", "cw-fold cw-course-fold", icon(rows.length ? "down" : "right", 12), el("span", "cw-course", name)), el("span", "cw-grade", grade)),
  el("div", "cw-course-line", el("span", "cw-course-says", says), el("button", `btn-link cw-about${about ? " on" : ""}`, "About"))), rows.length ? el("div", "cw-course-body", el("button", "cw-fold cw-group todo", icon("down", 10), el("span", "cw-group-name", "To do"), el("span", "cw-group-n", String(rows.length))), ...rows) : null);
const row = (name, when, made = "", on = false) => el("button", `cw-row${on ? " on" : ""}`, el("span", "cw-name", el("span", "cw-title", name), made ? el("span", "cw-made", made) : null, el("span", "cw-when", when)));
const list = (on, about = "") => el("div", "cw-list", el("div", "cw-filters", ...["All", "To hand in", "Exams", "Grades"].map((one, at) => button(`cw-chip${at ? "" : " on"}`, one, no))),
  course("CIVE 310", "88.4%", "1 to do \u00b7 next Fri 23:59", false, about === "CIVE 310", row("Problem set 2", "Fri 23:59", "", on === "Problem set 2")),
  course("ENGL 110", "93.0%", "2 to do \u00b7 next Thu 23:59", false, about === "ENGL 110", row("Reading response 2", "Thu 23:59", "", on === "Reading response 2"), row("Essay 1 outline", "19 Jan")),
  course("MATH 240", "91.2%", "Nothing to do", false, false),
  course("URBS 205", "96.1%", "1 to do \u00b7 next Sun 23:59", false, about === "URBS 205", row("Discussion 2", "Sun 23:59", "Checked", on === "Discussion 2")));
const page = (...nodes) => show(el("div", "page coursework", el("header", "page-head", el("div", "page-title", el("h1", "", "Assignments")), el("div", "cw-source", el("span", "due-source", "Canvas, Gradescope \u00b7 read 14:05"))), el("div", "cw", ...nodes)));
const asks = (hint, ...more) => el("aside", "cw-ask", el("div", "cw-head", "Your questions"), el("div", "ask-line", Object.assign(el("input", "input"), { placeholder: hint }), button("btn small", "Ask", no)), ...more);
const headed = (title, crumb, stand, ...more) => el("div", "cw-top", el("div", "cw-top-what", el("h2", "", title), el("div", "due-sub", el("span", "cw-crumb", crumb), stand ? el("span", "cw-stand", stand) : null), ...more));
const quote = (words, from) => [el("q", "", words), el("small", "", from)];
