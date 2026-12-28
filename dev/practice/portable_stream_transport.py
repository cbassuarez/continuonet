"""No-audio checks of release transport, take codec and rejected fallback seeds.

.venv/bin/python -IB dev/practice/portable_stream_transport.py 71241 71242
.venv/bin/python -IB dev/practice/portable_stream_transport.py --round 167 71241 71242
"""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from portable_stream import KEYBOARDS, HERE, bundle, folder, load, options, port, read

# Use the release test's exact module loader. Only the scheduler is active,
# with a timely worker response and a silent tick method.
PLAYBACK=r"""
const a = script.indexOf('function appendReading(');
assert.ok(a>=0);
const append = new Function(script.slice(a,script.indexOf('\n}',a)+2)+'\nreturn appendReading;')();
const perf=()=>({notes:[],bass:[],rounds:[],history:null,length:0,now:0,tick(){},add:Performance.prototype.add});
const result={};
for(const p of Object.values(PRESETS).flat()){
  if(!p.form||!readings[p.name])continue;
  const params=new URLSearchParams({k:p.k,m:p.m,n:'2',s:seed,b:p.b,g:p.g,i:instrument});
  for(const k of ['r','f','q'])if(p[k])params.set(k,p[k]);
  const of=open(address(open(params))), count=body(of);
  const {first,second,both,cfg}=readings[p.name];
  const intro=config({of,seed,passes:1,lead:true});
  assert.deepEqual(intro,{...cfg,finish:cfg.text.split(' ').filter(n=>n!=='|').slice(0,2).join(' ')});
  assert.deepEqual(config({of,seed,passes:2}),{...cfg,passes:2});
  const stream=perf(),direct=perf();
  append(stream,first,{count,rounds:1,last:false});
  assert.equal(stream.notes.length,first.notes.length);
  assert.equal(stream.bass.length,count);
  assert.equal(stream.history.digest,second.join29.before);
  append(stream,second,{count,rounds:1,last:true});
  append(direct,both,{count,rounds:2,last:true});
  assert.ok(stream.closed&&direct.closed);
  assert.equal(stream.history.digest,direct.history.digest);
  assert.equal(stream.bass.length,count*2);
  assert.equal(stream.notes.length,both.notes.length);
  assert.equal(stream.rounds.length,2);
  const span=(x,y)=>{
    assert.equal(x.length,y.length);
    return x.reduce((d,v,i)=>Math.max(d,Math.abs(v-y[i])),0);
  };
  const drift=Math.max(span(stream.bass.flat(),direct.bass.flat()),span(stream.notes.flat(),direct.notes.flat()),
    span(stream.rounds,direct.rounds),Math.abs(stream.length-direct.length));
  assert.ok(drift<1e-8);
  const codes=[stream,direct].map(q=>pack(last(heard(q,false),2)));
  const [t,u]=codes.map(code=>unpack(code,of));
  assert.ok(t&&u);
  assert.equal(t.rounds,2);
  assert.equal(t.bass.length,count*2);
  assert.equal(t.notes.length,both.notes.length);
  result[p.name]={drift,keys:t.notes.length,bass:t.bass.length,bytes:codes[0].length,encodedIdentical:codes[0]===codes[1],
    gridDrift:Math.max(span(t.bass,u.bass),span(t.notes.flat(),u.notes.flat()),Math.abs(t.length-u.length))};
}
process.stdout.write(JSON.stringify(result));
"""


def node(raw,seed,instrument,readings):
    modules={k:v.decode() for k,v in raw.items() if k.endswith('.js')}
    script=(HERE/'portable_check.mjs').read_text()
    assert script.count('const result={};')==1
    source=script.split('const result={};')[0]+PLAYBACK
    context=dict(instrument=instrument,seed=seed,modules=modules,readings=readings)
    result=subprocess.run(['node','--input-type=module','--eval',source],text=True,
                       input=json.dumps(context),capture_output=True,cwd=port.ROOT)
    if result.returncode:
        raise ValueError(result.stderr[-1400:])
    return json.loads(result.stdout)


def retry(api,row):
    reader=api['reader']
    original=reader.chains
    failures=[]
    def watch(**kw):
        try:
            return original(**kw)
        except Exception as e:
            failures.append(dict(seed=kw['seed'],kind=type(e).__name__,error=str(e)[:800]))
            raise
    with patch.object(reader,'chains',watch):
        replay=read(api,dict(row['config'],passes=2))
    assert replay==row['both']
    return failures


def named_returns(api,row):
    """Check the R167 reader's actual recall lookup against heard keys."""
    from r167 import named167
    direct=empty=0
    for part in row['both']['parts'][1:]:
        prior=part['request']['continuation']['after']
        packet=prior['strains']
        state=dict(strains=packet)
        if prior['form106'] is not None:
            state['form106']=prior['form106']
        named167.validate(state)
        current=part['result']['join29']['after']['witness']
        span=current['cut']-current['start']
        source=packet['recall'].get(packet['focus'])
        if source:
            assert source['ticks']==span
            direct+=1
        else:
            empty+=1
        keys=source['keys'] if source else []
        for a,b in ((0,span),(0,span//2),(span//2,span)):
            expected=[(t-a,m) for t,m in keys if a<=t<b]
            assert named167.contacts(state,span,a,b-a)==expected
        assert named167.contacts(state,span+1,0,span)==[]
    proof=dict(returns=direct,firstEncounters=empty)
    for scenario in ('wrongFocus','missingRecall'):
        # Supply a well-formed digest of an intentionally incomplete copy.
        # The semantic guard must fire independently of checksum validation.
        link=copy.deepcopy(row['first']['result']['join29']['after'])
        packet=link['body']['strains']
        if scenario=='wrongFocus':
            packet['focus']='B'
        else:
            del packet['recall']['B']
        link['digest']=api['fingerprint'](link['body'])
        c=dict(row['config'],seed=row['continuedSeed'],continuation=dict(after=link,keep=None))
        rejected=json.loads(api['realize'](json.dumps(c)))
        # named167.validate runs before the outer adapter's own check.
        # Two identical summary histories can reach the latter.
        expected=('Wrong earlier statement' if scenario=='wrongFocus' else 'Incomplete named history')
        assert rejected.get('error') in ('Form: '+expected,'Form: Incomplete named contacts'),rejected.get('error')
        proof[scenario]=rejected['error']
    return proof


def main(seeds,number='161'):
    player,raw,meta=bundle(number)
    root=folder(number)
    sys.path.insert(0,str(player))
    os.chdir(player)
    api={}
    exec(compile(raw['bridge.py'],'bridge.py','exec'),api)
    for seed in seeds:
        summary=json.loads((root/f'{seed}.json').read_bytes())
        assert summary['meta']['checkpoint']==meta['checkpoint']
        assert summary['meta']['files']==meta['files']
        result={}
        for instrument in KEYBOARDS:
            inputs={}
            extras={}
            for r in summary['rows']:
                if r['instrument']!=instrument:
                    continue
                name=r['name']
                row=load(root/str(seed)/instrument/(name+'.json.gz'))
                entry=extras[name]=dict(retries=[])
                if r['retries'] or r['refusals']:
                    entry['retries']=retry(api,row)
                    if not r['refusals']:
                        assert len(entry['retries'])==sum(z['issued']-z['requested'] for z in r['retries'])
                    print(seed,instrument,name,entry['retries'],flush=True)
                if not r.get('passed'):
                    continue
                inputs[name]=dict(cfg=row['config'],**{k:row[k]['result'] for k in ('first','second','both')})
                # The original signed hand is never modified.
                after=copy.deepcopy(inputs[name]['first']['join29']['after'])
                after['body']['strains']['heard']['A']['past'][0][0]+=1
                altered=dict(row['config'],seed=row['continuedSeed'],continuation=dict(after=after,keep=None))
                rejection=json.loads(api['realize'](json.dumps(altered)))
                assert 'error' in rejection
                entry['tamper']=rejection['error']
                if number=='167':
                    entry['named']=named_returns(api,row)
            checks=node(raw,seed,instrument,inputs)
            assert set(checks)==set(inputs)
            for name,values in checks.items():
                extras[name].update(values)
            print(seed,instrument,len(checks),'rejoined',
                  sum(c['encodedIdentical'] for c in checks.values()),'byte-identical',flush=True)
            result[instrument]=extras
        data=json.dumps(dict(meta=summary['meta'],rows=result),indent=1,ensure_ascii=False,
                        allow_nan=False)+'\n'
        dest=root/f'{seed}-transport.json'
        if dest.exists():
            assert dest.read_text()==data
        else:
            with dest.open('x') as f:
                f.write(data)


if __name__=='__main__':
    assert __debug__
    args=options()
    main(args.seeds,args.round)
