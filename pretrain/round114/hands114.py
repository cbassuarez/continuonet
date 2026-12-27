"""Exercise a real truncated hold, the continued hand and preparation across four keys."""
from pathlib import Path
import sys,json,copy
from unittest.mock import patch
from collections import Counter
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path[:0]=[str(D.parent/'round106'),str(D.parent/'round104'),str(D.parent)]
from sections106 import selection,run,pan,verify,continued
from panel104 import adapter
from round054.regression import capture
def organs():
    source=next(x[2]for x in capture.requests()if x[:2]==('extra',22))
    for key,start,low,third in (
        ('Bm','B2*2 C#3:6*2 | E3*2 G2*2 | A2:6*2 D3:6*2 | G2:763*3 F#2','B2','#'),
        ('Am','A2*2 B2:6*2 | D3*2 F2*2 | G2:6*2 C3:6*2 | F2:763*3 E2','A2','#'),
        ('Cm','C3*2 D3:6*2 | F3*2 Ab2*2 | Bb2:6*2 Eb3:6*2 | Ab2:763*3 G2','C3','n'),
        ('Dm','D3*2 E3:6*2 | G3*2 Bb2*2 | C3:6*2 F3:6*2 | Bb2:763*3 A2','D3','#')):
        for major in (True,False):
            c=dict(source,key=key,text=start+':85'+(third if major else '')+'3',finish=low+'*4',florid=1)
            if key=='Bm'and major:assert c==dict(source,florid=1)
            yield key+('-V' if major else '-v'),c

def hearing(v):
    spec=run.init(v)
    import reader,keyaudit,substitution15
    from r029 import join29
    from r044 import back44
    results={}
    for name,c in organs():
        try:p=reader.chains(**c)
        except ValueError as exc:
            results[name]=dict(error=str(exc)[:128]);continue
        doc=verify(p,c)
        turns=sorted([m for m in back44.motions(p)if back44.physical(p,m)])
        landings=[]
        rows=p['fingering']['assignments']
        for i in (7,15,23):
            s=p['structure'][i];a=round(960*s['t']);b=round(960*(s['t']+s['d']))
            quality=4 if name.endswith('-V') else 3
            assert (s['degrees'][3]-s['b'])%12==quality
            sounded={r['pitch']%12 for r in rows if r['tick']<b and r['end']>a and r['track']==2}
            landings.append(dict(slot=i,grip=s['voicing'],bass=s['b'],pcs=s['pcs'],third=(s['b']+quality)%12 in sounded))
        results[name]=dict(midi=doc['midi'],marks=turns,held=landings,
               bound=[(i,z.get('reserved114'))for i,z in enumerate(p['voicelines'])if z.get('reserved114')is not None],
               passaggi=sum(bool(z.get('passage113'))and z.get('type')=='diminution'for z in p['voicelines']))
        print(v,name,len(turns),[m[3:]for m in turns if m[2]=='cantizans'],[x['third']for x in landings],flush=True)
    return dict(archive=spec['after_sha256'],jobs=pan.fp(list(organs())),organs=results)

def loop(result):
    import reader,keyaudit,substitution15
    from r029 import join29
    from r114 import exchange114
    from r024.ledger24 import fingerprint
    contact=join29.contact29
    c=dict(selection('fresh'))['Thirds',9,'open',1.]
    source=reader.chains(**c)
    verify(source,c)
    witness=source['round024']['join29']
    state=witness['after']
    body=join29.state_of(state)
    physical=body['physical']
    r,=[n for n in physical['rows']if 'source114'in n.get('transfer',{})]
    change=r['transfer']
    assert r['pitch']==72 and change['fingers']==[3,2]and witness['pause_ms']==witness['edits']==0
    original,=[q for q in source['fingering']['assignments']if q['tick']==r['tick']and q['pitch']==72]
    transfer=original['transfer']
    assert all(transfer[k]==change[k]for k in ('fingers','start','end')) and original['end']>r['end']
    assert not contact._valid({**physical,'rows':[dict(n,transfer=transfer)if n==r else n for n in physical['rows']]})
    # Damage the data and reissue its checksum. The physical audit must still fail.
    bad=0
    for key,value in [('fingers',[3,4]),('fingers',[2,1]),('start',change['start']-1),('end',change['end']+1),
                      ('source114',0),('source114',True),('source114',change['source114']+1_000_000_000)]:
        damaged=copy.deepcopy(body)
        altered=damaged['physical']['rows'][physical['rows'].index(r)]
        altered['transfer'][key]=value
        try:valid=contact._valid(damaged['physical'])
        except ValueError:valid=False
        assert not valid
        try:join29.state_of(dict(body=damaged,digest=fingerprint(damaged)))
        except ValueError:bad+=1
        else:raise AssertionError(key)
    _,tempo,_=keyaudit.decode(reader.verified24(source))
    t=keyaudit.clock(tempo)
    row=contact._note(original)
    notes=[contact._note(n)for n in source['fingering']['assignments']]
    results={}
    for cut in (change['start']-1,change['end']+1,change['end']+82,change['end']+256,r['end'],original['end']-1):
        short=(row[0],cut,*row[2:])
        ok=exchange114.matches(short,change,notes,t,960000,tempo)
        assert ok==(t(cut)-t(change['end'])>=140*960000)
        results[cut]=ok
    assert not exchange114.matches(contact._note(r),change,notes+[(change['start'],change['end'],84,2)],t,960000,tempo)
    # The actual UI worker supplies a serialized receipt as the next input.
    api,code=adapter()
    prev=None;calls=[]
    for seed in (618819,618820,618821):
        request=continued(dict(c,seed=seed),prev)
        response=json.loads(api(json.dumps(request)))
        assert 'error'not in response,response.get('error')
        join=response['join29']
        assert join['before']==(prev or {}).get('digest')
        if not calls:assert join['after']==state
        prev=join['after']
        join29.state_of(prev)
        calls.append(dict(seed=seed,digest=prev['digest'],midi=response['sha256'],pause=join['pause_ms'],edits=join['edits']))
    result['cut']=dict(seed=c['seed'],original=original,played=r,retained=results,malformed=bad,worker=code,calls=calls)
    print(calls,flush=True)
if __name__=='__main__':
    v=sys.argv[1]
    basics=L/('keys-'+v+'.json')
    result=hearing(v)
    basics.write_text(json.dumps(result))
    if v=='114':loop(result)
    (D/('hands'+v+'.json')).write_text(json.dumps(result,indent=1)+'\n')
