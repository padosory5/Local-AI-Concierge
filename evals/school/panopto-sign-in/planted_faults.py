"""Faults planted one at a time in what a Panopto sign-in that goes wrong says (24 December 2026, after the user's first real one).
A fault no test catches is a gap in the tests. The harness is the lectures build's: the repository itself is never changed.

    python evals/school/panopto-sign-in/planted_faults.py [log]     # from the repository's top"""
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("harness", Path(__file__).parents[1] / "lectures" / "planted_faults.py")
harness = importlib.util.module_from_spec(spec)
spec.loader.exec_module(harness)

C, P, CARD = "concierge/connections/__init__.py", "concierge/connections/panopto.py", "concierge/ui/workspace/web/connections.js"
ENGINE, DRAWN = "tests/test_panopto.py", "tests/test_workspace_panopto.py"
harness.TESTS = {C: [ENGINE], P: [ENGINE], CARD: [DRAWN]}
harness.FAULTS = [
    # ---- never taken, and never ended, without this sign-in's own mark
    ("an answer with any mark is taken", C, 'and hmac.compare_digest(str(query.get("state") or "").encode(), signing["state"].encode()))', ")"),
    ("an answer with an old mark is taken", C, "            if ours:\n                signing[\"answered\"] = True", "            ours = ours or bool(signing and str(query.get(\"state\")) in self._given.get(key, []))\n            if ours:\n                signing[\"answered\"] = True"),
    ("an error with no mark ends the wait", C, 'bool(query.get("error"))), False', 'bool(query.get("error"))), bool(query.get("error"))'),
    # ---- pressed again
    ("pressed again is always a new sign-in", C, '            if (going.get("wait") and not going.get("failed")', '            if (False and going.get("wait") and not going.get("failed")'),
    ("pressed again with something else typed keeps the old one", C, '(going["way"], going["values"], going.get("finds")) == (way.key, begun["values"], finds)', '(going["way"], going.get("finds")) == (way.key, finds)'),
    ("pressed again keeps the note", C, '                    and going["wait"].again()):\n                going.pop("back", None)', '                    and going["wait"].again()):'),
    ("pressed again gives no more time", C, '                    and going["wait"].again()):', "                    ):"),
    ("opened again keeps the note", C, '                signing.pop("back", None)\n                return {"ok": True, "waiting": True, "open": signing["open"]', '                return {"ok": True, "waiting": True, "open": signing["open"]'),
    ("opened again gives no more time", C, '                    signing["wait"].again()\n', "                    pass\n"),
    ("the first clock goes on running", C, "                self._timer.cancel()\n            self._clock()", "                pass\n            self._clock()"),
    # ---- what each one is said to be
    ("an old tab isn't known", C, "            self._given[place.key] = [*self._given.get(place.key, []), state][-GIVEN_KEPT:]\n", ""),
    ("only the newest mark is remembered", C, "state][-GIVEN_KEPT:]", "state][-1:]"),
    ("the one that worked isn't remembered", C, '                self._took[key] = signing["state"]\n', ""),
    ("it worked is said of a place no longer connected", C, "            if not signing and state and place.key in self._state and same(", "            if not signing and state and same("),
    ("a tab that failed is said to be an old one", C, '            if signing.get("failed"):\n                return CAME_BACK_BADLY\n            if signing.get("answered") and same', '            if signing.get("answered") and same'),
    ("a second arrival isn't told Noir has it", C, '            if signing.get("answered") and same(signing["state"]):\n                return ALREADY_HAS\n', ""),
    ("a second arrival puts a note on the card", C, 'news = bool(signing) and not signing.get("answered") and signing.get("back") != back', 'news = bool(signing) and signing.get("back") != back'),
    ("an error sent back is no different from anything else", C, "            elif refused:\n", "            elif False:\n"),
    ("the note is put on nothing", C, '                signing["back"] = back\n', "                pass\n"),
    ("the window isn't told of the note", C, "        if news:\n            self._say()\n        return words", "        return words"),
    ("the window is told at every arrival", C, 'and signing.get("back") != back', "and True"),
    ("the listing leaves the note out", C, '                                  **({"back": signing["back"]} if signing.get("back") else {}),\n', ""),
    # ---- what to check
    ("sent back says nothing to check", C, "[BACK_TURNED.format(name=place.name), place.puts_right, TYPE_AGAIN]", "[BACK_TURNED.format(name=place.name), TYPE_AGAIN]"),
    ("unmatched says nothing to check", C, "[BACK_UNKNOWN, place.puts_right, TYPE_AGAIN]", "[BACK_UNKNOWN, TYPE_AGAIN]"),
    ("how to type again isn't said", C, "[BACK_TURNED.format(name=place.name), place.puts_right, TYPE_AGAIN]", "[BACK_TURNED.format(name=place.name), place.puts_right]"),
    ("turned down says nothing to check", C, 'f"{DECLINED.format(name=place.name)} {place.puts_right}".strip()', "DECLINED.format(name=place.name)"),
    ("nobody came says nothing to check", C, "*([SHOWED_AN_ERROR.format(name=place.name), place.puts_right] if place.puts_right else [])", "*[]"),
    ("the declaration doesn't say what to check", P, "puts_right=PUTS_RIGHT, ", ""),
    ("the client type to check is the wrong one", P, "Its Client type must be Server-side Web Application, and", "Its Client type must be Desktop Application, and"),
    ("a refused client doesn't name the type", P, ", and check there that its Client type is Server-side Web Application.\"", '."'),
    ("a refused code doesn't name the type", P, "\"that its Client type is Server-side Web Application.\")\nSIGN_IN_AGAIN", "\"that it is right.\")\nSIGN_IN_AGAIN"),
    ("the form doesn't say the type matters", P, " With another Client type the sign-in won't work.", ""),
    # ---- the card
    ("the card leaves the note out", CARD, '      state.back ? el("p", "part-quiet bad", state.back) : null,\n', ""),
    ("the card always has the line", CARD, 'state.back ? el("p", "part-quiet bad", state.back) : null', 'el("p", "part-quiet bad", state.back || "")'),
]

if __name__ == "__main__":
    harness.main()
