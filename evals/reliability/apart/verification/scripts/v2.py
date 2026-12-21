import json
base='evals/reliability/apart/main/runs/'
o=json.load(open(base+'repair.analyst.old.0.json',encoding='utf-8'))
n=json.load(open(base+'repair.analyst.new.0.json',encoding='utf-8'))
oc=o['calls'][0]; nc=n['calls'][0]
print('OLD reply type', type(oc['reply']), 'NEW reply', repr(nc['reply']))
print('schema same', oc['schema']==nc['schema'])
print(json.dumps(oc['schema'],indent=0)[:800])
for i,m in enumerate(oc['messages']):
    print('=== OLD',i,m['role']); print(m['content'])
for i,m in enumerate(nc['messages']):
    print('=== NEW',i,m['role']); print(m['content'])
print('=== OLD reply'); print(json.dumps(oc['reply'],ensure_ascii=False,indent=1))
