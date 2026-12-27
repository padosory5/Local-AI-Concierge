"""The reader as built, on public course websites (26 December 2026): what it reads of each, as it would for a student who said yes to it.

    python evals/school/course-sites/whole.py            # writes whole.json: counts and standings; what was read is printed, to be judged by eye

The sites of dates.py, none of them of a course of the user's, each read once the way Noir reads one: robots.txt first, a second between two requests, the first
page and the few it lists that say when or how. No sheet of work is fetched, and no page's words are kept here."""
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dates import PAGES  # noqa: E402

from concierge.connections import websites  # noqa: E402

NOW = datetime(2026, 10, 5, 12, tzinfo=timezone.utc)
SPAN = (date(2026, 8, 15), date(2027, 1, 5))


def one(pair):
    name, link = pair
    url = websites.address(link)
    site = {"key": "x", "course": "", "host": url.split("/")[2], "root": websites._folder(url.split(url.split("/")[2], 1)[1]), "start": url}
    websites.dates, kept = (lambda *told: {"things": []}), websites.dates  # no sheet of work is fetched: only the pages that say when
    try:
        told = websites.read_site(site, [], NOW, SPAN)
    finally:
        websites.dates = kept
    return name, site, told


if __name__ == "__main__":
    real, out = websites.dates, {}
    with ThreadPoolExecutor(10) as pool:
        for name, site, told in pool.map(one, PAGES.items()):
            websites.dates = real
            read = websites.dates(told, NOW, SPAN)
            out[name] = {"state": told["state"], "pages": len(told["pages"]), "dates": len(read["things"]), "passed over": read["passed"], "another term's": read["stale"]}
            print("==", name, out[name], [page["title"][:40] for page in told["pages"]])
            for thing in read["things"]:
                print("    ", thing["due"], thing["time"] or "-", "|", thing["title"], "  <<", re.sub(r"\s+", " ", thing["line"])[:110])
    Path(__file__).with_name("whole.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
