"""Faults planted one at a time in the fix of 26 December 2026: Sign in again opens one window. The first two are the code as it
was when the user reported it. A fault no test catches is a gap in the tests.

    python evals/school/one-window/planted_faults.py [log]        # from the repository's top; prints what was caught

It runs the way evals/school/lectures/planted_faults.py does: in copies in a temporary folder, never in the repository itself."""
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("faults", Path(__file__).resolve().parents[1] / "lectures" / "planted_faults.py")
faults = importlib.util.module_from_spec(spec)
spec.loader.exec_module(faults)
OWN = "concierge/browser/own.py"
faults.TESTS = {OWN: ["tests/test_own_browser.py"]}
faults.FAULTS = [
    ("only the first folder is cleared, as it was", OWN, '.glob("Sessions*")', '.glob("Sessions")'),
    ("nothing but Noir's own page is closed, as it was", OWN, "            if self._mine:\n                self._only_mine()\n", "            pass\n"),
    ("the pages a site stores for itself go too", OWN, '.glob("Sessions*")', '.glob("Session*")'),
    ("every folder goes, the sign-in with them", OWN, '.glob("Sessions*")', '.glob("*")'),
    ("tabs still held are not tried again", OWN, "    for turn in range(5):\n        kept = [", "    for turn in range(1):\n        kept = ["),
    ("tabs still held are waited for without a pause", OWN, "        if turn:\n            time.sleep(0.2)", "        if False:\n            time.sleep(0.2)"),
    ("a pause where nothing is held", OWN, "        if turn:\n            time.sleep(0.2)", "        if True:\n            time.sleep(0.2)"),
    ("Noir's own page is closed as well", OWN, ' and one["targetId"] != self._mine', ""),
    ("what is no page is closed as well", OWN, 'one.get("type") == "page" and one.get("targetId") and', 'one.get("targetId") and'),
    ("a browser that no longer answers is left running", OWN, "            pass  # a browser that no longer answers is ended all the same\n        finally:\n            self._line.close()", "            return\n        self._line.close()"),
    ("a browser that no longer answers fails the reading", OWN, "        except Trouble:\n            pass  # a browser that no longer answers", "        except KeyError:\n            pass  # a browser that no longer answers"),
    ("the driven browser may be told more", OWN, '"Target.closeTarget", "Runtime.evaluate"', '"Target.closeTarget", "Page.navigate", "Runtime.evaluate"'),
]

if __name__ == "__main__":
    faults.main()
