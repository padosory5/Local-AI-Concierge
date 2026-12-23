"use strict";

// Noir check: the part that reads. The popup puts this file into the tab the user is looking at and calls
// noirCheck.run() there, so every question is the page's own: same site, same sign-in, nothing added.
//
// What comes back is a report of SHAPES and never of content: how many of a thing, which HTTP status, how many
// milliseconds, the NAMES of fields, and a few fixed words from the short lists below. No name, title, text, id,
// score, date, address or host of anything read is ever put in it. Every value that goes into the report is made
// here, by one of the shape makers, from a count or from a word this file wrote itself.
//
// It also loads in Node, where tests/real_school_check.js plays it against made-up answers: nothing in it touches
// the page until run() is called, and run() takes the fetch and the document it uses as arguments.

(function (root) {
  // Pressed twice in one tab, the first copy stays, so a check that is under way is the one that answers.
  if (root.noirCheck && root.noirCheck.version === 1) return;

  const VERSION = 1;

  // ------------------------------------------------------------ what a report may hold

  // A field's name is written down only when it looks like one a program wrote. Anything else is counted, unnamed.
  const FIELD = /^[A-Za-z_][A-Za-z0-9_]{0,39}$/;
  const OTHER = "(other)";
  const MAX_FIELDS = 150; // names kept from one list; more than this are counted with the unnamed
  const BUCKETS = ["0", "1-200", "200-2k", "2k-20k", "20k+"]; // how long a text was, never what it said

  // The only words of an answer that are ever copied: each must be on its list, letter for letter.
  const LISTS = {
    submission_types: ["online_text_entry", "online_url", "online_upload", "media_recording", "student_annotation", "online_quiz", "discussion_topic",
      "external_tool", "on_paper", "none", "not_graded", "wiki_page"],
    item_types: ["File", "Page", "Discussion", "Assignment", "Quiz", "SubHeader", "ExternalUrl", "ExternalTool"],
    workflow_states: ["submitted", "unsubmitted", "graded", "pending_review", "available", "completed", "unpublished", "deleted"],
    plannable_types: ["assignment", "quiz", "discussion_topic", "wiki_page", "planner_note", "calendar_event", "announcement", "assessment_request", "sub_assignment"],
    grading_types: ["pass_fail", "percent", "letter_grade", "gpa_scale", "points", "not_graded"],
    tab_ids: ["home", "syllabus", "modules", "assignments", "grades", "files", "pages", "announcements", "discussions", "quizzes", "people"],
    // What the user is in a course, in Canvas's own words. Someone who helps teach a course is shown more of it than
    // a student is, so a report has to say which it looked at.
    roles: ["student", "teacher", "ta", "observer", "designer"],
    // Read only to tell "you may not see this" from "you are not signed in", and never written down.
    refusals: ["unauthenticated", "unauthorized"],
  };
  // Words this file works out for itself. Nothing on these lists is copied from an answer.
  const FILE_KINDS = ["pdf", "document", "slides", "sheet", "image", "video", "audio", "other"];
  const ATTEMPTS = ["unlimited", "one", "several", "not said"];
  const STATUS_KINDS = ["no submission", "submitted", "a score", "graded", "late", "other"];
  const STANDINGS = ["not handed in", "handed in", "nothing said"]; // where a Gradescope row stands by the rule Noir's own reader goes by
  const STAMP_KINDS = ["date time +hhmm", "date time +hh:mm", "date time Z", "no zone", "other"]; // how a due moment is written, never when it is
  const CAPTION_KINDS = ["srt", "vtt", "a web page", "other"];
  const ANSWER_KINDS = ["data", "page", "other", "empty"]; // what an answer was, from how it began
  const NOTES = { refused: "refused", sign_in: "a sign-in page" };
  const PAGE_KINDS = ["signed in", "not recognised"];
  const RECOGNISED = ["the page", "you", "nobody"];
  const FROM = { current: "current", finished: "finished" }; // which of Canvas's two lists a looked-into course came from
  const SCORE_WORDS = { came: "came", empty: "empty", none: "no place" }; // whether a score came for a course, and never the score
  const CHOSEN_BY = { counted: "a box that says it has assignments", first: "the first box", tab: "the tab's address", link: "a link to a course" };
  const CAPTION_BY = { named: "an address that came", first: "the usual address, for the first lecture", tab: "the usual address, for the lecture in this tab" };
  const WHY_NOT = {
    folder: "no folder id came with the first lecture",
    empty: "no lecture came",
    none: "no caption address came",
    elsewhere: "it is on another site",
    unknown: "not an address this check knows as captions",
  };
  const COLUMN_NAMES = ["name", "status", "released", "due"];
  const NAME = "noir check";
  const PARTS = { background: "background" }; // a report that is only the answer about reading in the background

  // The three sites, told by how their own addresses end. A site's name is looked at to decide and is never kept.
  const SITE_HOSTS = {
    canvas: ["instructure.com"],
    gradescope: ["gradescope.com", "gradescope.ca", "gradescope.com.au", "gradescope.eu"],
    panopto: ["panopto.com", "panopto.eu"],
  };
  // An outside link or tool is written down as a KIND from this list, by how its address ends, and never as its host.
  const TOOL_HOSTS = {
    gradescope: SITE_HOSTS.gradescope,
    panopto: SITE_HOSTS.panopto,
    google: ["google.com", "googleusercontent.com", "goo.gl", "forms.gle"],
    youtube: ["youtube.com", "youtu.be", "youtube-nocookie.com"],
    zoom: ["zoom.us", "zoom.com", "zoomgov.com"],
    piazza: ["piazza.com"],
    "ed discussion": ["edstem.org"],
    pearson: ["pearson.com", "pearsoncmg.com", "pearsoned.com"],
    "mcgraw hill": ["mheducation.com", "mhhe.com", "aleks.com"],
    cengage: ["cengage.com", "webassign.net", "webassign.com"],
    wiley: ["wiley.com", "wileyplus.com"],
    zybooks: ["zybooks.com"],
    turnitin: ["turnitin.com", "turnitinuk.com"],
    perusall: ["perusall.com"],
    kaltura: ["kaltura.com"],
    "top hat": ["tophat.com", "tophatmonocle.com"],
    iclicker: ["iclicker.com"],
  };
  // A tool in a course's menu comes with no address of its own, only the label the school gave it, and so does a
  // tool in a module now and then. Only then is the label looked through, for one of these as a whole word, and then
  // dropped: what is written down is still only the kind. A link that has an address is never judged by its title:
  // "Zoom in on the campus map" was once counted as Zoom, and "Mastering APA citations" as Pearson.
  const TOOL_WORDS = {
    gradescope: ["gradescope"], panopto: ["panopto"], google: ["google"], youtube: ["youtube"], zoom: ["zoom"], piazza: ["piazza"],
    "ed discussion": ["ed discussion", "edstem"], pearson: ["pearson", "mylab"], "mcgraw hill": ["mcgraw", "aleks"],
    cengage: ["cengage", "webassign", "mindtap"], wiley: ["wiley"], zybooks: ["zybooks"], turnitin: ["turnitin"], perusall: ["perusall"],
    kaltura: ["kaltura"], "top hat": ["top hat", "tophat"], iclicker: ["iclicker"],
  };
  const TOOL_KINDS = Object.keys(TOOL_HOSTS).concat("other");

  // An address is written down as a pattern: a part of it stays only if it is one of these words, which are the
  // sites' own, and anything else (a number, a long id, a file's name) becomes ":id".
  const PATH_WORDS = ["api", "v1", "users", "self", "courses", "assignment_groups", "grading_standards", "modules", "tabs", "pages", "files", "quizzes",
    "announcements", "planner", "items", "account", "Panopto", "me", "sessions", "viewed", "folders", "Pages", "Transcription", "GenerateSRT.ashx"];

  // How a check ended. Fixed sentences, so that nothing read can end up in one.
  const READ = "read";
  const NOT_ONE = "nothing read: not one of the three sites";
  const POINTS_AWAY = "nothing read: this page sends its addresses to another site";
  const NOT_SIGNED_IN = "not signed in";
  const NO_ANSWER = "no answer";
  const SLOW_DOWN = "asked to slow down";
  const PERSON = "asked to prove you are a person";
  const REFUSED = "the site refused the question";
  const NOT_AS_EXPECTED = "did not answer as expected";
  const UNEXPECTED = "something unexpected";
  const OUTCOMES = [READ, NOT_ONE, POINTS_AWAY, NOT_SIGNED_IN, NO_ANSWER, SLOW_DOWN, PERSON, REFUSED, NOT_AS_EXPECTED, UNEXPECTED];

  // ------------------------------------------------------------ how it reads

  const CANVAS = "canvas", GRADESCOPE = "gradescope", PANOPTO = "panopto", OTHER_SITE = "other";
  const COURSES_READ = 2; // only two courses are looked into
  // The most questions one check may ask, whatever an answer says. Canvas: who is signed in, the current courses,
  // the finished ones when the current list has too little in it, seven for each of two courses, announcements, the
  // weeks around today, and at most one "still signed in?".
  const MOST = { canvas: 20, gradescope: 2, panopto: 3 };
  const PAUSE_MS = 120; // between two questions, so a check is slower than the site's own pages are
  const RELATIVE = /^\/(?![/\\])[^\s\\]*$/; // an address on this very site: one slash, then no second slash or backslash
  const GUARD = /^\s*while\(1\);/; // Canvas puts this in front of what it answers a signed-in browser
  const MARKUP = /^\s*<(?:!doctype|html|head|body)\b/i;
  const NEXT_PAGE = /rel="?next"?/i;
  const SIGN_IN_PATH = /\/(?:login|log_in|signin|sign_in|saml|sso|cas|auth)(?:[/.]|$)/i;
  const PERSON_CHECKS = ["captcha", "verify you are human", "verify you are a human", "are you a robot", "just a moment", "cf-challenge", "challenge-platform", "unusual traffic"];
  const CANVAS_MARKS = "#application.ic-app, .ic-app-header, .ic-Layout-wrapper, .ic-Login";
  // Canvas writes a course kept in another part of its system as a number longer than a program's numbers hold
  // exactly, and a rounded number is another course. Asked this way, as its own pages ask, it sends every id as text.
  const CANVAS_ACCEPT = "application/json+canvas-string-ids, application/json";
  // What Canvas's own account of who is signed in always holds beside its number. A site that answers the first
  // question without them is not Canvas, whatever its address or the user said, and is asked nothing more.
  const CANVAS_SELF = ["name", "short_name", "sortable_name", "avatar_url", "effective_locale", "permissions"];
  const CANVAS_ID = /^[0-9]{1,20}(?:~[0-9]{1,20})?$/; // a course's number, the only thing of an answer that goes into an address
  const TAB_COURSE = /^\/courses\/([0-9]{1,20})(?:\/|$)/; // the course the tab itself is on, by its own address
  const TOOL_TAB = /^context_external_tool_(\d+)$/; // how Canvas names an outside tool in a course's menu: by the tool's number
  const SCORE_FIELDS = ["computed_current_score", "computed_final_score", "computed_current_grade", "computed_final_grade"];
  const LINK_TEXTS = 60; // texts of one list looked through for links
  const LINK_CHARS = 200000; // and none longer than this
  const FILE_LINK = /\/files\/\d+/;
  const LIST_ID = "assignments-student-table"; // Gradescope's own list of a course's assignments, as its page names it
  const COURSE_PATH = /^\/courses\/(\d{1,12})\/?$/;
  const SUBMISSION_PATH = /\/submissions\/\d+/;
  // The rules Noir's own reader of Gradescope goes by (concierge/connections/gradescope.py), so that the report says
  // what that reader would make of the real page, and not only that something is there.
  const READER_SUBMISSION = /\/courses\/\d+\/assignments\/\d+\/submissions\/\d+/;
  const READER_STAMP = /^\s*\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?\s*(Z|UTC|GMT|[+-]\d{2}:?\d{2})?\s*$/i;
  const READER_SCORE = /(?<![\d.])-?\d+(?:\.\d+)?\s*\/\s*\d+(?:\.\d+)?(?![\d.])/;
  const READER_NOT_HANDED = ["no submission", "not submitted"];
  const READER_HANDED = ["submitted", "graded", "late submission", "submission received"];
  const READER_TERM = /\b(?:winter|spring|summer|fall|autumn)\b\D*\d{4}/i; // a term's heading: a season, then a year
  const READER_COUNT = /^\s*(\d{1,4})\b/; // "3 assignments": how many a course's box says it has
  const COLUMNS = [[COLUMN_NAMES[0], /^name\b/], [COLUMN_NAMES[1], /^status\b/], [COLUMN_NAMES[2], /^releas/], [COLUMN_NAMES[3], /\bdue\b/]];
  const GUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
  const VIEWED = "/Panopto/api/v1/users/me/sessions/viewed";
  const LECTURE_PAGE = /\/Panopto\/Pages\/(?:Viewer|Embed)\.aspx$/i; // a tab that is on one lecture
  const LECTURE_IN_TAB = /[?&]id=([0-9a-f-]{36})(?:&|$)/i;
  // A captions address is asked for only if it reads like one: an answer could name any address on the site, and
  // some addresses do things when they are only looked at.
  const CAPTION_PATH = /^\/Panopto\/[^?#]*(?:caption|transcri|srt|vtt)/i;
  const NOT_A_CAPTION = /log(?:in|out|off)|sign|delete|remove/i;
  const STOP = {}; // thrown to end a check at once; why is already written in the report

  // ------------------------------------------------------------ the shape makers

  const isThing = (value) => value !== null && typeof value === "object" && !Array.isArray(value);
  const things = (value) => (Array.isArray(value) ? value.filter(isThing) : []);
  const count = (list, test) => list.reduce((sum, one) => sum + (test(one) ? 1 : 0), 0);
  const filled = (value) => typeof value === "string" && value.length > 0;
  const given = (value) => value !== null && value !== undefined;
  const words = (node) => String((node && node.textContent) || "").replace(/\s+/g, " ").trim();
  const all = (node, selector) => Array.from(node.querySelectorAll(selector));
  const endsWith = (host, ends) => ends.some((end) => host === end || host.endsWith("." + end));
  const tagOf = (node) => String((node && node.tagName) || "").toLowerCase();
  const hasClass = (node, name) => String(node.getAttribute("class") || "").split(/\s+/).includes(name);

  /** How long a text was, as one of five words. */
  function bucket(length) {
    const n = Number(length) || 0;
    return n <= 0 ? BUCKETS[0] : n <= 200 ? BUCKETS[1] : n <= 2000 ? BUCKETS[2] : n <= 20000 ? BUCKETS[3] : BUCKETS[4];
  }

  /** How many texts were of each length. Anything that is not a text counts as empty. */
  function lengths(values) {
    const out = {};
    BUCKETS.forEach((name) => { out[name] = 0; });
    values.forEach((value) => { out[bucket(typeof value === "string" ? value.length : 0)] += 1; });
    return out;
  }

  /** The names of the fields these things have, each with how many of the things have it. */
  function fields(list) {
    const seen = new Map();
    let unnamed = 0;
    list.filter(isThing).forEach((thing) => {
      Object.keys(thing).forEach((name) => {
        const known = FIELD.test(name) && name !== "__proto__" && (seen.has(name) || seen.size < MAX_FIELDS);
        if (known) seen.set(name, (seen.get(name) || 0) + 1);
        else unnamed += 1;
      });
    });
    const out = {};
    Array.from(seen.keys()).sort().forEach((name) => { out[name] = seen.get(name); });
    if (unnamed) out[OTHER] = unnamed;
    return out;
  }

  /** How many of these values are each word of a list. A value that is not on the list is counted as "other", unnamed. */
  function tally(values, allowed) {
    const seen = new Map();
    let other = 0;
    values.forEach((value) => {
      if (typeof value === "string" && allowed.includes(value)) seen.set(value, (seen.get(value) || 0) + 1);
      else other += 1;
    });
    const out = {};
    allowed.forEach((word) => { if (seen.has(word)) out[word] = seen.get(word); });
    if (other) out.other = (out.other || 0) + other;
    return out;
  }

  /** An address as a pattern, with everything that is not one of the sites' own words taken out. */
  function pattern(address) {
    const path = String(address || "").replace(/^[a-z][a-z0-9+.-]*:\/\/[^/?#]*/i, "").split(/[?#]/)[0];
    return path.split("/").map((part) => (part === "" || PATH_WORDS.includes(part) ? part : ":id")).join("/") || "/";
  }

  /** The site an address names, in small letters; "" when it names none. */
  function hostOf(address) {
    try { return new URL(String(address || "")).hostname.toLowerCase(); } catch (_) { return ""; }
  }

  const wholeWord = (said, word) => new RegExp("(?:^|[^a-z0-9])" + word + "(?![a-z0-9])").test(said);

  /** Which kind of outside site this is. An address that names a site decides alone, by how the name ends: a site
  that is on no list is "other", whatever its title says. Only where there is no address to go by is the label
  looked through, for a whole word of the lists above. */
  function toolKind(address, label) {
    const host = hostOf(address);
    if (host) {
      for (const kind of Object.keys(TOOL_HOSTS)) {
        if (endsWith(host, TOOL_HOSTS[kind])) return kind;
      }
      return "other";
    }
    const said = String(label || "").toLowerCase();
    if (said) {
      for (const kind of Object.keys(TOOL_WORDS)) {
        if (TOOL_WORDS[kind].some((word) => wholeWord(said, word))) return kind;
      }
    }
    return "other";
  }
  const kinds = (pairs) => tally(pairs.map(([address, label]) => toolKind(address, label)), TOOL_KINDS);

  /** Note which kind of site one of a course's tools leads to, under the tool's own number. A course's menu lists a
  tool by that number and with no address, so this is how the menu's tools get a kind that doesn't hang on a label.
  The number is used for this, in memory, and written nowhere. */
  function noteTool(ctx, id, address) {
    if (ctx && ctx.tools && given(id) && hostOf(address)) ctx.tools.set(String(id), toolKind(address, ""));
  }

  /** What kind of file this is, from the type its site gives it. */
  function fileKind(type, group) {
    const said = String(type || "").toLowerCase(), cls = String(group || "").toLowerCase();
    if (said.includes("pdf") || cls === "pdf") return "pdf";
    if (/presentation|powerpoint|keynote/.test(said) || cls === "ppt") return "slides";
    if (/spreadsheet|excel|csv/.test(said) || cls === "xls") return "sheet";
    if (/word|opendocument\.text|rtf|text\/plain/.test(said) || cls === "doc") return "document";
    if (said.startsWith("image/") || cls === "image") return "image";
    if (said.startsWith("video/") || cls === "video") return "video";
    if (said.startsWith("audio/") || cls === "audio") return "audio";
    return "other";
  }

  /** Where a Gradescope row stands, decided by pattern. Nothing of the words is kept. */
  function statusKind(text) {
    const said = String(text || "").toLowerCase();
    if (/no submission|not submitted/.test(said)) return "no submission";
    if (/\d\s*\/\s*\d/.test(said)) return "a score";
    if (/\bungraded\b/.test(said)) return "submitted";
    if (/\bgraded\b/.test(said)) return "graded";
    if (/\blate\b/.test(said)) return "late";
    if (/submitted|submission received/.test(said)) return "submitted";
    return "other";
  }

  /** Where a Gradescope row stands by the rule Noir's own reader goes by: what its first plain cell begins with. */
  function standing(text, href) {
    const low = String(text || "").toLowerCase().replace(/\s+/g, " ").trim();
    if (READER_NOT_HANDED.some((word) => low.startsWith(word))) return STANDINGS[0];
    if (READER_SCORE.test(low) || READER_HANDED.some((word) => low.startsWith(word)) || READER_SUBMISSION.test(String(href || ""))) return STANDINGS[1];
    return STANDINGS[2];
  }

  /** How a due moment is written, as Noir's own reader would take it: with which kind of zone, with none, or in a
  way it can't read. Nothing of the moment is kept. */
  function stampKind(text) {
    const found = READER_STAMP.exec(String(text || ""));
    if (!found) return STAMP_KINDS[4];
    const zone = found[1] || "";
    return !zone ? STAMP_KINDS[3] : /^[+-]\d{4}$/.test(zone) ? STAMP_KINDS[0] : /^[+-]/.test(zone) ? STAMP_KINDS[1] : STAMP_KINDS[2];
  }

  /** What a captions address answered with, from how it begins. */
  function captionKind(text, type) {
    const said = String(text || "").replace(/^\uFEFF/, "");
    if (/^\s*WEBVTT\b/.test(said)) return "vtt";
    if (/^\s*\d+\s*\r?\n\s*\d{1,2}:\d{2}:\d{2}[,.]\d{1,3}\s*-->/.test(said)) return "srt";
    if (MARKUP.test(said) || String(type || "").toLowerCase().includes("html")) return "a web page";
    return "other";
  }

  function attempts(value) {
    return typeof value !== "number" ? "not said" : value < 0 ? "unlimited" : value === 1 ? "one" : value > 1 ? "several" : "not said";
  }

  /** Where the links in these texts lead, as counts: to a file on this site, to another page of it, or to a kind of
  outside site. A syllabus or an assignment is often little more than a link, and its length alone doesn't show it.
  The texts are looked through here and dropped; `ctx` is how to read one and which site this is. */
  function linkShapes(texts, ctx) {
    const out = { looked_through: 0, with_links: 0, to_files: 0, to_pages: 0, outside: {} };
    const outside = [];
    const here = String((ctx && ctx.origin) || "");
    if (!ctx || typeof ctx.parse !== "function" || !here) return out;
    texts.filter((text) => filled(text) && text.length <= LINK_CHARS).slice(0, LINK_TEXTS).forEach((text) => {
      let links = [];
      try { links = all(ctx.parse(text), "a[href]"); } catch (_) { links = []; }
      out.looked_through += 1;
      let found = 0;
      links.forEach((link) => {
        let at = null;
        try { at = new URL(String(link.getAttribute("href") || ""), here); } catch (_) { at = null; }
        if (!at || (at.protocol !== "https:" && at.protocol !== "http:")) return;
        found += 1;
        if (at.origin !== here) outside.push([at.href, ""]);
        else if (FILE_LINK.test(at.pathname)) out.to_files += 1;
        else out.to_pages += 1;
      });
      if (found) out.with_links += 1;
    });
    out.outside = kinds(outside);
    return out;
  }

  // ------------------------------------------------------------ Canvas, answer by answer

  function courseShapes(list, ctx) {
    const open = list.filter((course) => course.access_restricted_by_date !== true);
    const enrolled = open.map((course) => things(course.enrollments));
    return {
      count: list.length,
      closed_by_date: list.length - open.length,
      fields: fields(open),
      states: tally(open.map((course) => course.workflow_state).filter(given), LISTS.workflow_states),
      term: { present: count(open, (course) => isThing(course.term)), fields: fields(open.map((course) => course.term)) },
      syllabus: {
        field: count(open, (course) => "syllabus_body" in course),
        with_text: count(open, (course) => filled(course.syllabus_body)),
        lengths: lengths(open.filter((course) => "syllabus_body" in course).map((course) => course.syllabus_body)),
        links: linkShapes(open.map((course) => course.syllabus_body), ctx),
      },
      grading_standard_set: count(open, (course) => given(course.grading_standard_id)),
      // The letter-grade cut-offs, which Canvas hands over with the course when asked. Whether they came, never what they are.
      grading_scheme: {
        field: count(open, (course) => "grading_scheme" in course),
        with_rows: count(open, (course) => Array.isArray(course.grading_scheme) && course.grading_scheme.length > 0),
      },
      weighted_groups: count(open, (course) => course.apply_assignment_group_weights === true),
      // Whether a score came, and never the score: `field` is the place for one being there, `value` something in it.
      scores: {
        enrolled: count(enrolled, (rows) => rows.length > 0),
        fields: fields(enrolled.flat()),
        field: count(enrolled, (rows) => rows.some((row) => SCORE_FIELDS.some((name) => name in row))),
        value: count(enrolled, (rows) => rows.some((row) => SCORE_FIELDS.some((name) => given(row[name])))),
        hidden: count(open, (course) => course.hide_final_grades === true),
      },
    };
  }

  /** One course's own row of the list, as a few yes-or-no answers and fixed words, so that what is read of the
  course next can be set beside it: the sums over all courses can't be joined to the two that were looked into. */
  function aboutCourse(course) {
    const rows = things(course.enrollments);
    const as = LISTS.roles.filter((role) => rows.some((row) => row.type === role));
    if (rows.some((row) => !LISTS.roles.includes(row.type))) as.push(OTHER_SITE);
    const place = rows.some((row) => SCORE_FIELDS.some((name) => name in row));
    const value = rows.some((row) => SCORE_FIELDS.some((name) => given(row[name])));
    return {
      as,
      weighted: course.apply_assignment_group_weights === true,
      standard_set: given(course.grading_standard_id),
      scheme_rows: Array.isArray(course.grading_scheme) && course.grading_scheme.length > 0,
      syllabus: bucket(typeof course.syllabus_body === "string" ? course.syllabus_body.length : 0),
      score: value ? SCORE_WORDS.came : place ? SCORE_WORDS.empty : SCORE_WORDS.none,
      hidden: course.hide_final_grades === true,
    };
  }

  function groupShapes(groups, ctx) {
    const work = groups.flatMap((group) => things(group.assignments));
    const handed = work.map((one) => one.submission).filter(isThing);
    // Canvas's own newer quizzes are built as an outside tool, and are not one: they are counted apart.
    const ownQuiz = (one) => one.is_quiz_lti_assignment === true;
    const viaTool = (one) => (Array.isArray(one.submission_types) && one.submission_types.includes("external_tool")) || isThing(one.external_tool_tag_attributes);
    const outside = work.filter((one) => viaTool(one) && !ownQuiz(one));
    const launch = (one) => (isThing(one.external_tool_tag_attributes) ? one.external_tool_tag_attributes : {}); // where an assignment's tool is, and which tool
    outside.forEach((one) => noteTool(ctx, launch(one).content_id, launch(one).url));
    const locked = work.filter((one) => one.locked_for_user === true);
    return {
      groups: groups.length,
      group_fields: fields(groups),
      weighted: count(groups, (group) => typeof group.group_weight === "number" && group.group_weight > 0),
      with_rules: count(groups, (group) => isThing(group.rules) && Object.keys(group.rules).length > 0),
      assignments: work.length,
      fields: fields(work),
      submission_types: tally(work.flatMap((one) => (Array.isArray(one.submission_types) ? one.submission_types : [])), LISTS.submission_types),
      grading_types: tally(work.map((one) => one.grading_type).filter(given), LISTS.grading_types),
      instructions: {
        with_text: count(work, (one) => filled(one.description)),
        lengths: lengths(work.map((one) => one.description)),
        links: linkShapes(work.map((one) => one.description), ctx),
      },
      with_rubric: count(work, (one) => Array.isArray(one.rubric) && one.rubric.length > 0),
      // Canvas keeps a locked assignment's instructions back until it opens. Counted together, so that shows.
      locked: locked.length,
      locked_with_text: count(locked, (one) => filled(one.description)),
      with_due: count(work, (one) => given(one.due_at)),
      with_points: count(work, (one) => given(one.points_possible)),
      attempts: tally(work.map((one) => attempts(one.allowed_attempts)), ATTEMPTS),
      outside_tools: {
        count: outside.length,
        with_text: count(outside, (one) => filled(one.description)),
        kinds: kinds(outside.map((one) => [launch(one).url, ""])),
        canvas_own_quizzes: count(work, ownQuiz),
      },
      // Only what the site sends about a hand-in, not how the user is doing: how many were late or are missing is
      // nothing this check needs, and the fields' names already show that Canvas says it.
      submissions: {
        present: handed.length,
        fields: fields(handed),
        states: tally(handed.map((one) => one.workflow_state).filter(given), LISTS.workflow_states),
        score_field: count(handed, (one) => "score" in one),
        score_value: count(handed, (one) => given(one.score)),
      },
    };
  }

  function moduleShapes(modules, ctx) {
    const listed = modules.filter((one) => Array.isArray(one.items));
    const items = listed.flatMap((one) => things(one.items));
    const of = (type) => items.filter((item) => item.type === type);
    of("ExternalTool").forEach((item) => noteTool(ctx, item.content_id, item.external_url));
    return {
      count: modules.length,
      fields: fields(modules),
      items_withheld: modules.length - listed.length, // a long module comes without its items
      items: items.length,
      item_fields: fields(items),
      types: tally(items.map((item) => item.type), LISTS.item_types),
      // A link is judged by its address alone. A tool is too, and by its label only when it came with no address.
      outside_links: kinds(of("ExternalUrl").map((item) => [item.external_url, ""])),
      outside_tools: kinds(of("ExternalTool").map((item) => [item.external_url, item.title])),
    };
  }

  function tabShapes(tabs, ctx) {
    const outside = tabs.filter((tab) => tab.type === "external" || TOOL_TAB.test(String(tab.id)));
    const own = tabs.filter((tab) => !outside.includes(tab));
    // A menu tool comes with no address of its own. Its kind is the one its number was seen with among the course's
    // assignments and modules, where a tool has an address; failing that, a whole word in its label. How many were
    // told each way is said, so that "other" can be read for what it is.
    const told = { address: 0, label: 0, neither: 0 };
    const found = outside.map((tab) => {
      const known = ctx && ctx.tools ? ctx.tools.get((TOOL_TAB.exec(String(tab.id)) || [])[1]) : undefined;
      const kind = known || toolKind("", tab.label);
      told[known ? "address" : kind !== "other" ? "label" : "neither"] += 1;
      return kind;
    });
    return {
      count: tabs.length,
      fields: fields(tabs),
      own: LISTS.tab_ids.filter((id) => own.some((tab) => tab.id === id)),
      other_own: count(own, (tab) => !LISTS.tab_ids.includes(tab.id)),
      hidden: count(tabs, (tab) => tab.hidden === true),
      outside_tools: { count: outside.length, kinds: tally(found, TOOL_KINDS), told_by: told },
    };
  }

  function fileShapes(files) {
    return {
      count: files.length,
      fields: fields(files),
      kinds: tally(files.map((file) => fileKind(file["content-type"], file.mime_class)), FILE_KINDS),
      with_download_address: count(files, (file) => filled(file.url)),
      locked: count(files, (file) => file.locked_for_user === true),
    };
  }

  /** A course's pages. The list is asked for with each page's words in it, since asking for one page by itself
  counts at Canvas as the user opening it: whether the words came this way is what is noted, by their length. */
  function pageShapes(pages) {
    return {
      count: pages.length,
      fields: fields(pages),
      body: {
        field: count(pages, (page) => "body" in page),
        with_text: count(pages, (page) => filled(page.body)),
        lengths: lengths(pages.filter((page) => "body" in page).map((page) => page.body)),
      },
    };
  }

  function plannerShapes(items) {
    return {
      count: items.length,
      fields: fields(items),
      types: tally(items.map((item) => item.plannable_type).filter(given), LISTS.plannable_types),
      with_handed_in_state: count(items, (item) => isThing(item.submissions)),
    };
  }

  const listShapes = (list) => ({ count: list.length, fields: fields(list) });

  /** One answer as a part of the report: its status, whether a list came, and the list's shapes. */
  function section(got, shape) {
    const out = { status: got.status, answered: got.status === 200 && Array.isArray(got.data) };
    if (out.answered) Object.assign(out, shape(things(got.data)));
    return out;
  }

  // ------------------------------------------------------------ recognising a site and a sign-in page

  /** Which of the three sites this page is. The name is looked at here and kept nowhere. */
  function site(page) {
    const where = (page && page.location) || {};
    const host = String(where.hostname || "").toLowerCase();
    if (endsWith(host, SITE_HOSTS.gradescope)) return GRADESCOPE;
    if (endsWith(host, SITE_HOSTS.panopto) || /^\/Panopto(?:\/|$)/i.test(String(where.pathname || ""))) return PANOPTO;
    if (endsWith(host, SITE_HOSTS.canvas) || host.split(".")[0] === CANVAS) return CANVAS;
    try { if (page && page.querySelector(CANVAS_MARKS)) return CANVAS; } catch (_) { /* a page that can't be looked through is not one of the three */ }
    return OTHER_SITE;
  }

  /** Whether this page would send a relative address somewhere else than its own site. */
  function pointsAway(page) {
    const where = (page && page.location) || {};
    if (!page || !page.baseURI) return false;
    try { return new URL(page.baseURI).origin !== where.origin; } catch (_) { return true; }
  }

  // ------------------------------------------------------------ the door: every question goes through here

  function door(options, report, most) {
    const origin = String(((options.document && options.document.location) || {}).origin || "");
    let made = 0;

    function stop(outcome, at) {
      report.outcome = outcome;
      const last = report.requests[report.requests.length - 1];
      if (at || last) report.stopped_at = at || last.address;
      throw STOP;
    }

    async function ask(address, how) {
      const want = how || {};
      if (report.outcome) throw STOP; // once a check has stopped, nothing more is asked
      if (typeof address !== "string" || !RELATIVE.test(address) || made >= most) stop(UNEXPECTED, want.label || pattern(address));
      if (made && options.pause) await new Promise((done) => setTimeout(done, options.pause));
      made += 1;
      const entry = { address: want.label || pattern(address), status: 0, ms: 0 };
      report.requests.push(entry);
      const began = options.now();
      const spent = () => Math.max(0, Math.round(options.now() - began));
      let answer, text;
      try {
        // "same-origin" twice over: the sign-in goes only to this site, and an answer that sends the question on to
        // another site ends in an error here instead of being followed there.
        answer = await options.fetch(address, { method: "GET", credentials: "same-origin", mode: "same-origin", redirect: "follow", cache: "no-store",
          headers: { Accept: want.accept || "application/json" } });
        text = String(await answer.text());
      } catch (_) {
        entry.ms = spent();
        entry.failed = true;
        return { entry, failed: true, status: 0, text: "", kind: "", page: () => null };
      }
      const header = (name) => { try { return String(answer.headers.get(name) || ""); } catch (_) { return ""; } };
      const type = header("Content-Type").toLowerCase();
      const got = { entry, failed: false, status: Number(answer.status) || 0, text, type, redirected: answer.redirected === true, challenged: header("WWW-Authenticate") !== "", path: "" };
      try { got.path = new URL(String(answer.url || ""), origin || undefined).pathname; } catch (_) { got.path = ""; }
      got.kind = ANSWER_KINDS[2];
      if (!text) got.kind = ANSWER_KINDS[3];
      else {
        try { got.data = JSON.parse(text.replace(GUARD, "")); got.kind = ANSWER_KINDS[0]; } catch (_) { got.kind = type.includes("html") || MARKUP.test(text) ? ANSWER_KINDS[1] : ANSWER_KINDS[2]; }
      }
      let parsed;
      got.page = () => {
        if (parsed === undefined) { try { parsed = options.parse(text) || null; } catch (_) { parsed = null; } }
        return parsed;
      };
      entry.status = got.status;
      entry.ms = spent();
      entry.kind = got.kind;
      entry.length = bucket(text.length);
      entry.next_page = NEXT_PAGE.test(header("Link"));
      entry.rate_limit = { remaining: header("X-Rate-Limit-Remaining") !== "", cost: header("X-Request-Cost") !== "" };
      if (got.redirected) entry.redirected = true;
      if (GUARD.test(text)) entry.guard = true;
      return got;
    }

    return { ask, stop, origin };
  }

  /** Whether an answer is a page that asks for a sign-in. */
  function signInPage(got) {
    if (got.kind !== ANSWER_KINDS[1]) return false;
    if (got.redirected && SIGN_IN_PATH.test(got.path)) return true;
    const page = got.page();
    try { return !!(page && page.querySelector('input[type="password"]')); } catch (_) { return false; }
  }

  /** Whether an answer is a page that asks to prove one is a person. Nothing ever tries to get past one. */
  function personCheck(got) {
    if (got.kind !== ANSWER_KINDS[1]) return false;
    const said = got.text.slice(0, 200000).toLowerCase();
    return PERSON_CHECKS.some((word) => said.includes(word));
  }

  /** What stops any check, whichever site: no sign-in, a site that asks for fewer questions, a check for a person. */
  function stopsOn(way, got, first) {
    if (got.status === 429 || (got.status === 403 && /rate limit exceeded/i.test(got.text.slice(0, 2000)))) way.stop(SLOW_DOWN);
    if (signInPage(got)) { got.entry.note = NOTES.sign_in; way.stop(NOT_SIGNED_IN); }
    if ([403, 429, 503].includes(got.status) && personCheck(got)) way.stop(PERSON);
    if (got.failed && first) way.stop(NO_ANSWER);
  }

  const pathOf = (page) => String(((page && page.location) || {}).pathname || "");

  // ------------------------------------------------------------ Canvas

  const coursesAsked = (state) => `/api/v1/courses?enrollment_state=${state}&include[]=term&include[]=total_scores&include[]=syllabus_body&include[]=grading_scheme&per_page=50`;
  /** Whether a course has dates of its own or of its term. The dates are looked at here and written nowhere. */
  const dated = (course) => [isThing(course.term) && course.term.start_at, isThing(course.term) && course.term.end_at, course.start_at, course.end_at].some(filled);
  /** When a course ended, only to put finished ones in order; a course that doesn't say comes last. */
  function ended(course) {
    const when = Date.parse(String((isThing(course.term) && course.term.end_at) || course.end_at || ""));
    return Number.isFinite(when) ? when : -Infinity;
  }

  async function canvas(way, report, options) {
    const out = (report.canvas = {});
    let failures = 0, stillIn = false;

    async function ask(address, first) {
      const got = await way.ask(address, { accept: CANVAS_ACCEPT });
      stopsOn(way, got, first);
      if (got.failed) {
        failures += 1;
        if (failures >= 2) way.stop(NO_ANSWER); // twice in a row: the site has stopped answering
        return got;
      }
      failures = 0;
      if (got.status === 401) {
        // Canvas says 401 both for "not signed in" and, at some schools, for "you may not see this". Only the
        // first ends the check. They are told apart by Canvas's own word, by the header it sends only to someone
        // signed out, and failing both by asking once more who is signed in.
        const word = isThing(got.data) && typeof got.data.status === "string" ? got.data.status : "";
        if (first || got.challenged || word === LISTS.refusals[0]) way.stop(NOT_SIGNED_IN);
        if (word !== LISTS.refusals[1] && !stillIn) {
          const again = await way.ask("/api/v1/users/self", { accept: CANVAS_ACCEPT });
          if (again.failed) way.stop(NO_ANSWER);
          if (again.status !== 200) way.stop(NOT_SIGNED_IN, got.entry.address);
          stillIn = true;
        }
        got.entry.note = NOTES.refused;
      }
      return got;
    }

    // The site has to answer as Canvas does before anything more is asked of it, and before the name of a single
    // field is written down: an address that begins with "canvas", or the user's word, is not enough to go on.
    const me = await ask("/api/v1/users/self", true);
    const ours = me.status === 200 && isThing(me.data) && "id" in me.data && count(CANVAS_SELF, (name) => name in me.data) >= 2;
    if (!ours) way.stop(NOT_AS_EXPECTED);
    out.self = { fields: fields([me.data]) };

    const ctx = { parse: options.parse, origin: way.origin };
    const usable = (got) => things(got.data).filter((course) => course.access_restricted_by_date !== true && CANVAS_ID.test(String(course.id)));
    const current = await ask(coursesAsked("active"));
    out.courses = section(current, (list) => courseShapes(list, ctx));
    const inTab = (TAB_COURSE.exec(pathOf(options.document)) || [])[1] || "";
    const pool = usable(current).map((course) => ({ course, id: String(course.id), from: FROM.current }));
    // Canvas counts a course as current by its dates. Between two terms that list is empty, or holds only shells
    // with no dates (an orientation, an advising page), and a check of those alone would learn nothing about real
    // course work. So when fewer than two current courses have dates, or the course the tab is on is not among the
    // current ones, the finished courses are asked for as well, once.
    if (count(pool, (one) => dated(one.course)) < COURSES_READ || (inTab && !pool.some((one) => one.id === inTab))) {
      const past = await ask(coursesAsked("completed"));
      out.finished = section(past, (list) => courseShapes(list, ctx));
      usable(past).forEach((course) => {
        if (!pool.some((one) => one.id === String(course.id))) pool.push({ course, id: String(course.id), from: FROM.finished });
      });
    }
    // Which two are looked into. First the course the tab is on, then current courses with dates. After those, a
    // finished course, the one that ended last, and then a current one without dates: a course without dates may be a
    // shell, or may be real at a school that sets no dates, while a finished one was real. So with no dated current
    // course at all, one of each is looked into.
    const rest = pool.filter((one) => one.id !== inTab);
    const bare = rest.filter((one) => one.from === FROM.current && !dated(one.course));
    const past = rest.filter((one) => one.from === FROM.finished).sort((a, b) => ended(b.course) - ended(a.course));
    const order = pool.filter((one) => one.id === inTab).concat(rest.filter((one) => one.from === FROM.current && dated(one.course)));
    for (let at = 0; at < Math.max(past.length, bare.length); at += 1) order.push(...[past[at], bare[at]].filter(Boolean));
    const chosen = order.slice(0, COURSES_READ);
    out.looked_into = chosen.length;

    const READS = [
      ["assignment_groups", "/assignment_groups?include[]=assignments&include[]=submission&per_page=50", groupShapes],
      ["grading_standards", "/grading_standards", listShapes],
      ["modules", "/modules?include[]=items&per_page=50", moduleShapes],
      ["tabs", "/tabs", tabShapes],
      ["pages", "/pages?include[]=body&per_page=50", pageShapes],
      ["files", "/files?per_page=50", fileShapes],
      ["quizzes", "/quizzes?per_page=50", listShapes],
    ];
    out.course = [];
    for (const { course, id, from } of chosen) {
      const one = { chosen: { from, the_tabs: id === inTab, dated: dated(course) }, about: aboutCourse(course) };
      out.course.push(one);
      const own = { parse: options.parse, origin: way.origin, tools: new Map() };
      for (const [name, tail, shape] of READS) {
        one[name] = section(await ask(`/api/v1/courses/${id}${tail}`), (list) => shape(list, own));
      }
    }

    const day = (offset) => new Date(new Date(options.today).getTime() + offset * 86400000).toISOString().slice(0, 10);
    if (chosen.length) {
      // One question for both courses: each announcement says which course it is for.
      const codes = chosen.map((one) => `context_codes[]=course_${one.id}`).join("&");
      const got = await ask(`/api/v1/announcements?${codes}&start_date=${day(-120)}&end_date=${day(1)}&per_page=50`);
      chosen.forEach((picked, at) => {
        out.course[at].announcements = section(got, (list) => ({ count: count(list, (one) => one.context_code === `course_${picked.id}`) }));
      });
      out.announcement_fields = got.status === 200 ? fields(things(got.data)) : {};
    }

    // Four weeks back as well as ahead: between two terms the weeks ahead are empty, and what the list is made of
    // shows as well in what has just passed.
    out.planner = section(await ask(`/api/v1/planner/items?start_date=${day(-28)}&end_date=${day(28)}&per_page=50`), plannerShapes);
  }

  // ------------------------------------------------------------ Gradescope

  function courseId(href, origin) {
    let at;
    try { at = new URL(String(href || ""), origin || undefined); } catch (_) { return ""; }
    if (origin && at.origin !== origin) return "";
    const found = COURSE_PATH.exec(at.pathname);
    return found ? found[1] : "";
  }

  /** One row of a table as Noir's own reader would take it, or null for a row of headings. Nothing of its words is kept. */
  function rowShape(row) {
    const cells = Array.from(row.children || []).filter((cell) => tagOf(cell) === "th" || tagOf(cell) === "td");
    if (!cells.some((cell) => tagOf(cell) === "td")) return null;
    const head = cells[0];
    const next = cells.slice(1).find((cell) => tagOf(cell) === "td") || null; // the first plain cell after the name: where a row says how it stands
    const links = all(head, "a[href]");
    const link = links.find((one) => String(one.getAttribute("href") || "").includes("/assignments/")) || null;
    const press = all(head, "button").find((one) => hasClass(one, "js-submitAssignment")) || null; // the button a file is handed in through
    const dues = all(row, ".submissionTimeChart--dueDate");
    const inText = row.querySelector(".submissionStatus--text"), inStatus = row.querySelector(".submissionStatus");
    const href = link ? String(link.getAttribute("href") || "") : "";
    return {
      th: tagOf(head) === "th",
      named: words(link || press || head) !== "",
      link: links[0] || null,
      to_assignment: !!link,
      to_submission: links.some((one) => SUBMISSION_PATH.test(String(one.getAttribute("href") || ""))),
      press: !!press,
      button: !!head.querySelector("button"),
      times: all(row, "time[datetime]").length,
      dues: dues.length,
      stamp: dues.length ? stampKind(dues[0].getAttribute("datetime")) : "",
      late: count(dues, (one) => stampKind(one.getAttribute("datetime")) !== STAMP_KINDS[4]) > 1,
      status: statusKind(words(inText || inStatus || next)),
      found_in: inText ? "text_class" : inStatus ? "status_class" : "first_cell",
      standing: standing(words(next), href),
    };
  }

  /** A course's page as shapes: whether its list is there, what the rows of that list are like, and how many of
  them Noir's own reader would take. */
  function courseList(page) {
    const table = page.querySelector("table#" + LIST_ID);
    if (!table) {
      // With no list of that name the reader takes a row anywhere that is marked as an assignment's.
      const marked = all(page, "tr").map(rowShape).filter((row) => row && row.th && row.named && (row.dues || row.to_assignment || row.press));
      return { list: false, tables: all(page, "table").length, tables_named_like_a_list: all(page, 'table[id*="assignment"]').length, times: all(page, "time[datetime]").length,
        rows_marked_as_assignments: marked.length };
    }
    const heads = all(table, "thead th").map((cell) => words(cell).toLowerCase());
    const rows = all(table, "tr").map(rowShape).filter((row) => row);
    const where = { text_class: 0, status_class: 0, first_cell: 0 };
    rows.forEach((row) => { where[row.found_in] += 1; });
    return {
      list: true,
      columns: heads.length,
      known_columns: COLUMNS.filter(([, test]) => heads.some((text) => test.test(text))).map(([name]) => name),
      other_columns: count(heads, (text) => !COLUMNS.some(([, test]) => test.test(text))),
      rows: rows.length,
      rows_first_cell_th: count(rows, (row) => row.th),
      rows_as_read: count(rows, (row) => row.th && row.named), // the reader passes over any other row of the list
      rows_with_time: count(rows, (row) => row.times > 0),
      rows_with_due_mark: count(rows, (row) => row.dues > 0),
      rows_with_due_time: count(rows, (row) => row.dues > 0 && row.stamp !== STAMP_KINDS[4]),
      rows_with_late_due: count(rows, (row) => row.late),
      due_stamps: tally(rows.filter((row) => row.dues > 0).map((row) => row.stamp), STAMP_KINDS),
      statuses: tally(rows.map((row) => row.status), STATUS_KINDS),
      status_found_in: where,
      standing_as_read: tally(rows.filter((row) => row.th && row.named).map((row) => row.standing), STANDINGS),
      names: {
        to_a_submission: count(rows, (row) => row.to_submission),
        other_links: count(rows, (row) => !!row.link && !row.to_submission),
        buttons: count(rows, (row) => !row.link && row.button),
        buttons_as_read: count(rows, (row) => !row.link && row.press),
        plain: count(rows, (row) => !row.link && !row.button),
      },
    };
  }

  async function gradescope(way, report, options) {
    const out = (report.gradescope = {});
    const got = await way.ask("/account", { accept: "text/html" });
    if (got.status === 401) way.stop(NOT_SIGNED_IN);
    stopsOn(way, got, true);
    const page = got.kind === ANSWER_KINDS[1] ? got.page() : null;
    if (got.status !== 200 || !page) {
      out.account = { status: got.status, answered: false };
      way.stop(NOT_AS_EXPECTED);
    }

    // The page lists the courses under headings; the ones the user teaches are passed over, as Noir's own reader
    // does. A box is found the way that reader finds one (a link to a course that holds the course's short or full
    // name) or by the name the page gives its boxes, and the report says how many were found each way.
    let heading = "";
    const boxes = [], linked = [];
    all(page, "h1, h2, h3, a").forEach((node) => {
      if (tagOf(node) !== "a") {
        const said = words(node).toLowerCase();
        if (said.includes("course")) heading = said;
        return;
      }
      const id = courseId(node.getAttribute("href"), way.origin);
      if (!id) return;
      if (!linked.includes(id)) linked.push(id);
      const short = words(node.querySelector(".courseBox--shortname")) !== "", full = words(node.querySelector(".courseBox--name")) !== "";
      const byClass = hasClass(node, "courseBox");
      if (!(short || full || byClass) || boxes.some((box) => box.id === id)) return;
      const said = READER_COUNT.exec(words(node.querySelector(".courseBox--assignments")));
      boxes.push({ id, short, full, byClass, taught: heading.includes("instructor"), said: said ? Number(said[1]) : null });
    });
    const mine = boxes.filter((box) => !box.taught), taught = boxes.filter((box) => box.taught);
    const terms = all(page, ".courseList--term");
    const signed = !!page.querySelector('a[href*="logout"]') || !!page.querySelector(".courseList, #account-show") || boxes.length > 0;
    if (!signed && personCheck(got)) way.stop(PERSON);
    out.account = {
      status: got.status,
      answered: true,
      page: signed ? PAGE_KINDS[0] : PAGE_KINDS[1],
      course_boxes: mine.length,
      taught_boxes: taught.length,
      boxes_as_read: count(mine, (box) => box.short || box.full),
      boxes_by_class: count(mine, (box) => box.byClass),
      boxes_with_short_name: count(mine, (box) => box.short),
      boxes_with_full_name: count(mine, (box) => box.full),
      links_to_a_course: linked.length,
      elements_named_like_a_box: all(page, '[class*="courseBox"]').length,
      term_headings: terms.length,
      term_headings_season_year: count(terms, (term) => READER_TERM.test(words(term))),
      boxes_saying_how_many: count(mine, (box) => box.said !== null),
      boxes_saying_some: count(mine, (box) => box.said > 0),
    };

    // Which course's page is asked for: a course whose own box says it has assignments, since a new, empty one has
    // no list to look at; else the first box. Where the page has no box this check knows, the course the tab is on,
    // or the first course the page links to, so that the page the reader depends on most is still looked at.
    let id = "", by = "";
    const counted = mine.find((box) => box.said > 0);
    if (counted) [id, by] = [counted.id, CHOSEN_BY.counted];
    else if (mine.length) [id, by] = [mine[0].id, CHOSEN_BY.first];
    else if (!boxes.length) {
      const inTab = (TAB_COURSE.exec(pathOf(options.document)) || [])[1] || "";
      if (COURSE_PATH.test(`/courses/${inTab}`)) [id, by] = [inTab, CHOSEN_BY.tab];
      else if (linked.length) [id, by] = [linked[0], CHOSEN_BY.link];
    }
    if (!id) return;

    const list = await way.ask(`/courses/${id}`, { accept: "text/html" });
    if (list.status === 401) way.stop(NOT_SIGNED_IN);
    stopsOn(way, list, false);
    const course = list.kind === ANSWER_KINDS[1] ? list.page() : null;
    out.course = { chosen_by: by, status: list.status, answered: list.status === 200 && !!course };
    if (out.course.answered) Object.assign(out.course, courseList(course));
  }

  // ------------------------------------------------------------ Panopto

  const usualCaptions = (id) => `/Panopto/Pages/Transcription/GenerateSRT.ashx?id=${id}&language=0`;

  /** The lecture the tab itself is on, by its own address; "" when it is on none. */
  function tabLecture(page) {
    const where = (page && page.location) || {};
    if (!LECTURE_PAGE.test(String(where.pathname || ""))) return "";
    const id = (LECTURE_IN_TAB.exec(String(where.search || "")) || [])[1] || "";
    return GUID.test(id) ? id : "";
  }

  async function panopto(way, report, options) {
    const out = (report.panopto = {});
    const inTab = tabLecture(options.document);

    /** Ask for one lecture's captions and say what kind of thing came, and how long. Nothing of it is kept. */
    async function captions(address, by) {
      const got = await way.ask(address, { accept: "text/vtt, application/x-subrip, text/plain, */*" });
      stopsOn(way, got, false);
      return { asked: true, by, status: got.status, kind: captionKind(got.text, got.type), length: bucket(got.text.length) };
    }

    const got = await way.ask(VIEWED);
    stopsOn(way, got, true);
    const wrapped = isThing(got.data) && Array.isArray(got.data.Results);
    const lectures = things(wrapped ? got.data.Results : got.data);
    if (!(got.status === 200 && (wrapped || Array.isArray(got.data)))) {
      if (got.status !== 401 && got.status !== 403) way.stop(NOT_AS_EXPECTED);
      // Panopto's lists are made for programs that hold a pass of their own, and may refuse a browser's sign-in:
      // then a refusal says nothing about captions. The page's own way to a lecture's captions asks for no pass,
      // so with a lecture open in the tab that one question is still asked. With none open there is nothing left
      // to ask, and the check stops.
      if (!inTab) way.stop(got.status === 401 ? NOT_SIGNED_IN : REFUSED);
      got.entry.note = NOTES.refused;
      out.viewed = { status: got.status, answered: false };
      out.caption = await captions(usualCaptions(inTab), CAPTION_BY.tab);
      return;
    }
    out.viewed = { status: got.status, answered: true };
    const address = (one) => (isThing(one.Urls) ? one.Urls.CaptionDownloadUrl : "");
    Object.assign(out.viewed, {
      wrapper_fields: wrapped ? fields([got.data]) : {},
      count: lectures.length,
      first_fields: fields(lectures.slice(0, 1)),
      first_address_fields: fields(lectures.slice(0, 1).map((one) => one.Urls)),
      with_caption_address: count(lectures, (one) => filled(address(one))),
    });

    // The first lecture's folder. Its list may name captions where the list of what was watched names none.
    const first = lectures[0];
    let inside = [];
    const folder = first ? String((isThing(first.FolderDetails) && first.FolderDetails.Id) || first.FolderId || "") : "";
    if (!first) out.folder = { asked: false, why: WHY_NOT.empty };
    else if (!GUID.test(folder)) out.folder = { asked: false, why: WHY_NOT.folder };
    else {
      const listed = await way.ask(`/Panopto/api/v1/folders/${folder}/sessions`);
      stopsOn(way, listed, false);
      const list = isThing(listed.data) && Array.isArray(listed.data.Results) ? listed.data.Results : listed.data;
      out.folder = { asked: true, status: listed.status, answered: listed.status === 200 && Array.isArray(list) };
      if (out.folder.answered) {
        inside = things(list);
        Object.assign(out.folder, { count: list.length, first_address_fields: fields(inside.slice(0, 1).map((one) => one.Urls)), with_caption_address: count(inside, (one) => filled(address(one))) });
      }
    }

    // One lecture's captions: by the first address either list named, and only when it is on this very site and
    // reads like one; where neither named any, by the address Panopto's own pages use, for the first lecture or the
    // one the tab is on. An id goes into that address only when it is built as Panopto's ids are.
    const named = lectures.concat(inside).map(address).find(filled);
    if (named) {
      let at = null;
      try { at = new URL(named, way.origin || undefined); } catch (_) { at = null; }
      if (!at || at.origin !== way.origin) out.caption = { asked: false, why: WHY_NOT.elsewhere };
      else if (!CAPTION_PATH.test(at.pathname) || NOT_A_CAPTION.test(at.pathname)) out.caption = { asked: false, why: WHY_NOT.unknown };
      else out.caption = await captions(at.pathname + at.search, CAPTION_BY.named);
      return;
    }
    const own = first && GUID.test(String(first.Id)) ? String(first.Id) : "";
    if (own || inTab) out.caption = await captions(usualCaptions(own || inTab), own ? CAPTION_BY.first : CAPTION_BY.tab);
    else out.caption = { asked: false, why: WHY_NOT.none };
  }

  // ------------------------------------------------------------ one check

  const READERS = { canvas, gradescope, panopto };

  async function check(asked) {
    const page = asked.document || root.document;
    const options = {
      document: page,
      fetch: asked.fetch || ((address, init) => root.fetch(address, init)),
      parse: asked.parse || ((markup) => new root.DOMParser().parseFromString(markup, "text/html")),
      now: asked.now || (() => (root.performance ? root.performance.now() : Date.now())),
      today: asked.today === undefined ? Date.now() : asked.today,
      pause: asked.pause === undefined ? PAUSE_MS : asked.pause,
    };
    const report = { check: NAME, version: VERSION, site: OTHER_SITE, recognised_by: RECOGNISED[2], outcome: "", requests: [] };
    try {
      const found = site(page);
      if (found !== OTHER_SITE) Object.assign(report, { site: found, recognised_by: RECOGNISED[0] });
      else if (asked.as === CANVAS) Object.assign(report, { site: CANVAS, recognised_by: RECOGNISED[1] }); // the one way out: "It is Canvas, check anyway"
      if (report.site === OTHER_SITE) report.outcome = NOT_ONE;
      else if (pointsAway(page)) report.outcome = POINTS_AWAY;
      else {
        await READERS[report.site](door(options, report, MOST[report.site]), report, options);
        report.outcome = READ;
      }
    } catch (thrown) {
      if (thrown !== STOP || !report.outcome) report.outcome = UNEXPECTED; // never the error's own words: they can hold an address
    }
    return report;
  }

  let under = null; // the check under way in this tab: a second press is answered by the same one

  /** Check the page this runs in, and hand back the report. It never throws, and it asks one question at a time. */
  function run(asked) {
    if (!under) {
      under = check(asked || {}).then((report) => { under = null; return report; });
    }
    return under;
  }

  // ------------------------------------------------------------ the report in plain lines, for the popup

  const some = (n, one, many) => `${n} ${n === 1 ? one : many}`;
  const line = (mark, text) => ({ mark, text });
  const SITE_NAMES = { canvas: "Canvas", gradescope: "Gradescope", panopto: "Panopto" };
  const WITH_A_LECTURE = "Open any lecture in this tab and press Check this site again: with a lecture open, the check asks for its captions the way the page itself does.";

  function stoppedLines(report) {
    const name = SITE_NAMES[report.site] || "this site";
    if (report.outcome === NOT_ONE) return [line("no", "This doesn't look like Canvas, Gradescope or Panopto, so nothing was read.")];
    if (report.outcome === POINTS_AWAY) return [line("no", "This page sends its addresses to another site, so nothing was read.")];
    if (report.outcome === NOT_SIGNED_IN) {
      const last = report.requests[report.requests.length - 1];
      // Panopto answers a browser's sign-in with "not signed in" when it wants a pass of its own. So unless it sent
      // a sign-in page, that answer is itself something the check was after.
      if (report.site === PANOPTO && !(last && last.note === NOTES.sign_in)) {
        return [line("no", "Panopto answered as if you weren't signed in."),
          line("", "If you aren't, sign in the way you always do and press Check this site again. If you are, save the report: that is worth knowing. " + WITH_A_LECTURE)];
      }
      return [line("no", `You're not signed in to ${name} in this browser.`), line("", "Sign in the way you always do, then press Check this site again.")];
    }
    if (report.outcome === REFUSED) return [line("no", `${name} said this sign-in may not see its list of the lectures you've watched. Save the report: that is worth knowing.`), line("", WITH_A_LECTURE)];
    if (report.outcome === NO_ANSWER) return [line("no", `${name} didn't answer, or sent the question on to another site. Nothing more was asked.`)];
    if (report.outcome === SLOW_DOWN) return [line("no", `${name} asked for fewer questions, so the check stopped there.`)];
    if (report.outcome === PERSON) return [line("no", `${name} asked to prove you're a person. The check stopped and did not try to get past that.`)];
    if (report.outcome === NOT_AS_EXPECTED) return [line("no", `This site didn't answer the way ${name} does, so the check stopped.`)];
    if (report.outcome === UNEXPECTED) return [line("no", "Something went wrong in the check itself. The report says how far it got.")];
    return [];
  }

  function canvasLines(found) {
    const out = [];
    if (found.self) out.push(line("yes", "You are signed in, and Canvas answered."));
    const current = found.courses, past = found.finished;
    if (current && current.answered) {
      // Between two terms the finished courses were asked for as well: what came with the courses is said of both lists together.
      const lists = [current, past].filter((list) => list && list.answered);
      const sum = (pick) => lists.reduce((total, list) => total + pick(list), 0);
      const n = sum((list) => list.count - list.closed_by_date);
      out.push(line(n ? "yes" : "no", lists.length > 1 ? `Courses: ${current.count} current and ${past.count} finished found.` : `Courses: ${current.count} found.`));
      if (n) {
        const texts = sum((list) => list.syllabus.with_text), scores = sum((list) => list.scores.value), places = sum((list) => list.scores.field);
        out.push(line(texts ? "yes" : "no", `Syllabus: text came for ${texts} of ${n}.`));
        out.push(scores ? line("yes", `Where you stand: a score came for ${scores} of ${n}. The report doesn't hold it.`)
          : line("no", places ? "Where you stand: the place for a score is there, but it came empty." : "Where you stand: no score came."));
        out.push(line("", `Grading: ${sum((list) => list.weighted_groups)} of ${n} weigh their parts, ${sum((list) => list.grading_standard_set)} of ${n} have a grading scale set, `
          + `and the letter cut-offs came for ${sum((list) => list.grading_scheme.with_rows)} of ${n}.`));
      }
    } else if (current) out.push(line("no", "Courses: the list did not come."));
    const PARTS = [["modules", "module", "modules"], ["tabs", "menu entry", "menu entries"], ["pages", "page", "pages"], ["files", "file", "files"], ["quizzes", "quiz", "quizzes"],
      ["announcements", "announcement", "announcements"], ["grading_standards", "grading scale", "grading scales"]];
    const looked = found.course || [];
    looked.forEach((one, at) => {
      const tags = [];
      if (one.chosen && one.chosen.from === FROM.finished) tags.push("a finished one");
      if (one.chosen && one.chosen.the_tabs) tags.push("the one in this tab");
      const name = `Course ${at + 1}${tags.length ? " (" + tags.join(", ") + ")" : ""}`;
      const work = one.assignment_groups;
      if (work && work.answered) {
        out.push(line("yes", `${name}: ${some(work.assignments, "assignment", "assignments")} in ${some(work.groups, "group", "groups")}. `
          + `Instructions came for ${work.instructions.with_text}, and ${work.outside_tools.count} ${work.outside_tools.count === 1 ? "is" : "are"} done on another site.`));
      } else if (work) out.push(line("no", `${name}: the assignments did not come.`));
      const came = PARTS.filter(([key]) => one[key] && one[key].answered).map(([key, single, many]) => some(one[key].count, single, many));
      const missing = PARTS.filter(([key]) => one[key] && !one[key].answered).map(([, , many]) => many);
      if (came.length || missing.length) {
        out.push(line(missing.length ? "no" : "yes", `Course ${at + 1}: ${came.length ? "also " + came.join(", ") + "." : "nothing else came."}${missing.length ? " Did not come: " + missing.join(", ") + "." : ""}`));
      }
    });
    // Ticks beside two empty courses would read as a check that went well, when it learned nothing of real course work.
    if (found.looked_into === 0) out.push(line("no", "No course is open to look into, so nothing about assignments could be read. If you can open one of your courses, do, and press Check again there."));
    else if (looked.length && looked.every((one) => one.assignment_groups && one.assignment_groups.answered && one.assignment_groups.assignments === 0)) {
      out.push(line("no", `${looked.length === 1 ? "The course looked into has" : "Neither course looked into has"} any work in it. Open a course that has, in this tab, and press Check again.`));
    }
    if (found.planner) out.push(found.planner.answered ? line("yes", `Four weeks back and four ahead: ${some(found.planner.count, "thing", "things")} listed.`) : line("no", "Four weeks back and four ahead: the list did not come."));
    return out;
  }

  function gradescopeLines(found) {
    const out = [];
    const account = found.account;
    if (account && account.answered) {
      out.push(line(account.page === PAGE_KINDS[0] ? "yes" : "no", account.page === PAGE_KINDS[0] ? "You are signed in, and Gradescope's page of courses came." : "A page came, but not one this check knows."));
      out.push(line(account.course_boxes ? "yes" : "no", `Courses: ${account.course_boxes} found under ${some(account.term_headings, "term heading", "term headings")}. `
        + `${account.boxes_saying_how_many} say how many assignments they have.`));
      if (account.course_boxes && account.boxes_as_read < account.course_boxes) out.push(line("no", `Noir's own reader would find ${account.boxes_as_read} of those ${account.course_boxes}.`));
      else if (!account.course_boxes && !account.taught_boxes && account.links_to_a_course) {
        out.push(line("no", `The page links to ${some(account.links_to_a_course, "course", "courses")}, but not built the way this check looks for them.`));
      }
    }
    const course = found.course;
    if (course && course.answered && course.list) {
      out.push(line("yes", `The course looked into: its list of assignments is there, with ${some(course.rows, "row", "rows")} and ${some(course.columns, "column", "columns")}.`));
      out.push(line(course.rows && course.rows_as_read === course.rows ? "yes" : "no", `Rows built the way Noir's own reader takes them: ${course.rows_as_read} of ${course.rows}.`));
      out.push(line(course.rows_with_due_time ? "yes" : "no", `Due times a program can read: on ${course.rows_with_due_time} of ${course.rows}.`));
      const stands = STATUS_KINDS.filter((kind) => course.statuses[kind]).map((kind) => `${course.statuses[kind]} ${kind}`);
      out.push(line("", `Where each one stands: ${stands.join(", ") || "nothing said"}.`));
      out.push(line("", `${some(course.names.to_a_submission, "name leads", "names lead")} to what you handed in.`));
    } else if (course && course.answered) {
      out.push(line("no", `The course looked into: its page came, but the list of assignments was not found on it. ${some(course.rows_marked_as_assignments, "row is", "rows are")} marked as an assignment's.`));
    } else if (course) out.push(line("no", "The course looked into: its page did not come."));
    return out;
  }

  function panoptoLines(found) {
    const out = [];
    const viewed = found.viewed, folder = found.folder, caption = found.caption;
    if (viewed && viewed.answered) {
      out.push(line("yes", `Lectures you've watched: ${viewed.count} listed.`));
      const more = folder && folder.answered ? `, and with ${folder.with_caption_address} of ${folder.count} in the first lecture's folder` : "";
      out.push(line(viewed.with_caption_address || (folder && folder.with_caption_address) ? "yes" : "no", `Captions: an address for them came with ${viewed.with_caption_address} of ${viewed.count} of those${more}.`));
    } else if (viewed) out.push(line("no", "Lectures you've watched: Panopto refused the list. It may want a pass of its own, which a browser's sign-in is not."));
    if (folder && folder.asked && !folder.answered) out.push(line("no", "The first lecture's folder: its list did not come."));
    else if (folder && !folder.asked && viewed && viewed.count) out.push(line("no", "The first lecture's folder: not asked, since no folder came with the lecture."));
    if (caption && caption.asked) {
      const which = caption.by === CAPTION_BY.tab ? "This lecture's captions" : "The first lecture's captions";
      const good = caption.status === 200 && (caption.kind === "srt" || caption.kind === "vtt");
      out.push(line(good ? "yes" : "no", good ? `${which}: they came as a captions file. Nothing of them was kept.`
        : `${which}: what came was ${caption.kind === "a web page" ? "a web page" : "not a captions file"}. Nothing of it was kept.`));
    } else if (caption) out.push(line("no", `Captions: not asked for (${caption.why}).`));
    return out;
  }

  /** The report as about a dozen plain lines: what answered and what did not. Counts and this file's own words only. */
  function lines(report) {
    const out = stoppedLines(report);
    if (report.site === CANVAS && report.canvas) out.push(...canvasLines(report.canvas));
    if (report.site === GRADESCOPE && report.gradescope) out.push(...gradescopeLines(report.gradescope));
    if (report.site === PANOPTO && report.panopto) out.push(...panoptoLines(report.panopto));
    const asked = report.requests.length;
    if (asked) {
      const answered = count(report.requests, (one) => one.status === 200);
      out.push(line("", `${some(asked, "question", "questions")} asked, one at a time. ${answered} answered.`));
    }
    const back = report.background;
    if (back) {
      out.push(!back.allowed ? line("", "Reading in the background: you said no, so nothing was asked.")
        : back.worked ? line("yes", "Reading in the background: it worked.")
        : line("no", back.status === 401 ? "Reading in the background: it did not work. Canvas answered as if you weren't signed in."
          : "Reading in the background: it did not work."));
    }
    return out;
  }

  /** The name the report is saved under. An answer about reading in the background that was collected by itself,
  after the little window had closed, is a small file of its own. */
  function fileName(report) {
    if (report && report.part === PARTS.background) return `noir-check-${PARTS.background}.json`;
    return `noir-check-${SITE_NAMES[report && report.site] ? report.site : "site"}.json`;
  }

  // Every word a report's values may be, besides counts and the patterns of addresses. A test holds every report to it.
  const VOCABULARY = [NAME, CANVAS, GRADESCOPE, PANOPTO, OTHER_SITE].concat(RECOGNISED, OUTCOMES, BUCKETS, ANSWER_KINDS, Object.values(NOTES), PAGE_KINDS, Object.values(WHY_NOT), COLUMN_NAMES,
    CAPTION_KINDS, LISTS.tab_ids, LISTS.roles, Object.values(FROM), Object.values(SCORE_WORDS), Object.values(CHOSEN_BY), Object.values(CAPTION_BY), Object.values(PARTS));

  root.noirCheck = {
    version: VERSION, name: NAME, run, site, lines, fileName,
    bucket, lengths, fields, tally, pattern, toolKind, fileKind, statusKind, standing, stampKind, captionKind, linkShapes,
    shapes: { courses: courseShapes, about: aboutCourse, groups: groupShapes, modules: moduleShapes, tabs: tabShapes, files: fileShapes, pages: pageShapes, planner: plannerShapes, courseList },
    FIELD, OTHER, BUCKETS, LISTS, FILE_KINDS, ATTEMPTS, STATUS_KINDS, STANDINGS, STAMP_KINDS, CAPTION_KINDS, SITE_HOSTS, TOOL_HOSTS, TOOL_WORDS, TOOL_KINDS, PATH_WORDS, OUTCOMES, VOCABULARY, MOST,
    COURSES_READ,
  };
})(typeof globalThis !== "undefined" ? globalThis : this);
