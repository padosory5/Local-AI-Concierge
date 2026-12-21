import json, sys
A = 'C:/Users/pados/localProj/Local-AI-Concierge/evals/reliability/apart/'
case = sys.argv[1]; reps = sys.argv[2].split(',') if len(sys.argv)>2 else ['0']
part = 'checklist' if case=='checklist' else 'main'
showfiles = True
for arm in ('old','new'):
    for rep in reps:
        d = json.load(open(A+f'{part}/runs/{case}.analyst.{arm}.{rep}.json', encoding='utf-8'))
        if showfiles:
            print('######## FILES')
            for fn, t in d['files'].items(): print('---', fn); print(t)
            showfiles = False
        print(f'######## {arm} {rep} ended={d["ended"]}')
        print('--- FINAL:'); print(d['final'])
        if d['final'] != d['body']:
            print('--- BODY:'); print(d['body'])
