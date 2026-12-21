"""Skeptic's recount of form debris, web fallback lines and text-there refusals in kept records."""
import sys, re, collections, json, difflib
sys.path.insert(0, __file__.rsplit("/", 1)[0].rsplit("\\", 1)[0])
from verify_A_load import records, purpose

used_tail, used_any, source_tag, brace_end, fallback, refusals = [], [], [], [], [], []
for name, path, d in records():
    final = d.get("final") or ""
    if d["ended"] == "Finished":
        if re.search(r"used\s*:\s*,?\s*$", final.strip(), re.I) or re.search(r"used\s*:\s*,", final, re.I):
            used_tail.append((name, path, d.get("plant") or d.get("case")))
        if re.search(r"\bused\s*:", final, re.I):
            used_any.append((name, path))
        if re.search(r"\[Source:\s*\d", final, re.I):
            source_tag.append((name, path))
        if re.search(r"\}\s*$", final.strip()):
            brace_end.append((name, path))
        if "What each page says is listed below." in final:
            fallback.append((name, path))
    else:
        why = d.get("why") or ""
        if "no text came" in why:
            refusals.append((name, path))

def show(title, rows):
    print(title, len(rows), dict(collections.Counter(r[0] for r in rows)))
show("finals with a 'used:' label followed by comma/end:", used_tail)
show("finals with any 'used:' label:", used_any)
show("finals with '[Source: n' tag:", source_tag)
show("finals ending with '}':", brace_end)
print("  ", sorted(set(p for _, p in source_tag) & set(p for _, p in brace_end)) and len(set(p for _, p in source_tag) & set(p for _, p in brace_end)), "have both")
show("web fallback line:", fallback); [print("  ", r) for r in fallback]
show("text-there refusals:", refusals)
# configs/plants of the 'used:' ones
cfg = collections.Counter()
for name, path, d in records():
    if (name, path) in {(a, b) for a, b, _ in used_tail}:
        cfg[(d.get("config"), str(d.get("plant") or d.get("trial") or "")[:30], d.get("arm"), str(d.get("layouts") or d.get("switches") or "")[:40])] += 1
for k, v in cfg.items(): print("   used-tail:", k, v)

# text-there copies: for each refusal, the copied text vs the task, by own difflib
for name, path, d in records():
    if (name, path) not in set(refusals): continue
    for c in d.get("calls") or []:
        if purpose(c) == "text-there form" and isinstance(c.get("reply"), dict):
            task = " ".join(str(c["messages"][-1]["content"]).split()).lower()
            copy = " ".join(str(c["reply"].get("text", "")).split()).lower()
            tw, cw = task.split(), copy.split()
            sm = difflib.SequenceMatcher(a=cw, b=tw, autojunk=False)
            matched = sum(b.size for b in sm.get_matching_blocks())
            missing = [" ".join(tw[j1:j2]) for tag, i1, i2, j1, j2 in sm.get_opcodes() if tag in ("delete", "replace", "insert") and j2 > j1]
            print(f"   {path}: copy words {len(cw)}, in task in order {matched}, task words not in copy: {missing[:3]}")
            break
