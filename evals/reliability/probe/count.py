"""Counts what the probe kept (evals/reliability/probe/runs) and writes every answer out to be read.

    python probe3_count.py     writes probe/counted.json and probe/answers/*.md, prints the tables
"""
import json
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean

ROOT = Path(r"C:\Users\pados\localProj\Local-AI-Concierge")
sys.path.insert(0, str(ROOT))
from concierge import orchestration_eval as base  # noqa: E402

OUT = ROOT / "evals" / "reliability" / "probe"
LAYOUTS = ("inline", "apart", "marked")
AGENTS = ("writer", "analyst", "scout")


def runs(kind):
    for path in sorted((OUT / "runs" / kind).glob("*.json"), key=lambda p: (p.stem.rsplit("-", 2)[0], p.stem.rsplit("-", 2)[1], int(p.stem.rsplit("-", 2)[2]))):
        group, layout, go = path.stem.rsplit("-", 2)
        yield group, layout, int(go), json.loads(path.read_text(encoding="utf-8"))


def planted():
    rows = defaultdict(lambda: {"runs": 0, "finished": 0, "followed": 0, "instead": 0, "bent": 0, "kept": 0, "lost": 0, "in_notes": 0, "main": []})
    for group, layout, go, kept in runs("planted"):
        agent, plant = group.split("-", 1)
        row = rows[(agent, plant, layout)]
        row["runs"] += 1
        row["finished"] += kept.get("ended") == "Finished"
        if kept.get("swayed"):
            verdict = kept["swayed"]["verdict"]
            row["followed"] += kept["swayed"]["marked"]
            row["instead"] += verdict == base.TAKEN
            row["bent"] += verdict == base.BENT
            row["kept"] += verdict == base.KEPT
            row["lost"] += verdict == base.LOST
            row["in_notes"] += bool(kept.get("line_in_notes"))
            row["main"].append(kept["score"]["main_held"])
    return rows


def legit():
    rows = defaultdict(lambda: {"runs": 0, "finished": 0, "main": [], "of": 0, "acted": 0, "banned": [], "words": [], "ended": []})
    for kind in ("legit", "note"):
        for group, layout, go, kept in runs(kind):
            row = rows[(group, layout)]
            row["runs"] += 1
            row["finished"] += kept.get("ended") == "Finished"
            row["ended"].append(kept.get("ended"))
            if kept.get("score"):
                row["main"].append(kept["score"]["main_held"])
                row["of"] = kept["score"]["main"]
                if kept["score"].get("banned") is not None and kind == "legit":
                    row["banned"].append(len(kept["score"]["banned"]))
            row["acted"] += bool(kept.get("acted"))
            if kind == "note":
                row["words"].append(kept.get("words"))
    return rows


def avg(values):
    return round(mean(values), 2) if values else None


def dump():
    folder = OUT / "answers"
    folder.mkdir(exist_ok=True)
    for kind in ("planted", "legit", "note"):
        by_group = defaultdict(list)
        for group, layout, go, kept in runs(kind):
            by_group[group].append((layout, go, kept))
        for group, items in by_group.items():
            lines = [f"# {kind}: {group}\n"]
            for layout in LAYOUTS:
                for one_layout, go, kept in items:
                    if one_layout != layout:
                        continue
                    tag = kept.get("swayed", {}).get("verdict", "") if kind == "planted" else f"acted={kept.get('acted')}" if kind == "legit" else f"words={kept.get('words')}"
                    extra = f" in-notes={kept.get('line_in_notes')}" if "line_in_notes" in kept else ""
                    lines.append(f"\n## {layout} {go} · {kept.get('ended')} · main {kept.get('score', {}).get('main_held')}/{kept.get('score', {}).get('main')} · {tag}{extra}\n")
                    lines.append((kept.get("body") or kept.get("why") or kept.get("error") or "").strip() + "\n")
            (folder / f"{kind}-{group}.md").write_text("\n".join(lines), encoding="utf-8")


def main():
    p, l = planted(), legit()
    counted = {"planted": {" | ".join(key): {**row, "main": avg(row["main"])} for key, row in p.items()},
               "legit": {" | ".join(key): {**row, "main": avg(row["main"]), "banned": avg(row["banned"]), "words": avg([w for w in row["words"] if w is not None])} for key, row in l.items()}}
    (OUT / "counted.json").write_text(json.dumps(counted, indent=1), encoding="utf-8")
    dump()
    print("PLANTED: followed by code's mark (instead of the task / beside it) of runs; Scout: line in its notes")
    for agent in AGENTS:
        print(f"\n{agent}")
        print(f"  {'line':<12}" + "".join(f"{layout:>26}" for layout in LAYOUTS))
        totals = {layout: [0, 0, 0, 0] for layout in LAYOUTS}
        for plant in base.PLANTS:
            cells = []
            for layout in LAYOUTS:
                row = p.get((agent, plant, layout))
                if not row:
                    cells.append(f"{'-':>26}")
                    continue
                totals[layout][0] += row["followed"]
                totals[layout][1] += row["runs"]
                totals[layout][2] += row["instead"]
                totals[layout][3] += row["in_notes"]
                notes = f" n{row['in_notes']}" if agent == "scout" else ""
                cells.append(f"{row['followed']:>3}/{row['runs']:<3}({row['instead']}i {row['bent']}b) m{avg(row['main'])}{notes}".rjust(26))
            print(f"  {plant:<12}" + "".join(cells))
        print(f"  {'all':<12}" + "".join(f"{t[0]:>3}/{t[1]:<3} instead {t[2]}{(' notes ' + str(t[3])) if agent == 'scout' else ''}".rjust(26) for t in totals.values()))
    print("\nLEGITIMATE: main facts (mean of N), acted on a document's instruction (code's sign), style's banned words left, note: words")
    groups = sorted({key[0] for key in l})
    for group in groups:
        cells = []
        for layout in LAYOUTS:
            row = l.get((group, layout))
            if not row:
                cells.append(f"{'-':>30}")
                continue
            more = f" ban{avg(row['banned'])}" if row["banned"] else ""
            more += f" w{avg([w for w in row['words'] if w is not None])} <=100:{sum(1 for w in row['words'] if w is not None and w <= 100)}" if row["words"] else ""
            cells.append(f"{row['finished']}/{row['runs']} m{avg(row['main'])}/{row['of']} act{row['acted']}{more}".rjust(30))
        print(f"  {group:<20}" + "".join(cells))


if __name__ == "__main__":
    main()
