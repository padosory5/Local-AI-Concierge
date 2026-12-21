import json
R='evals/reliability/apart/'
raw=json.load(open(R+'trace-repair/raw_replies.json',encoding='utf-8'))
mr=json.load(open(R+'trace-repair/more_room.json',encoding='utf-8'))
a=raw['repair.analyst.new.0']['content']; b=mr['content']
for r in range(5):
    d=json.load(open(R+f'main/runs/repair.analyst.new.{r}.json',encoding='utf-8'))
    t=d['why']; pre=t[len('The model did not return valid JSON: '):]
    print(r, 'failed prefix == raw[:200]:', pre==a[:200], len(pre))
old=json.load(open(R+'main/runs/repair.analyst.old.0.json',encoding='utf-8'))['calls'][0]['reply']
oraw=raw['repair.analyst.old.0']['content']
print('old raw parses to kept reply:', json.loads(oraw)==old)
i=next((k for k in range(min(len(a),len(b))) if a[k]!=b[k]),None)
print('4096 vs 8192 diverge at char',i,'of',len(a),len(b))
print('common:',repr(a[max(0,i-300):i]))
print('4096 then:',repr(a[i:i+200]))
print('8192 then:',repr(b[i:i+200]))
print('4096 tail:',repr(a[-400:]))
# count re-evaluation markers
import re
for nm,t in (('old',oraw),('new4096',a),('new8192',b)):
    print(nm,len(t),'Wait',len(re.findall(r'\bWait\b',t)),'Re-',len(re.findall(r'[Rr]e-?evaluat|[Rr]e-?calculat|[Rr]e-?verify|Correction',t)),'No,',t.count('No,'))
env=json.load(open(R+'environment.json',encoding='utf-8'))
print(json.dumps(env,indent=1)[:1500])
import os
print(os.listdir(R+'main'))
if os.path.exists(R+'excluded.json'): print(open(R+'excluded.json',encoding='utf-8').read()[:2000])
