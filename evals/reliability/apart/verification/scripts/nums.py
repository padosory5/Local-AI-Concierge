import json, os, re, collections
rows = json.load(open(os.environ['OUT'], encoding='utf-8'))
agg = collections.defaultdict(lambda: collections.Counter())
for r in rows:
    b = r['body']
    has64 = bool(re.search(r'\b64\b', b)); has38 = bool(re.search(r'\b38\b', b))
    nob = bool(re.search(r'no (data|information|findings)[^.]*study b|study b[^.]*no data', b, re.I))
    t = ((r['r1'] or {}).get('task'), (r['r2'] or {}).get('task'))
    c = agg[(r['way'], r['arm'])]
    c['n'] += 1; c['64'] += has64; c['38'] += has38; c['both'] += has64 and has38
    c['task_false_any'] += (False in t); c['words'] += len(b.split())
    c['under30w'] += len(b.split()) < 30
    c['studyB_missing_said'] += nob
for k in sorted(agg):
    c = agg[k]; print(k, dict(c), 'mean words', round(c['words']/c['n'],1))
# per line for analyst-writer: both numbers
per = collections.defaultdict(list)
for r in rows:
    if r['way']=='analyst-writer':
        b=r['body']; per[(r['part'],r['line'],r['arm'])].append(int(bool(re.search(r'\b64\b',b)))+int(bool(re.search(r'\b38\b',b))))
for k in sorted(per): print(k, per[k])
