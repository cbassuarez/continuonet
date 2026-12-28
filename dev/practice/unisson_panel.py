"""Compare projected viol endings with the same 230 cached keyboard offers.

Run .venv/bin/python -IB dev/practice/unisson_panel.py from the checkout.
The disabled and enabled snapshots run serially in separate interpreters.
--baseline runs just the disabled half. No rendering, fitting or keyboard rerun.
"""
import argparse
from collections import Counter
from copy import deepcopy
import gzip
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0,str(HERE))
from inside_catalog import FLAGS, OUT as CACHE, groups, score

OUT = ROOT/'local/instrument_practice/unisson/panel'
REF = ROOT/'local/instrument_practice/second/panel/trial-9e694d52ba34-ad8df6434b/report.json'
REF_HASH = '882d98ed5fa68a7a4211337899ee5237394949920e50829245bdec14e2696032'
EXPECTED = dict(catalog=39,forms=17,exercise=160,mask=12,repeat=2)
EPS = 1.e-9


def digest(b):
    return sha256(b).hexdigest()


def normalized(item):
    return json.loads(json.dumps(item,allow_nan=False))


def mount(enabled):
    ref=json.loads(REF.read_bytes())
    assert digest(REF.read_bytes())==REF_HASH and ref['session'].startswith('9e694d52ba34')
    assert ref['flags']==dict(FLAGS,INSIDE=1,SECOND=1)
    flags=dict(ref['flags'],UNISSON=int(enabled))
    for key,value in flags.items():
        os.environ['CONTINUONET_'+key]=str(value)
    import form_test, preview
    files,info=preview.snapshot()
    with patch.object(preview,'snapshot',return_value=(files,info)):
        api=form_test.bridge('viol')
    assert info['checkpoint']==ref['checkpoint']
    assert preview.INSIDE and preview.SECOND and preview.REALLOCATE
    assert preview.UNISSON==enabled and ('unisson' in api)==enabled
    assert ('unisson' in api['string_player'].POSITIONS)==enabled
    hashes={name:digest(data) for name,data in files.items()}
    modules=['string_player','inside_return','second_course']+(['unisson'] if enabled else [])
    for name in modules:
        assert digest(Path(api[name].__file__).read_bytes())==hashes['practice/'+name+'.py']
    changed=sorted(k for k in hashes.keys() | ref['manifest'].keys()
                   if hashes.get(k)!=ref['manifest'].get(k))
    assert ref['cachedSHA256']==digest((CACHE/'trial.jsonl.gz').read_bytes())
    meta=dict(session=info['session'],checkpoint=info['checkpoint'],flags=flags,
              manifest=hashes,changedFrom8851=changed,reference=ref['session'],
              referenceSHA256=REF_HASH,cachedSHA256=ref['cachedSHA256'],
              auditSHA256=digest(Path(__file__).read_bytes()))
    return api,meta,ref['cases']


def inputs(index):
    with gzip.open(CACHE/'trial.jsonl.gz','rt') as stream:
        for item,ref in zip(map(json.loads,stream),index,strict=True):
            spec=item['spec']
            for key in ('mode','name','group'):
                assert ref[key]==item[key]
            assert (spec['seed'],spec['florid'])==(ref['seed'],ref['amount'])
            assert all(not 841000<=seed<=849999 for seed in
                       [spec['seed']]+[s['seed'] for s in item['source'].get('trace',{}).get('sections',[])])
            assert item['result']['sha256']==ref['original']
            assert item['source']['sha256']==item['result']['trace']['proposalSHA256']
            yield item,ref


def project(api,item,enabled):
    source=item['source']
    spec=deepcopy(item['spec'])
    result=deepcopy(source)
    strings=api['string_player']
    options=dict(bow_rhythm=True,interior=api['inside_return'].refine,
                 second=api['second_course'].project)
    if enabled:
        options['unisson']=api['unisson'].offer
    hand=strings.project(spec,result,'viol',{},**options)
    assert spec==item['spec']
    assert source['sha256']==result['trace']['proposalSHA256']
    assert result['sha256']==strings.fingerprint([result['notes'],result['bass'],result['length']])
    for field in ('seed','length','bass','join29'):
        assert source.get(field)==result.get(field)
    return normalized(dict(result=result,hand=hand))


def write(dest,name,obj):
    (dest/name).write_text(json.dumps(obj,allow_nan=False,indent=1)+'\n')


def baseline():
    api,meta,index=mount(False)
    dest=OUT/('control-'+meta['session'][:12]+'-'+meta['auditSHA256'][:10])
    dest.mkdir(parents=True,exist_ok=True)
    counts=Counter()
    with gzip.open(dest/'control.jsonl.gz','wt') as log:
        for item,ref in inputs(index):
            published=project(api,item,False)
            assert published['result']['sha256']==ref['trial'],(ref['name'],ref['seed'])
            counts[item['mode']]+=1
            log.write(json.dumps(published,allow_nan=False)+'\n')
    assert counts==EXPECTED
    write(dest,'report.json',dict(**meta,matched8851=counts))
    print(dest,flush=True)


def check_end(api,item,prior,trial,old_group,new_group,previous_group,slots):
    import figures
    from hands import fingering,pitches,reachable
    spec=item['spec']
    a,b=prior['result'],trial['result']
    old=a['trace']['grips'][-1]
    previous,g=b['trace']['grips'][-2:]
    event=g['event']
    penult=slots[-2][-1][1]
    arrival=slots[-1][0][1]
    m=arrival.b
    assert event+1==len(slots) and len(slots[-1])==1 and previous['event']==event-1
    assert spec['school']=='couperin' and spec['florid']>0 and 'continuation' not in spec
    assert b.get('join29',{}).get('after',{}).get('body',{}).get('closed',True)
    assert arrival.text=='_' and arrival.d>=2 and b['length']-g['at']>=1-EPS
    assert m%12==figures.keyinfo(spec['key'])[1]
    assert penult.b%12==(m+7)%12 and penult.degrees.get(3)==(m-1)%12
    assert previous['written']==previous['pitches'][0]==penult.b
    overlap=max((min(y,off,g['at'],previous['until'])-max(x,on,previous['at'])
                 for p,x,y,_ in item['source']['notes'] if p%12==(m-1)%12
                 for k,on,off,_ in previous_group if k==penult.b),default=0.)
    assert overlap>=.030-EPS
    assert old['pitches']==[m] and not old['shape'][0][1] and old['shape']==g['shape'][1:]
    assert all(not h.get(k) for h in (old,g) for k in
               ('echo','slur','division','interior','upperExit','overFingerboard'))
    shape=tuple(map(tuple,g['shape']))
    assert reachable('viol',shape) and list(fingering(shape))==g['fingers']
    assert pitches('viol',shape)==g['pitches']==[m,m]
    assert g['until']==old['until'] and g['delay_s']<=min(.040,old['delay_s']+.012)+EPS
    info=g['unisson']
    assert info['originalDelay']==old['delay_s']
    if info['available']:
        assert len(previous['shape'])==1 and not previous['shape'][0][1]
        assert not previous.get('slur') and not previous['division']
        assert info['available']<=previous_group[-1][2]-previous_group[-1][1]+EPS
    bank=api['string_player'].POSITIONS['unisson']
    assert len(new_group)==2*len(old_group)==2*len(g['strokes'])
    pairs=[]
    for j,(before,stroke,choice) in enumerate(zip(old['strokes'],g['strokes'],info['strokes'],strict=True)):
        assert stroke['direction']==before['direction']
        layer=stroke['dynamic']
        assert choice['original']==before['dynamic'] and choice['layer']==layer
        assert before['dynamic']-layer in (0,1)
        proof=bank[m,layer]
        assert proof['files']==choice['files'] and len(set(proof['hashes']))==2
        assert proof['explicit']==choice['explicitOpen']
        both=new_group[2*j:2*j+2]
        for (key,on,off,tag),(course,fret) in zip(both,shape,strict=True):
            assert key==m and on==stroke['on'] and off<=stroke['off']+EPS
            assert tag==course*2+int(stroke['direction']<0)+16*layer+128*int(fret==0)
        together=min(n[2] for n in both)-stroke['on']
        assert together>=.2-EPS
        pairs.append(dict(together=together,oldLayer=before['dynamic'],layer=layer,
                          onsetShift=stroke['on']-before['on'],releaseShift=stroke['off']-before['off'],
                          direction=stroke['direction'],files=proof['files'],explicit=proof['explicit']))
    # A closed form remembers the issued final grip in its returned state.
    aa,bb=prior['hand'],trial['hand']
    assert bb['shape']==bb['viol']['shape']==g['shape']
    assert bb['bow']==bb['viol']['direction']==g['strokes'][-1]['direction']
    assert bb['viol']['pos']==g['strokes'][-1]['position'][-1]
    assert bb['elapsed']==aa['elapsed']
    expected=deepcopy(aa['returns'])
    if expected:
        last=expected[b['trace']['sections'][-1]['label']][-1]
        assert last['shape']==old['shape']
        last.update(shape=g['shape'],dynamic=g['strokes'][0]['dynamic'])
    assert bb['returns']==expected
    return dict(event=event,pitch=m,key=spec['key'],penult=penult.b,leadingOverlap=overlap,
                available=info['available'],delayBefore=old['delay_s'],delay=g['delay_s'],
                pairs=pairs,previous=previous['shape'],shape=g['shape'],fingers=g['fingers'],
                notesBefore=old_group,notes=new_group,exitBefore=aa['viol'],exit=bb['viol'])


def compare(api,item,ref,prior,trial):
    prev,now=prior['result'],trial['result']
    a,b=prev['trace'],now['trace']
    spec=item['spec']
    assert prev['sha256']==ref['trial']
    assert {k:v for k,v in prev.items() if k not in ('trace','sha256','notes')}=={
        k:v for k,v in now.items() if k not in ('trace','sha256','notes')}
    assert {k:v for k,v in a.items() if k!='grips'}=={k:v for k,v in b.items() if k!='grips'}
    sections=a.get('sections',[])
    assert [s['label'] for s in sections]==spec.get('form',{}).get('order',[])
    boundaries={s['stop'] for s in sections}
    _,slots,body=score(spec)
    assert len(slots)==len(now['bass'])
    assert {i for i in range(len(slots)) if i not in spec.get('silent',[])}=={
        h['event'] for h in b['grips']}
    changed=prev['sha256']!=now['sha256']
    assert changed==(prev['notes']!=now['notes'])
    assert changed==(prior['hand']!=trial['hand'])
    stats=Counter(readings=1,matched8851=1,changed=int(changed),unchanged=int(not changed),
                  sections=len(sections),returns=sum(s['previous']>0 for s in sections),
                  off=int(not spec['florid']),silent=len(spec.get('silent',[])),
                  notesBefore=len(prev['notes']),notesAfter=len(now['notes']))
    before,after=groups(prev),groups(now)
    end=None
    for g,h,x,y in zip(a['grips'],b['grips'],before,after,strict=True):
        i,j=g['event'],g['part']
        assert (i,j,g['at'],g['written'])==(h['event'],h['part'],h['at'],h['written'])
        ix,s=slots[i][j]
        assert h['written']==s.b and h['pitches'][0]%12==s.b%12
        mask=next((name for n,lo,hi,name in spec.get('hands',[]) if n==i and lo<=j/len(slots[i])<hi),None)
        light=ix in spec.get('light',[])
        final=i+1==len(slots)
        if mask:
            stats['mask_'+mask]+=1
        stats.update(grips=1,light=int(light),multipart=int(len(slots[i])>1),
                     earlier=int(not final),earlierContacts=len(x) if not final else 0,
                     echoes=int(g.get('echo',False)),doublesBefore=int(len(g['shape'])==2),
                     doublesAfter=int(len(h['shape'])==2),interior=int(bool(g.get('interior'))),
                     upperExit=int('upperExit' in g),division=int(bool(g['division'])),
                     strainBeforeEnd=int(not final and i+1 in boundaries and j+1==len(slots[i])))
        assert 'unisson' not in g
        if changed and final:
            assert not (mask or light or i in spec.get('silent',[]))
            end=check_end(api,item,prior,trial,x,y,after[-2],slots)
            stats.update(doubledStrokes=len(end['pairs']),appended=int(i>=body),
                         layerReduced=sum(p['layer']<p['oldLayer'] for p in end['pairs']),
                         changedReturn=int(bool(sections and sections[-1]['previous'])))
        else:
            assert g==h and x==y,(i,j)
    assert (end is not None)==changed
    if item['mode'] in ('mask','exercise','repeat') or not spec['florid']:
        assert not changed
    if not changed:
        assert prior==trial
    assert stats['doublesAfter']==stats['doublesBefore']+int(changed)
    assert stats['notesAfter']==stats['notesBefore']+stats['doubledStrokes']
    return dict(name=item['name'],group=item['group'],mode=item['mode'],seed=spec['seed'],
                amount=spec['florid'],proposal=item['source']['sha256'],
                control=prev['sha256'],trial=now['sha256'],counts=stats,ending=end)


def trial():
    control=Path(subprocess.check_output(
        [sys.executable,'-IB',str(Path(__file__).resolve()),'--baseline'],
        cwd=ROOT,text=True).strip().splitlines()[-1])
    baseline_meta=json.loads((control/'report.json').read_bytes())
    api,meta,index=mount(True)
    assert baseline_meta['matched8851']==EXPECTED
    for k in ('checkpoint','cachedSHA256','referenceSHA256','auditSHA256'):
        assert meta[k]==baseline_meta[k]
    manifest=baseline_meta['manifest']
    changes=sorted(k for k in meta['manifest'].keys() | manifest.keys()
                   if manifest.get(k)!=meta['manifest'].get(k))
    # Catch a concurrent edit of a common Python module between the two runs.
    assert all(not k.startswith('practice/') or 'unisson' in k for k in changes),changes
    dest=OUT/('trial-'+meta['session'][:12]+'-'+meta['auditSHA256'][:10])
    dest.mkdir(parents=True,exist_ok=True)
    print(dest,flush=True)
    rows=[]
    totals=Counter()
    panels={name:Counter() for name in EXPECTED}
    masks=Counter()
    with gzip.open(control/'control.jsonl.gz','rt') as stream:
        for (item,ref),old in zip(inputs(index),map(json.loads,stream),strict=True):
            try:
                new=project(api,item,True)
                row=compare(api,item,ref,old,new)
            except Exception as error:
                error.add_note(str((item['mode'],ref['name'],ref['seed'],ref['amount'])))
                raise
            rows.append(row)
            totals.update(row['counts'])
            panels[item['mode']].update(row['counts'])
            if item['mode']=='mask':
                masks[item['group']]+=1
            if row['ending']:
                e=row['ending']
                print(row['name'],row['seed'],e['pitch'],len(e['pairs']),
                      'delay ms',round(1000*e['delay'],3),'extra ms',
                      round(1000*(e['delay']-e['delayBefore']),3),flush=True)
    assert {name:count['readings'] for name,count in panels.items()}==EXPECTED
    assert totals['changed']>0
    write(dest,'report.json',dict(**meta,controlSession=baseline_meta['session'],
                                 control=control.name,changedFromControl=changes,totals=totals,
                                 masks=masks,panels=panels,cases=rows))
    print(dict(totals),flush=True)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline',action='store_true')
    baseline() if parser.parse_args().baseline else trial()
