"""Inspect one R165 reader on the portable catalogue. No fit or publishing.

.venv/bin/python -IB dev/practice/recall_probe.py
"""
from collections import Counter,defaultdict
from contextlib import nullcontext
from copy import deepcopy
import json
import os
from pathlib import Path
import sys
from time import process_time
from unittest.mock import patch

for k in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','MKL_NUM_THREADS']:
    os.environ[k]='1'

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import portable_check as shared

OUT=shared.ROOT/'local/instrument_practice/recall_probe'
PIN='87834deebbb4c594e68d986945915528cfd8982c3e327090bcd638accd15e560'
SEEDS=(71102,71107)


def mount(number='165',pin=PIN):
    player,_,raw,meta=shared.build(number)
    assert meta['checkpoint']==pin
    modules={k:raw[k].decode() for k in ('address.js','music.js','character.js','audio.js','take.js',
                                          'source.js','form.js','presets.js','script.js')}
    cfg={s:shared.node('portable_check.mjs',dict(instrument='harpsichord',seed=s,modules=modules)) for s in SEEDS}
    api={}
    sys.path.insert(0,str(player))
    os.chdir(player)
    exec(compile(raw['bridge.py'],'bridge.py','exec'),api)
    assert Path(api['reader'].__file__).parent==player
    return meta,cfg,api


def heard(r):
    if 'error' in r:return {'error':r['error']}
    join=r['join29']
    cut=join['keep']
    limit=r['bass'][cut] if cut else r['length']
    notes=[[m,on,min(off,limit),key] for m,on,off,key in r['notes'] if not cut or on<limit-.01]
    assert len(notes)==join['notes']
    return dict(notes=notes,bass=r['bass'][:cut],seconds=limit,pause=join['pause_ms'],seed=r['seed'])


def changes(a,b):
    x,y=heard(a),heard(b)
    if 'error' in y:return y
    clock=all(x[k]==y[k] for k in ('seconds','bass','pause'))
    return dict(sameClock=clock,sameSeed=x['seed']==y['seed'],contacts=len(y['notes']),
                sameAttacks=sorted((m,t) for m,t,_,_ in x['notes'])==sorted((m,t) for m,t,_,_ in y['notes']),
                sameNotes=x['notes']==y['notes'],sameMidi=a['sha256']==b['sha256'])


def trial(api,cfg,name,named_api=None):
    from r106 import form106
    from r121 import phrase121
    from r113 import passage113
    order=cfg['form']['order']
    native=api['_read']
    old_past=form106.past
    old_earlier=phrase121.earlier
    seen=defaultdict(list)
    hands={}
    last=None
    rows=[]
    source=None
    mode='baseline'
    counters=Counter()
    queries=[]
    lookups=[]
    if named_api:
        old_contacts=named_api.contacts
    def contacts(body,duration,offset,width):
        # Withdraw only the selector's answer. Every caller sees the same
        # validated input, summary, hand and unmodified continuity digest.
        actual=old_contacts(body,duration,offset,width)
        focus=body['strains']['focus']
        assert focus==order[len(rows)] and hands[focus] is source
        start=source['starts'][-1]
        assert duration==source['physical']['cut']-start
        expected=sorted((r['tick']-start-offset,r['pitch']) for r in source['physical']['rows']
            if r['track']==2 and start+offset<=r['tick']<min(start+offset+width,source['physical']['cut']))
        assert actual==expected
        if mode=='baseline':
            lookups.append(dict(offset=offset,width=width,found=len(actual)))
        return [] if mode=='noContacts' else actual
    def past(cont):
        data=old_past(cont)
        caller=sys._getframe(1)
        where=caller.f_globals['__name__'].rsplit('.',1)[-1]+'.'+caller.f_code.co_name
        if data and where in ('phrase121.earlier','passage113.options','section106.choose'):
            counters[where]+=1
            if mode=='without':return {}
        return data
    def earlier(p,i,cont=None):
        result=old_earlier(p,i,cont)
        if mode=='without' or source is None:return result
        if cont is None:
            req=passage113._request.get()
            if not req:return result
            _,cont=req
        e=p.env
        score=passage113.shape(e)
        pairs=form106.statements(score,cont.get('keep'))
        if not pairs or not cont.get('after'):return result
        a,b=pairs[0]
        if not a<=e.sl[i].event<b:return result
        target=form106.identity(score,a,b,form106.words(score))
        if old_past(cont).get('score')!=target:
            counters['scoreMismatch']+=1
            return result
        first=source['starts'][-1]
        assert source['physical']['cut']-first==form106.at(score,b)-form106.at(score,a)
        left=first+p.a-form106.at(score,a)
        notes=sorted((q['tick']-left,q['pitch']) for q in source['physical']['rows']
                     if q['track']==2 and left<=q['tick']<left+p.b-p.a)
        named=('across',notes) if len(notes)>=3 else None
        caller=sys._getframe(1)
        who=caller.f_globals['__name__'].split('.')[-1]
        if mode=='baseline':
            queries.append(dict(event=e.sl[i].event,selector=who,actual=result,named=named))
            if named_api:
                assert result==named
                if named and caller.f_code is phrase121.alternative.__code__:
                    queries[-1]['near']=phrase121.near(p,caller.f_locals['c'],named[1])
        if mode=='named':
            return named
        return result

    def probe(part,section=False):
        nonlocal last,source,mode
        j=len(rows)
        label=order[j]
        incoming=part['continuation']['after']
        log=old_past(part['continuation'])
        assert log.get('past',[])==seen[label]
        if last:
            body=api['state_of'](incoming)
            assert {k:v for k,v in body.items() if k not in ('form106','strains')}=={
                    k:v for k,v in last.items() if k not in ('form106','strains')}
            if named_api:
                packet=body['strains']
                assert packet['focus']==label
                assert set(packet['recall'])==set(packet['heard'])==set(hands)
                for key,h in hands.items():
                    start=h['starts'][-1]
                    hand=h['physical']
                    keys=sorted([r['tick']-start,r['pitch']] for r in hand['rows']
                        if r['track']==2 and start<=r['tick']<hand['cut'])
                    assert packet['heard'][key]['past']==seen[key]
                    assert packet['recall'][key]==dict(ticks=hand['cut']-start,keys=keys)
                if label in hands:
                    ref=packet['recall'][label]
                    assert old_contacts(body,ref['ticks'],0,ref['ticks'])==[tuple(x) for x in ref['keys']]
        source=hands.get(label)
        original=deepcopy(part)
        counters.clear()
        queries.clear()
        lookups.clear()
        mode='baseline'
        r=json.loads(native(part,section=section))
        assert 'error' not in r,(name,label,r.get('error'))
        variation,=r['variation']
        assert variation['previous']==len(seen[label])
        assert variation['first']==0 and variation['stop']==cfg['form']['counts'][j]
        join=r['join29']
        assert join['before']==(incoming and incoming['digest'])
        priorWidth=last['physical']['cut']-last['starts'][-1] if last else None
        namedWidth=source['physical']['cut']-source['starts'][-1] if source else None
        row=dict(label=label+str(len(seen[label])+1),previousLabel=order[j-1] if j else None,
                 history=deepcopy(seen[label]),played=variation['played'],seed=r['seed'],
                 priorWidth=priorWidth,namedWidth=namedWidth,readers=dict(counters),queries=list(queries),
                 hash=r['sha256'],heard=len(heard(r)['notes']))
        if source:
            if named_api:
                row['recalledKeys']=len(ref['keys'])
                row['lookups']=list(lookups)
                assert len(lookups)==len(queries)
                mode='noContacts'
                raw=json.loads(native(deepcopy(original),section=True))
                row['noContacts']=changes(r,raw)
                assert raw['join29']['before']==join['before'] and raw['variation'][0]['previous']==variation['previous']
                if not row['noContacts']['sameNotes']:
                    before,after=(Counter((m,t) for m,t,*_ in heard(q)['notes']) for q in (r,raw))
                    row['noContacts'].update(addedByHistory=list((before-after).elements()),
                                              removedByHistory=list((after-before).elements()))
            # Suppress history only at the decision sites. Keep the original
            # incoming hand, continuation digest, verification and commit.
            mode='without'
            raw=json.loads(native(deepcopy(original),section=True))
            row['without']=changes(r,raw)
            if named_api:
                assert raw['join29']['before']==join['before'] and raw['variation'][0]['previous']==variation['previous']
                assert part['continuation']==original['continuation']
            if order[j-1]!=label and any(q['actual']!=q['named'] for q in queries):
                # Only replace the selector's earlier-contact lookup with
                # the previous named strain. Never change incoming hand rows.
                mode='named'
                raw=json.loads(native(deepcopy(original),section=True))
                row['named']=changes(r,raw)
        mode='baseline'
        last=join['after']['body']
        seen[label].append(variation['played'])
        hands[label]=last
        rows.append(row)
        return json.dumps(r)
    with patch.dict(api,{'_read':probe}),patch.object(form106,'past',past),patch.object(phrase121,'earlier',earlier),\
            (patch.object(named_api,'contacts',contacts) if named_api else nullcontext()):
        reply=json.loads(api['realize'](json.dumps(cfg)))
    assert 'error' not in reply,(name,reply.get('error'))
    assert [s['previous'] for s in reply['trace']['sections']]==[len(s['history']) for s in rows]
    assert reply['sha256']==api['fingerprint']([reply[k] for k in ('notes','bass','length')])
    return dict(name=name,seed=cfg['seed'],level=cfg['florid'],instrument=cfg['instrument'],hash=reply['sha256'],rows=rows)


def main():
    assert __debug__
    start=process_time()
    meta,config,api=mount()
    OUT.mkdir(exist_ok=True,parents=True)
    names=['Rondeau','Loure','Courante','Gavotta']
    names.extend(k for k,v in config[71102].items() if k not in names and v.get('form'))
    assert len(names)==17
    for name in names:
        for seed in SEEDS:
            result=trial(api,config[seed][name],name)
            print(name,seed,round(process_time()-start,2),[(r['label'],r['readers'],len(r['queries']),
                  sum(q['actual']!=q['named'] for q in r['queries']),r['without'].get('sameNotes'),
                  r.get('named',{}).get('sameNotes')) for r in result['rows'] if r['history']],flush=True)
            (OUT/f'{name}-{seed}.json').write_text(json.dumps(result,indent=1)+'\n')
    (OUT/'meta.json').write_text(json.dumps(dict(meta=meta,names=names,seeds=SEEDS),indent=1)+'\n')


if __name__=='__main__':
    main()
