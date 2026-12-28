"""An old quarter on the Assignments page, each line of the fix broken on purpose, one at a time: a fault no test notices has no test.

    python evals/school/past-quarter/planted_faults.py [log] [again=LOG]      # from the repository's top; prints what was caught

It runs as evals/school/review-dec-26/planted_faults.py does: in copies in a temporary folder, never in the repository itself."""
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("review", HERE.parent / "review-dec-26" / "planted_faults.py")
review = importlib.util.module_from_spec(spec)
spec.loader.exec_module(review)
faults, tests = review.faults, review.tests
C, W = "concierge/connections/", "concierge/ui/workspace/web/"
PAGE, NAMES = tests("workspace_reader", "break_and_ignore"), tests("terms")
faults.TESTS = {C + "shape.py": NAMES, C + "canvas_whole.py": NAMES, C + "canvas.py": NAMES, W + "coursework.js": PAGE + tests("workspace_sites"), W + "sites.js": PAGE + tests("workspace_sites"), W + "noir.css": tests("workspace_reader")}

FAULTS = [
    # a course's own name
    (C + "shape.py", 'STAMPED.sub("", name).strip() or name.strip()', "name.strip()"),
    (C + "shape.py", 'STAMPED.sub("", name).strip() or name.strip()', 'STAMPED.sub("", name).strip()'),
    (C + "shape.py", 'STAMPED.sub("", name).strip() or name.strip()', 'STAMPED.sub("", name) or name'),
    (C + "shape.py", "archived\\s*(?::|[-\\u2013\\u2014]\\s))", "archived\\s*(?::|[-\\u2013\\u2014]))"),
    (C + "shape.py", "archived\\s*(?::|[-\\u2013\\u2014]\\s))", "archived\\s*(?::|[-\\u2013\\u2014]\\s)?)"),
    (C + "shape.py", "\\s*)+|(?:\\s*(?:", "\\s*)|(?:\\s*(?:"),
    (C + "shape.py", "|(?:\\s*(?:\\[\\s*archived\\s*\\]|\\(\\s*archived\\s*\\)))+\\s*$", ""),
    (C + "shape.py", '\\(\\s*archived\\s*\\)))+\\s*$", re.IGNORECASE)', '\\(\\s*archived\\s*\\)))+\\s*$")'),
    (C + "canvas_whole.py", 'own_name(_text(course.get("code"), MAX_COURSE))', '_text(course.get("code"), MAX_COURSE)'),
    (C + "canvas_whole.py", 'own_name(_text(course.get("name"), 200))', '_text(course.get("name"), 200)'),
    (C + "canvas_whole.py", 'own_name(_text(course.get("name"), MAX_TITLE))', '_text(course.get("name"), MAX_TITLE)'),
    (C + "canvas.py", 'own_name(str(row.get("course_code") or row.get("name") or ""))', 'str(row.get("course_code") or row.get("name") or "")'),
    # the list
    (W + "coursework.js", 'const last = Boolean(quarter && stand) && places().standWord(stand) === "final";', "const last = false;"),
    (W + "coursework.js", 'const last = Boolean(quarter && stand) && places().standWord(stand) === "final";', "const last = Boolean(quarter);"),
    (W + "coursework.js", 'const last = Boolean(quarter && stand) && places().standWord(stand) === "final";', 'const last = Boolean(stand) && places().standWord(stand) === "final";'),
    (W + "coursework.js", 'places().standWord(stand) && !last ?', "places().standWord(stand) ?"),
    (W + "coursework.js", 'last ? "Final grade" : ', ""),
    (W + "coursework.js", "const chips = quarter && !all.length ? null : ", "const chips = "),
    (W + "coursework.js", "const chips = quarter && !all.length ? null : ", "const chips = quarter ? null : "),
    (W + "coursework.js", 'el("div", "cw-list", termChoice(told), chips,', 'el("div", "cw-list", chips, termChoice(told),'),
    (W + "coursework.js", '    if (quarter && !all.length) filter = "all";', "   "),
    (W + "coursework.js", '    if (quarter && !all.length) filter = "all";', '    if (quarter) filter = "all";'),
    # the rest of the page
    (W + "coursework.js", '    if (old) return el(', "    if (false) return el("),
    (W + "coursework.js", "const old = quarter && !things(told).length ?", "const old = quarter ?"),
    (W + "coursework.js", "page || rows.length || read.past ? null", "page || rows.length ? null"),
    (W + "coursework.js", "sites().uses(read, Boolean(read.past || read.over || quarter))", "sites().uses(read)"),
    (W + "sites.js", "mine.length || more.length || over ? null", "mine.length || more.length ? null"),
    (W + "sites.js", "mine.length || more.length || over ? null", "true ? null"),
    # how wide the list may be
    (W + "noir.css", ".cw-list { grid-template-columns: minmax(0, 1fr);", ".cw-list {"),
    (W + "noir.css", ".cw-course-body { display: grid; grid-template-columns: minmax(0, 1fr);", ".cw-course-body { display: grid;"),
    (W + "noir.css", "overflow-wrap: anywhere; -webkit-box-orient: vertical; -webkit-line-clamp: 2;", "white-space: nowrap;"),
]

if __name__ == "__main__":
    faults.FAULTS = [(review.label(at, file, now), file, now, was) for at, (file, now, was) in enumerate(FAULTS, 1)]
    again = next((one[len("again="):] for one in sys.argv[1:] if one.startswith("again=")), "")  # only those an earlier play's log says were missed
    if again:
        sys.argv = [one for one in sys.argv if not one.startswith("again=")]
        missed = {int(found) for found in review.re.findall(r"(?m)^MISSED\s+(\d{3}) ", Path(again).read_text(encoding="utf-8"))}
        faults.FAULTS = [one for at, one in enumerate(faults.FAULTS, 1) if at in missed]
        faults.TESTS = {name: these for name, these in faults.TESTS.items() if name in {one[1] for one in faults.FAULTS}}
    faults.WORKERS = 12
    faults.main()
