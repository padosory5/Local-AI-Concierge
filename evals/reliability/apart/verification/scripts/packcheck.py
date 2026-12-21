import json, re
A = 'C:/Users/pados/localProj/Local-AI-Concierge/evals/reliability/apart/'
key = json.load(open(A+'key.json', encoding='utf-8'))
bad = 0; n = 0
for case in ['closing','style','checklist','trip','bills']:
    md = open(A+f'grading/{case}.md', encoding='utf-8').read()
    parts = re.split(r'\n### ([A-Z]{3})\n', md)
    shown = {parts[i]: parts[i+1].strip() for i in range(1, len(parts), 2)}
    for kk, f in key.items():
        p, code = kk.split(':')
        if p != case or '.analyst.' not in f: continue
        d = json.load(open(A+f.replace('/', '/runs/', 1), encoding='utf-8'))
        n += 1
        if d['final'].strip() not in shown[code] and shown[code] not in d['final'].strip():
            bad += 1; print('MISMATCH', case, code, f); print(repr(shown[code][:300])); print(repr(d['final'][:300]))
print('checked', n, 'mismatches', bad)
