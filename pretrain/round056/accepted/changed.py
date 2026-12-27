"""Inspect the changed accepted cases only, against prior exact stored ledger hashes."""
from collections import Counter
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import run
from run import D,OUT,audit,write
from check import source_document

def summarize(before,after):
    def counter(x,hand,kind):
        return Counter(kind(v) for v in x['contacts'] if v['hand']==hand)
    def delta(hand,kind):
        a,b=[counter(x,hand,kind) for x in (before,after)]
        return [(a-b).total(),(b-a).total()]
    def summarize_hand(hand):
        return {k:delta(hand,fn) for k,fn in {
            'attack_tick':lambda v:v['start'],
            'pitch':lambda v:v['pitch'],
            'tick_pitch':lambda v:(v['start'],v['pitch']),
            'release_pitch':lambda v:(v['stop'],v['pitch']),
            'fingers':lambda v:(v['start'],v['pitch'],v['physical']['finger'],audit.digest(v['physical']['transfer']))
        }.items()}
    assert all(before[k]==after[k] for k in ('instrument','primary','registration','seed','school','ppq'))
    assert [(e['tick'],e['pitch']) for e in before['events']]==[(e['tick'],e['pitch']) for e in after['events']]
    assert [v['cadences'] for v in before['events']]==[v['cadences'] for v in after['events']]
    assert len(before['tempo'])==len(after['tempo'])
    assert all(before['summary']['physical'][k]==after['summary']['physical'][k] for k in ('missing','unresolved_exact'))
    def contacts(z):
        return {(n['start'],n['pitch']):(n['stop'],n['physical']['finger'],n['physical']['transfer'])
                for n in z['contacts'] if n['hand']=='L'}
    x,y=contacts(before),contacts(after)
    assert x.keys()==y.keys()
    edits=[dict(tick=t,on_key=m,prior=x[t,m],actual=y[t,m]) for t,m in sorted(x) if x[t,m]!=y[t,m]]
    return dict(left=summarize_hand('L'),right=summarize_hand('R'),lower_edits=edits,
        contacts=[len(v['contacts']) for v in (before,after)],
        changed_tempo_segments=sum(a!=b for a,b in zip(before['tempo'],after['tempo'],strict=True)),
        changed_grips=sum(a['voicing']!=b['voicing'] for a,b in zip(before['slots'],after['slots'],strict=True)),
        changed_slots=before['slots']!=after['slots'],
        changed_fields=sorted(k for k in before if before[k]!=after[k]),
        before=before['midi'],after=after['midi'])

def main():
    assert sys.dont_write_bytecode and __debug__
    result=json.loads((D/'results.json').read_bytes())
    old=run.read('direct.json')
    rows=json.loads((OUT/'direct.json').read_bytes())
    assert run.sequence(rows)==result['direct']['after']
    # Resolve the sealed model actually tested, even if the current candidate pointer moves.
    receipt=result['player']
    name='player-'+receipt['model'][:12]
    info=dict(source=name,after_sha256=receipt['archive'],parent=result['prior']['archive'],
              size=(OUT.parent/(name+'.zip')).stat().st_size,files=receipt['members'],checkpoint=receipt['model'])
    target=run.install(info,run.read('results.json'))
    assert result['player']==target
    cases,_=run.fixtures()
    info=[]
    assert result['direct']['changed']==result['direct']['changed_ledger']==result['bridge']['changed']
    assert result['bridge']['changed']==result['bridge']['changed_midi']
    for i in result['direct']['changed']:
        old_doc=source_document(old[i])
        case,_=cases[i]
        p=audit.reader.chains(**case['config'])
        replay=run.legal(p,old[i]['seed'])
        assert replay['ledger']==rows[i]['ledger'] and replay['sha256']==rows[i]['sha256']
        doc=json.loads(audit.stable(audit.reader.performance(p)))
        info.append(dict(index=i,label=rows[i]['label'],seed=rows[i]['seed'],meter=rows[i]['meter'],
                       instrument=doc['instrument'],**summarize(old_doc,doc)))
    write(D/'changed.json',info)
    for v in info:print(v)
if __name__=='__main__':main()
