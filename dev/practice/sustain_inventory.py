"""Issue the 39 native viol presets for an offline sustain audit.

.venv/bin/python -IB dev/practice/sustain_inventory.py
node dev/practice/sustain_inventory.mjs
Append 71107 to both commands for a separate fresh panel.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OUT=ROOT/'local/instrument_practice/sustain/inventory'
sys.path.insert(0,str(HERE))
from inside_catalog import groups
from handoff_panel import FLAGS,PIN

SESSION='bd7d67e0fbf3eab281d61f8a87f643f431371cec6f7a8cbd9160181ae065b25f'
RESOURCES='7270c21e9df03b9df9e23f2268adcc808bb464ef663f0d8af2fe779e67839baf'
PLAYER='627dd1ec87c1fb8804afc7755e4754306f41065c8c3978f92539e0a83489d7d1'
BANK='e6c6a02e7756297f3729d46273372a8747df9b5e6d6c311f4dc3e45e87dcb574'


def presets(api,files,seed):
    # Use the same preset converter as inside_catalog, with the new seed
    # available to the character reader before any tempi are chosen.
    script=files['plain/script.js'].decode()
    configuration=script[script.index('function configuration'):script.index('// ---- drawing')]
    debug=files['script.js'].decode()
    assert configuration==debug[debug.index('function configuration'):debug.index('// ---- drawing')]
    imports=(HERE/'form_test.mjs').read_text().split('const cases = {};')[0]
    code=imports+'\n'+configuration+"""
const configs=[];
for(const [group,list] of Object.entries(PRESETS)) for(const p of list) {
  const params=new URLSearchParams({k:p.k,m:p.m,n:p.n??0,s:seed,b:p.b,g:p.g,i:instrument});
  for(const k of ['r','f','q']) if(p[k])params.set(k,p[k]);
  const of=open(params);
  configs.push([p.name,group,configuration({of,passes:1})]);
}
process.stdout.write(JSON.stringify(configs));
"""
    return json.loads(subprocess.check_output(
        ['node','--v8-pool-size=1','--input-type=module','--eval',code,'--','--context'],
        cwd=ROOT,text=True,input=json.dumps(dict(seed=seed,instrument='viol',modules=api['modules']))))


def issue(seed,trial=False):
    flags=dict(FLAGS,HANDOFF=1)
    os.environ['CONTINUONET_SUSTAIN']=('2' if os.environ.get('CONTINUONET_SUSTAIN')=='2' else '1') if trial else '0'
    for key,v in flags.items():
        os.environ['CONTINUONET_'+key]=str(v)
    import preview,form_test
    with patch.object(preview,'SUSTAIN',False):
        base,parent=preview.snapshot()
    resources={k:sha256(v).hexdigest() for k,v in base.items() if k!='checkpoint.json'}
    digest=sha256(json.dumps(resources,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    assert parent['checkpoint']==PIN and digest==RESOURCES,parent['session']
    assert parent['recordings']['viol']==BANK and resources['strings.js']==PLAYER
    files,info=preview.snapshot() if trial else (base,parent)
    if trial:
        assert info['sustain'] and {k for k in files if files[k]!=base.get(k)}=={
            'audio.js','plain/audio.js','strings.js','checkpoint.json','recorded/viol/sustain.json','recorded/viol/sustain.wav'}
    with patch.object(preview,'snapshot',return_value=(files,info)):
        api=form_test.bridge('viol')
    out=OUT if seed==71102 else OUT/f'seed-{seed}'
    out.mkdir(exist_ok=True,parents=True)
    if not trial:
        (out/'strings.mjs').write_bytes(files['strings.js'])
        (out/'manifest.json').write_bytes(files['recorded/viol/manifest.json'])
    cases=[]
    for name,group,c in presets(api,files,seed):
        assert c['seed']==seed and c['instrument']=='viol'
        result=json.loads(api['realize'](json.dumps(c)))
        assert 'error' not in result,(name,result.get('error'))
        assert result['sha256']==api['string_player'].fingerprint(
            [result['notes'],result['bass'],result['length']])
        assert result['trace']['instrument']=='viol'
        owners=[]
        for g,notes in zip(result['trace']['grips'],groups(result),strict=True):
            owners.extend(dict(event=g['event'],part=g['part'],at=g['at'],pitch=g['written'],
                               shape=g['shape'],echo=g.get('echo',False),count=len(notes)) for _ in notes)
        assert len(owners)==len(result['notes'])
        cases.append(dict(name=name,group=group,spec=c,seed=result['seed'],notes=result['notes'],
                          bass=result['bass'],length=result['length'],sha256=result['sha256'],
                          proposal=result['trace']['proposalSHA256'],owners=owners))
        print(len(cases),name,result['seed'],len(owners),flush=True)
    assert len(cases)==39
    manifest={k:sha256(files[k]).hexdigest() for k in ('strings.js','presets.js','audio.js','bridge.py')}
    if trial:
        original=json.loads((out/'native.json').read_bytes())
        assert original['cases']==cases
        (out/'trial-check.json').write_text(json.dumps(dict(session=info['session'], seed=seed,
             control=original['session'], resources=digest, files=manifest,
             matched=[r['sha256'] for r in cases]),indent=1)+'\n')
        print('Matched all',len(cases),'native readings on',info['session'])
        return
    receipt=dict(session=info['session'],reference=SESSION,resources=digest,bank=BANK,
                 checkpoint=PIN,flags=flags,manifest=manifest,cases=cases)
    (out/'native.json').write_text(json.dumps(receipt,allow_nan=False)+'\n')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('seed',nargs='?',type=int,choices=(71102,71107),default=71102)
    parser.add_argument('--verify-trial',action='store_true')
    options=parser.parse_args()
    issue(options.seed,options.verify_trial)
