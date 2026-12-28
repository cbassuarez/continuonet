"""Inventory the original 61483 harpsichord in two binary forms. No trial.

.venv/bin/python -IB dev/practice/strain_windows.py
Append --reuse to rerun only the window analysis on these local receipts.
"""
import argparse
from collections import Counter
from hashlib import sha256
from itertools import accumulate, pairwise
import json
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

for var in ('MKL_NUM_THREADS','OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):
    os.environ[var] = '1'
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT/'local/instrument_practice/middle/strains'
STUDY = ROOT/'pretrain/instrument_practice'
sys.path[:0] = [str(HERE),str(STUDY)]
from cell_timing import WIDTHS, context, key, label

SEEDS = (73580,73581,73582,73583)
PIECES = ('Pavane','Loure')
SESSION = 'e9af31f26f64bf97eaf7e4e8ac92e38037dacef15f3907fba872faaf4ddc684d'
RESOURCES = '99e7cbb227efecf0f8bd53d5898fc3fde2789c9f0c3f4b95238fb8287c4cf6f4'
FLAGS = dict(ROUND=120,SPEAK=2,ENTRANCE=2,BOW_RHYTHM=1,SLUR=1,FIGURE=1,
             INSIDE=1,SECOND=1,UNISSON=1,HANDOFF=1,SUSTAIN=2)


def digest(data):
    return sha256(data).hexdigest()


def mount():
    for k in list(os.environ):
        if k.startswith('CONTINUONET_') and k != 'CONTINUONET_SITE':
            del os.environ[k]
    for k,v in FLAGS.items():
        os.environ['CONTINUONET_'+k] = str(v)
    import preview, form_test
    files,info = preview.snapshot()
    assets = {k:digest(v) for k,v in files.items() if k != 'checkpoint.json'}
    assert digest(json.dumps(assets,sort_keys=True,separators=(',',':')).encode()) == RESOURCES
    assert info['checkpoint'].startswith('4f134d4cd3f6') and info['sustain']
    with patch.object(preview,'snapshot',return_value=(files,info)):
        api = form_test.bridge('harpsichord')
    assert (form_test.PLAYER/'r120/cell_timing.json').read_bytes() == (STUDY/'cell_timing.json').read_bytes()
    return api,files,info


def presets(api, files, seed):
    script = files['script.js'].decode()
    setup = script[script.index('function configuration'):script.index('// ---- drawing')]
    imports = (HERE/'form_test.mjs').read_text().split('const cases = {};')[0]
    code = imports+'\n'+setup+"""
const output={};
for(const p of Object.values(PRESETS).flat()){
  if(!['Pavane','Loure'].includes(p.name))continue;
  const params=new URLSearchParams({k:p.k,m:p.m,n:p.n??0,s:seed,b:p.b,g:p.g,i:instrument});
  for(const k of ['r','f','q'])if(p[k])params.set(k,p[k]);
  const of=open(params);
  output[p.name]=configuration({of,passes:1});
}
process.stdout.write(JSON.stringify(output));
"""
    configs = json.loads(subprocess.check_output(
        ['node','--v8-pool-size=1','--input-type=module','--eval',code,'--','--context'],
        cwd=ROOT,text=True,input=json.dumps(dict(seed=seed,instrument='harpsichord',modules=api['modules']))))
    assert set(configs) == set(PIECES)
    return configs


def issue(api,name,c,info):
    import assess10,keyaudit,record,substitution15
    assert c['instrument']=='harpsichord' and c['seed'] in SEEDS and c['form']['kind']=='binary'
    reader=api['reader']
    read=reader.chains
    plans={}
    def observe(*args,**kw):
        p=read(*args,**kw)
        encoded=assess10.encode(p)
        plans[digest(encoded)] = (p,encoded)
        return p
    with patch.object(reader,'chains',observe):
        r=json.loads(api['realize'](json.dumps(c)))
    assert 'error' not in r,r.get('error')
    assert r['sha256']==api['fingerprint']([r['notes'],r['bass'],r['length']])
    trace=r['trace']['sections']
    assert ''.join(s['label'] for s in trace)=='AABB'
    wire=Counter((m,on,off) for m,on,off,_ in r['notes'])
    sections=[]
    for k,part in enumerate(trace):
        p,midi=plans[part['midiSHA256']]
        assert p['seed']==part['seed'] and p['instrument']=='harpsichord'
        decoded=keyaudit.decode(midi)
        assert decoded[2]==960 and keyaudit.scan(*decoded)['passed']
        assert substitution15.verify(*decoded,p['fingering']['assignments'])
        midi_keys={(m,t,u) for t,u,m,track in decoded[0] if track==2}
        at=record.clock(p)[1]
        origin=r['bass'][part['first']]
        keep=part['stop']-part['first']
        cut=round((p['bass'][keep][1] if k<3 else p['length'])*960)
        upper={}
        for a in p['actions']:
            m,t,u=a['m'],round(a['on']*960),round(a['end']*960)
            if k<3 and at(t/960)>=at(cut/960)-.01:
                continue
            start=origin+at(t/960)
            stop=origin+at(min(u,cut)/960)
            assert wire[m,start,stop]>0,(name,k,m,t,u,start,stop)
            wire[m,start,stop]-=1
            if a['hand']=='R':
                assert (m,t,u) in midi_keys
                upper[m,t]=dict(end=u,kind=a['kind'],on=start,off=stop)
        sec=dict(part,cut=cut,lines=[],preview=0)
        for v in p['voicelines']:
            if 'open_passage' not in v:
                continue
            i=v['slot']
            s=p['structure'][i]
            if s['event']>=keep:
                sec['preview']+=1
                continue
            assert v['action']=='line' and v['score']['score']=='passaggio'
            start,stop=round(s['t']*960),round((s['t']+s['d'])*960)
            assert start<stop<=cut
            pitches=list(v['keys'])
            nominal=list(v['nominal'])+[stop]
            actual=v.get('actual_ticks',[])
            assert len(nominal)==len(pitches)+1 and nominal[0]==start
            assert v.get('division_verified') and len(actual)==len(pitches)
            contacts=[upper[m,t] for m,t in zip(pitches,actual,strict=True)]
            sec['lines'].append(dict(slot=i,event=s['event'],rank=v['rank'],beat=round(s['beat']*960),
                keys=pitches,nominal=nominal,written=v['score']['written_ticks'],actual=actual,
                intended=v['onsets'],fresh=[t>=start for t in actual],contacts=contacts,
                signature=p['time_signature'],pcs=s['pcs']))
        sections.append(sec)
    assert not +wire, list((+wire).items())[:2]
    return dict(name=name,seed=c['seed'],instrument=c['instrument'],session=info['session'],
                resources=RESOURCES,checkpoint=info['checkpoint'],meter=c['meter'],bpm=c['bpm'],
                amount=c['florid'],wireSHA256=r['sha256'],contacts=len(r['notes']),sections=sections)


def inventory(r,table):
    for k,sec in enumerate(r['sections']):
        for line in sec['lines']:
            times=line['nominal']
            n,d=line['signature']
            bar=3840*n//d
            for j in range(len(times)-2):
                for count in (2,3,4):
                    end=j+count
                    if end>=len(times):break
                    keys=line['keys'][j:end]
                    old=times[j:end+1]
                    width=old[-1]-old[0]
                    beat=(line['beat']+old[0]-times[0])%bar
                    pos='inside' if j and end<len(times)-1 else 'both' if not j and end==len(times)-1 else 'start' if not j else 'end'
                    row=dict(name=r['name'],seed=r['seed'],strain=k,slot=line['slot'],index=j,
                        count=count,keys=keys,position=pos,nominal=old,actual=line['actual'][j:end],
                        unique=len(set(keys))==count,offers=[])
                    if not all(line['fresh'][j:end]):row['status']='carried'
                    elif any(a==b for a,b in pairwise(keys)):row['status']='repeat'
                    elif beat+width>bar:row['status']='barline'
                    elif width not in WIDTHS:row['status']='width'
                    else:
                        ctx=context(f'{n}/{d}',beat,width,keys)
                        phase=table.get(key(ctx[:4]))
                        gaps=tuple(b-a for a,b in pairwise(old))
                        before=label(gaps)
                        row.update(context=key(ctx[:4]),before=before)
                        if not phase:
                            row['status']='unsupported'
                        else:
                            row.update(status='supported',support=phase['support'])
                            meter=table[key(ctx[:3])]
                            for after,evidence in phase['counts'].items():
                                if not evidence or after in (before,'other'):continue
                                parts=tuple(map(int,after.split(':')))
                                if len(parts)!=count or width%sum(parts):continue
                                ratio=phase['p'][after]/phase['p'][before]
                                boost=ratio*meter['p'][before]/meter['p'][after]
                                alternative=list(accumulate((width*t//sum(parts) for t in parts),initial=old[0]))
                                motion=max(abs(a-b) for a,b in zip(old,alternative,strict=True))
                                assert alternative[-1]==old[-1]
                                if ratio>=3 and boost>=1.5 and 0<motion<=480:
                                    row['offers'].append(dict(after=after,ratio=ratio,boost=boost,
                                        observations=evidence,motion=motion,nominal=alternative))
                    yield row


def summary(rows):
    offered=[r for r in rows if r['offers']]
    known=[r for r in offered if r['before']!='other']
    def describe(sub):
        return dict(windows=len(sub),unique=sum(r['unique'] for r in sub),
                    lines=len({(r['name'],r['seed'],r['strain'],r['slot']) for r in sub}),
                    positions=Counter(r['position'] for r in sub),
                    patterns=Counter(r['before'] for r in sub))
    return dict(windows=len(rows),status=Counter(r['status'] for r in rows),
                allOffers=describe(offered),named=describe(known),
                strict=describe([r for r in known if r['position']=='inside' and r['unique']]))


def write(path,data):
    path.write_text(json.dumps(data,indent=1,allow_nan=False)+'\n')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reuse',action='store_true')
    reuse=parser.parse_args().reuse
    OUT.mkdir(parents=True,exist_ok=True)
    if not reuse:
        api,files,info=mount()
    model=STUDY/'cell_timing.json'
    table=json.loads(model.read_bytes())
    all_rows=[]
    for seed in SEEDS:
        if not reuse:configs=presets(api,files,seed)
        for name in PIECES:
            path=OUT/f'{name}-{seed}.json'
            if not reuse:write(path,issue(api,name,configs[name],info))
            r=json.loads(path.read_bytes())
            assert r['resources']==RESOURCES and (r['name'],r['seed'])==(name,seed)
            rows=list(inventory(r,table))
            print(name,seed,'lines',sum(len(s['lines']) for s in r['sections']),summary(rows),flush=True)
            all_rows+=rows
    write(OUT/'windows.json',all_rows)
    result=dict(source=SESSION,assets=RESOURCES,audit=digest(Path(__file__).read_bytes()),
                model=digest(model.read_bytes()),overall=summary(all_rows),
                pieces={n:summary([r for r in all_rows if r['name']==n]) for n in PIECES})
    print(result,flush=True)
    write(OUT/'summary.json',result)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Run with assertions enabled')
    main()
