"""Re-send kept messages to the local Ollama. Usage: send.py <label> <variant>. Writes scratch output only."""
import json, sys, requests, time
from pathlib import Path
OUT=Path(r'C:/Users/pados/AppData/Local/Temp/claude/5ece528f7519a88c/6488b2d8-c1fd-4e57-9450-3eb313c89fbf/scratchpad/verify')
R=Path('evals/reliability/apart/main/runs')
label,variant=sys.argv[1],sys.argv[2]
new=json.loads((R/'repair.analyst.new.0.json').read_text(encoding='utf-8'))['calls'][0]
old=json.loads((R/'repair.analyst.old.0.json').read_text(encoding='utf-8'))['calls'][0]
schema=new['schema']
nm=new['messages']; om=old['messages']
mat=nm[1]['content'][nm[1]['content'].index('MATERIAL:\n'):]  # 'MATERIAL:\n' + excerpts
if variant=='new': msgs=nm
elif variant=='old': msgs=om
elif variant=='apart_noframe':  # own turn, no framing instructions
    msgs=[nm[0],{'role':'user','content':mat},nm[2],nm[3]]
elif variant=='one_turn':  # new system + framing + material + task in one user message, no ack
    msgs=[nm[0],{'role':'user','content':nm[1]['content']+'\n\n'+nm[3]['content']}]
else: raise SystemExit('unknown')
body={'model':'noir','messages':msgs,'format':schema,'stream':False,'options':{'temperature':0},'think':False}
t=time.time()
rep=requests.post('http://127.0.0.1:11434/api/chat',json=body,timeout=600).json()
c=rep['message']['content']
try: json.loads(c); ok=True
except ValueError: ok=False
res={'label':label,'variant':variant,'read':rep.get('prompt_eval_count'),'written':rep.get('eval_count'),'done_reason':rep.get('done_reason'),'valid_json':ok,'chars':len(c),'seconds':round(time.time()-t,2),'content':c}
(OUT/f'send_{label}.json').write_text(json.dumps(res,ensure_ascii=False,indent=1),encoding='utf-8')
print({k:v for k,v in res.items() if k!='content'})
