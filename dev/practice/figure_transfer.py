"""Paired R120 keyboard transfer. Run twice in fresh processes, FIGURE=0 then 1.

CONTINUONET_ROUND=120 CONTINUONET_SPEAK=2 CONTINUONET_BOW_RHYTHM=1 \
CONTINUONET_SLUR=1 CONTINUONET_ENTRANCE=2 CONTINUONET_FIGURE=0 \
.venv/bin/python -IB dev/practice/figure_transfer.py
"""
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import time
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from passage_audit import LOCAL, load, request

OUT=LOCAL/'figure/transfer'
PIN='4f134d4cd3f6c2ba8512222fc977adf8a3b8279a822d211ca3a5f7bea99529c2'


def cases():
    base=dict(request(),closing='key',seed=71111,tries=1)
    for voice in ('harpsichord','organ'):
        def case(name,key,first,ending,amount,eligible=True,**params):
            spec=dict(base,text=' | '.join(first+[ending]),key=key,florid=amount,instrument=voice)
            spec.update(params)
            return dict(name=f'{voice}-{name}-{amount}',spec=spec,focus=len(first),eligible=eligible)

        minor='A2:#3*4 | D3*4'
        for amount in (.25,.5,.75,1):
            yield case('Dm','Dm',['D3*4']*4,minor,amount)
            yield case('F','F',['F3*4']*5,'C3:7*4 | F3*4',amount,bpm=72,seed=51309)
            yield case('Gm','Gm',['G2*3']*4,'D3:#3*3 | G2*3',amount,
                       meter='6/8',bpm=66,seed=19027)
            yield case('dominant','C',['G2*4']*4,'C3:53*4',amount,seed=38821)
        for figure in ('53','6','63'):
            for amount in (.5,1):
                yield case('written'+figure,'Dm',['D3:'+figure+'*4']*4,minor,amount)
        yield case('long','C',['C3*16'],'G2:7*4 | C3*4',1,seed=25571)
        yield case('short','Dm',['D3*4'],minor,1,False)
        yield case('changes','Dm',['D3*4','D3:64-53*4','D3:64-53*4','D3*4'],minor,1,False)
        yield case('alternating','F',['F3:53*4','F3:6*4']*2,'C3:7*4 | F3*4',.5,False)
        for mode,extra in [('light',dict(light=[1])),('bare',dict(hands=[[1,0,1,'bare']])),
                           ('silent',dict(silent=[1])),('off',{})]:
            yield case(mode,'Dm',['D3*4']*4,minor,0 if mode=='off' else 1,False,**extra)


def digest(value):
    return sha256(json.dumps(value,sort_keys=True,allow_nan=False).encode()).hexdigest()


def audit(api,test):
    import assess10, figcheck, figures, keyaudit, record, substitution15
    c,count=test['spec'],test['focus']
    meter=c['meter']
    beats=4*float(Fraction(meter)) if isinstance(meter,str) else meter
    source=figures.read(c['text'],c['key'],beats)
    attempts=[]
    chains=api['reader'].chains
    def collect(**kw):
        row=dict(text=kw['text'])
        attempts.append(row)
        try:
            row['plan']=chains(**kw)
            return row['plan']
        except Exception as exc:
            row['error']=type(exc).__name__+' '+str(exc)[:120]
            raise
    with patch.object(api['reader'],'chains',collect):
        issued=json.loads(api['realize'](json.dumps(c)))
    receipt=dict(requests=[{k:v for k,v in x.items() if k!='plan'} for x in attempts])
    if 'error' in issued:
        return dict(receipt,refusal=issued['error'])
    assert issued['seed']==c['seed']
    p=attempts[-1]['plan']
    midi=assess10.encode(p)
    assert sha256(midi).hexdigest()==issued['sha256']
    raw=keyaudit.decode(midi)
    rows=p['fingering']['assignments']
    physical=keyaudit.scan(*raw)
    assert physical['passed'] and substitution15.verify(*raw,rows)
    assert p['bass']==source['events']
    assert [(m,t) for t,_,m,tr in raw[0] if tr==0]==[
        (m,round(q*raw[2])) for m,q,_,_ in p['bass']]
    literal=figcheck.check(c['text'],p['sig'],p['events'],.01)
    assert literal['bass']['pitches_and_onsets_match'] and not literal['misses']
    clock=record.clock(p)[1]
    at=lambda q:clock(round(q*960)/960)
    bass=issued['bass']
    assert bass==[at(q) for _,q,_,_ in p['bass']]
    notes=issued['notes']
    assert all(0<=on<off<=issued['length']+1e-8 for _,on,off,_ in notes)
    # The bridge removes contacts after MIDI validation for silent/bare
    # masks. Check the delivered notes independently, including any carries.
    if c.get('silent') or c.get('hands'):
        masked=[m for m,a,b,_ in notes if a<bass[2]-.01 and b>bass[1]+.01]
        assert masked==([] if c.get('silent') else [50])
    else:
        assert len(rows)==len(notes)==len(p['actions'])
        for n,(m,a,b,_) in zip(p['actions'],notes,strict=True):
            assert (m,a,b)==(n['m'],at(n['on']),at(n['end']))
    for i,(m,_,_,_) in enumerate(source['events']):
        assert any(pitch==m and a==bass[i] for pitch,a,b,_ in notes)==(i not in c.get('silent',[]))
    missing=[]
    for _,m,_,_,figs in figcheck.parse(c['text'],p['sig']):
        for f in figs:
            start,stop=at(f['start']),at(f['end'])
            if not any(k>m and k%12==f['pc'] and min(stop,b)-max(start,a)>.001
                       for k,a,b,_ in notes):
                missing.append(f)
    assert not missing, missing
    upper=[]
    quiet=[]
    for slot in source['slots']:
        if slot.event>=count:break
        lo,hi=at(slot.t),at(slot.t+slot.d)
        present=set()
        for m,a,b,_ in notes:
            if m<=slot.b or a>=hi or b<=lo:continue
            present.add(m%12)
            upper.append(dict(event=slot.event,part=slot.part,m=m,on=a,off=b,
                              overlap=min(b,hi)-max(a,lo),carry=a<lo,
                              outside=m%12 not in slot.pcs))
        if not present:quiet.append([slot.event,slot.part])
    wrong=[x for x in upper if x['outside']]
    left=[[m,t,u] for t,u,m,tr in raw[0] if tr==0]
    edge=round(source['events'][count][1]*raw[2])
    suffix=sorted((t-edge,u-edge,m,tr) for t,u,m,tr in raw[0] if t>=edge)
    return dict(receipt,checked=len(rows),written=literal['hits'],midi=issued['sha256'],wire=digest(notes),
                seed=issued['seed'],left=left,clock=bass,upper=upper,focusHash=digest(upper),quiet=quiet,
                suffixMIDI=digest(suffix),suffixKeys=[m for _,_,m,tr in suffix if tr!=0],
                suffixHash=digest([n for n in notes if n[1]>=bass[count]]),
                readOriginal=attempts[-1]['text']==c['text'],foreign=len(wrong),
                foreignAttacks=sum(not x['carry'] for x in wrong),
                upperAttacks=sum(not x['carry'] for x in upper))


def summary(results):
    by_role={}
    for r in results.values():
        test=r['test']
        key=test['spec']['instrument']+('-eligible' if test['eligible'] else '-control')
        bucket=by_role.setdefault(key,Counter())
        bucket['requests']+=1
        if 'wire' not in r:continue
        bucket.update(issued=1,checked=r['checked'],written=r['written'],original=int(r['readOriginal']),
                      upper=r['upperAttacks'],foreign=r['foreignAttacks'],quiet=len(r['quiet']),
                      changedHarmony=int(bool(r['foreign'])))
    return {k:dict(v) for k,v in by_role.items()}


def main():
    assert __debug__
    for key,value in dict(ROUND='120',SPEAK='2',BOW_RHYTHM='1',SLUR='1',ENTRANCE='2').items():
        assert os.getenv('CONTINUONET_'+key)==value
    trial=os.getenv('CONTINUONET_FIGURE')=='1'
    start=time.process_time()
    tests=list(cases())
    api,info=load(None)
    assert info['checkpoint']==PIN
    OUT.mkdir(parents=True,exist_ok=True)
    path=OUT/('trial.json' if trial else 'base.json')
    print(info,flush=True)
    if trial:
        base=json.loads((OUT/'base.json').read_text())
        assert base['session']!=info['session'] and base['checkpoint']==PIN
        assert list(base['cases'])==[t['name'] for t in tests]
    results={}
    totals=Counter()
    errors=[]
    for test in tests:
        name=test['name']
        r={}
        try:
            r=audit(api,test)
            totals.update(issued=int('refusal' not in r),refusals=int('refusal' in r),
                          contacts=r.get('checked',0),foreignAttacks=r.get('foreignAttacks',0))
            if trial:
                old=base['cases'][name]
                assert old['test']==test
                if 'refusal' in old or 'refusal' in r:
                    assert 'refusal' in old,'new refusal'
                    totals['recovered']+=int('refusal' not in r)
                else:
                    assert old['seed']==r['seed']
                    assert [(m,t) for m,t,u in old['left']]==[(m,t) for m,t,u in r['left']]
                    for k in ('left','clock','wire','midi','focusHash','suffixHash','suffixMIDI','suffixKeys'):
                        totals[k+'Changes']+=int(old[k]!=r[k])
                    if not test['eligible']:
                        assert r['wire']==old['wire'] and r['midi']==old['midi'],'changed control'
                if test['eligible'] and 'refusal' not in r:
                    assert not r['foreign'],'unwritten upper pitch'
        except Exception as e:
            errors.append([name,repr(e)])
            print('ERROR',name,repr(e),flush=True)
        results[name]=dict(r,test=test)
        if 'refusal' in r:print(name,r['refusal'],flush=True)
    report=dict(**info,trial=trial,cases=results,summary=summary(results),totals=dict(totals),
                errors=errors,cpu=time.process_time()-start)
    payload=json.dumps(report,indent=1,allow_nan=False)+'\n'
    path.write_text(payload)
    path.with_name(f'{path.stem}-{info["session"][:12]}.json').write_text(payload)
    print(path,report['summary'],totals,'errors',len(errors),'cpu',round(report['cpu'],2))
    assert not errors,errors


if __name__=='__main__':main()
