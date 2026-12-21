import json, os
R='evals/reliability/'
key=json.load(open(R+'apart/key.json',encoding='utf-8'))
def mains(case):
    c=json.load(open(R+f'criteria/{case}.json',encoding='utf-8'))
    return [f['key'] for f in c['facts'] if f['main']]
res={}
for case in ('trip','repair','bills','handbook','suppliers'):
    m=mains(case)
    grades={rd: json.load(open(R+f'apart/grades/{case}.{rd}.json',encoding='utf-8'))['outputs'] for rd in ('r1','r2')}
    for arm in ('old','new'):
        rows=[]
        for code,f in key.items():
            pack,cd=code.split(':',1)
            if pack!=case: continue
            name=os.path.basename(f)
            parts=name.split('.')
            if parts[1]!='analyst' or parts[2]!=arm: continue
            pt,fn=f.split('/',1); run=json.load(open(R+'apart/'+pt+'/runs/'+fn,encoding='utf-8'))
            per=[]
            for rd in ('r1','r2'):
                g=grades[rd][cd]['facts']
                missing_keys=[k for k in m if k not in g]
                right=sum(1 for k in m if g.get(k)=='right'); wrong=sum(1 for k in m if g.get(k)=='wrong')
                per.append((right,wrong,missing_keys))
            rows.append((name,run['ended'],run['calls'][0]['read'] if run['calls'] else None,[ (c['read'],c['written']) for c in run['calls']],per))
        rows.sort()
        n=len(m)
        right=sum(p[0] for r in rows for p in r[4])/(2*len(rows))/n*100
        wrong=sum(p[1] for r in rows for p in r[4])/(2*len(rows))/n*100
        res[(case,arm)]=(right,wrong)
        print(case,arm,'mains',n,'runs',len(rows),'right%%=%.2f wrong%%=%.2f'%(right,wrong))
        for r in rows: print('   ',r[0],r[1],r[3],[(p[0],p[1]) for p in r[4]], [p[2] for p in r[4] if p[2]])
def kind(cases,arm): 
    return sum(res[(c,arm)][0] for c in cases)/len(cases), sum(res[(c,arm)][1] for c in cases)/len(cases)
for cases in (('trip','repair','bills'),('trip','bills'),('handbook','suppliers')):
    o=kind(cases,'old'); n=kind(cases,'new')
    print(cases,'right old %.2f new %.2f fall %.2f | wrong old %.2f new %.2f rise %.2f'%(o[0],n[0],o[0]-n[0],o[1],n[1],n[1]-o[1]))
# repair with new failures replaced by old's value
o=kind(('trip','repair','bills'),'old')
alt=(res[('trip','new')][0]+res[('repair','old')][0]+res[('bills','new')][0])/3
print('if repair new == repair old: right new %.2f fall %.2f'%(alt,o[0]-alt))
