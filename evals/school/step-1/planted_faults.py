"""Faults planted one at a time in step 1's code, each of which the tests must catch (19 December 2026).

Each fault is put into the file, tests/test_connections.py and tests/test_workspace_due.py are run, and the
file is put back as it was. A fault no test fails on is a gap. The first play caught 44 of 45: a
carried-over calendar line that kept its space was missed, the test's line was changed to cut a word in two, and all 45 are
caught since. Run from the repository's root:

    python evals/school/step-1/planted_faults.py
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
C, I, W = "concierge/connections/canvas.py", "concierge/connections/__init__.py", "concierge/ui/workspace/web/"
B = "concierge/ui/workspace/__init__.py"
FAULTS = [
    ("a redirect is followed", C, "allow_redirects=False", "allow_redirects=True"),
    ("the next page is asked for where the reply says", C, """url, asked = f"{base}{there.path}{'?' + there.query if there.query else ''}", {}""", "url, asked = more.group(1), {}"),
    ("announcements are listed", C, "if kind in NOT_DUE or due is None:", "if due is None:"),
    ("work waiting to be graded counts as not handed in", C, 'if handed.get("submitted") or handed.get("needs_grading"):', 'if handed.get("submitted"):'),
    ("a zero for work never handed in counts as handed in", C, '    if handed.get("missing"):\n        return MISSING\n', ""),
    ("a link away from the school is kept", C, 'return address if address.startswith(f"{base}/") else ""', "return address"),
    ("an address without https is taken", C, "if scheme != \"https\" and name != LOOPBACK:", "if False:"),
    ("a trouble is said with the whole address", C, "raise ConnectionProblem(UNREACHED.format(host=host)) from None", "raise ConnectionProblem(UNREACHED.format(host=url)) from None"),
    ("a carried-over line keeps its space", C, "lines[-1] += line[1:]", "lines[-1] += line"),
    ("what the user put away in Canvas is listed", C, "if ticked.get(\"dismissed\") and _past(due, now) and state in (MISSING, NOT_HANDED_IN):", "if False:"),
    ("a day with no time is read as midnight", C, 'if told.get("VALUE") == "DATE" or len(value) == 8:', "if False:"),
    ("the guard before JSON is not read", C, "if not text.startswith(GUARD):", "if True:"),
    ("the feed is asked with no check that it is a calendar", C, 'if not text.lstrip("\\ufeff \\r\\n\\t").upper().startswith("BEGIN:VCALENDAR"):', "if False:"),
    ("the secret is written in the file", I, "for s in chosen.settings if s.kind != SECRET}", "for s in chosen.settings}"),
    ("a secret's slot is told to the page", I, "for setting in (way.settings if way else ()) if setting.kind != SECRET}", "for setting in (way.settings if way else ())}"),
    ("nothing is tried before it is kept", I, "checked = place.check(chosen.key, given, self._now(), self._stand_in(place))", 'checked = {"found": "", "values": given}'),
    ("disconnecting keeps the secret", I, "                self._forget_secrets(place)\n                if self._state.pop(place.key, None) is not None:", "                if self._state.pop(place.key, None) is not None:"),
    ("a failed read says nothing", I, 'now["error"] = problem', 'now["error"] = ""'),
    ("a failed read is called read", I, "            if items is not None:\n                now[\"items\"], now[\"checked\"] = items, moment(self._now())", "            now[\"checked\"] = moment(self._now())"),
    ("a practice run uses the real password store", I, "keys or (MemoryKeys() if practice else PasswordStore())", "keys or PasswordStore()"),
    ("a fault's own words are let through", I, "        except Exception:  # a fault in the reading: said plainly, and never with what the fault held, which may be the secret\n            return {\"ok\": False, \"why\": NOT_UNDERSTOOD.format(name=place.name)}\n", ""),
    ("the watching ends at the first bad turn", I, "                except Exception:\n                    pass  # one bad turn (a window that is closing) mustn't end the watching", "                except ZeroDivisionError:\n                    pass"),
    ("a missing secret is asked with anyway", I, "gone = any(not values.get(setting.slot) for setting in way.settings)", "gone = False"),
    ("an item that is no item is kept from the file", I, 'if isinstance(item, dict) and all(isinstance(item.get(name), str) for name in ("id", "title", "due", "state"))]', "]"),
    ("the window with no connections given uses the real ones", B, "self._connections = Connections(practice=True)", "self._connections = Connections()"),
    ("the page is told with no window there", B, "        if self._window is not None:\n            self._window.evaluate_js(f\"window.noir.connections.heard({json.dumps(listing)})\")", "        self._window.evaluate_js(f\"window.noir.connections.heard({json.dumps(listing)})\")"),
    ("anything past its time is overdue", W + "due.js", "if (owed(item)) out.overdue.push(item);", "if (true) out.overdue.push(item);"),
    ("what is handed in still counts as to do", W + "due.js", ".filter((item) => !settled(item) && !passed(item, now))", ".filter((item) => !passed(item, now))"),
    ("a day with no time is due at its start", W + "due.js", "return new Date(year, month - 1, day, 23, 59, 59).getTime();", "return new Date(year, month - 1, day).getTime();"),
    ("the seventh day is left out of the week", W + "due.js", "else if (day <= week.getTime()) out.week.push(item);", "else if (day < week.getTime()) out.week.push(item);"),
    ("a time loses its leading nought", W + "due.js", "return `${two(at.getHours())}:${two(at.getMinutes())}`;", "return `${at.getHours()}:${two(at.getMinutes())}`;"),
    ("the seventh day is said by its weekday alone", W + "due.js", "if (days < WEEK_DAYS) return", "if (days <= WEEK_DAYS) return"),
    ("every tag is amber", W + "due.js", 'passed(item, now) ? "need" : ""', '"need"'),
    ("tomorrow is said by its weekday", W + "due.js", "if (days === 1) return", "if (days === 100) return"),
    ("a secret is typed into a plain box", W + "connections.js", 'if (secret) { node.type = "password"; node.autocomplete = "off"; }', ""),
    ("the places are read again on every press", W + "connections.js", "if (reading || !api()) return;", "if (!api()) return;"),
    ("a window that opens does not read again", W + "connections.js", "if (told && told.due.sources.length) check();", ""),
    ("disconnecting does not wait for a yes", W + "connections.js", 'yes: "Disconnect", danger: true })) take(', 'yes: "Disconnect", danger: true }) || true) take('),
    ("a refused connection closes the form", W + "connections.js", '(done && done.why) || "That didn\'t work.";\n            return false;', '(done && done.why) || "That didn\'t work.";'),
    ("Due is drawn with nothing connected", W + "connections.js", "const sorted = () => (told && told.due.sources.length ? due.groups", "const sorted = () => (told ? due.groups"),
    ("Open goes somewhere other than the row's link", W + "connections.js", "api().open_link(item.link)", "api().open_link(item.id)"),
    ("the count is amber with nothing overdue", W + "connections.js", 'all.overdue.length ? " asking" : ""', '" asking"'),
    ("a failed read is not said on Home", W + "connections.js", "const errors = sources.filter((one) => one.error);", "const errors = [];"),
    ("the secret is kept by the page after it is handed over", W + "connections.js", "take(done.listing);\n          toast(", "take(done.listing);\n          told.typed = Object.values(inputs).map((node) => node.value);\n          toast("),
    ("the address is not filled in when changing", W + "connections.js", '!secret && one.state.way === way ? one.state.shown[setting.slot] || "" : ""', '""'),
]

env = dict(os.environ, LOCALAPPDATA=tempfile.mkdtemp(prefix="noir-planted-"), PYTHONIOENCODING="utf-8")
missed, caught, absent = [], 0, []
for what, name, old, new in FAULTS:
    path = ROOT / name
    raw = path.read_bytes()
    text = raw.decode("utf-8")
    ending = "\r\n" if "\r\n" in text else "\n"
    old, new = old.replace("\n", ending), new.replace("\n", ending)
    if text.count(old) != 1:
        absent.append(f"{what} ({text.count(old)} places)")
        continue
    try:
        path.write_bytes(text.replace(old, new).encode("utf-8"))
        done = subprocess.run([sys.executable, "-m", "pytest", "tests/test_connections.py", "tests/test_workspace_due.py", "-q", "-x", "-p", "no:cacheprovider"], cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8")
    finally:
        path.write_bytes(raw)
    if done.returncode == 0:
        missed.append(what)
    else:
        caught += 1
    print(("caught  " if done.returncode else "MISSED  ") + what, flush=True)
print(f"\n{caught} of {len(FAULTS)} caught; missed: {missed or 'none'}; not planted: {absent or 'none'}")
