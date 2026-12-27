"""Two ordinary histories, two intervening statements in common, one return."""
import sys,json,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sections106 import *
from panel104 import adapter,patch,reading
score=dict(text='C3*2 F3*2 | D3*2 E3*2 | A2*2 D3*2 | G2*2 C3*2',meter='4/4',key='C',style='air',
    instrument='harpsichord',timing='auto',bpm=97,school='continuo',closing='key',florid=1,passes=1)
seeds=[(790005,790026),(790011,)*2,(790019,)*2,(790008,)*2]
def test(v):
    spec=run.init(v)
    import reader
    from r024.ledger24 import fingerprint
    from r029.join29 import state_of
    from r106 import form106
    from r054 import perform54
    realize,code=adapter()
    def request(seed,h):
        c=continued(dict(score,seed=seed),h)
        root=reader.chains;seen=[]
        def play(*a,**kw):
            p=root(*a,**kw);seen.append(p)
            return p
        with patch.object(reader,'chains',play): response=json.loads(realize(json.dumps(c)))
        assert 'error'not in response,response.get('error')
        p,=seen
        doc=audit(p,c);t=p['round024']
        assert doc['midi']==response['sha256']
        join=response['join29'];assert join['keep']==8 and join['before']==(h and h['digest'])
        after=join['after'];body=state_of(after)
        assert after['digest']==t['join29']['after']['digest']
        issued=body['physical']
        data={k:doc.get(k)for k in ('seed','midi','wanted','played','notes','seconds','n','runs')}
        data.update(notes=pan.fp(response['notes']),hand=pan.fp(issued),gap=join['pause_ms'],
            edits=join['edits'],observed=doc['history'][0]['played'])
        assert data['observed']==body['form106']['past'][-1]
        return after,data,p
    def pair(z):
        return [k for k in z[0]['body']if z[0]['body'][k]!=z[1]['body'].get(k)]
    histories=[None,None]
    stages=[]
    sources=[]
    for i,both in enumerate(seeds):
        if i==3:before=histories
        result=[request(s,h)for s,h in zip(both,histories,strict=True)]
        histories,rows,pieces=map(list,zip(*result,strict=True))
        delta=pair(histories)
        if i in (1,2):
            assert rows[0]==rows[1],(i,rows)
        if i==2:
            assert delta==['form106'] and len(histories[0]['body']['history30'])==16
            past=[h['body']['form106']for h in histories]
            assert past[0]['score']==past[1]['score'] and past[0]['past'][1:]==past[1]['past'][1:]
        if i in (0,3):
            assert bool(rows[0]['played'])==(i==0) and bool(rows[1]['played'])==(i==3)
            assert rows[0]['midi']!=rows[1]['midi'] and rows[0]['notes']!=rows[1]['notes']
        stages.append(dict(stage=i+1,readings=rows,different=delta))
        sources.append(pieces)
        print(i,delta,[r['played']for r in rows],flush=True)
    # Controls use deletions only. Neither test creates a fictitious played gesture.
    retained=copy.deepcopy(before)
    for r in retained:
        del r['body']['form106']['past'][0]
        r['digest']=fingerprint(r['body'])
    assert retained[0]==retained[1]
    _,forgot,_=request(seeds[-1][0],retained[0])
    assert forgot==stages[-1]['readings'][1]
    # Reject a modified record even in the remote history; reject a malformed entry
    # even if an external caller reserializes it with a new digest.
    for redigest in (False,True):
        test=copy.deepcopy(before[0])
        test['body']['form106']['past'][0][1]=12345 if redigest else 112
        if redigest:test['digest']=fingerprint(test['body'])
        try:state_of(test)
        except ValueError:pass
        else:raise AssertionError('accepted invalid variation')
    for i in (0,3):
        p=sources[i][0];p['round024']['variation106'][0]['played'][1]+=1
        try:reader.verified24(p)
        except ValueError:pass
        else:raise AssertionError('edited realization still verified')
    doc=dict(archive=spec['after_sha256'],adapter=code,score=score,stages=stages,unchanged=16,
             withheld=forgot['midi'],rejects=4)
    save(D.parent/('round'+v)/'history.json',doc)
if __name__=='__main__':test(sys.argv[1])
