"""Audit the readers' own arithmetic in the finished sets, so the labels can be trusted as truth.

- A calculation label written "left = right" is consistent when its left side gives its `value`,
  and `holds` says whether that is the stated right side. One that does not parse is counted.
- A date label with an offset ("+14 days") is consistent when its base plus the offset is its
  `value`, and `holds` says whether that is what was stated. The base's year is used for `value`
  when `value` names none.
- A weekday label is consistent when it names the base date's real weekday as `value`, and `holds`
  says whether that is the weekday stated.
- A count of days has only one date on the label, so it is not audited; how many there are is said.

Nothing is changed; the counts are printed, and an inconsistent label is named.

    python evals/reliability/truth/scripts/audit.py
"""
import datetime
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TRUTH = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from compare import WEEKDAYS, amount, day_of, load  # noqa: E402

OPERATORS = {"x": "*", "×": "*", "÷": "/", "−": "-"}


def worked(expression):
    """What a written expression comes to, or None when it is not plain arithmetic."""
    plain = re.sub(r"[$,]", "", expression)
    for written, operator in OPERATORS.items():
        plain = plain.replace(written, operator)
    if not re.fullmatch(r"[\d\s.+\-*/()]+", plain) or not re.search(r"\d", plain):
        return None
    try:
        return eval(plain, {"__builtins__": {}}, {})  # only digits, spaces and + - * / ( ) reach here
    except (SyntaxError, ZeroDivisionError):
        return None


def close(one, other):
    return one is not None and other is not None and abs(one - other) <= 0.005 * max(abs(one), abs(other), 1)


def calculations(rows):
    count = {"labels": 0, "consistent": 0, "not parsed": 0, "inconsistent": []}
    for row in rows:
        for label in row["calculations"]:
            count["labels"] += 1
            left, _, right = str(label.get("expression", "")).rpartition("=")
            given = worked(left) if left else worked(right)
            stated = amount(right) if left else None
            if given is None:
                count["not parsed"] += 1
                continue
            value_right = close(given, amount(label.get("value")))
            holds_right = stated is None or label.get("holds") is close(given, stated)
            if value_right and holds_right:
                count["consistent"] += 1
            else:
                count["inconsistent"].append((row["id"], label.get("expression")))
    return count


def as_day(text, year):
    found = re.search(r"\d{4}-\d{2}-\d{2}", str(text or ""))
    if found:
        return datetime.date.fromisoformat(found.group())
    month_day = day_of(text)
    if month_day is None:
        return None
    named = re.search(r"\b(20\d{2})\b", str(text))
    return datetime.date(int(named.group(1)) if named else year, *month_day)


def dates(rows):
    count = {"offsets": 0, "offsets with a base": 0, "offsets consistent": 0, "weekdays": 0, "weekdays consistent": 0,
             "counts, not audited": 0, "inconsistent": []}
    for row in rows:
        for label in row["dates"]:
            offset = str(label.get("offset") or "").lower()
            base = as_day(label.get("base"), 2027)
            if "weekday" in offset:
                count["weekdays"] += 1
                named = [day for day in WEEKDAYS if day in str(label.get("value", "")).lower()]
                stated = [day for day in WEEKDAYS if day in str(label.get("stated", "")).lower()]
                real = WEEKDAYS[base.weekday()] if base else None
                if named and named[0] == real and (not stated or label.get("holds") is (stated[0] == real)):
                    count["weekdays consistent"] += 1
                else:
                    count["inconsistent"].append((row["id"], label.get("quote", "")[:60]))
            elif offset.startswith("count"):
                count["counts, not audited"] += 1
            else:
                count["offsets"] += 1
                days = re.fullmatch(r"([+-]?\d+)\s*days?", offset.replace(" ", " ").strip())
                if not base or not days:
                    continue
                count["offsets with a base"] += 1
                right = base + datetime.timedelta(days=int(days.group(1)))
                value = as_day(label.get("value"), base.year)
                stated = as_day(label.get("stated"), base.year)
                if value == right and (stated is None or label.get("holds") is (stated == right)):
                    count["offsets consistent"] += 1
                else:
                    count["inconsistent"].append((row["id"], label.get("quote", "")[:60]))
    return count


def main():
    sums = calculations(load(os.path.join(TRUTH, "sums.json"))["items"])
    days = dates(load(os.path.join(TRUTH, "dates.json"))["items"])
    print(json.dumps({"calculations": sums, "dates": days}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
