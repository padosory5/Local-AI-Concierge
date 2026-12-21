import json, hashlib, glob, os
def h(x): return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True).encode()).hexdigest()[:10]
R='evals/reliability/apart/'
# every analyst run in every part: are repeats identical per (case/line, arm)?
groups={}
for part in ('main','checklist','note','plants','held-out'):
    for p in glob.glob(R+part+'/runs/*.json'):
        n=os.path.basename(p)[:-5].split('.')
        if 'analyst' not in n: continue
        rep=n[-1]; arm=n[-2]; way=n[-3]; case='.'.join(n[:-3])
        d=json.load(open(p,encoding='utf-8'))
        docs=[c for c in d['calls'] if c['kind']=='form' and 'used' in (c.get('schema') or {}).get('properties',{})]
        sig=tuple((h(c['messages']),h(c['reply']),c['read'],c['written']) for c in docs)
        groups.setdefault((part,case,way,arm),[]).append((rep,d['ended'],sig, d['calls'][0].get('at') if d['calls'] else None, d['at']))
for k,v in sorted(groups.items()):
    if k[2]!='analyst': continue
    sigs=set(x[2] for x in v)
    if len(sigs)>1:
        print(k)
        for x in sorted(v): print('   ',x[0],x[1],x[2],x[4])
# cutoffs across all analyst-way runs
cut={'old':0,'new':0}
for part in ('main','checklist','note','plants','held-out'):
    for p in glob.glob(R+part+'/runs/*.json'):
        n=os.path.basename(p)[:-5].split('.')
        if n[-3] not in ('analyst','analyst-writer'): continue
        d=json.load(open(p,encoding='utf-8'))
        for c in d['calls']:
            if (c.get('read') or 0)+(c.get('written') or 0)>=4096:
                cut[n[-2]]+=1; print('CUT',part,os.path.basename(p),c['kind'],c['read'],c['written'],d['ended'])
print(cut)
