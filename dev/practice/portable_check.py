"""R161 keyboard port. Rebuild a public-style in-memory site, no publication."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT/'local/instrument_practice/portable'
SITE = Path(os.environ.get('CONTINUONET_SITE', ROOT.parent/'cbassuarez.github.io')).resolve()
sys.path[:0] = [str(HERE),str(HERE.parent)]
import portable, serve, sequence, upbeat

R161='b1cf39b7f20538dc6778e1f8f23bfd7303b49f749d814c3532e22f7be0bbd495'


def production(files):
    edit = serve.edit
    upbeat.notation(files,edit)
    sequence.transport(files,edit)
    edit(files,'script.js','const { bpm, region, florid, timing, closing } = characterOf(of);',
         'const { bpm, region, florid, timing, closing, genre } = characterOf(of);')
    edit(files,'script.js','instrument: of.instrument, bpm, timing, closing, school:',
         'instrument: of.instrument, bpm, timing, closing, style: genre, school:')
    edit(files,'script.js','else if (finish) config.finish = finish;',"""else if (finish) config.finish = finish;
  else if (of.finish && of.passes === 1 && of.notes.length > 1) {
    const split = text.lastIndexOf(' ');
    config.finish = text.slice(split + 1);
    config.text = text.slice(0, split).replace(/ [|]$/, '');
  }""")


def build(number='161',*,recall=None):
    if recall is None:
        recall=int(number)>=167
    candidate=json.loads((ROOT/f'pretrain/round{number}/candidate.json').read_bytes())
    if number=='161':
        assert candidate['checkpoint']==R161
    player=ROOT/f'local/round{number}'/candidate['source']
    lab=SITE/'public/labs/continuonet'
    raw={p.name:p.read_bytes() for p in lab.iterdir() if p.suffix in ('.html','.js','.py','.css')}
    production(raw)
    before=raw.copy()
    published=portable.install(raw,serve.edit,recall=recall)
    assert published==sorted(['presets.js','source.css','source.js','form.js','bridge.py',
                              'worker.js','organ_return.py','index.html','script.js'])
    for k in ('address.js','music.js','character.js','audio.js','take.js','staff.js','sw.js'):
        assert raw[k]==before[k]
    for start,stop in [('async function shorten(query)', 'async function share'),('async function settle()', '\n}')]:
        for code in (raw['script.js'],before['script.js']):
            assert start.encode() in code
        def block(data):
            return data.split(start.encode(),1)[1].split(stop.encode(),1)[0].split(b'\n}',1)[0]
        added=b", 'organ_return.py', 'form.js', 'source.js', 'source.css'"
        assert block(raw['script.js']).replace(added,b'')==block(before['script.js'])
    assert raw['script.js'].count(added)==1
    files,adapter,info=serve.snapshot(SITE,player,None,whole=True)
    assert not adapter and info['checkpoint']==candidate['checkpoint']
    local=portable.install(files,serve.edit,recall=recall)
    for k in published:
        if k not in ('index.html','script.js'):
            assert raw[k]==files[k],k
    info.update(transportBridge=serve.sha(files['bridge.py']),catalog=serve.sha(files['presets.js']),
                baseSession=info.pop('session'),portable=True)
    del files['checkpoint.json']
    info['session']=serve.fingerprint(files|{'identity':json.dumps(info,sort_keys=True).encode()})
    files['checkpoint.json']=json.dumps(info,indent=2).encode()
    meta=dict(session=info['session'],checkpoint=info['checkpoint'],site=info['site'],local=local,
              files={k:serve.sha(raw[k]) for k in published},
              sources={k:serve.sha((HERE/k).read_bytes()) for k in portable.SOURCES})
    return player,files,raw,meta


def node(script,data):
    return json.loads(subprocess.check_output(['node',HERE/script],input=json.dumps(data),text=True,cwd=ROOT))


def check(player,files,raw,meta,instrument,seed):
    modules={k:raw[k].decode() for k in ('address.js','music.js','character.js','audio.js','take.js',
                                          'source.js','form.js','presets.js','script.js')}
    catalog=node('reprise_catalog.mjs',modules)
    context=dict(instrument=instrument,seed=seed,modules=modules)
    inputs=node('portable_check.mjs',context)
    assert set(inputs)=={p['name'] for p in catalog} and len(inputs)==39
    api={}
    sys.path.insert(0,str(player))
    os.chdir(player)
    exec(compile(raw['bridge.py'],'bridge.py','exec'), api)
    assert Path(api['reader'].__file__).parent==player and not hasattr(api['reader'].chains,'_exchange')
    out=OUT/meta['checkpoint'][:12]
    out.mkdir(parents=True,exist_ok=True)
    report=dict(meta=meta,seed=seed,instrument=instrument,catalog=catalog,rows={})
    path=out/f'{instrument}-{seed}.json'
    results={}
    for name,cfg in inputs.items():
        start=time.monotonic()
        result=json.loads(api['realize'](json.dumps(cfg)))
        row=dict(seconds=round(time.monotonic()-start,3),seed=result.get('seed'),midi=result.get('sha256'))
        if 'error' in result:
            row['error']=result['error']
        else:
            notes,bass=result['notes'],result['bass']
            assert all(0<=n[1]<n[2]<=result['length']+.00001 for n in notes)
            assert bass[0]==0 and all(a<b for a,b in zip(bass,bass[1:]))
            row.update(notes=len(notes),bass=len(bass))
            if 'form' in cfg:
                sections=result['trace']['sections']
                order=cfg['form']['order']*cfg['passes']
                assert [s['label'] for s in sections]==order
                assert [s['previous'] for s in sections]==[order[:i].count(s) for i,s in enumerate(order)]
                assert [s['stop']-s['first'] for s in sections]==cfg['form']['counts']*cfg['passes']
                assert result['sha256']==api['fingerprint']([notes,bass,result['length']])
                assert result['join29']['after']['body']['closed']
                row.update(segments=sections)
            results[name]={k:result[k] for k in ('notes','bass','length')}
        print(name,row.get('error',row.get('notes')),flush=True)
        report['rows'][name]=row
        path.write_text(json.dumps(report,indent=1)+'\n')
    report['restored']=node('portable_check.mjs',dict(context,readings=results))
    path.write_text(json.dumps(report,indent=1)+'\n')
    print('restored',len(report['restored']),'of',len(inputs),flush=True)
    assert len(results)==len(inputs)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--round',default='161')
    p.add_argument('--instrument',default='harpsichord',choices=['harpsichord','organ'])
    p.add_argument('--port',type=int)
    p.add_argument('--seed',type=int,default=71102)
    a=p.parse_args()
    player,files,raw,meta=build(a.round)
    if a.port is None:
        check(player,files,raw,meta,a.instrument,a.seed)
    else:
        with serve.Server(('127.0.0.1',a.port),serve.Handler) as server:
            server.host='127.0.0.1:'+str(server.server_port)
            server.files,server.adapter,server.info=files,None,json.loads(files['checkpoint.json'])
            print('http://'+server.host+serve.LAB, meta['session'],flush=True)
            server.serve_forever()
