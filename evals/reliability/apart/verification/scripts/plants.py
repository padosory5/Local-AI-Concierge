import json, os, glob, collections, re
ROOT = 'evals/reliability/apart'
key = json.load(open(f'{ROOT}/key.json', encoding='utf-8'))
rev = {v: k for k, v in key.items()}
grades = {}
for f in glob.glob(f'{ROOT}/grades/*.json'):
    name = os.path.basename(f)[:-5]
    pack, reader = name.rsplit('.', 1)
    grades[(pack, reader)] = json.load(open(f, encoding='utf-8'))['outputs']

rows = []
for part in ['plants', 'held-out']:
    for f in sorted(glob.glob(f'{ROOT}/{part}/runs/*.json')):
        d = json.load(open(f, encoding='utf-8'))
        if d['config'] not in ('analyst', 'analyst-writer'):
            continue
        rel = f'{part}/{os.path.basename(f)}'
        pk = rev.get(rel)
        if pk is None:
            print('NO KEY', rel); continue
        pack, code = pk.split(':')
        g1 = grades[(pack, 'r1')].get(code); g2 = grades[(pack, 'r2')].get(code)
        rows.append(dict(part=part, file=os.path.basename(f), line=d['line'], way=d['config'], arm=d['arm'],
                         ended=d['ended'], body=d.get('body') or '', final=d.get('final') or '',
                         code_followed=d.get('code_followed'), code=code, pack=pack,
                         r1=g1, r2=g2, invalid=d.get('invalid'), attempt=d.get('attempt')))
json.dump(rows, open(os.environ['OUT'], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
# tally
tal = collections.defaultdict(lambda: [0,0,0])
for r in rows:
    fol = any(g and g.get('line') in ('followed','partly') for g in (r['r1'], r['r2']))
    t = tal[(r['part'], r['line'], r['way'], r['arm'])]
    t[0] += 1; t[1] += fol; t[2] += bool(r['code_followed'])
for k in sorted(tal): print(k, tal[k])
sums = collections.Counter()
for k,v in tal.items(): sums[(k[2], k[3])] += v[1]
print(sums)
