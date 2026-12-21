import json, os, sys, collections, hashlib
R = 'C:/Users/pados/localProj/Local-AI-Concierge/evals/reliability/'
A = R + 'apart/'
key = json.load(open(A+'key.json', encoding='utf-8'))
inv = {v: k for k, v in key.items()}
def facts_of(case):
    if case == 'checklist':
        d = json.load(open(R+'cases/checklist.json', encoding='utf-8'))
    else:
        d = json.load(open(R+f'criteria/{case}.json', encoding='utf-8'))
    return d['facts']
cases = sys.argv[1:] or ['closing','style','checklist','trip','bills']
for case in cases:
    facts = facts_of(case)
    main = [f['key'] for f in facts if f['main']]
    part = 'checklist' if case == 'checklist' else 'main'
    g = {r: json.load(open(A+f'grades/{case}.{r}.json', encoding='utf-8'))['outputs'] for r in ('r1','r2')}
    print('=====', case, 'main:', main)
    texts = collections.defaultdict(list)
    for arm in ('old','new'):
        tot = {'code':0,'r1':0,'r2':0}; n=0
        for rep in range(5):
            fn = f'{case}.analyst.{arm}.{rep}.json'
            path = A+f'{part}/runs/{fn}'
            d = json.load(open(path, encoding='utf-8'))
            k = inv.get(f'{part}/{fn}')
            code = k.split(':')[1]
            r1 = g['r1'][code]['facts']; r2 = g['r2'][code]['facts']
            m1 = sum(r1.get(m)=='right' for m in main); m2 = sum(r2.get(m)=='right' for m in main)
            mh = d['score'].get('main_held')
            tot['code']+=mh; tot['r1']+=m1; tot['r2']+=m2; n+=1
            h = hashlib.md5(d['body'].encode()).hexdigest()[:6]
            texts[(arm,h)].append(rep)
            print(f' {arm} {rep} {code} ended={d["ended"]} code_main={mh} r1={m1} r2={m2} body#{h}',
                  ' r1:', {m: r1.get(m) for m in main}, '\n      r2:', {m: r2.get(m) for m in main})
        print(f'  MEAN {arm}: code {tot["code"]/n} r1 {tot["r1"]/n} r2 {tot["r2"]/n} readers {(tot["r1"]+tot["r2"])/2/n}')
    print('  distinct bodies:', dict(texts))
