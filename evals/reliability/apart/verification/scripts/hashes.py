import hashlib, json, os, sys
R = "C:/Users/pados/localProj/Local-AI-Concierge/"
env = json.load(open(R+"evals/reliability/apart/environment.json", encoding="utf-8"))
def d(p): return hashlib.sha256(open(p,"rb").read().replace(b"\r\n", b"\n")).hexdigest()
for k,v in env["engine_files"].items():
    h = d(R+"concierge/"+k); print("engine", k, "same" if h==v else "DIFF", os.path.getmtime(R+"concierge/"+k))
for k,v in env["harness"].items():
    h = d(R+"concierge/"+k); print("harness", k, "same" if h==v else "DIFF")
for k,v in env["cases"].items():
    print("case", k, "same" if d(R+"evals/reliability/cases/"+k)==v else "DIFF")
print("plan", "same" if d(R+"evals/reliability/apart/plan.md")==env["plan_md_sha256"] else "DIFF")
import datetime
for f in ["concierge/layout_eval.py","concierge/execution.py","concierge/coverage.py","concierge/orchestration_eval.py","concierge/reliability_eval.py"]:
    print(f, datetime.datetime.fromtimestamp(os.path.getmtime(R+f)))
