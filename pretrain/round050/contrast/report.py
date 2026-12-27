"""Read all ordinary pairs and count the entire screen, keeping the extension distinct."""
from collections import Counter
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import screen as s
from extra import extra

def changed(a,b):
    return [n for n in a if n not in b]

def clock_ms(tempo,t):
    return sum((min(t,e)-x)*mpb for (x,mpb),(e,_) in zip(tempo,tempo[1:]+[[t,0]]) if x<t)/960000

def decision(seed):
    traces=json.loads((s.OUT/f'trace-{seed}.json').read_bytes())
    pair=[r['steps'] for r in traces]
    for i,(a,b) in enumerate(zip(*pair)):
        assert a['stage']==b['stage']
        if a['stage']!='draw':continue
        assert a['noise']==b['noise']
        if a['chosen']==b['chosen']:continue
        votes=[z[i+1] for z in pair]
        assert all(v['stage']=='vote' and v['head']==a['head'] for v in votes)
        assert all(abs(x-y-u+v)<1e-12 for x,y,u,v in zip(a['logits'],b['logits'],*(q['tilt'] for q in votes),strict=True))
        return dict(sha=[r['sha'] for r in traces],slot=a['slot'],head=a['head'],votes=votes,
                    noise=a['noise'],logits=[a['logits'],b['logits']],
                    local_retries=[[z for z in seq if z['stage']=='committed' and z['trial']] for seq in pair])
    raise AssertionError

def comparison(r):
    a,b=r['a'],r['b']
    cfg=r['cfg']
    d=decision(cfg['seed'])
    assert d['sha']==[a['sha'],b['sha']]
    ticks=[round(t*960) for _,t,_,_ in a['bass']]
    def delta(t):return round(clock_ms(a['tempo'],t)-clock_ms(b['tempo'],t),4)
    slot=d['slot']
    changes=sorted(set(n[0] for n in changed(a['read'],b['read'])+changed(b['read'],a['read'])))
    assert changes[0]==slot
    assert all(delta(t)==0 for t in ticks[:slot+2])
    return dict(id=r['id'],cfg=cfg,decision=d,slot_changes=changes,
                event_clock_diff_ms=list(map(delta,ticks)),
                max_abs_clock_diff_ms=max(abs(delta(t)) for t in ticks+[ticks[-1]+2880]),
                lead_ms=clock_ms(a['tempo'],ticks[slot]),
                actions_at_first=[[n for n in v['read'] if n[0]==slot] for v in (a,b)],
                later_assignment_equal=[x for x in a['rows'] if x['tick']>=ticks[slot+1]]==
                                       [x for x in b['rows'] if x['tick']>=ticks[slot+1]],
                left_differences=[[n for n in changed(v['notes'],w['notes']) if n[-1]!=2] for v,w in [(a,b),(b,a)]])
def panel(jobs):
    count=Counter()
    failed=[]
    aliases={}
    contrasts=[]
    for k,seed,meter in jobs:
        ident=f"{k+1}-{meter[0]}-{seed}"
        r=json.loads((s.OUT/f'{ident}.json').read_bytes())
        a,b=r['a'],r['b']
        assert r['cfg']['text']==s.GRIDS[k]
        aliases.update(r['aliases'])
        count['requested']+=1
        if 'error' in a or 'error' in b:
            failed.append(dict(id=ident,reasons=[v.get('message') for v in (a,b)]))
            continue
        count['played']+=1
        assert (a['style'],b['style'])==s.NAMES[meter]
        assert a['meter']==b['meter']==list(map(int,meter.split('/')))
        assert a['bass']==b['bass'] and a['registration']==b['registration']
        assert all(x['applied'] and x['sig']==meter for v in (a,b) for x in v['gates'])
        for n,track in [('bass',0),('other_left',1),('right',2)]:
            count[n+'_changed']+= [x for x in a['notes'] if x[-1]==track]!=[x for x in b['notes'] if x[-1]==track]
        count['approved']+=all(q['judge']=='accepted' for q in (a,b))
        count['midi_changed']+=a['sha']!=b['sha']
        count['tempo_changed']+=a['tempo']!=b['tempo']
        count['assignments_changed']+=a['rows']!=b['rows']
        for head in (1,2):
            def votes(q):
                return {x['slot']:x for x in q['gates'] if x['head']==head}
            x,y=votes(a),votes(b)
            count[f'head{head}_shared']+=bool(x.keys()&y.keys())
            count[f'head{head}_p_changed']+=any(x[j]['p']!=y[j]['p'] for j in x.keys()&y.keys())
        if a['sha']!=b['sha']:contrasts.append(comparison(r))
    assert all(v['identical'] and v['sha'] for v in aliases.values())
    return dict(counts=count,aliases=aliases,contrasts=contrasts,failed=failed)

if __name__=='__main__':
    report={'archive':s.ZIP,'exercises':s.GRIDS}
    for meter in s.NAMES:
        report[meter]=panel([r for r in s.jobs() if r[-1]==meter])
    report['3/4 extra']=panel(extra())
    for k,v in report.items():
        if not isinstance(v,dict):continue
        print(k,v['counts'])
        for row in v['contrasts']:
            print(row['id'],row['lead_ms'],row['max_abs_clock_diff_ms'],row['slot_changes'],row['later_assignment_equal'])
    (s.D/'results.json').write_text(json.dumps(report,indent=1,allow_nan=False)+'\n')
