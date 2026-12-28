"""Mechanical transfer panel. No search over seeds or fitting to the results."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from leonarda_hand_audit import request, bridge
from checkpoint import ROUND


def main():
    assert ROUND=='115'
    base=dict(request(),closing='key',seed=42017,tries=1)
    api=bridge()
    import assess10,figcheck,figures,keyaudit,substitution15
    model=api['pedal_improv']
    read=api['reader'].chains
    reports=[]
    # Each exercise is a tonic pedal with subsequent dominant and return.
    # Keep whole score cases including declines and failures for inspection.
    for key,root,fifth in [('C','C3','G2'),('F','F3','C3'),('Gm','G2','D3:#3')]:
        for meter,bar in [('4/4',4),('3/4',3),('6/8',3)]:
            for fig in ('_','53','6','63','held'):
                note=root+('' if fig in ('_','held') else ':'+fig)
                first=[note+'*'+str(4*bar)] if fig=='held' else [note+'*'+str(bar)]*4
                text=' | '.join(first+[fifth+'*'+str(bar),root+'*'+str(bar)])
                for instrument in ('organ','harpsichord'):
                    spec=dict(base,text=text,instrument=instrument,key=key,meter=meter)
                    slots=figures.read(text,key,bar)['slots'][:len(first)]
                    counts=model.grid(slots,spec,bar)
                    expected={'3/4':3,'6/8':2,'4/4':2}[meter]
                    assert counts==([4*expected] if fig=='held' else [1,expected,expected,1]),counts
                    attempts=[]
                    def capture(**kw):
                        row={'text':kw['text']}
                        attempts.append(row)
                        try:
                            row['p']=read(**kw)
                            return row['p']
                        except Exception as exc:
                            row['error']=f'{type(exc).__name__} {str(exc)[:140]}'
                            raise
                    with patch.object(api['reader'],'chains',capture):
                        r=json.loads(api['realize'](json.dumps(spec)))
                    entry=dict(key=key,meter=meter,fig=fig,instrument=instrument,text=text,parts=counts,
                               declined=[x['error'] for x in attempts if 'error' in x])
                    reports.append(entry)
                    if 'error' in r:
                        entry.update(error=r['error'])
                        continue
                    entry.update(used=attempts[-1]['text']!=text,sha=r['sha256'])
                    p=attempts[-1]['p']
                    midi=assess10.encode(p)
                    assert sha256(midi).hexdigest()==r['sha256'] and r['seed']==base['seed']
                    assert substitution15.verify(*keyaudit.decode(midi),p['fingering']['assignments'])
                    check=figcheck.check(text,p['sig'],p['events'],.01)
                    assert not check['misses'] and check['bass']['pitches_and_onsets_match']
                    assert len(r['bass'])==len(first)+2
                    sounds=[x for x in p['structure'] if x['event']<len(first)]
                    grips=[sorted({m%12 for m in x['voicing']}) for x in sounds]
                    attacks=[x for x in p['actions'] if x['event']<len(first) and x['hand']=='R']
                    entry.update(hits=check['hits'],voicedChanges=sum(a!=b for a,b in zip(grips,grips[1:])),
                                 attacks=len(attacks),pitches=len({x['m']%12 for x in attacks}))
    totals=Counter('error' if 'error' in r else 'fallback' if not r['used'] else
                   'moved' if r['voicedChanges'] else 'unchanged' for r in reports)
    assert len(reports)==90
    for f in ('_','53','6','63','held'):
        subset=[r for r in reports if r['fig']==f]
        print(f,len(subset),'readings',sum(r.get('used',False) for r in subset),'accepted',
              sum(r.get('voicedChanges',0)>0 for r in subset),'moving',flush=True)
    print(totals,flush=True)
    path=HERE.parents[1]/'pretrain/instrument_practice/pedal_transfer.json'
    fixed={k:v for k,v in base.items() if k not in ('instrument','meter','text','key')}
    path.write_text(json.dumps(dict(seed=base['seed'],base=fixed,counts=totals,cases=reports),indent=2)+'\n')
    assert totals['moved']==len(reports),totals


if __name__=='__main__':
    main()
