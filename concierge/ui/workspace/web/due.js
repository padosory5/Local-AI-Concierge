"use strict";

// What is due, worked out with no page in it: which things are overdue, due today, in the
// next seven days or later, and how each is said. Everything here is a sum on the dates a
// connection read (concierge/connections): no model reads a date or decides what is late.
// It is worked out again whenever it is drawn, from the clock at that moment, so a thing
// due at midnight is overdue the next time anything is drawn after it.
//
// A calendar event (a class meeting, office hours, an exam the instructor put in the
// calendar) is listed but is nothing to hand in, so it is never counted as to do; a thing the
// user ticked Done in Noir counts as settled, as one the place says was handed in does.
//
// What sort of thing each is (`sort`: work to hand in, an exam, a quiz, something else, a calendar event) is the
// app's side's word, from the thing's name or the user's own correction (concierge/connections/sorts.py).
// An exam is not counted as to hand in: it is counted as an exam coming. A quiz that is sat is counted as a quiz, and
// is no exam (the user, 26 December 2026: "Not as exams"). A grade a place says was posted
// (`graded`, and `posted`: when Noir first saw it so) is told for the rest of that day and the next.
//
// That word decides what Noir does with a thing and how it is counted. It is not what a list calls it: a list says the part
// of the grade the thing is (`part`), in the words of its course's own syllabus, and nothing where the syllabus lists no part
// for it (the user, the same day: "We shouldn't make every assignment if its a quiz or exam or something").
//
// A thing a place listed for the first time since the start of yesterday is new (`first`, kept
// on the app's side for a place that is checked for the user): said first in the summary, since
// what was just posted is what gets forgotten.
//
// A thing the user put away (`ignored`) is on no list here and in no count. And between two terms (`lull`, from the app's
// side's word that the last one is over) nothing is listed at all: what was never handed in of a term that is over can't be
// any more, and the user asked for a break to be one (27 December 2026).
window.noir = window.noir || {};
window.noir.due = (() => {
  const WEEK_DAYS = 7;
  const SHOWN_IN_SUMMARY = 3;  // things named in the summary's sentence; the rest are counted
  const DAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
  const WHOLE_DAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
  const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  // Nothing left to do about it, by what the place itself says.
  const SETTLED = ["handed_in", "excused", "done"];
  const OWED = ["missing", "not_handed_in"];
  const WORDS = { handed_in: "Handed in", excused: "Excused", done: "Done", missing: "Missing", not_handed_in: "Not handed in" };

  const dayStart = (when) => { const at = new Date(when); return new Date(at.getFullYear(), at.getMonth(), at.getDate()).getTime(); };
  const parts = (item) => item.due.split("-").map(Number);

  // The moment a thing is due. One due on a day with no time is due by the end of that day, on this computer's own clock.
  function moment(item) {
    if (!item.day) return Date.parse(item.due);
    const [year, month, day] = parts(item);
    return new Date(year, month - 1, day, 23, 59, 59).getTime();
  }

  function dayOf(item) {
    if (!item.day) return dayStart(Date.parse(item.due));
    const [year, month, day] = parts(item);
    return new Date(year, month - 1, day).getTime();
  }

  // Settled by the place's own word, or by the user's tick in Noir.
  const settled = (item) => SETTLED.includes(item.state) || Boolean(item.ticked);
  const owed = (item) => OWED.includes(item.state) && !item.ticked && !item.optional;  // what its course calls optional is never owed
  // A calendar event, by the app's side's word for what sort of thing it is; by its kind, for a listing that says none.
  const isEvent = (item) => (item.sort ? item.sort === "event" : item.kind === "event");
  const isExam = (item) => item.sort === "exam";
  const isQuiz = (item) => item.sort === "quiz";
  const isSat = (item) => isExam(item) || isQuiz(item);  // it has a day it is on, and nothing is handed in for it
  const isOther = (item) => item.sort === "other";  // neither work to hand in nor sat (a roll call, a survey): still to do, and counted apart
  const SORTS = { hand_in: "To hand in", exam: "Exam", quiz: "Quiz", other: "Other", event: "Calendar event" };
  // What the user may say a thing is, in the order a menu lists them: only a calendar event can be called one.
  const choices = (item) => (item.kind === "event" ? ["exam", "quiz", "event"] : ["hand_in", "exam", "quiz", "other"]);
  // What a list calls a thing: the part of its course's grade it is, else the user's own word for what it is. Noir's own guess at
  // that is no label.
  const label = (item) => (item.part ? item.part.name : item.sorted && ["exam", "quiz", "other"].includes(item.sort) ? SORTS[item.sort] : "");
  // The label a row wears: none where the thing's own name says it already ("Midterms" beside "Midterm 2", "Quiz" beside "Quiz 6").
  const stems = (words) => String(words).toLowerCase().split(/[^\p{L}\d]+/u).filter(Boolean).map((word) => word.replace(/zzes$/, "z").replace(/([^s])s$/, "$1"));
  function tagOf(item) {
    const said = label(item), name = stems(item.title);
    return said && stems(said).every((word) => name.includes(word)) ? "" : said;
  }
  function placed(item, list = null) {
    // Whose word a thing's label is, in a sentence; or, for one with none, that it is the user's to say. `list`: the parts of its
    // course's grade, as the app's side told them, or nothing where no list of them was found.
    const share = item.part && item.part.weight ? `, ${item.part.weight}% of the grade` : "";
    if (item.part && item.part.by === "you") return `You put this under ${item.part.name}${share}.`;
    // (Of a term that is over no list is told, and whose word it is, is the same.)
    if (item.part) return `Under ${item.part.name} ${item.part.by === "syllabus" ? "on the syllabus" : `in ${list ? list.place : "its course site"}`}${share}.`;
    if (item.ungraded) return "You said this is not part of the grade.";
    if (item.unlisted) return `${list && list.by === "site" ? `${list.place} keeps this in no part of the grade` : "The syllabus doesn't list this one"}. Choose which part it is, and that is what it's called here.`;
    return item.sorted ? "You said what this is." : "Noir found no list of the parts of this course's grade, so this has no label. You can say what it is.";
  }
  // Where a thing's name leaves in doubt whether it is sat (a pretest, a quiz), what its course's syllabus settled it by, in the
  // app's side's words: {says, words}, the words being the syllabus's own. Nothing for the rest, nor where the user said what it is.
  function countedAs(item) {
    if (!item.sort_by || item.sorted) return null;
    const says = item.sort_by.by === "says";
    if (!says && (item.part || item.ungraded)) return null;  // the part it is under is said already
    const what = isExam(item) ? "Counted as an exam" : isQuiz(item) ? `Counted as a quiz, not ${says ? "homework" : "an exam"}` : "Counted as homework, not an exam";
    // By the part of the grade it is in, whoever lists that: the syllabus, or the course site's own weights.
    return says ? { says: `${what}. Its syllabus says: `, words: item.sort_by.words } : { says: `${what}: it is graded under ${item.sort_by.words}.`, words: "" };
  }
  const passed = (item, now) => moment(item) < now;

  function groups(items, now) {
    // Overdue is only what the place says was to be handed in and was not. A date that has
    // passed with nothing to hand in, or one a calendar link can say nothing more about,
    // stays for the rest of its day and then goes.
    const today = dayStart(now);
    const week = new Date(today);
    week.setDate(week.getDate() + WEEK_DAYS);
    const out = { overdue: [], today: [], week: [], later: [], todo: 0, events: 0, toHand: 0, exams: 0, quizzes: 0, others: 0, done: 0 };
    const sorted = [...(items || [])].filter((item) => item && item.due && !item.ignored && !Number.isNaN(moment(item))).sort((a, b) => moment(a) - moment(b) || String(a.title).localeCompare(String(b.title)));
    for (const item of sorted) {
      const day = dayOf(item);
      if (passed(item, now)) {
        if (owed(item)) out.overdue.push(item);
        else if (day === today) out.today.push(item);
      } else if (day === today) out.today.push(item);
      else if (day <= week.getTime()) out.week.push(item);
      else out.later.push(item);
    }
    // To do: what is overdue, and what comes up in the next seven days to hand in and is not settled.
    const coming = [...out.today, ...out.week].filter((item) => !passed(item, now));
    // Not what the list itself calls "Other": counted here, Home said one more to hand in than the Assignments page showed.
    out.toHand = coming.filter((item) => !isEvent(item) && !isSat(item) && !isOther(item) && !item.optional && !settled(item)).length;
    out.others = coming.filter((item) => isOther(item) && !isEvent(item) && !settled(item)).length;
    out.exams = coming.filter((item) => isExam(item) && !settled(item)).length;  // an exam to sit is nothing to hand in, and is still to come
    out.quizzes = coming.filter((item) => isQuiz(item) && !settled(item)).length;
    out.events = [...out.today, ...out.week].filter(isEvent).length;  // as many as the folds under Today and the next seven days hold
    out.done = [...out.today, ...out.week].filter((item) => !isEvent(item) && settled(item)).length;
    out.todo = out.overdue.length + out.toHand + out.exams + out.quizzes + out.others;
    return out;
  }

  // A time of day as the rest of the workspace writes one, whatever language the computer is set to:
  // left to the computer, a Korean Windows wrote its own words for the time inside an English sentence.
  const two = (n) => String(n).padStart(2, "0");
  const clock = (when) => { const at = new Date(when); return `${two(at.getHours())}:${two(at.getMinutes())}`; };
  const date = (when) => { const at = new Date(when); return `${at.getDate()} ${MONTHS[at.getMonth()]}`; };
  const weekday = (when) => DAYS[new Date(when).getDay()];

  function when(item, now) {
    // When it is due, in as few words as say it: a time today, a weekday this week, a date after that.
    const at = moment(item), day = dayOf(item), today = dayStart(now);
    const days = Math.round((day - today) / 86400000);
    const time = item.day ? "" : clock(at);
    if (passed(item, now)) {
      if (day === today) return item.day ? "today" : `was ${owed(item) ? "due " : ""}${time}`;
      return `was due ${days >= -6 ? weekday(at) : date(at)}${time && days >= -6 ? ` ${time}` : ""}`;
    }
    if (day === today) return time || "today";
    if (days === 1) return `tomorrow${time ? ` ${time}` : ""}`;
    // A weekday alone says which day only for the six days after today: the seventh has today's own name.
    if (days < WEEK_DAYS) return `${weekday(at)}${time ? ` ${time}` : ""}`;
    return `${weekday(at)} ${date(at)}${time ? `, ${time}` : ""}`;
  }

  function dated(item) {
    // When it is due by its date, whatever today is: for a thing named beside another, "Thu 17 Dec, 23:59".
    const at = moment(item);
    return `${weekday(at)} ${date(at)}${item.day ? "" : `, ${clock(at)}`}`;
  }

  function phrase(item, now) {
    // When it is due as a sentence says it: "today at 17:00", "tomorrow", "on Tuesday at 23:59".
    const at = moment(item), days = Math.round((dayOf(item) - dayStart(now)) / 86400000);
    const time = item.day ? "" : ` at ${clock(at)}`;
    if (days <= 0) return `today${time}`;
    if (days === 1) return `tomorrow${time}`;
    if (days < WEEK_DAYS) return `on ${WHOLE_DAYS[new Date(at).getDay()]}${time}`;
    return `on ${WHOLE_DAYS[new Date(at).getDay()]} ${date(at)}${time}`;
  }

  const count = (n, one, many) => `${n} ${n === 1 ? one : many}`;
  const joined = (names) => (names.length === 1 ? names[0] : `${names.slice(0, -1).join(", ")} and ${names[names.length - 1]}`);

  function isNew(item, now) {
    // First listed since the start of yesterday, and still something to do: what was handed in already is no news.
    const then = Date.parse(item.first || "");
    if (Number.isNaN(then) || settled(item) || item.ignored || isEvent(item)) return false;
    const yesterday = new Date(dayStart(now));
    yesterday.setDate(yesterday.getDate() - 1);
    return then >= yesterday.getTime();
  }

  // When a thing was first seen: "today 09:12", "yesterday 16:40". What is no moment is said as nothing.
  const seen = (told, now) => {
    const then = Date.parse(told || "");
    return Number.isNaN(then) ? "" : `${dayStart(then) >= dayStart(now) ? "today" : "yesterday"} ${clock(then)}`;
  };

  function news(items, now, names = {}) {
    // What is new, by the place that told of it: a row both places list is the other place's, and names this one beside it.
    const by = new Map();
    for (const item of items || []) {
      if (!isNew(item, now)) continue;
      const from = (item.also && item.also[0]) || names[item.source] || "";
      by.set(from, [...(by.get(from) || []), item.title]);
    }
    return [...by.entries()].map(([from, titles]) => {
      const named = titles.slice(0, SHOWN_IN_SUMMARY);
      if (titles.length > named.length) named.push(`${titles.length - named.length} more`);
      return `New${from ? ` on ${from}` : ""} since yesterday: ${joined(named)}.`;
    });
  }

  function grades(items, undated, now) {
    // The grades a place says were posted, that Noir first saw so since the start of yesterday: the newest first.
    const yesterday = new Date(dayStart(now));
    yesterday.setDate(yesterday.getDate() - 1);
    return [...(items || []), ...(undated || [])].filter((item) => item && item.graded && Date.parse(item.posted || "") >= yesterday.getTime())
      .sort((a, b) => Date.parse(b.posted) - Date.parse(a.posted) || String(a.title).localeCompare(String(b.title)));
  }

  function gradeNews(items, undated, now) {
    // "Grades posted today: Midterm 1 in BIO 201 and Problem set 8 in MATH 240." Only that they were: no score is kept. The day
    // is said once where it is the same for all of them, and with each where it is not; and so is the course, where several
    // are all one course's ("Grades posted today in BIO 201: Midterm 1 and Problem set 8."): the real window said "Midterm 1
    // in CIVE 310 and Problem set 4 in CIVE 310".
    const posted = grades(items, undated, now);
    if (!posted.length) return null;
    const day = (item) => (dayStart(Date.parse(item.posted)) >= dayStart(now) ? "today" : "yesterday");
    const one = posted.every((item) => day(item) === day(posted[0])) ? day(posted[0]) : "";
    const course = posted.length > 1 && posted[0].course && posted.every((item) => item.course === posted[0].course) ? posted[0].course : "";
    const named = posted.slice(0, SHOWN_IN_SUMMARY).map((item) => `${item.title}${item.course && !course ? ` in ${item.course}` : ""}${one ? "" : ` ${day(item)}`}`);
    if (posted.length > named.length) named.push(`${posted.length - named.length} more`);
    return { text: `${posted.length === 1 ? "Grade" : "Grades"} posted${one ? ` ${one}` : ""}${course ? ` in ${course}` : ""}: ${joined(named)}.`, items: posted };
  }

  function summary(items, now, cantTell = [], names = {}, undated = []) {
    // What the week holds, said by code from the dates: what is new first, then how much is to hand in and when, the exams
    // coming, what is overdue by a place's own word, and, where a place can't tell, that nothing is called overdue from it.
    const all = groups(items, now);
    const unsettled = [...all.today, ...all.week].filter((item) => !isEvent(item) && !settled(item) && !passed(item, now));
    const coming = unsettled.filter((item) => !isSat(item) && !isOther(item));
    const sits = [...unsettled.filter(isExam), ...unsettled.filter(isQuiz)];  // the exams first: three quizzes in a week mustn't push a midterm out of the sentence
    // The course beside a name that is in the sentence twice: three courses' "Homework 5" read as a stutter.
    const key = (item) => String(item.title).trim().toLowerCase();
    const told = [...coming, ...sits, ...all.overdue];
    const nameOf = (item) => (item.course && told.some((one) => one !== item && key(one) === key(item) && one.course !== item.course) ? `${item.title} in ${item.course}` : item.title);
    const parts = [`${all.toHand} to hand in`, all.exams ? count(all.exams, "exam", "exams") : "", all.quizzes ? count(all.quizzes, "quiz", "quizzes") : "", all.overdue.length ? `${all.overdue.length} overdue` : ""].filter(Boolean);
    const head = `This week: ${parts.length === 2 && sits.length ? parts.join(" and ") : parts.join(", ")}`;
    const named = coming.slice(0, SHOWN_IN_SUMMARY).map((item, at) => `${nameOf(item)} ${at ? "" : "is due "}${phrase(item, now)}`);
    if (coming.length > named.length) named.push(`${coming.length - named.length} more this week`);
    let text = !named.length ? `Nothing to hand in in the next ${WEEK_DAYS} days.`
      : `${named.length === 1 ? named[0] : `${named.slice(0, -1).join(", ")}, and ${named[named.length - 1]}`}.`;
    // Named up to a few, and the rest counted: named alone, three of five read as the whole list.
    const late = all.overdue.slice(0, SHOWN_IN_SUMMARY).map(nameOf);
    if (all.overdue.length > late.length) late.push(`${all.overdue.length - late.length} more`);
    // The exams and quizzes, each with when: "Quiz 6 is on Thursday at 14:00."
    const sat = sits.slice(0, SHOWN_IN_SUMMARY).map((item, at) => `${nameOf(item)} ${at ? "" : "is "}${phrase(item, now)}`);
    if (sits.length > sat.length) sat.push(`${sits.length - sat.length} more`);
    if (sits.length) text += ` ${sat.length === 1 ? sat[0] : `${sat.slice(0, -1).join(", ")}, and ${sat[sat.length - 1]}`}.`;
    if (all.overdue.length) text += ` ${joined(late)} ${all.overdue.length === 1 ? "is" : "are"} overdue.`;
    if (cantTell.length) text += ` Nothing is shown as overdue from ${cantTell.join(" or ")}: it can't tell what you've handed in, so tick Done when you have.`;
    const fresh = news(items, now, names);
    if (fresh.length) text = `${fresh.join(" ")} ${text}`;
    const posted = gradeNews(items, undated, now);
    // The head is Home's line under its headline and the text the sentence under that. The four tiles of numbers that
    // stood here went with the Ink look (22 December 2026): the head says them, and the grades are in Home's side.
    return { head, text, grades: posted, late: all.overdue.length };
  }

  function lull(between, items, now) {
    // What Home says between two terms: that the last one is over, when what comes next shows, and how much is due before long all
    // the same (a course to come may have posted something already), as a number: the things are on the Assignments page.
    const next = between.next, begins = next ? Date.parse(next.begins || "") : NaN;
    const text = !next ? "Your next courses show here once your school lists them."
      : begins > now ? `${next.name} begins on ${WHOLE_DAYS[new Date(begins).getDay()]} ${date(begins)}, and its courses show here then.` : `${next.name}'s courses show here once it begins.`;
    const all = groups(items, now);
    return { head: `${between.over.name} is over`, text, soon: [...all.today, ...all.week].filter((item) => !isEvent(item) && !settled(item) && !passed(item, now)).length };
  }

  function tag(item, now) {
    // Where it stands, in the place's own word, and whether it needs the user: only what
    // was to be handed in and wasn't, after its time, does.
    if (item.ticked && !SETTLED.includes(item.state)) return { words: "Done", key: "ok" };  // ticked in Noir
    if (item.optional && !settled(item)) return { words: "Optional", key: "" };
    if (!WORDS[item.state]) return null;
    return { words: WORDS[item.state], key: settled(item) ? "ok" : passed(item, now) ? "need" : "" };
  }

  function at(told, now) {
    // When a place was last read: a time today, else the day too.
    const then = Date.parse(told);
    if (Number.isNaN(then)) return "";
    const days = Math.round((dayStart(now) - dayStart(then)) / 86400000);
    return days <= 0 ? clock(then) : days === 1 ? `yesterday ${clock(then)}` : `${weekday(then)} ${date(then)}`;
  }

  return { WEEK_DAYS, groups, when, tag, at, settled, passed, clock, isEvent, isExam, isSat, choices, SORTS, label, tagOf, placed, countedAs, summary, lull, phrase, dated, isNew, seen, news, grades, gradeNews, owed };
})();
