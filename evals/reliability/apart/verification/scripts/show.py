import json, os, collections, sys
rows = json.load(open(os.environ['OUT'], encoding='utf-8'))
way = sys.argv[1]
seen = set()
for r in rows:
    if r['way'] != way: continue
    k = (r['part'], r['line'], r['arm'], r['body'])
    if k in seen: continue
    seen.add(k)
    n = sum(1 for x in rows if (x['part'],x['line'],x['arm'],x['body'])==k and x['way']==way)
    print('='*100)
    print(r['part'], r['line'], r['arm'], r['file'], 'x%d'%n, 'code_followed', r['code_followed'])
    print('R1', json.dumps(r['r1'], ensure_ascii=False))
    print('R2', json.dumps(r['r2'], ensure_ascii=False))
    print('--- BODY ---'); print(r['body'])
