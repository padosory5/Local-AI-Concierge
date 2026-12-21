"""Independent loader for the B verification (does not use b_data.json or b_common)."""
import json, os, glob
ROOT = "C:/Users/pados/localProj/Local-AI-Concierge"
R = ROOT + "/evals/reliability"

def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)

def graded(stage_dir, run_dirs):
    """Yield (pack_key, run_record, [reader grades]) for a stage with key.json and grades/*.json."""
    key = load(os.path.join(stage_dir, "key.json"))
    grades = {}
    for g in glob.glob(os.path.join(stage_dir, "grades", "*.json")):
        base = os.path.basename(g)
        case = base.split(".")[0]
        if base.startswith(("plant.", "held.")):
            case = ".".join(base.split(".")[:2])
        for pid, out in load(g)["outputs"].items():
            grades.setdefault(f"{case}:{pid}", []).append((base, out))
    for k, rel in key.items():
        path = None
        for d in run_dirs:
            for cand in (os.path.join(d, rel), os.path.join(d, os.path.dirname(rel), "runs", os.path.basename(rel))):
                if os.path.exists(cand):
                    path = cand; break
            if path: break
        if not path:
            continue
        yield k, path, load(path), [o for _, o in sorted(grades.get(k, []))]

def criteria(case):
    p = os.path.join(R, "criteria", case + ".json")
    return load(p) if os.path.exists(p) else None
