"""How far off are the explicit date pairs that don't match (b2)? A pair one day off may be a
counting convention ("within 30 days" read as inclusive), not an error the reader would mark.
Usage: python b_offbyone.py"""
from collections import Counter
from b_common import distinct, body, year_of
from b_check_dates import explicit
miss = Counter()
for cases in (["trip"], ["repair"], ["bills"], ["chairs"], ["project"]):
    for it in distinct(cases):
        for line, d1, d2, k, gap in explicit(body(it), year_of(it))[1]:
            miss["one day off" if abs(gap - k) == 1 else "more"] += 1
print(dict(miss))
