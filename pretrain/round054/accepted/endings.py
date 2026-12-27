"""Repeat the changed and declined native calls. Compare actual final keys with R053."""
from pathlib import Path
import json,sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from check import audit,baseline,source_document,write,OUT,CANDIDATE,SHA,fingerprint

def contact(c):
    return (c['pitch'],c['stop'],c['physical']['finger'],fingerprint(c['physical']['transfer']))

def main():
    _,cases,_=baseline()
    direct=json.loads((OUT/'direct.json').read_bytes())
    assert audit.hash_bytes(CANDIDATE.with_suffix('.zip').read_bytes())==SHA
    archive=audit.player(CANDIDATE,54)
    details=[]
    for i,((case,prior),info) in enumerate(zip(cases,direct,strict=True)):
        if info['intent']=='none':continue
        original=source_document(prior)
        p=audit.reader.chains(**case['config'])
        doc=json.loads(audit.stable(audit.reader.performance(p)))
        assert fingerprint(doc)==info['ledger']
        assert audit.hash_bytes(audit.reader.verified54(p))==info['sha256']
        trace=p['round024']['performance54']
        assert trace['reference']==prior['sha256'] and not trace['explicit']
        result=dict(i=i,panel=case['panel'],label=case['label'],seed=p['seed'],status=trace['status'],
                    requested=trace.get('wanted_end'),refusals=trace['attempts'])
        details.append(result)
        if trace['status']=='declined':
            assert doc==original
            continue
        assert trace['ending']['mode']=='spread'
        cutoff=original['events'][-1]['tick']
        assert doc['slots']==original['slots'] and doc['tempo']==original['tempo']
        def partition(ledger):
            frozen=[]
            opening={}
            for c in ledger['contacts']:
                if c['hand']=='L' or c['start']<cutoff:
                    frozen.append((c['start'],*contact(c)))
                else:
                    assert contact(c) not in opening
                    opening[contact(c)]=c
            return sorted(frozen),opening
        left,a=partition(original)
        right,b=partition(doc)
        assert left==right and set(a)==set(b)
        assert min(c['start'] for c in a.values())==min(c['start'] for c in b.values())
        moved=[k for k in a if a[k]['start']!=b[k]['start']]
        assert moved and all(a[k]['kind']!='resolution' for k in moved)
        assert all(a[k]['off_ms']==b[k]['off_ms'] for k in a)
        deltas=[round(b[k]['on_ms']-a[k]['on_ms'],3) for k in moved]
        result.update(frozen=len(left),onset_changes_ms=deltas,settle=round(trace['ending']['settle_ms'],3),
                      ring=round(trace['ending']['ring_ms'],3))
    print(details)
    write(D/'endings.json',dict(package=archive,checks=details))
if __name__=='__main__':main()
