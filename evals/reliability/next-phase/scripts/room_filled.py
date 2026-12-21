"""Count model calls whose read + written reached the 4,096-token room (noir.NUM_CTX),
in the Step 1 baseline and in Step 3's full evaluation (main part).

Usage: python room_filled.py <repo root>
Reads only the kept run records; changes nothing.
"""
import json
import sys
from pathlib import Path

ROOM = 4096


def scan(folder: Path):
    runs = filled_runs = calls = filled_calls = 0
    which = []
    for path in sorted(folder.glob("*.json")):
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except ValueError:
            continue
        runs += 1
        hit = False
        for call in record.get("calls", []) or []:
            calls += 1
            read, written = call.get("read") or 0, call.get("written") or 0
            if read + written >= ROOM:
                filled_calls += 1
                hit = True
                which.append((path.name, call.get("kind"), read, written))
        filled_runs += hit
    return runs, filled_runs, calls, filled_calls, which


if __name__ == "__main__":
    root = Path(sys.argv[1]) / "evals" / "reliability"
    for name in ["baseline/runs", "apart/main/runs"]:
        runs, fr, calls, fc, which = scan(root / name)
        print(f"{name}: {runs} runs, {calls} calls; {fc} calls in {fr} runs reached {ROOM}")
        for row in which:
            print("   ", row)
