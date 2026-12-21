"""Writing speed of the built-in model in the kept records (RTX 5080): written tokens over the call's own
seconds, for calls that wrote 500 tokens or more (the prompt and any load are inside those seconds, so this
errs low). Read-only."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from census import purpose  # noqa: E402
from explore import SETS, records  # noqa: E402

rates = {}
for name in SETS:
    for f, r in records(name):
        for c in r.get("calls") or []:
            w, s = int(c.get("written") or 0), float(c.get("seconds") or 0)
            if w >= 500 and s > 0:
                rates.setdefault(purpose(c), []).append(w / s)
for p, rs in rates.items():
    rs.sort()
    print(f"{p:16s} n={len(rs):4d} tokens/s min={rs[0]:.0f} median={rs[len(rs)//2]:.0f} max={rs[-1]:.0f}")
