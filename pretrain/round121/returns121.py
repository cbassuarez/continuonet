"""One seed, four consecutive verified readings, one history intervention."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
from unittest.mock import patch
from contextlib import nullcontext
import sys,json,gzip
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D.parent/m)for m in ('round120','round113','round115','round104')]
from panel120 import report,moving,run,continued,verify,save
from trials113 import grounds
from takes115 import scores

def exercises():
    yield 'pedal',dict(report,florid=1.)
    yield 'moving',dict(moving,florid=1.)
    for tag,c in scores():
        if tag!='control':yield 'pickup-'+tag,c
    for tag,c in grounds('conditioned'):
        if tag[1]in (0,1,2):
            yield tag[0]+'-'+str(tag[1]),{k:v for k,v in c.items()if k not in ('finish','continuation')}

def fingerprint(x):return sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def play(c):
    import reader,keyaudit
    from r029 import join29
    from r029.contact import contact29
    p=reader.chains(**c)
    r=verify(p,c)
    t=p['round024'];j=t.get('join29')
    notes,tempo,_=keyaudit.decode(reader.verified24(p))
    if j:
        h=j['after']
        b=join29.state_of(h)
        body=b['physical']
        assert contact29._valid(body)
        origin=b['starts'][-1]
        rows=[(q['tick']-origin,q['end']-origin,q['pitch'],q['track'])for q in body['rows']if q['tick']>=origin]
        width=body['cut']-origin
    else:
        h=None;rows=notes;width=round(960*p['length'])
    voiced={(x,m)for x,e,m,k in rows if k==2}
    marked=[];answer=[];declined=0
    for s,row in zip(p['structure'],p['voicelines'],strict=True):
        tick=round(960*s['t']);i=row['slot']
        if tick>=width:continue
        changed=row.get('answer121')
        if changed and 'withdrawn'in changed:
            declined+=1;changed=None
        if not(changed or row.get('open_passage')):continue
        hits=[(t,m)for t,m in zip(row['onsets'][1:],row['keys'][1:],strict=True)if t<width]
        assert hits and all(q in voiced for q in hits),(i,hits,s)
        if changed:
            assert changed['history']==('across'if j else'within')and list(row['keys'])==changed['proposed']
            assert changed['former'][0]==row['keys'][0]and changed['former'][-1]==row['keys'][-1]
            assert changed['shared']>=.72 and changed['overlap']<.55
            answer.append((i,changed['former']!=changed['proposed'],len(hits),fingerprint(hits)))
        if row.get('open_passage'):
            assert c['florid']>=.75 and s['d']>=max(3,p['meter']) and row.get('passage113')
            assert i not in t['omit']
            marked.append((i,len(hits)))
    result=dict(midi=r['midi'],heard=fingerprint(sorted(rows)),right=fingerprint(sorted(voiced)),
        principal=fingerprint(sorted((x,m)for x,e,m,k in rows if k==0)),width=width,
        notes=len(rows),early=t['variation106'][0]['previous'],declined=declined,
        answer=answer,marked=marked,allocation=t['allocation'],
        history=h and h['digest'],pause=j and j['pause_ms'])
    return result,h

def capture(v,variant):
    spec=run.init(v)
    from r121 import phrase121
    out={}
    for tag,c in exercises():
        after=None;stream=[]
        try:
            for j in range(4):
                q=continued(c,after)
                with (patch.object(phrase121,'earlier',lambda *args:None)if variant=='without'else nullcontext()):
                    item,after=play(q)
                assert item['early']==j
                stream.append(item)
            out[tag]=dict(stream=stream)
        except ValueError as err:
            out[tag]=dict(stream=stream,fail=str(err)[:150])
        if tag.endswith('-0')or tag in ('pedal','moving'):
            try:
                with (patch.object(phrase121,'earlier',lambda *args:None)if variant=='without'else nullcontext()):
                    item,_=play(dict(c,passes=3))
                out[tag]['multi']=item
            except ValueError as err:out[tag]['failMulti']=str(err)[:150]
        print(v,variant,tag,len(stream),len(set(r['right']for r in stream)),sum(len(r['answer'])for r in stream),flush=True)
    path=D.parents[1]/'local'/('round'+v)
    path.mkdir(exist_ok=True)
    (path/('returns-'+variant+'.json.gz')).write_bytes(gzip.compress(json.dumps(
        dict(checkpoint=spec['checkpoint'],inputs=fingerprint(list(exercises())),data=out)).encode(),mtime=0))
if __name__=='__main__':capture(*sys.argv[1:])
