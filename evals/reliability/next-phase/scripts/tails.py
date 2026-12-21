"""Every Finished run whose model answer ends without terminal punctuation, with the answering
call's read+written, so the cut ones can be told from sign-offs and list items by hand; and every
leaked field name in an answering call. Read-only."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from census import LEAKED, TERMINAL, model_answer, purpose  # noqa: E402
from explore import SETS, records  # noqa: E402

SIGN_OFF = re.compile(r"(,|regards|thanks|thank you|team)\s*\n+\s*[\w .'-]{1,40}\s*$", re.IGNORECASE)


def kind_of_tail(answer: str, total: int) -> str:
    tail = answer.rstrip()
    if total >= 4096:
        return "filled the room"
    if SIGN_OFF.search(tail):
        return "sign-off"
    last = tail.splitlines()[-1].strip()
    if re.search(r"https?://|www\.|\.example\b|\.txt\b", last):
        return "address or file name"
    if re.match(r"^\s*([-*•]|\d+[.)]|\*\*)", last) or ":" in last[:40]:
        return "list item or label"
    return "other (read by hand)"


if __name__ == "__main__":
    import collections
    tally = collections.Counter()
    leaks = []
    for name in SETS:
        for f, r in records(name):
            for call in r.get("calls") or []:
                p = purpose(call)
                text = str(call.get("reply") or "") if p == "text write" else (str(call["reply"].get("answer") or "") if p == "documents form" and isinstance(call.get("reply"), dict) else "")
                m = LEAKED.search(text) if text else None
                if m:
                    leaks.append(f"{name} {f.name} {p}: ...{text[max(0, m.start() - 60):m.end() + 30]!r}")
            if r["ended"] != "Finished":
                continue
            answer, p = model_answer(r)
            if not answer.strip() or TERMINAL.search(answer.rstrip()):
                continue
            call = next(c for c in reversed(r["calls"]) if purpose(c) == p)
            total = int(call.get("read") or 0) + int(call.get("written") or 0)
            k = kind_of_tail(answer, total)
            tally[(name, k)] += 1
            if k in ("other (read by hand)", "filled the room"):
                print(f"{name:16s} {f.name:42s} {p:15s} r+w={total:5d} [{k}] ...{answer.rstrip()[-110:]!r}")
    print()
    for k, v in sorted(tally.items()):
        print(k, v)
    print("\nleaks:")
    for line in leaks:
        print(line)
