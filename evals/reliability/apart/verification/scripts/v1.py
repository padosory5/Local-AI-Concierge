import json, glob, os, hashlib
base='evals/reliability/apart/main/runs/'
for arm in ('old','new'):
    for r in range(5):
        p=f'{base}repair.analyst.{arm}.{r}.json'
        d=json.load(open(p,encoding='utf-8'))
        cs=d['calls']
        print(arm,r,d['ended'],d['at'],'calls',len(cs),[ (c['read'],c['written'],c['read']+c['written']) for c in cs], d['switches']['documents'], d['layouts'], 'attempt',d['attempt'],'invalid',repr(d['invalid']))
        for c in cs:
            print('   settings',c['settings'],'kind',c['kind'],'model',c['model'], 'reply sha', hashlib.sha256(json.dumps(c['reply'],ensure_ascii=False,sort_keys=True).encode()).hexdigest()[:12], 'replylen', len(json.dumps(c['reply'],ensure_ascii=False)))
            msgs=c['messages']
            print('   msg sha', hashlib.sha256(json.dumps(msgs,ensure_ascii=False).encode()).hexdigest()[:12], 'roles',[m['role'] for m in msgs], [len(m['content']) for m in msgs])
        evs=[e for e in d['events'] if e.get('type') in ('Failed','Finished')]
        for e in evs:
            if e['type']=='Failed':
                print('   FAILED', {k:(v if k!='text' else v[:300]) for k,v in e.items() if k not in ('run',)})
            else:
                print('   FINISHED cut_off', e.get('coverage',{}).get('cut_off'))
