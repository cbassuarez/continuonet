"""Survey actual ascending openings in two panels with an unmodified reader."""
import json,sys,os
from pathlib import Path
from collections import Counter
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'round051'))
from panel import cases
def prompts():
    for i,r in enumerate(json.loads((D.parent/'round030/cues/frozen.json').read_bytes())['cases']):
        if r['cfg']['instrument']=='harpsichord':yield f'30-{i}',r['cfg']
    for j,(_,c) in enumerate(cases()):
        if c['instrument']=='harpsichord':yield f'51-{j}',c

def classify(p):
    import keyaudit,reader
    from r042 import memory42
    from r024.strokes import strokes24
    from r025.opening import execute25
    from r022.gesture.gesture22 import opening
    raw=reader.verified51(p)
    notes,tempo,ppq=keyaudit.decode(raw)
    clock=keyaudit.clock(tempo)
    events=[]
    for i,s in enumerate(p['structure']):
        j=s['event']
        if s['part']:continue
        a=round(p['bass'][j][1]*ppq)
        b=round((p['bass'][j+1][1] if j+1<len(p['bass']) else p['length'])*ppq)
        def sec(t):return (clock(t)-clock(a))/960000000
        keys=sorted((sec(t),m,sec(u)) for t,u,m,h in notes if h==2 and a<=t<b)
        observed=execute25.observed(s['b'],sec(b),[(m,t,u) for t,m,u in keys])
        if not observed:continue
        hits=[(t,m) for t,m,u in keys if m>=max(48,s['b']+3) and t<=min(.24,sec(b)-.061)]
        x,y,z=(h[0] for h in hits)
        row=dict(event=j,kind=observed[0],gaps=[(y-x)*1000,(z-y)*1000])
        try:
            strokes24._group(p,i,'rise')
            if j in memory42.protected(p):raise strokes24.Decline('protected')
            if sec(b)<.45:raise strokes24.Decline('short')
        except strokes24.Decline as ex:row.update(stop=str(ex))
        events.append(row)
    return events
def run(player):
    os.chdir(player)
    sys.path.insert(0,str(player))
    import reader
    rows=[]
    with (D.parents[1]/'local/round052/screen.jsonl').open('w') as out:
        for i,(name,cfg) in enumerate(prompts()):
            p=reader.chains(**cfg)
            r=dict(id=name,sha=p['round024']['sha256'],events=classify(p))
            rows.append(r)
            print(json.dumps(r),file=out,flush=True)
            if i in (47,127,255,303):print(i,Counter((p['kind'],p.get('stop','eligible')) for r in rows for p in r['events'] if 'stop' not in p or p['kind']=='up'),flush=True)
    (D/'screen.json').write_text(json.dumps(rows,indent=1)+'\n')
if __name__=='__main__':run(Path(sys.argv[1]).resolve())
