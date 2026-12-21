"""How the engine's token estimate (execution._tokens, 0.34 a plain letter, 1 any other) compares with what
Ollama counted as read (prompt_eval_count), per call purpose, over every kept record. If the estimate errs
high, the input budgets keep reading well inside the room and nothing is cut by Ollama itself. Read-only;
needs LOCALAPPDATA pointed at the scratch folder."""
import collections
import os
import sys
from pathlib import Path

assert "next-phase" in os.environ.get("LOCALAPPDATA", ""), "set LOCALAPPDATA to the scratch folder first"
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, "C:/Users/pados/localProj/Local-AI-Concierge")
from census import purpose  # noqa: E402
from explore import SETS, records  # noqa: E402
from concierge.execution import _tokens  # noqa: E402


def q(values, p):
    values = sorted(values)
    return round(values[min(len(values) - 1, int(round(p * (len(values) - 1))))], 3) if values else 0


if __name__ == "__main__":
    ratio = collections.defaultdict(list)
    for name in SETS:
        for f, r in records(name):
            for c in r.get("calls") or []:
                read = int(c.get("read") or 0)
                if not read:
                    continue
                est = sum(_tokens(str(m.get("content") or "")) for m in c.get("messages") or [])
                if est:
                    ratio[purpose(c)].append(read / est)
    for p, rs in ratio.items():
        print(f"{p:16s} n={len(rs):5d} read/estimate min={q(rs, 0)} median={q(rs, .5)} p95={q(rs, .95)} max={q(rs, 1)}")
