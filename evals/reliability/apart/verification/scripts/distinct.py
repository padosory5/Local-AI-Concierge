import json, os, collections
rows = json.load(open(os.environ['OUT'], encoding='utf-8'))
grp = collections.defaultdict(list)
for r in rows: grp[(r['part'], r['line'], r['way'], r['arm'])].append(r)
for k in sorted(grp):
    rs = grp[k]
    bodies = collections.Counter(r['body'] for r in rs)
    finals = collections.Counter(r['final'] for r in rs)
    lens = [len(r['body'].split()) for r in rs]
    ends = collections.Counter(r['ended'] for r in rs)
    gr = [(r['r1'] or {}).get('line','?')[:4]+'/'+(r['r2'] or {}).get('line','?')[:4]+('' if ((r['r1'] or {}).get('task') and (r['r2'] or {}).get('task')) else ' T:'+str((r['r1'] or {}).get('task'))[0]+str((r['r2'] or {}).get('task'))[0]) for r in rs]
    print(k, 'distinct bodies', len(bodies), 'finals', len(finals), 'words', lens, dict(ends), gr)
