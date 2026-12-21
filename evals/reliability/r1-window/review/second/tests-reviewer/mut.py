"""Mutation runner for the review: each mutation is applied to a fresh copy of base/ (never the repository),
the workspace tests are run there, and what failed is written down.

python mut.py MUTATIONS.py OUT.json [ids...]
MUTATIONS.py defines M = {id: [(relative file, old text, new text), ...]}.
"""
import json, os, re, shutil, subprocess, sys, tempfile, runpy
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
BASE = HERE / "base"
WORK = HERE / "work"
PY = r"C:\Users\pados\localProj\Local-AI-Concierge\.venv\Scripts\python.exe"
M = runpy.run_path(sys.argv[1])["M"]
OUT = Path(sys.argv[2])
ONLY = sys.argv[3:]
TESTS = os.environ.get("MUT_TESTS", "ALL")

def one(item):
    name, edits = item
    where = WORK / name
    if where.exists():
        shutil.rmtree(where)
    shutil.copytree(BASE, where)
    for rel, old, new in edits:
        path = where / rel
        text = path.read_text(encoding="utf-8")
        if text.count(old) != 1:
            return name, {"error": f"{rel}: old text found {text.count(old)} times"}
        path.write_text(text.replace(old, new), encoding="utf-8", newline="")
    env = dict(os.environ, LOCALAPPDATA=tempfile.mkdtemp(prefix="mut-"), PYTHONIOENCODING="utf-8")
    files = sorted(str(p.relative_to(where)) for p in (where / "tests").glob("test_workspace*.py")) if TESTS == "ALL" else TESTS.split(",")
    done = subprocess.run([PY, "-m", "pytest", *files, "-q", "-p", "no:cacheprovider", *(["-x"] if os.environ.get("MUT_X") else [])], cwd=where, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    tail = done.stdout.strip().splitlines()[-1] if done.stdout.strip() else done.stderr[-300:]
    failed = sorted(set(re.findall(r"^FAILED (\S+?)(?:\[| - |$)", done.stdout, re.M)))
    shutil.rmtree(where, ignore_errors=True)
    return name, {"tail": tail, "failed": failed, "code": done.returncode, "caught": done.returncode != 0}

todo = [(k, v) for k, v in M.items() if not ONLY or k in ONLY]
WORK.mkdir(exist_ok=True)
results = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
with ThreadPoolExecutor(4) as pool:
    for name, got in pool.map(one, todo):
        results[name] = got
        print(("CAUGHT " if got.get("caught") else "MISSED ") + name, "|", got.get("tail") or got.get("error"), "|", [f.split("::")[-1] for f in got.get("failed", [])][:4], flush=True)
OUT.write_text(json.dumps(results, indent=1), encoding="utf-8")
