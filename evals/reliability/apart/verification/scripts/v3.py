import json, hashlib
base='evals/reliability/apart/main/runs/'
def h(x): return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True).encode()).hexdigest()[:12]
mats=set(); files=set(); tasks=set(); reqs=set(); plans=set()
for arm in ('old','new'):
    for r in range(5):
        d=json.load(open(f'{base}repair.analyst.{arm}.{r}.json',encoding='utf-8'))
        m=d['calls'][0]['messages']
        if arm=='old':
            sysc=m[0]['content']; i=sysc.index('[1] From'); mat=sysc[i:]; task=m[-1]['content']
        else:
            u=m[1]['content']; i=u.index('[1] From'); mat=u[i:]; task=m[-1]['content']
        mats.add((arm,h(mat),len(mat))); tasks.add(h(task)); files.add((arm,h(d['files']))); reqs.add(h(d['request']))
        p=dict(d['plan']); p.pop('run',None)
        plans.add((arm,h(p)))
        print(arm,r,'scans',d['scans'],'material',d['material'][:3] if d['material'] else d['material'],'model',d['model'])
print('materials',mats); print('tasks',tasks); print('files',files); print('requests',reqs); print('plans',plans)
o=json.load(open(base+'repair.analyst.old.0.json',encoding='utf-8'))['calls'][0]['messages']
n=json.load(open(base+'repair.analyst.new.0.json',encoding='utf-8'))['calls'][0]['messages']
a=o[0]['content'][o[0]['content'].index('[1] From'):]; b=n[1]['content'][n[1]['content'].index('[1] From'):]
print('material byte-identical:', a==b)
print('old system header:', repr(o[0]['content'][:o[0]['content'].index('[1] From')]))
print('new system:', repr(n[0]['content']))
print('new material header:', repr(n[1]['content'][:n[1]['content'].index('[1] From')]))
print(type(o[0]['content']))
