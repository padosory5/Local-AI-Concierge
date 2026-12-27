"""Faults planted one at a time in the code that checks Gradescope for the user, each of which the tests must
catch (21 December 2026).

The repository's code and tests are copied to a temporary folder, and the faults are planted in the copy: the
working files are never touched. For each fault the tests of the connections and the window's pages are run in
the copy, and the file is put back as it was. A fault no test fails on is a gap. Run from the repository's root:

    python evals/school/gradescope-check/planted_faults.py            # every fault
    python evals/school/gradescope-check/planted_faults.py tracker    # only the ones whose name holds a word
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
GS, CN, B = "concierge/connections/gradescope.py", "concierge/connections/__init__.py", "concierge/ui/workspace/__init__.py"
CJ, DJ = "concierge/ui/workspace/web/connections.js", "concierge/ui/workspace/web/due.js"
# The new tests first: most faults fail there in a second or two.
TESTS = ["tests/test_gradescope_check.py", "tests/test_workspace_gradescope.py", "tests/test_due_together.py", "tests/test_connections.py", "tests/test_workspace_due.py",
         "tests/test_panopto.py", "tests/test_workspace_panopto.py", "tests/test_workspace.py"]
FAULTS = [
    # Which Gradescope, and where the sign-in may go
    ("any site can be signed in to", GS, '    if name != LOOPBACK and not any(name == site or name.endswith(f".{site}") for site in SITES):\n        raise ConnectionProblem(NOT_AN_ADDRESS)\n', ""),
    ("a look-alike host is taken for Gradescope", GS, 'any(name == site or name.endswith(f".{site}") for site in SITES)', "any(site in name for site in SITES)"),
    ("plain http is taken", GS, '    if parts.scheme != "https" and name != LOOPBACK:\n        raise ConnectionProblem(NOT_SECURE)\n', ""),
    ("an address with a user name in it is taken", GS, 'if not name or not HOST.fullmatch(name) or parts.username or parts.password or parts.scheme not in ("http", "https"):', 'if not name or not HOST.fullmatch(name) or parts.scheme not in ("http", "https"):'),
    ("an address is Gradescope's when it only starts like it", GS, 'return url.lower() == base.lower() or url[:len(base) + 1].lower() == f"{base}/".lower()', "return url.lower().startswith(base.lower())"),
    ("no page counts as a sign-in page", GS, 'return any(path == one or path.startswith(f"{one}/") for one in SIGN_IN_PATHS)', "return False"),
    ('a cookie that is no part of the sign-in is kept', GS, '    return isinstance(name, str) and name in SIGN_IN_COOKIES and isinstance(value, str) and bool(COOKIE_VALUE.fullmatch(value))', '    return isinstance(name, str) and isinstance(value, str) and bool(COOKIE_VALUE.fullmatch(value))'),
    ('a cookie no header can carry is kept', GS, 'and isinstance(value, str) and bool(COOKIE_VALUE.fullmatch(value))', 'and isinstance(value, str) and bool(value)'),
    ("another site's cookie is taken", GS, 'return bool(domain) and (host == domain or (host.endswith(f".{domain}") and "." in domain))', "return bool(domain)"),
    ("a cookie for every site of an ending is taken", GS, '(host.endswith(f".{domain}") and "." in domain)', 'host.endswith(f".{domain}")'),
    ("a sign-in too large to keep is kept", GS, "    if len(text) > MAX_SESSION_CHARS:\n        raise ConnectionProblem(TOO_BIG)\n", ""),
    ("a redirect is followed by itself", GS, "allow_redirects=False", "allow_redirects=True"),
    ("the check calls itself a browser", GS, 'USER_AGENT = "NoirAgents (a student\'s own assignment check)"', 'USER_AGENT = "Mozilla/5.0 NoirAgents"'),
    ("the check doesn't say what it is", GS, '"User-Agent": USER_AGENT, "Accept": "text/html"}', '"Accept": "text/html"}'),
    # One page, asked for
    ("a sign-in Gradescope changed is not sent on", GS, "                self.jar[name], self.changed = value, True", "                self.changed = True"),
    ("a sign-in Gradescope changed is not kept", GS, "                self.jar[name], self.changed = value, True", "                self.jar[name] = value"),
    ("the sign-in is carried to another site", GS, '                if not _there(self.base, to):  # the sign-in is never carried to another site\n                    raise ConnectionProblem(MOVED.format(to=_host(to) or "an address Noir couldn\'t read"))\n', ""),
    ("a redirect to the sign-in page is followed", GS, "                if _sign_in_path(urlsplit(to).path):\n                    raise SignedOut(SIGN_IN_AGAIN)\n", ""),
    ("a 401 is not signed out", GS, "            if code == 401:\n                raise SignedOut(SIGN_IN_AGAIN)\n", ""),
    ("a 429 is not busy", GS, "            if code == 429:\n                raise ConnectionProblem(BUSY)\n", ""),
    ("a 403 is not being turned away", GS, "            if code == 403 or (code >= 500 and _asks_for_a_person(text)):", "            if code >= 500 and _asks_for_a_person(text):"),
    ("a person check with a 503 is plain trouble", GS, "            if code == 403 or (code >= 500 and _asks_for_a_person(text)):", "            if code == 403:"),
    ("a page that is gone is plain trouble", GS, "            if code == 404:\n                raise _Gone()\n", ""),
    ("redirects are followed without end", GS, "        for _ in range(HOPS + 1):", "        for _ in range(50):"),
    # Reading the pages
    ("a link to a course in a menu is a course", GS, "        if short is None and full is None:\n            continue  # a link", "        if False:\n            continue  # a link"),
    ("a course listed twice is two", GS, "        if not found or found.group(1) in seen:", "        if not found:"),
    ("courses the user teaches are read", GS, 'mine = [one for one in every if not one["staff"] and one["short"]]', 'mine = [one for one in every if one["short"]]'),
    ("every term's courses are read", GS, 'chosen = [one for one in mine if one["term"] in terms[:TERMS_READ]][:MAX_COURSES]', "chosen = mine[:MAX_COURSES]"),
    ("any number of courses is read at one check", GS, 'chosen = [one for one in mine if one["term"] in terms[:TERMS_READ]][:MAX_COURSES]', 'chosen = [one for one in mine if one["term"] in terms[:TERMS_READ]]'),
    ("the oldest terms are read first", GS, "        terms.sort(key=_term_key, reverse=True)", "        terms.sort(key=_term_key)"),
    ("a sign-in page is not told apart", GS, '        told["login"] = True', "        pass"),
    ("a moment's own zone is passed over", GS, "            when = when.replace(tzinfo=timezone(sign * timedelta(hours=int(digits[:2]), minutes=int(digits[2:]))))", "            when = when.astimezone()"),
    ("a zone behind UTC is read as ahead", GS, 'sign, digits = (-1 if zone[0] == "-" else 1), zone[1:].replace(":", "")', 'sign, digits = 1, zone[1:].replace(":", "")'),
    ("UTC is read as this computer's time", GS, '        if zone and zone.upper() in ("Z", "UTC", "GMT"):\n            when = when.replace(tzinfo=timezone.utc)', '        if zone and zone.upper() in ("Z", "UTC", "GMT"):\n            when = when.astimezone()'),
    ("a year far from now is a moment", GS, "        if abs(when.year - now.astimezone().year) > MAX_YEARS:\n            return None  # before any clock is asked: one such row (1969, 9999) stopped a whole check\n", ""),
    ("the release date is taken for the due date", GS, 'chart = node.first(lambda one: one.has("submissionTimeChart--dueDate"))', 'chart = node.first(lambda one: one.has("submissionTimeChart--releaseDate"))'),
    ("no submission is not read", GS, "    if low.startswith(NOT_SUBMITTED):\n        return NOT_HANDED_IN\n", ""),
    ("a score is not read as handed in", GS, "    if SCORE_IN.search(low) or low.startswith(SUBMITTED) or SUBMISSION_LINK.search(href):", "    if low.startswith(SUBMITTED) or SUBMISSION_LINK.search(href):"),
    ("a name that leads to a submission is not read as handed in", GS, "    if SCORE_IN.search(low) or low.startswith(SUBMITTED) or SUBMISSION_LINK.search(href):", "    if SCORE_IN.search(low) or low.startswith(SUBMITTED):"),
    ("a status nobody knows is guessed as handed in", GS, "        return HANDED_IN\n    return NOTHING\n", "        return HANDED_IN\n    return HANDED_IN\n"),
    ("a name with no due date is dropped unsaid", GS, "        if due is None:\n            left += 1\n            continue", "        if due is None:\n            continue"),
    ("a row that is no assignment's is read", GS, '        if not cells or cells[0].tag != "th":\n            odd += table  # a row of the course\'s own list that isn\'t built as an assignment\'s is: the page may have changed\n            continue\n', '        if not cells:\n            continue\n'),
    # The questions asked
    ("a sign-in page for the list of courses is plain trouble", GS, '    if found["login"]:\n        raise SignedOut(SIGN_IN_AGAIN)\n    raise TurnedAway', "    raise TurnedAway"),
    ("a person check for the list of courses is plain trouble", GS, "    raise TurnedAway(TURNED_AWAY) if _asks_for_a_person(page) else ConnectionProblem(NOT_AS_EXPECTED)", "    raise ConnectionProblem(NOT_AS_EXPECTED)"),
    ("any page of Gradescope's is a signed-in one for sure", GS, '    return "sure" if path.startswith(("/account", "/courses")) else "maybe"', '    return "sure"'),
    ("the sign-in page is worth trying", GS, '    if not _there(base, url) or _sign_in_path(path):\n        return ""', '    if not _there(base, url):\n        return ""'),
    ("another site's page is worth trying", GS, '    if not _there(base, url) or _sign_in_path(path):\n        return ""', '    if _sign_in_path(path):\n        return ""'),
    ('with none of its cookies Gradescope is asked anyway', GS, '    if not jar:\n        raise SignedOut(SIGN_IN_AGAIN)\n    session = _Session(base, jar, reach.door)', '    session = _Session(base, jar, reach.door)'),
    ("every cookie the window holds is tried and kept", GS, 'if isinstance(one, dict) and _ours(base, one.get("domain")) and _kept(one.get("name"), one.get("value"))}', 'if isinstance(one, dict) and _kept(one.get("name"), one.get("value"))}'),
    ("with no sign-in kept Gradescope is asked anyway", GS, "    if not jar:\n        raise SignedOut(SIGN_IN_AGAIN)\n    session, signed = _Session(base, jar, get), False", "    session, signed = _Session(base, jar, get), False"),
    ("two courses of one short name share their ids", GS, 'if twice[course_part(course["short"])] == 1 else', "if True else"),
    ("one course that can't be read ends the check", GS, '            except _Gone:\n                courses.append({**told, "unread": True})\n                continue', "            except _Gone:\n                raise ConnectionProblem(NOT_AS_EXPECTED) from None"),
    ("a course's page that is the sign-in page is an empty course", GS, '                if listed["login"]:\n                    raise SignedOut(SIGN_IN_AGAIN)\n', ""),
    ("a person check on a course's page is an unread course", GS, "                if _asks_for_a_person(page):\n                    raise TurnedAway(TURNED_AWAY)\n", ""),
    ("no course readable at all is a good check", GS, '        if courses and all(one.get("unread") for one in courses):\n            raise ConnectionProblem(NOT_AS_EXPECTED)\n', ""),
    ("a changed sign-in is not written back", GS, "        if session.changed and signed and reach is not None:", "        if False and reach is not None:"),
    ("Open leads nowhere", GS, "link=f\"{base}/courses/{course['id']}\"", 'link=""'),
    ("a thing doesn't say which course's page it is from", GS, 'more={"own": course["id"]})', "more=None)"),
    ("the window opens on a page behind the sign-in", GS, '"open": f"{base}/login"}', '"open": f"{base}/account"}'),
    ("the way says nothing before it opens", GS, "consent=CONSENT,", "consent=None,"),
    ("nothing is ever told as new", GS, "gives=False, news=True,", "gives=False, news=False,"),
    ("its things are not put beside the course site's", GS, "beside=True,", "beside=False,"),
    # The password store
    ("a long sign-in is kept in one entry", CN, "        if len(value) <= PART_CHARS and not self._parts(value):", "        if True:"),
    ("an old sign-in's parts are left behind", CN, "        self._forget_parts(name)\n        if len(value) <= PART_CHARS", "        if len(value) <= PART_CHARS"),
    ("half a sign-in is handed back", CN, 'return "".join(parts) if all(parts) else ""', 'return "".join(parts)'),
    ("forgetting leaves the parts", CN, "        self._forget_parts(name)\n        try:\n            keyring.delete_password(KEY_STORE, name)", "        try:\n            keyring.delete_password(KEY_STORE, name)"),
    # Agreeing, and the window
    ("nothing needs agreeing to", CN, '        if chosen.consent and (values or {}).get("agreed") is not True:', "        if False:"),
    ("anything said counts as agreeing", CN, '(values or {}).get("agreed") is not True:', 'not (values or {}).get("agreed"):'),
    ("with no window Noir waits anyway", CN, "        if handle is None:\n            with self._lock:", "        if False:\n            with self._lock:"),
    ("the wait has no end", CN, "        else:\n            timer.start()\n", "        else:\n            pass\n"),
    ("the window's address is handed to the page", CN, '        return {"ok": True, "waiting": True, "window": True, "listing": self.listing()}\n\n    def _shut', '        return {"ok": True, "waiting": True, "window": True, "open": begun["open"], "listing": self.listing()}\n\n    def _shut'),
    ("asked for again, the address is handed to the page", CN, '                    return {"ok": True, "waiting": True, "window": True, "listing": self.listing()}\n                return {"ok": True, "waiting": True, "open"', '                    return {"ok": True, "waiting": True, "window": True, "open": signing["open"], "listing": self.listing()}\n                return {"ok": True, "waiting": True, "open"'),
    ("asked for again, the window is not brought forward", CN, '                        signing["window"].show()', "                        pass"),
    ("closing the window leaves Noir waiting", CN, "            if ours:\n                self._signing.pop(key)\n        if ours:\n            if signing.get(\"timer\"):", "            if False:\n                self._signing.pop(key)\n        if ours:\n            if signing.get(\"timer\"):"),
    ("a page that may not be signed in ends the wait", CN, "                if not sure:\n                    return\n                problem = NOT_TAKEN", "                problem = NOT_TAKEN"),
    ("a sign-in Gradescope won't take is waited on for good", CN, "                if not sure:\n                    return\n                problem = NOT_TAKEN", "                if True:\n                    return\n                problem = NOT_TAKEN"),
    ("a page reached while one is tried is dropped", CN, '                again = signing.pop("again", None)\n                if again:', "                again = None\n                if again:"),
    ("the window stays open once signed in", CN, "        self._let_go(signing)\n        if stored:\n            self.check(key, asked=True)", "        if stored:\n            self.check(key, asked=True)"),
    ("nothing is read once signed in", CN, "        if stored:\n            self.check(key, asked=True)\n        self._say()", "        self._say()"),
    ('signing in again forgets what was read', CN, '                if before.get("way") == way.key:\n                    kept = {name: before[name]', '                if False:\n                    kept = {name: before[name]'),
    ("signing in over a pasted list keeps the list's own time", CN, '                if before.get("way") == way.key:\n                    kept = {name: before[name]', '                if True:\n                    kept = {name: before[name]'),
    ("when they agreed is not kept", CN, '"agreed": signing.get("agreed") or kept.get("agreed") or now}', '"agreed": ""}'),
    ("the sign-in is written in the file", CN, '"since": now, "found": done["found"], "checked": "", "error": "", "items": [], **kept,', '"since": now, "found": done["found"], "checked": "", "error": "", "items": [], "kept": done.get("secrets"), **kept,'),
    # Read on the timer
    ("a place that wants a sign-in is asked on the timer", CN, '            if not asked and (one.get("out") or one.get("stopped")):\n                return', "            if False:\n                return"),
    ("asked for, a place left alone is still not tried", CN, '            if not asked and (one.get("out") or one.get("stopped")):', '            if one.get("out") or one.get("stopped"):'),
    ("signed out is not marked", CN, "                items, problem, out = None, str(trouble), True", "                items, problem, out = None, str(trouble), False"),
    ("turned away is not marked", CN, "                items, problem, stopped = None, str(trouble), True", "                items, problem, stopped = None, str(trouble), False"),
    ("a mark is never taken off", CN, '            elif items is not None:\n                now.pop("out", None), now.pop("stopped", None)\n', ""),
    ("a course that couldn't be read loses what was read of it", CN, '                    items = items + [item for item in now.get("items", []) if item.get("own") in unread]', "                    items = items + []"),
    ("a choice for a course no longer listed stays", CN, '                    now["goes"] = {ident: told for ident, told in (now.get("goes") or {}).items() if ident in {course["id"] for course in courses}}', '                    now["goes"] = now.get("goes") or {}'),
    ("everything is new at the first read", CN, '                    stamp = moment(self._now()) if now.get("checked") else ""', "                    stamp = moment(self._now())"),
    ("what was seen before is new at every read", CN, '                        first = before[item["id"]].get("first", "") if item["id"] in before else fresh', "                        first = fresh"),
    ("a course read for the first time is all news", CN, '                        fresh = stamp if known is None or item.get("own") in known else ""', "                        fresh = stamp"),
    ("a course with nothing dated counts as never read", CN, '                    known = {course["id"] for course in now.get("courses") or [] if not course.get("unread")} | {item.get("own") for item in now.get("items", [])}', '                    known = {item.get("own") for item in now.get("items", [])}'),
    ("a pasted list is read on the timer", CN, "            if not way.due or not place.read or way.pasted:", "            if not way.due or not place.read:"),
    # Which course, and what is listed
    ("a course goes with any course another place names", CN, '            same = next((named[course_key(name)] for name in (course["name"], course["full"]) if name and course_key(name) in named), None)', "            same = next(iter(named.values()), None)"),
    ("a course's full name is not tried", CN, 'for name in (course["name"], course["full"]) if name and course_key(name) in named', 'for name in (course["name"],) if name and course_key(name) in named'),
    ("a course of its own by the user's word is matched anyway", CN, "            if chosen is not None:\n                goes[course", '            if chosen is not None and chosen["course"]:\n                goes[course'),
    ("a place is its own other place for a course", CN, '"of": of if course and of in self._state and of != place.key else ""}', '"of": of if course and of in self._state else ""}'),
    ("a course the place doesn't list can be matched", CN, '            if not one or str(ident) not in {each["id"] for each in one.get("courses") or []}:', "            if not one:"),
    ("which course is not kept", CN, "            self._spread()\n            self._write_file()\n            return {\"ok\": True, \"listing\": self.listing()}", "            self._spread()\n            return {\"ok\": True, \"listing\": self.listing()}"),
    ("a matched course's things stay under its own name", CN, '            if to and to["course"]:\n                item["course"] = to["course"]', '            if False:\n                item["course"] = to["course"]'),
    ("a thing handed in can be ticked", CN, '            if ticks and item.get("state") and item["state"] not in SETTLED:', '            if ticks and item.get("state"):'),
    ("a row both list loses the tick box", CN, '            if one.get("ticks"):\n                match["ticks"] = True', '            if False:\n                match["ticks"] = True'),
    ("a new thing is not new on the row both list", CN, '        if one.get("first"):\n            match["first"] = one["first"]', '        if False:\n            match["first"] = one["first"]'),
    ("Home is not told a place wants a sign-in", CN, '**({"out": True} if one["state"]["out"] else {}),', "**{},"),
    ("Home is not told a place stopped", CN, '**({"stopped": True} if one["state"]["stopped"] else {})}', "**{}}"),
    ("a pasted list leaves the sign-in kept", CN, "                self._end_wait(place.key)\n                self._forget_secrets(place)\n                self._held.pop(place.key, None)\n                self._state.pop(place.key)", "                self._end_wait(place.key)\n                self._held.pop(place.key, None)\n                self._state.pop(place.key)"),
    ("a paste is not said to end the check", CN, '"ends": other.label if other else ""}', '"ends": ""}'),
    # The app's side
    ("every place read again is tried as if each was asked about", CN, "                self._read(name, asked and bool(key))", "                self._read(name, True)"),
    ("pressed for, a place left alone is not tried", B, 'return self._places().check(str(key or ""), asked=bool(asked))', 'return self._places().check(str(key or ""), asked=False)'),
    ("the sign-in window is handed the app's side", B, "address, width=wide, height=tall,", "address, js_api=object(), width=wide, height=tall,"),
    ("the title stays on the first address", B, "            window.set_title(_title(name, address, url))", "            pass"),
    ("the title shows what was asked of the address", B, '    text = f"{parts.scheme}://{site}{parts.path}"', "    text = str(url)"),
    ("the window keeps the sign-in when it closes", B, "for act in (self._window.clear_cookies, self._window.destroy):", "for act in (self._window.destroy,):"),
    ("closing the window is not told", B, "    window.events.closed += on_closed\n", ""),
    ("the real window has no sign-in window to open", B, "Connections(opener=sign_in_window)", "Connections()"),
    # The page
    ("the sheet goes on without the tick", CJ, '          if (!tick.checked) { said.textContent = "Tick the box first: nothing opens until you have."; said.hidden = false; return false; }\n', ""),
    ("the yes is not sent", CJ, "[slot, node.value])), agreed: true });", "[slot, node.value])) });"),
    ("the box starts ticked", CJ, 'Object.assign(tick, { type: "checkbox", checked: false });', 'Object.assign(tick, { type: "checkbox", checked: true });'),
    ("the warning is not shown", CJ, 'el("p", "conn-weigh", icon("warn", 14), el("span", "", consent.warning)),', ""),
    ("what the way says is not shown", CJ, 'el("div", "conn-told first", ...consent.told.map(([label, text]) => fact(label, text))),', 'el("div", "conn-told first"),'),
    ("the window opening is a press", CJ, 'try { take(await (typeof place === "string" && place ? api().check_connections(true, place) : api().check_connections())); }', "try { take(await api().check_connections(true, place)); }"),
    ("Check now is not the user asking", CJ, 'const again = button("btn", reading ? "Checking…" : "Check now", () => check(one.key));', 'const again = button("btn", reading ? "Checking…" : "Check now", () => check());'),
    ("a refusal closes the sheet", CJ, 'said.hidden = false; return false; }\n          take(done.listing);\n          toast(done.waiting ?', 'said.hidden = false; }\n          take(done.listing);\n          toast(done.waiting ?'),
    ("the waiting card can't show the window", CJ, 'button("btn", "Show the sign-in window", () => signIn(one)), ', ""),
    ("a card that wants a sign-in has no way to it", CJ, 'state.out && !waits ? button("btn primary", "Sign in again", () => signIn(one)) : null,\n        paste ?', "null,\n        paste ?"),
    ("Home has no way to sign in again", CJ, '        one.out ? button("btn small", "Sign in again"', '        false ? button("btn small", "Sign in again"'),
    ("Home names Check now and has none", CJ, ': one.stopped ? button("btn small", "Check now", () => check(one.key)) : null)),', ": null)),"),
    ("stopped is not said on the card", CJ, 'state.stopped ? ["wait", "Stopped"] : ', ""),
    ("needs your sign-in is not said on the card", CJ, 'state.out ? ["wait", "Needs your sign-in"] : state.stopped', "state.stopped"),
    ("a next check is promised while it is stopped", CJ, "const next = state.checked && state.every && !state.error ? ", "const next = state.checked && state.every ? "),
    ("signing out doesn't ask", CJ, 'yes: "Sign out", danger: true })) take(await api().disconnect(one.key));', 'yes: "Sign out", danger: true }) || true) take(await api().disconnect(one.key));'),
    ("which place names the course is not sent", CJ, "const done = await api().match_course(one.key, course.id, to[0], to[1]);", 'const done = await api().match_course(one.key, course.id, to[0], "");'),
    ("a matched course still asks", CJ, "          goes ? match || own : ask);", "          ask);"),
    ("a course that couldn't be read doesn't say so", CJ, 'course.unread ? "couldn\'t be read this time" : ""', '""'),
    ("names with no due date are not counted on the card", CJ, "course.left ? `${course.left} with no due date` : \"\"", '""'),
    ("a pasted list's card hides the other way", CJ, "      ...(waits ? [] : others.flatMap(", "      ...(true ? [] : others.flatMap("),
    ("the paste sheet doesn't say what it ends", CJ, "    if (found.ends) lines.push(", "    if (false) lines.push("),
    ("New is not marked on the row", CJ, 'fresh ? el("span", "due-tag new", "New") : null,', "null,"),
    ("first seen is not said", CJ, "fresh ? `first seen ${due.seen(item.first, now)}` : \"\"", '""'),
    ("a checked thing can't be ticked", CJ, "Boolean(item.pasted || item.ticks)", "Boolean(item.pasted)"),
    ("a checked place's things don't say where they are from", CJ, "told.due.sources.filter((one) => one.pasted || one.beside)", "told.due.sources.filter((one) => one.pasted)"),
    ("the summary doesn't know the places' names", CJ, "due.summary(forHome(), now, cantTell, Object.fromEntries(told.connections.map((one) => [one.key, one.name])))", "due.summary(forHome(), now, cantTell)"),
    # What is new
    ("what is handed in is news", DJ, "if (Number.isNaN(then) || settled(item) || isEvent(item)) return false;", "if (Number.isNaN(then) || isEvent(item)) return false;"),
    ("a calendar event is news", DJ, "if (Number.isNaN(then) || settled(item) || isEvent(item)) return false;", "if (Number.isNaN(then) || settled(item)) return false;"),
    ("news is news for good", DJ, "    return then >= yesterday.getTime();", "    return true;"),
    ("yesterday's is no longer news", DJ, "    yesterday.setDate(yesterday.getDate() - 1);\n", ""),
    ("every new thing is named in the summary", DJ, "      const named = titles.slice(0, SHOWN_IN_SUMMARY);", "      const named = titles;"),
    ("first seen yesterday is said as today", DJ, 'dayStart(then) >= dayStart(now) ? "today" : "yesterday"', '"today"'),
    ("a row both list is not the other place's news", DJ, 'const from = (item.also && item.also[0]) || names[item.source] || "";', 'const from = names[item.source] || "";'),
    ("the summary doesn't lead with what is new", DJ, "    if (fresh.length) text = `${fresh.join(\" \")} ${text}`;", "    if (fresh.length) text = `${text} ${fresh.join(\" \")}`;"),
    ("no moment is said as a time", DJ, '    return Number.isNaN(then) ? "" : `', "    return `"),
    # What an independent review found (21 December): each fix, taken out again
    ("a backslash in a site's name is taken", GS, "    if not name or not HOST.fullmatch(name) or parts.username or parts.password", "    if not name or parts.username or parts.password"),
    ("a sign-in Gradescope doesn't take is tried once more with every cookie of its own", GS, "    found = _account(session)  # asked once: what Gradescope doesn't take as it is, is not tried with anything more", '    try:\n        found = _account(session)\n    except SignedOut:\n        session = _Session(base, {one.get("name"): one.get("value") for one in cookies or [] if isinstance(one, dict) and _ours(base, one.get("domain"))}, reach.door)\n        found = _account(session)'),
    ('a cookie a page sets is added to the sign-in', GS, '            if _kept(name, value) and self.jar.get(name) != value:', '            if isinstance(value, str) and value and self.jar.get(name) != value:'),
    ("a redirect to another page of Gradescope's is followed", GS, '                if (urlsplit(to).path.rstrip("/") or "/") not in (path.rstrip("/") or "/", *also):\n                    raise _Gone()', "                if False:\n                    raise _Gone()"),
    ("the same page written another way is not followed", GS, '                if (urlsplit(to).path.rstrip("/") or "/") not in (path.rstrip("/") or "/", *also):', "                if urlsplit(to).path != path:"),
    ("the list of courses is not read at the front page", GS, 'page = session.page("/account", also=("/",))', 'page = session.page("/account")'),
    ("no course listed is nothing due", GS, '        if not found["courses"]:\n            raise ConnectionProblem(NO_COURSES)', "        if False:\n            raise ConnectionProblem(NO_COURSES)"),
    ("what a sign-in page hands out is kept as the sign-in", GS, "        if session.changed and signed and reach is not None:", "        if session.changed and reach is not None:"),
    ("a forgotten sign-in is put back in the password store", CN, "                if self._held.get(place.key) is not held:\n                    return\n", ""),
    ("an asked try that fails another way takes the mark off", CN, "            elif items is not None:\n                now.pop(\"out\", None), now.pop(\"stopped\", None)", "            else:\n                now.pop(\"out\", None), now.pop(\"stopped\", None)"),
    ("shown the sign-in page it is still called stopped", CN, '                now["out"] = True\n                now.pop("stopped", None)', '                now["out"] = True'),
    ('a page with no list on it empties its course', GS, '            if not listed["rows"] and not listed["left"] and (listed["odd"] or not (said == 0 or (said is None and listed["table"]))):', '            if False:'),
    ('a course of undated names only is taken for an unread page', GS, '            if not listed["rows"] and not listed["left"] and (listed["odd"]', '            if not listed["rows"] and (listed["odd"]'),
    ("a course's own list with no row in it is called unread", GS, '(listed["odd"] or not (said == 0 or (said is None and listed["table"]))):', '(listed["odd"] or said != 0):'),
    ('a thing whose id moved is another thing', CN, '                moved = _followed([*now.get("items", []), *(aside if whole else [])], items)', '                moved = {}'),
    ("a tick does not follow a thing whose id moved", CN, '                    if old["id"] in self._marks["done"]:\n                        self._marks["done"].setdefault(ident, self._marks["done"][old["id"]])', '                    pass'),
    ("a thing whose id moved is told as new", CN, '                    before = {**{ident: old for ident, old in moved.items()}, **{item["id"]: item for item in now.get("items", [])}}', '                    before = {item["id"]: item for item in now.get("items", [])}'),
    ("a thing of another course's is taken for the same thing", CN, "        return one.get(\"own\"), _same_name(one.get(\"title\"))", "        return _same_name(one.get(\"title\"))"),
    ("a date that moved makes a thing another thing", CN, "            fits = [new for new in came if named(new) == named(old)]\n            if len(fits) == 1:\n                take(old, fits[0])", "            pass"),
    ("a second thing of a name takes the first one's place", CN, '        fits = [new for new in came if named(new) == named(old) and new["due"] == old["due"]]\n        if len(fits) == 1:\n            take(old, fits[0])', "        pass"),
    ('a pasted tick is guessed between two things', CN, '        if len(fits) == 1 and fits[0]["id"] not in same:\n            same[fits[0]["id"]] = old', '        if fits and fits[0]["id"] not in same:\n            same[fits[0]["id"]] = old'),
    ('a pasted tick follows a name to another day', CN, '        fits = [new for new in items if new["due"] == old["due"] and new.get("day") == old.get("day") and _related(', '        fits = [new for new in items if _related('),
    ("a course site's thing is followed by its name and due alone", CN, '    for old in [one for one in gone if not one.get("own") and one.get("pasted")]:', '    for old in [one for one in gone if not one.get("own")]:'),
    ("what was ticked on a pasted list is not kept aside", CN, '                    kept = {"was": aside} if aside else {}', "                    kept = {}"),
    ("what was kept aside stays once the check was read", CN, '                now.pop("was", None)\n', ""),
    ("what was kept aside goes at a first check that could not be read", CN, '            now["error"] = problem\n', '            now["error"] = problem\n            now.pop("was", None)\n'),
    ("ticks go when a pasted list takes the check's place", CN, '            old = [item for item in one["items"] if _same_course(item, {"course": course})] + checked', '            old = [item for item in one["items"] if _same_course(item, {"course": course})]'),
    ("an address that is no address stops the listing", CN, "    try:\n        return urlsplit(value).netloc or value\n    except ValueError:\n        return \"\"", "    return urlsplit(value).netloc or value"),
    ("a school's own page is called the place's own", B, '    return (OWN_PAGE if there else ON_THE_WAY if address else NOT_YET_ANYWHERE).format(', '    return (OWN_PAGE if True else ON_THE_WAY if address else NOT_YET_ANYWHERE).format('),
    ("a long site's name is cut at its end", B, '    site = parts.netloc if len(parts.netloc) <= MAX_SHOWN_HOST else f"…{parts.netloc[1 - MAX_SHOWN_HOST:]}"', "    site = parts.netloc"),
    ("the sign-in window stays when Noir's own closes", B, "        window.events.closed += bridge._connections.stop\n", ""),
    ("asked about one place, every place is read and none asked", B, 'return self._places().check(str(key or ""), asked=bool(asked))', 'return self._places().check("", asked=bool(asked))'),
    ("a wait given up on says the place is connected", CJ, " && one.state.way === was.signing.way\n        && (!was.connected || was.way !== one.state.way || was.since !== one.state.since || was.error)) toast(", ") toast("),
    ("a sign-in that came through is not said", CJ, "&& (!was.connected || was.way !== one.state.way || was.since !== one.state.since || was.error)) toast(", "&& false) toast("),
    ("the sheet doesn't say the pasted list goes", CJ, "        takes, ...fields, el(", "        ...fields, el("),
    ("Read again is asking about a place", CJ, 'const again = button("btn", reading ? "Reading…" : "Read again", () => check());', 'const again = button("btn", reading ? "Reading…" : "Read again", () => check(one.key));'),
    ("Home's Check now asks about no place", CJ, ': one.stopped ? button("btn small", "Check now", () => check(one.key)) : null)),', ': one.stopped ? button("btn small", "Check now", () => check()) : null)),'),
    # What a second review found in the first review's fixes (21 December): each fix, taken out again
    ('a kept sign-in with anything else in it is sent as it is', GS, '    return {name: value for name, value in jar.items() if _kept(name, value)} if isinstance(jar, dict) else {}', '    return {name: value for name, value in jar.items() if isinstance(name, str) and isinstance(value, str) and value} if isinstance(jar, dict) else {}'),
    ('an address no reader can take is an error of its own', GS, '    try:\n        parts = urlsplit(text if "://" in text else f"https://{text}")\n        name, port = (parts.hostname or "").lower(), parts.port', '    parts = urlsplit(text if "://" in text else f"https://{text}")\n    try:\n        name, port = (parts.hostname or "").lower(), parts.port'),
    ("a port typed for Gradescope's own is kept", GS, '        if port not in (None, 443):\n            raise ConnectionProblem(NOT_AN_ADDRESS)\n        port = None', '        pass'),
    ("any port is taken for Gradescope's own", GS, '        if port not in (None, 443):\n            raise ConnectionProblem(NOT_AN_ADDRESS)\n', ''),
    ("a course's box is not asked how many assignments it has", GS, '                      "said": int(said.group(1)) if said else None})', '                      "said": None})'),
    ('a box that says nothing is read as none', GS, '                      "said": int(said.group(1)) if said else None})', '                      "said": int(said.group(1)) if said else 0})'),
    ('a page with no list is an empty course whatever its box says', GS, '(listed["odd"] or not (said == 0 or (said is None and listed["table"]))):', '(listed["odd"]):'),
    ("rows Noir can't read are an empty course", GS, '(listed["odd"] or not (said == 0 or (said is None and listed["table"]))):', '(not (said == 0 or (said is None and listed["table"]))):'),
    ("a row outside the list counts as one Noir can't read", GS, "            odd += table  # a row of the course's own list that isn't built as an assignment's is: the page may have changed", '            odd += 1'),
    ("what a course's page hands out on the way to the sign-in is kept", GS, "    except SignedOut:\n        signed = False  # a course's page sent Noir to the sign-in: what it handed out on the way is nobody's sign-in either\n        raise\n", ''),
    ('a practice run has no sign-in to hold', GS, '    return [{"name": SIGN_IN_COOKIES[0], "value": "practice", "domain": urlsplit(address).hostname or ""}]', '    return []'),
    ('what was kept aside is used at a check that read only some courses', CN, '                whole = not any(course["unread"] for course in courses or [])', '                whole = True'),
    ('what was kept aside is dropped at a check that read only some courses', CN, '                aside = [] if whole else aside\n', '                aside = []\n'),
    ("a tick waiting for its course's page is forgotten", CN, '                self._forget_marks(key, {item["id"] for item in [*items, *aside]})', '                self._forget_marks(key, {item["id"] for item in items})'),
    ('signing in again drops what was kept aside', CN, '("items", "courses", "goes", "checked", "agreed", "was") if name in before}', '("items", "courses", "goes", "checked", "agreed") if name in before}'),
    ('what was kept aside is read as the file has it', CN, '                    one["was"] = [item for item in one["was"] if isinstance(item, dict) and _readable(item, key)] if isinstance(one["was"], list) else []', '                    pass'),
    ('a pasted thing is looked for only among what came at this read', CN, '        fits = [new for new in items if new["due"] == old["due"] and new.get("day") == old.get("day") and _related(', '        fits = [new for new in came if new["due"] == old["due"] and new.get("day") == old.get("day") and _related('),
    ("the other courses' ticks go at the first list pasted over the check", CN, '"error": "", "items": [], "lists": {}, "was": checked}', '"error": "", "items": [], "lists": {}}'),
    ("a tick waiting for its course's list is forgotten at a paste", CN, '            self._forget_marks(place.key, {item["id"] for item in [*one["items"], *aside]})', '            self._forget_marks(place.key, {item["id"] for item in one["items"]})'),
    ('a tick that found its list is still kept aside', CN, "            aside = [item for item in aside if item not in checked]  # this course's have their list now\n", ''),
    ("a tick waiting for its course's list is forgotten when another list goes", CN, '                    self._forget_marks(place.key, {item["id"] for item in [*one["items"], *aside] if isinstance(item, dict) and isinstance(item.get("id"), str)})', '                    self._forget_marks(place.key, {item["id"] for item in one["items"]})'),
    ('what is kept aside is kept as it was listed', CN, '                checked = [{**{name: value for name, value in item.items() if name not in WORKED_OUT}, "alone": alone(item)} for item in listed', '                checked = [{**item, "alone": alone(item)} for item in listed'),
    ('the title ends in now on with nothing after it', B, '    return (OWN_PAGE if there else ON_THE_WAY if address else NOT_YET_ANYWHERE).format(', '    return (OWN_PAGE if there else ON_THE_WAY).format('),
    # What a third read found in the second review's fixes (21 December 2026).
    ("every table's rows are read as the course's list", GS, '    for node in (own or tree).walk():\n        if node.tag != "tr":', '    for node in tree.walk():\n        if node.tag != "tr":'),
    ("any table is the course's own list", GS, '        if own is None and node.tag == "table" and str(node.attrs.get("id") or "") == LIST_ID:', '        if own is None and node.tag == "table":'),
    ("a nameless row outside the list counts as one Noir can't read", GS, '        if not title:\n            odd += table\n', '        if not title:\n            odd += 1\n'),
    ('any table makes a page a signed-in one', GS, '    told["signed"] = told["signed"] or table or bool(rows or left)', '    told["signed"] = told["signed"] or table or bool(rows or left) or "<table" in page'),
    ("a page with the course's list is not known for a course's page", GS, '    told["signed"] = told["signed"] or table or bool(rows or left)', '    told["signed"] = told["signed"] or bool(rows or left)'),
    ('with no list of that name any named row is an assignment', GS, '        if not table and chart is None and link is None and press is None:\n            continue', '        if False:\n            continue'),
    ('with no list of that name nothing is read', GS, '        if not table and chart is None and link is None and press is None:\n            continue', '        if not table:\n            continue'),
    ("a list with no row is an empty course though its box says it has some", GS, '(listed["odd"] or not (said == 0 or (said is None and listed["table"]))):', '(listed["odd"] or not (said == 0 or listed["table"])):'),
    ("a box that says a course has none is not believed", GS, '(listed["odd"] or not (said == 0 or (said is None and listed["table"]))):', '(listed["odd"] or not (said is None and listed["table"])):'),
    ("a box that says nothing counts as one that says none", GS, '(listed["odd"] or not (said == 0 or (said is None and listed["table"]))):', '(listed["odd"] or not (said == 0 or said is None)):'),
    ("what was kept aside is dropped when the check takes a pasted list's place again", CN, '                    aside = [dict(item) for item in [*before.get("items", []), *earlier] if item.get("id") in self._marks["done"]][:MAX_MARKS]', '                    aside = [dict(item) for item in before.get("items", []) if item.get("id") in self._marks["done"]][:MAX_MARKS]'),
    ('what was kept aside is dropped when a list is pasted over the check', CN, '                checked = (checked + [item for item in earlier if item.get("id") in self._marks["done"] and item["id"] not in {one["id"] for one in checked}])[:MAX_MARKS]', '                checked = checked[:MAX_MARKS]'),
    ('a tick is never carried to a list pasted under another name', CN, '            for gone in [item for item in aside if item not in checked and item.get("alone") is True and item["id"] in self._marks["done"]]:', '            for gone in []:'),
    ('a tick is carried by name and hour though another course had its twin', CN, '"alone": alone(item)} for item in listed', '"alone": True} for item in listed'),
    ("a tick carried under another name still waits aside", CN, '                    checked.append(gone)  # it has its thing now\n', ''),
    ("a tick is put on the first of several pasted things that answer to it", CN, '                if len(same) == 1:\n                    self._marks["done"].setdefault(same[0]["id"], self._marks["done"][gone["id"]])\n                    checked.append(gone)', '                if same:\n                    self._marks["done"].setdefault(same[0]["id"], self._marks["done"][gone["id"]])\n                    checked.append(gone)'),
    # Six of step 5's 176 faults stood on lines this build wrote again, so they no longer plant from that list.
    # Here they are on today's lines. (A seventh, a pasted list read on the timer, is above.)
    ("step 5: a labelled release is not passed over", GS, '    if "due" not in named and "release" in named and plain:', "    if False:"),
    ("step 5: what was handed in can be ticked", CJ, "(Boolean(item.pasted || item.ticks) && !due.settled(item))", "Boolean(item.pasted || item.ticks)"),
    ("step 5: a thing on another day says nothing of it", CJ, "const sub = [course, due.when(item, now), twin, copied, fresh", "const sub = [course, due.when(item, now), copied, fresh"),
    ("step 5: a pasted thing long past is listed", CN, "for item in self._listed(key, one) if _day(item) >= since]", 'for item in self._listed(key, one) if one.get("lists") or _day(item) >= since]'),
    ("step 5: what a paste replaces isn't said", CN, '"replaces": {"course": was[0], "when": was[1].get("when", ""), "count": was[1].get("count", 0)} if was else None,', '"replaces": None,'),
    ("step 5: an odd field in a kept thing is listed", CN, '        if not all(isinstance(item.get(name, ""), str) for name in ("course", "kind", "link", "of", "pasted", "ref", "own", "first")) or not isinstance(item.get("day"), bool):\n            return False\n', ""),
]

copy = Path(tempfile.mkdtemp(prefix="noir-planted-"))
for name in ("concierge", "tests"):
    shutil.copytree(ROOT / name, copy / name, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
for name in ("pyproject.toml", "pytest.ini", "conftest.py"):
    if (ROOT / name).exists():
        shutil.copy2(ROOT / name, copy / name)
env = dict(os.environ, LOCALAPPDATA=tempfile.mkdtemp(prefix="noir-planted-data-"), PYTHONIOENCODING="utf-8", PYTHONPATH=str(copy))
only = sys.argv[1:]
missed, caught, absent = [], 0, []


def run() -> bool:
    done = subprocess.run([sys.executable, "-m", "pytest", *TESTS, "-q", "-x", "-p", "no:cacheprovider"], cwd=copy, env=env, capture_output=True, text=True, encoding="utf-8", timeout=900)
    return done.returncode == 0


if not only:
    assert run(), "the tests must pass in the copy before anything is planted"
    print("the tests pass in the copy with nothing planted", flush=True)
for what, name, old, new in FAULTS:
    if only and not any(word in what for word in only):
        continue
    path = copy / name
    raw = path.read_bytes()
    text = raw.decode("utf-8")
    ending = "\r\n" if "\r\n" in text else "\n"
    old, new = old.replace("\n", ending), new.replace("\n", ending)
    if text.count(old) != 1:
        absent.append(f"{what} ({text.count(old)} places)")
        print("NOT PLANTED  " + what, flush=True)
        continue
    try:
        path.write_bytes(text.replace(old, new).encode("utf-8"))
        passed = run()
    finally:
        path.write_bytes(raw)
    if passed:
        missed.append(what)
    else:
        caught += 1
    print(("MISSED  " if passed else "caught  ") + what, flush=True)
shutil.rmtree(copy, ignore_errors=True)
print(f"\n{caught} of {len(FAULTS) if not only else caught + len(missed)} caught; missed: {missed or 'none'}; not planted: {absent or 'none'}")
