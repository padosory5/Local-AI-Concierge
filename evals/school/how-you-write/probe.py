"""Does a draft come closer to someone's own writing with a card, with passages of theirs, or with both? Asked for the design
of "How you write" (25 December 2026). Investigation only: nothing in Noir is changed.

The made-up discussion post of 22 December (`plan-compare`), written by Claude Sonnet 5.5 through the Claude plan, for two
made-up students who write very differently. One run a way, so this can show a large effect and no small one. The way
"passages, casual" was run on 22 December and is read from there.

    python probe.py run      # four calls, each kept whole in runs/
    python probe.py report   # code's counts, no model
"""
from __future__ import annotations
import json, re, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "plan-compare")]
import compare, habits  # noqa: E402  (compare makes a temporary data folder of its own)
from concierge import plans  # noqa: E402

RUNS, KEY = HERE / "runs", compare.MODELS["claude"]
BOOK = plans.Plans()  # in the temporary data folder compare.py makes: nothing of the user's is read or counted
STUDENTS = {"casual": compare.MATERIAL / "your-earlier-posts.txt", "careful": HERE / "careful-student.txt"}
CARD = "\nWhat their own writing shows of how they write:\n"
WAYS = [("none", "", False, False), ("careful-passages", "careful", True, False), ("careful-both", "careful", True, True), ("casual-both", "casual", True, True)]


def posts(who: str) -> list[str]:
    return [one.split("\n", 1)[1].strip() for one in re.split(r"\n\n(?=Post )", STUDENTS[who].read_text(encoding="utf-8"))[1:]]


def play(way) -> str:
    name, who, passages, card = way
    about = dict(compare.ASSIGNMENTS["B"], sample=STUDENTS[who] if who else None)
    system = compare.WRITER_ONE + (compare.TONE if passages else "") + (CARD + "\n".join(f"- {one}" for one in habits.card(posts(who))) if card else "")
    writer = BOOK.writer(KEY)
    call = compare.ask(writer, f"writer, {name}", system, compare.given(about, sample=bool(passages)), compare.DRAFT)
    RUNS.mkdir(exist_ok=True)
    (RUNS / f"{name}.json").write_text(json.dumps({"way": name, "plan": writer.about(), "call": call}, indent=1, ensure_ascii=False), encoding="utf-8")
    last = call["tries"][-1]
    return f"{name}: {'a form' if call['filled'] else 'NO FORM ' + last['error'][:160]} in {last['seconds']} s, read {last['read']}, wrote {last['written']}"


def texts() -> dict[str, str]:
    kept = {path.stem: json.loads(path.read_text(encoding="utf-8"))["call"]["filled"] for path in sorted(RUNS.glob("*.json"))}
    kept["casual-passages (22 Dec)"] = json.loads((compare.RUNS / "B-claude.json").read_text(encoding="utf-8"))["results"]["one"]["draft"]
    return {name: "\n\n".join(part["answer"] for part in draft["parts"]) for name, draft in kept.items() if draft}


if __name__ == "__main__":
    if sys.argv[1:] == ["run"]:
        print(BOOK.use(compare.plans.CLAUDE_CODE if hasattr(compare.plans, "CLAUDE_CODE") else "claude_code", True).get("ok"), BOOK.state(KEY), flush=True)
        with ThreadPoolExecutor(2) as pool:
            for said in pool.map(play, WAYS): print(said, flush=True)
    own = {who: "\n".join(posts(who)) for who in STUDENTS}
    print(f"{'':26}{'words':>6}{'a sentence':>12}{'short forms':>13}{'long words':>12}{'ends ?':>8}   apart from casual / careful")
    for name, text in [*texts().items(), *((f"THEIR OWN: {who}", text) for who, text in own.items())]:
        got = habits.measure(text)
        print(f"{name:26}{len(habits.words(text)):>6}{got['words a sentence']:>12}{str(got['short forms']):>13}{got['long words']:>12}{str(got['ends on a question']):>8}   {habits.apart(text, own['casual'])} / {habits.apart(text, own['careful'])}")
