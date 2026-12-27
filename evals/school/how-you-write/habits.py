"""What plain code can read of how someone writes: from passages of theirs, and from what they changed in a draft.
A probe for the design of "How you write" (25 December 2026). Nothing in Noir uses it, and no model is asked."""

from __future__ import annotations

import re
from difflib import SequenceMatcher

WORD = re.compile(r"[^\W\d_]+(?:['\u2019][^\W\d_]+)?")
SHORT = re.compile(r"\b(?:\w+n['\u2019]t|(?:i|you|he|she|it|we|they|that|there|what|who)['\u2019](?:s|m|re|ve|ll|d))\b", re.I)
LONG = re.compile(r"\b(?:do|does|did|is|are|was|were|have|has|had|can|could|would|should|will) not\b|\bcannot\b|\b(?:it|that|there) is\b|\bI (?:am|have|will|would)\b", re.I)
DASH = re.compile(r"\u2014|\u2013| - ")
LIST = re.compile(r"^\s*(?:[-*\u2022]|\d+[.)])\s", re.M)
NUMBER = re.compile(r"(?<![^\W\d_])(?:\d[\d,.]*\d|\d)")  # the 3 of m3 is no figure
UNIT = re.compile(r"\d[ \t]*(?:m\d?|km|cm|mm|kg|g|l|L|s|h|min|V|A|W|N|Pa|Hz|C|K|J|mol|%|percent|dollars)(?:[/^\u00b2\u00b3\d]\w*)*\b|\d[ \t]*[%\u03a9\u00b0$]")
LEAN = {"the", "a", "an", "and", "or", "but", "of", "to", "in", "on", "at", "it", "is", "was", "are", "were", "be", "that", "this", "for", "with", "as", "by", "so", "not", "too", "also", "there", "they", "them", "than", "then", "its", "has", "had", "have", "which", "who", "what", "when", "from", "into", "their", "well", "more"}


def sentences(text: str) -> list[str]:
    return [one for one in (each.strip() for each in re.split(r"(?<=[.!?])\s+|\n+", text or "")) if WORD.search(one)]


def words(text: str) -> list[str]:
    return [one.lower().replace("\u2019", "'") for one in WORD.findall(UNIT.sub("", text or ""))]  # a unit is no word


def measure(text: str) -> dict:
    each, all_words = sentences(text), words(text)
    lengths = sorted(len(words(one)) for one in each) or [0]
    short, full = len(SHORT.findall(text)), len(LONG.findall(text))
    return {"sentences": len(each), "words a sentence": round(sum(lengths) / len(lengths), 1), "longest": lengths[-1],
            "short forms": round(short / (short + full), 2) if short + full else None, "starts with I": round(sum(words(one)[0] in ("i", "i'm", "i'd", "i've", "i'll") for one in each) / max(1, len(each)), 2),
            "dashes": len(DASH.findall(text)), "lists": len(LIST.findall(text)), "ends on a question": bool(re.search(r"\?\s*$", (text or "").strip())), "long words": round(sum(len(one) >= 9 for one in all_words) / max(1, len(all_words)), 3)}


def card(passages: list[str]) -> list[str]:
    """The habits said of someone's own passages, each only where the passages agree on it."""
    seen = [measure(one) for one in passages]
    whole = measure("\n".join(passages))
    said = [f"About {round(whole['words a sentence'])} words a sentence, {'short ones' if whole['words a sentence'] < 15 else 'long ones that join several points' if whole['words a sentence'] > 20 else 'of middling length'}."]
    if whole["short forms"] is not None and whole["short forms"] >= 0.6: said.append("Writes short forms: don't, it's, I'd.")
    if whole["short forms"] is not None and whole["short forms"] <= 0.15: said.append("Writes words out: do not, it is, I would.")
    if not any(one["dashes"] for one in seen): said.append("No dashes.")
    if not any(one["lists"] for one in seen): said.append("Whole paragraphs, no lists.")
    if len(seen) > 1 and all(one["ends on a question"] for one in seen): said.append("Ends a post by asking something.")
    openings = [" ".join(words(one)[:3]) for one in passages]
    if len(openings) > 1 and len(set(openings)) == 1: said.append(f"Opens with \"{' '.join(WORD.findall(passages[0])[:3])}\".")
    return said


def lessons(before: str, after: str, pasted: bool = False) -> list[str]:
    """What one changed part says about how someone writes. A changed fact, a typo and pasted words say nothing."""
    if pasted: return []
    was, now = measure(before), measure(after)
    out: list[str] = []
    a, b = words(before), words(after)
    gone = [one for one in dict.fromkeys(a) if one not in b and one not in LEAN and len(one) >= 6]
    came = [one for one in dict.fromkeys(b) if one not in a]
    near = lambda one: one == "cannot" or any(SequenceMatcher(None, one, other).ratio() >= 0.8 for other in came)  # a typo put right, or the same word in another form
    gone = [one for one in gone if not near(one)]
    facts = set(NUMBER.findall(before)) != set(NUMBER.findall(after))
    # A few words changed and a figure with them: the fact was put right, and nothing is learned.
    if facts and len(gone) <= 2 and len(came) <= 3 and abs(now["words a sentence"] - was["words a sentence"]) < 2: return []
    out += [f"out:{one}" for one in gone]
    if was["sentences"] and now["sentences"] and was["lists"] == now["lists"]:
        ratio = now["words a sentence"] / max(1, was["words a sentence"])
        if ratio <= 0.8 and was["words a sentence"] >= 7: out.append("shorter")
        if ratio >= 1.4: out.append("longer")
    if (now["short forms"] or 0) - (was["short forms"] or 0) >= 0.5 and len(SHORT.findall(after)) >= 2: out.append("contractions")
    if len(UNIT.findall(after)) - len(UNIT.findall(before)) >= 2: out.append("units")
    if was["lists"] >= 2 and not now["lists"]: out.append("no lists")
    if was["dashes"] and not now["dashes"]: out.append("no dashes")
    one, other = sentences(before), sentences(after)
    if len(one) > 2 and other:
        last = set(NUMBER.findall(one[-1])) - set(NUMBER.findall(" ".join(one[:-1])))
        if last and last <= set(NUMBER.findall(other[0])): out.append("answer first")
    return out


def learned(changes: list[list[str]], times: int = 2) -> list[str]:
    """Only what came up in at least `times` separate changes."""
    seen: dict[str, int] = {}
    for one in changes:
        for each in set(one): seen[each] = seen.get(each, 0) + 1
    opposite = {"shorter": "longer", "longer": "shorter"}  # one each way says nothing
    return [one for one, count in seen.items() if count - seen.get(opposite.get(one, ""), 0) >= times]


FEATURES = {"words a sentence": 6.0, "short forms": 0.35, "long words": 0.04, "starts with I": 0.15}


def apart(text: str, own: str) -> float:
    """How far a text's measures are from someone's own, 0 being the same. For comparing drafts only: it is no claim about a reader."""
    one, other = measure(text), measure(own)
    gaps = [min(2.0, abs((one[key] or 0) - (other[key] or 0)) / width) for key, width in FEATURES.items()]
    gaps.append(float(one["ends on a question"] != other["ends on a question"]))
    return round(sum(gaps) / len(gaps), 2)
