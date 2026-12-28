"""Reproduce the selected demonstrations. These are exposed examples, never preference tests."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from auditions172 import score,run,save,D,L,one

DEMO=[('ornament',0,8,0),('lower',0,9,0),('quiet',1,2,0),
      ('fifth',2,23,1),('sixth',2,23,1),('pulse',3,44,6),
      ('measure',4,50,3),('held',6,0,2)]

def take(version):
    assert version in ('167','172')
    spec=run.init(version)
    import reader
    bank=dict(checkpoint=spec['checkpoint'],takes={})
    doc=dict(checkpoint=spec['checkpoint'],cases={},matched=[],declined=[])
    for label,j,k,i in DEMO:
        c=score(j,k)
        if label=='sixth':
            c['text']=c['text'].replace('F2*3','F2:6*3')
        key='source-r172-'+label
        try: summary,p,t=one(c)
        except reader.NoReading:
            if version!='167' or label!='held':raise
            doc['declined'].append(key)
            continue
        z=summary['rows'][i]
        a=z['start']
        b=summary['rows'][i+(label=='held')]['end']
        witness=[n for act,n in zip(p['actions'],t['notes'],strict=True)
                 if act['hand']=='R' and n[1]<b-1e-8 and n[2]>a+1e-8]
        assert witness
        if label in ('fifth','sixth'):
            pcs={m%12 for _,_,m in z['played']}
            if label=='sixth' or version=='167':assert 2 in pcs and 0 not in pcs,pcs
            else:assert 0 in pcs and 2 not in pcs,pcs
        if version=='172':
            if j<2:
                proposal=z['gesture']
                assert proposal and len(proposal['notes'])<=len(proposal['replaced'])
                # A continuing key may outlive the slot. Check the physical length through the boundary.
                span=round(p['structure'][i]['d']*960)
                assert all(any(on==s and keyno==m and min(lift,span)==e
                               for on,lift,keyno in z['played']) for s,e,m in proposal['notes']),z
            if j in (3,4):
                assert z['response'] and z['response']['edits']
            if label=='held':
                assert any(m==77 and s<0 and e==1440 for s,e,m in z['played'])
                assert any(m==76 and s==0 for s,e,m in summary['rows'][3]['played'])
        bank['takes'][key]=dict(config=c,take=t)
        doc['cases'][key]=dict(label=label,slot=i,events=len(t['bass']),sha256=summary['midi'],
            contacts=len(t['notes']),seconds=t['length'],start=a,stop=b,witness=witness,
            instrument=c['instrument'],seed=c['seed'],ordinary=True,voice=z['voice'],
            played=z['played'],gesture=z['gesture'],response=z['response'])
        print(version,label,len(t['notes']),len(witness),z['voice'],summary['midi'][:10],flush=True)
    assert len(doc['declined'])==(version=='167')
    folder=L/('takes-'+spec['source'])
    folder.mkdir(exist_ok=True,parents=True)
    save(folder/'source.json',bank)
    save(D/('before.json'if version=='167'else'takes.json'),doc)

if __name__=='__main__':take(sys.argv[1])
