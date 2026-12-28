"""Whether two places' names are one piece of work's (27 December 2026).

Played on the user's own courses, 37 pieces of work marked at one place stood apart from the course site's own rows, and 27 of
them were the same work listed twice. Two habits of real courses did it. A place that takes hand-ins gives a quarter of an hour's
grace past midnight, so its day is another day than the course site's 23:59 ("the same name on another day is another thing"). And
each place names the work its own way: "Homework 5" and "Homework 5: Sorting", "Lab 4 - report" and "Lab 4 - report Fall 26",
"Part 2 - Map" and "Project Part 2 - Map".

Code decides, from the words. A name goes with another when one is the other with something added that says no other piece of the
work: never "Lab 3" with "Lab 3 prelab", or "Essay 1" with "Essay 1 outline". That alone joins nothing: the two must be due within
a day of each other too, and each be the only one of its place that fits (`_near`, beside the other pairing rules).
"""

from __future__ import annotations

import functools
import re

from . import dated, sorts

WITHIN_HOURS = 24  # less than this apart, by the clock: the grace a place gives past midnight, and a course site's end of that same day
A_TOKEN = re.compile(r"\d+(?:\.\d+)*|[^\W\d_]+")
SPLITS = re.compile(r"\s*:\s+|\s+[-–—]\s+|\s*\(")
# A piece or a stage of the work, or another kind of it: with one of these added, the longer name is another thing's.
ANOTHER = re.compile(r"^(?:prelab|pretest|postlab|inlab|late|early|again|second|first|redo|part|section|group|individual|video|checkoff|demo|signoff|"
                     r"설명|수정|재제출)$")
SMALL = {"and", "of", "the", "a", "an", "in", "on", "to", "for", "with"}


def _tokens(name: str) -> list[str]:
    """The words of a name, a plural as its singular, numbers as they are."""
    found = []
    for word in A_TOKEN.findall(name.casefold()):
        if word[0].isdigit():
            found.append(re.sub(r"^0+(?=\d)", "", word))
        else:
            found.append(word[:-1] if len(word) > 3 and word.endswith("s") and not word.endswith("ss") else word)
    return found


def _says_another(word: str) -> bool:
    return bool(ANOTHER.match(word) or dated.A_STAGE.fullmatch(word))


def _added(short: list[str], long: list[str]) -> tuple[list[str], list[str]] | None:
    """What the longer name has beside the shorter one's words in their order: before them, and among or after them. None where they aren't in it."""
    before, after, at = [], [], 0
    for word in long:
        if at < len(short) and word == short[at]:
            at += 1
        elif at == 0:
            before.append(word)
        else:
            after.append(word)
    return (before, after) if at == len(short) else None


@functools.lru_cache(maxsize=8192)  # the same names, at every listing
def alike(one: str, other: str, course: str = "") -> bool:
    """Whether two names may be one piece of work's, its course's own name and the term's set aside."""
    first, second = sorts.bare(one, course), sorts.bare(other, course)
    mine, theirs = _tokens(first), _tokens(second)
    if not mine or not theirs:
        return False
    if mine == theirs:
        return True
    short, long = sorted((mine, theirs), key=len)
    if len(short) >= 2 and any(word[0].isdigit() for word in short):
        added = _added(short, long)
        if added is not None:
            before, after = added
            if not any(_says_another(word) for word in [*before, *after]) and not any(word in dated.FAMILIES for word in after):
                # A number added is another number of the work, but for a name that says enough by itself; and a kind of work may stand
                # before a name that does ("Project Part 2 - Map").
                known = len(short) >= 4 or not any(word[0].isdigit() for word in [*before, *after]) and (len(short) >= 3 or not any(word in dated.FAMILIES for word in before))
                if known:
                    return True
    # One heading with a number in it, and what stands after it said nearly alike ("Unit 5 HW: Optical properties", "... Optic properties").
    heads = [SPLITS.split(name, maxsplit=1) for name in (first, second)]
    if all(len(parts) == 2 for parts in heads):
        head, same_head = _tokens(heads[0][0]), _tokens(heads[1][0])
        tails = [{word[:5] for word in _tokens(parts[1]) if word not in SMALL} for parts in heads]
        if head == same_head and any(word[0].isdigit() for word in head) and min(map(len, tails)) >= 2:
            shared = tails[0] & tails[1]
            return len(shared) * 5 >= max(map(len, tails)) * 4 and not any(_says_another(word) for word in tails[0] ^ tails[1])
    return False
