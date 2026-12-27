"""Check every possible threshold crossing of the grid variants on unaltered R026."""
import sys,os,json
from pathlib import Path
from collections import Counter
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import quant27 as fit
import playback as prev
from playback import echo_panel as panel


def cadence(p):
    import reader,keyaudit
    notes,tempo,ppq=keyaudit.decode(reader.verified26(p))
    starts=[round(t*ppq) for m,t,*extra in p['bass']]+[round(p['length']*ppq)]
    n=sum(s['cycle']==0 and s['part']==0 for s in p['structure'])
    protected=set(range(n*len(p['plans']),len(p['bass'])))
    protected.update(p['structure'][r[k]]['event'] for r in p['cadential']['cadences']
                     for k in ('approach','arrival'))
    for r in p['round024']['details'].get('approaches',()):
        protected.update([r['event'],r['event']+1])
    indices=sorted(k for k in protected if k+1<len(starts))
    return {i:[n for n in notes if n[0]<starts[i+1] and n[1]>starts[i]] for i in indices}


def intervention(cfg,p,event,delta):
    from r025.returns import echo25
    import reader
    original=echo25.adjust
    def adjust(self,i,head,z):
        z=original(self,i,head,z)
        if head==1 and self.env.sl[i].event==event and self.log[-1].get('echo25'):
            return [z[0],z[1]-delta/2,z[2]+delta/2]
        return z
    with reader._LOCK,echo25.matched(p),patch.object(echo25,'adjust',adjust):
        try:
            q=reader.chains(**cfg,repeat={'trace':True})
        except reader.NoReading:
            return dict(status='refused')
    if reader.verified26(q)==reader.verified26(p):
        return dict(status='same')
    report=panel.compare(p,q,event)
    required=('prefix','complete_prior','clock','tempo','fingers','left','left_fingers',
              'registration','bass','seed','omit','before')
    failed=[k for k in required if not report[k]]
    if not report['distinct'] or not q['voicelines'][event].get('echo25'):
        failed.append('target')
    a,b=cadence(p),cadence(q)
    return dict(status='withheld' if failed else 'accepted',failed=failed,
                cadence=[i for i in sorted(set(a)|set(b)) if a.get(i)!=b.get(i)],
                midi=q['round024']['sha256'])


def main(player):
    sys.path.insert(0,str(player))
    os.chdir(player)
    import reader
    assert reader.chains is reader.round026
    weights=fit.models(json.loads((HERE/'results.json').read_bytes()))
    frozen={tuple(r[k] for k in ('case','seed','event')):r for r in json.loads(
        (fit.run.OUT/'playback.json').read_bytes())}
    trials=[]
    totals={k:Counter() for k in weights}
    for case in ('steps','long'):
        stable=False
        for seed in range(25121,25153):
            cfg=panel.config(case,seed)
            p=reader.chains(**cfg,repeat={'trace':True})
            x=prev.history(p)
            for v in p['voicelines']:
                if not v.get('echo25'):
                    continue
                event=v['echo25'][0]['event']
                earlier=frozen.pop((case,seed,event))
                assert earlier['source']==p['round024']['sha256']
                offsets={k:prev.correction(x[:event],{a:b.tolist() for a,b in w.items()},'full') for k,w in weights.items()}
                assert abs(offsets['post8']-earlier['offsets']['packed'])<1e-10
                cross={k:bool(prev.possible(seed,v,d)) for k,d in offsets.items()}
                if not any(cross.values()) and stable:
                    continue
                stable|=not any(cross.values())
                result={k:intervention(cfg,p,event,d) for k,d in offsets.items()}
                for name,r in result.items():
                    if not cross[name]:
                        assert r['status']=='same'
                    for label in ('accepted','withheld','refused','same'):
                        totals[name][label]+=int(r['status']==label)
                    def released(row):
                        return row.get('midi') if row['status']=='accepted' else None
                    totals[name]['candidate_disagrees']+=r.get('midi')!=result['full'].get('midi')
                    totals[name]['released_disagrees']+=released(r)!=released(result['full'])
                    totals[name]['cadence_changes']+=bool(r.get('cadence') and released(r))
                    def guarded(row):
                        return None if row.get('cadence') else released(row)
                    totals[name]['after_ending_check']+=bool(guarded(r))
                    totals[name]['guarded_disagrees']+=guarded(r)!=guarded(result['full'])
                trials.append(dict(case=case,seed=seed,event=event,cross=cross,results=result))
        print(case,len(frozen),len(trials),flush=True)
    assert not frozen
    fit.old.save(HERE/'play.json',dict(player=player.name,totals=totals,trials=trials))
    print(totals)


if __name__=='__main__':
    main(Path(sys.argv[1]).resolve())
