"""Two-round release-bridge audit of the exact preset configurations.

.venv/bin/python -IB dev/practice/portable_stream.py 71241 71242
.venv/bin/python -IB dev/practice/portable_stream_check.py 71241 71242
Append --round 167 to use its signed recall extension and isolated output.

The second call uses the same seed as the matching first strain of the
second pass. It preserves the bridge's fixed sequence advancement while
allowing every played note and every signed section to be compared.
"""
import argparse
import copy
import gzip
import json
import os
from pathlib import Path
import sys
from time import monotonic
from unittest.mock import patch

for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS','MKL_NUM_THREADS',
             'NUMEXPR_NUM_THREADS','BLIS_NUM_THREADS'):
    os.environ[name]='1'
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import portable_check as port

OUT=port.OUT/'stream'
KEYBOARDS=('harpsichord','organ')
R167='d1a9a0eaa674f01e0901f7d091ae92ef658a282429af395d94f7cd4fafbf7f41'
ZIP167='bafd476796cacc2271b9540b4e5d3b2cd185413ad2664d59e2ea288ba94f56d3'


def options(*,partial=False):
    p=argparse.ArgumentParser()
    p.add_argument('--round',choices=('161','167'),default='161')
    p.add_argument('seeds',type=int,nargs='*',default=[71241,71242])
    if partial:
        p.add_argument('--partial',action='store_true')
    return p.parse_args()


def folder(number):
    return OUT if number=='161' else port.OUT/'stream167'


def bundle(number):
    player,files,raw,meta=port.build(number)
    if number=='167':
        assert meta['checkpoint']==R167 and port.serve.sha(files['player.zip'])==ZIP167
        assert b'focus=next_label, recall=dict(recall)' in raw['bridge.py']
        meta.update(archive=ZIP167,recall=True)
    else:
        assert meta['checkpoint']==port.R161
    return player,raw,meta


def save(path,data):
    raw=json.dumps(data,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
    with path.open('xb') as f:
        f.write(gzip.compress(raw,compresslevel=1,mtime=0))


def load(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def requests(raw,instrument,seed):
    modules={k:v.decode() for k,v in raw.items() if k.endswith('.js')}
    inputs=port.node('portable_check.mjs',dict(instrument=instrument,seed=seed,modules=modules))
    forms={k:c for k,c in inputs.items() if c.get('form')}
    assert len(forms)==17 and all(c['passes']==1 and c['seed']==seed for c in forms.values())
    return forms


def state(api,link):
    if not link:
        return None
    body=link['body']
    result=dict(digest=link['digest'],valid=api['fingerprint'](body)==link['digest'],
                form106=body.get('form106'),strains=body.get('strains'),
                closed=body.get('closed'),instrument=body.get('instrument'))
    if 'recall' in api['_remember'].__code__.co_varnames:
        hand=body['physical']
        start=body['starts'][-1]
        result['witness']=dict(start=start,cut=hand['cut'],digest=api['fingerprint'](hand),
            rows=[[r[k] for k in ('tick','pitch','track','end','hand')] for r in hand['rows']
                  if r['tick']>=start],tempo=hand['tempo'])
    return result


def read(api,c):
    original=api['_read']
    trace=[]
    def observed(part,section=False):
        copy_in=copy.deepcopy(part)
        before=copy_in['continuation']['after']
        copy_in['continuation']['after']=state(api,before)
        out=original(part,section)
        r=json.loads(out)
        if 'join29' in r:
            j=r['join29']
            j['after']=state(api,j['after'])
        trace.append(dict(request=copy_in,section=section,result=r))
        return out
    with patch.dict(api,_read=observed):
        result=json.loads(api['realize'](json.dumps(c)))
    return dict(parts=trace,result=result)


def compare(api,c):
    words=c['text'].replace('|',' ').split()
    lead=' '.join(words[:2])
    count=sum(c['form']['counts'])
    span=len(c['form']['order'])
    assert count==len(words)
    first=read(api,dict(c,finish=lead,continuation=dict(after=None,keep=count)))
    aligned=1+(c['seed']-1+7919*span)%999999
    second=None
    if 'error' not in first['result']:
        signed=first['result']['join29']['after']
        second=read(api,dict(c,seed=aligned,continuation=dict(after=signed,keep=None)))
    both=read(api,dict(c,passes=2))
    return dict(config=c,continuedSeed=aligned,first=first,second=second,both=both)


def main(seeds,number='161'):
    player,raw,meta=bundle(number)
    sys.path.insert(0,str(player))
    os.chdir(player)
    api={}
    exec(compile(raw['bridge.py'],'bridge.py','exec'),api)
    assert Path(api['reader'].__file__).parent==player
    start=monotonic()
    print('Pinned',meta['session'],meta['files']['bridge.py'],flush=True)
    for seed in seeds:
        inputs={k:requests(raw,k,seed) for k in KEYBOARDS}
        for name in sorted(inputs['organ'],key=lambda n:(n!='Rondeau',n)):
            for instrument in KEYBOARDS:
                directory=folder(number)/f'{seed}'/instrument
                directory.mkdir(parents=True,exist_ok=True)
                output=directory/(name+'.json.gz')
                c=inputs[instrument][name]
                if output.exists():
                    previous=load(output)
                    assert previous['meta']==meta and previous['config']==c
                    continue
                row=compare(api,c)
                save(output,dict(meta=meta,**row))
                errors={k:v['result']['error'] for k,v in row.items()
                        if k in ('first','second','both') and v and 'error' in v['result']}
                print(seed,instrument,name,errors or 'issued',round(monotonic()-start,2),flush=True)


if __name__=='__main__':
    args=options()
    main(args.seeds,args.round)
