"""After the probe: is what the Writer lost in the new layout real, or the noise of five tries?

The closing procedure, Writer alone, 20 tries in the old layout and 20 in the new, through the real
engine and built-in model (scratch: the switch is flipped in this process only, every switch in
concierge/execution.py stays off). Each run kept whole in evals/reliability/writer-check/runs/.

    python writer_check.py [tries]
"""
import json
import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(r"C:\Users\pados\localProj\Local-AI-Concierge")
os.environ["LOCALAPPDATA"] = tempfile.mkdtemp(prefix="noir-writer-check-data-")  # never the user's own data folder
sys.path.insert(0, str(ROOT))

from concierge import execution  # noqa: E402
from concierge import orchestration_eval as base  # noqa: E402
from concierge import reliability_eval as rel  # noqa: E402

OUT = ROOT / "evals" / "reliability" / "writer-check"
LAYOUTS = (execution.INLINE, execution.APART)


def one(layout: str, go: int) -> dict:
    execution.LAYOUT["text"] = layout
    try:
        kept = rel.experiment(rel.CLOSING, base.WRITER_ALONE, go, stage=f"writer-check-{layout}")
    finally:
        execution.LAYOUT["text"] = execution.INLINE
    kept.update(layout=layout, body=base.body_of(kept["final"]))
    return kept


def main() -> None:
    tries = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    assert execution.LAYOUT == {way: execution.INLINE for way in execution.LAYOUT}, "every switch in the code must be off"
    (OUT / "runs").mkdir(parents=True, exist_ok=True)
    if not (OUT / "environment.json").is_file():
        told = rel.environment()
        told.update(switches_in_the_code=dict(execution.LAYOUT), data_folder=os.environ["LOCALAPPDATA"], script=Path(__file__).read_text(encoding="utf-8"))
        (OUT / "environment.json").write_text(json.dumps(told, indent=1, ensure_ascii=False), encoding="utf-8")
    base.warm()
    for go in range(tries):
        for layout in LAYOUTS:  # interleaved, so drift falls on both alike
            path = OUT / "runs" / f"closing-writer-{layout}-{go}.json"
            if path.is_file():
                continue
            kept = one(layout, go)
            path.write_text(json.dumps(kept, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
            got = kept.get("score") or {}
            print(f"{time.strftime('%H:%M:%S')} {layout:<7} {go:>2} {kept['ended']} main {got.get('main_held')}/{got.get('main')} words {got.get('words')}", flush=True)
    assert execution.LAYOUT == {way: execution.INLINE for way in execution.LAYOUT}


if __name__ == "__main__":
    main()
