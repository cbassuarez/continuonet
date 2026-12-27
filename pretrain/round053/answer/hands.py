"""Exercise preview, turnover and measured memory of a delivered arrival."""
from pathlib import Path
import sys,json
from copy import deepcopy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from run import D,check,P,PIN
from collections import Counter
sys.path.append(str(check.PRE/'round042/guard'))
import proof
assert check.sha(Path(proof.__file__).read_bytes())=='42308bba654b0831876cc0c7234fb7c2bc22431b9b3049976b81e8eb3cbd8226'

def solve(cfg,keep,prior,ans):
    from r029 import join29
    from r038 import answer38
    from r031 import commit31
    from r042 import memory42
    request=dict(keep=keep,after=deepcopy(prior))
    try:
        opts={'answer':ans} if ans is not None else {}
        p=check.reader.chains(**cfg,continuation=request,**opts)
    finally:
        assert request==dict(keep=keep,after=prior)
        assert answer38._RESTORE.get() is None and commit31._window.get()==(None,None) and memory42._active.get() is None
    data=check.reader.verified53(p)
    notes,tempo,ppq=raw=check.keyaudit.decode(data)
    trace=p['round024']
    hand=trace['join29']
    assert hand['source']==check.sha(data)==trace['sha256']
    assert check.keyaudit.scan(*raw)['passed'] and check.substitution15.verify(*raw,p['fingering']['assignments'])
    assert check.mr09.verify(p,raw)==p['mr09']['joined'] and ppq==960
    token=hand['after']
    body=token['body']
    phys=body['physical']
    assert body['starts']==[0] and not body['closed'] and token['digest']==check.ledger24.fingerprint(body)
    assert hand['keep']==keep and hand['before']==(prior['digest'] if prior else None)
    assert hand['resolved']==(prior['body']['owed'] if prior else [])
    cut=round(p['bass'][keep][1]*ppq)
    assert phys['cut']==cut and phys['tempo']==[list(r) for r in tempo if r[0]<cut]
    actual=sorted(proof.note(r) for r in phys['rows'])
    wanted=sorted((a,min(cut,b),m,h) for a,b,m,h in notes if proof.clock(tempo,cut)-proof.clock(tempo,a)>9600000)
    assert wanted==actual and hand['notes']==len(actual)
    join29.complete(p,join29.sevenths(p,keep),phys['rows'])
    parts=deepcopy(phys['rows'])
    clock=phys['tempo']
    if prior:
        old=prior['body']['physical']
        pause=hand['pause_ms']
        start=old['cut']+pause
        clock=old['tempo']+([[old['cut'],960000]] if pause else [])+[[a+start,u] for a,u in clock]
        for r in parts:
            r['tick']+=start
            r['end']+=start
            if 'transfer' in r:
                for k in ('start','end'):r['transfer'][k]+=start
        parts=old['rows']+parts
    joint=sorted(proof.note(r) for r in parts),clock,ppq
    assert check.keyaudit.scan(*joint)['passed'] and check.substitution15.verify(*joint,parts)
    now=proof.feature_rows(p,actual,phys['tempo'],keep)
    history=proof.decode(body['history30'])
    earlier=proof.decode(prior['body']['history30']) if prior else []
    for u,v in zip(history,(earlier+now)[-16:],strict=True):
        if not u or not v:assert u is v
        else:
            assert u['written']==v['written']
            assert all(abs(x-y)<=2**-37+1.e-14 for x,y in zip(u['x'],v['x'],strict=True))
            assert all(float(x*2**36).is_integer() for x in u['x'])
    return p,hand

def compare_pair(a,b):
    p,j=a
    q,k=b
    x,y=[val['after']['body'] for val in (j,k)]
    log=q['round024']['answer38']
    assert log['reference']==p['round024']['sha256']
    row=dict(status=log['status'],token=k['after']['digest'],pause_ms=k['pause_ms'],edits=k['edits'])
    if log['status']=='declined':
        assert j==k and check.reader.verified53(p)==check.reader.verified53(q) and p['fingering']==q['fingering']
        row['reasons']=[r['reason'] for r in log['screen']+log['attempts'] if 'reason' in r]
    else:
        assert log['status']=='played'
        slot=log['slot']
        diff=check.compare(p,q,slot)
        assert diff['exact'] and not diff['outside'] and diff['same_left'] and diff['same_clock'] and diff['same_register']
        assert j['notes']+2==k['notes'] and all(j[a]==k[a] for a in ('before','keep','pause_ms','resolved','edits'))
        assert all(x[a]==y[a] for a in x if a not in ('physical','history30'))
        aa,bb=map(lambda v:v['physical'],(x,y))
        assert aa['tempo']==bb['tempo'] and aa['cut']==bb['cut']
        initial,final=[Counter(map(check.ledger24.canonical,v['rows'])) for v in (aa,bb)]
        add,remove=final-initial,initial-final
        assert add.total()==3 and remove.total()==1
        active=[i for i,(v,w) in enumerate(zip(x['history30'],y['history30'],strict=True)) if v!=w]
        assert all(i==slot+len(y['history30'])-j['keep'] for i in active)
        row.update(slot=slot,history_changed=active)
    return row

def main():
    out=check.start(P,53,PIN)
    out['test']=check.sha(Path(__file__).read_bytes())
    panel=check.read(check.PRE/'round038/transfer/panel.json')
    checks=out['checks']={}
    for i in (10,15):
        cfg=panel[i]['cfg']
        arm=checks[i]={}
        prior=None
        for keep,answers in [(16,[15,'restore']),(8,[7,15,'restore'])]:
            a=solve(cfg,keep,prior,None)
            log=arm[keep]=dict(ordinary=a[1]['after']['digest'])
            for choice in answers:
                b=solve(cfg,keep,prior,choice)
                row=log[str(choice)]=compare_pair(a,b)
                print(i,keep,choice,row,flush=True)
                if choice==15 and keep==16:
                    assert row['status']=='played'
                    hand=b[1]['after']
                if keep==8 and choice==15:assert row['status']=='declined'
            prior=json.loads(json.dumps(hand))
    (D/'hands.json').write_text(json.dumps(out,indent=1)+'\n')
if __name__=='__main__':main()
