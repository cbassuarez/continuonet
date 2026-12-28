"""Round-trip every paired-panel practice take on the mounted player code."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from collections import Counter

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import preview
from balance_returns import OUT, digest

program=r"""
const tick=t=>Math.round(t*200);
const ms=x=>5*x;
const rows=[],different=[],internalLight=[],requests=[];
let contacts=0;
for (const row of readings) {
  const {cfg,name,notes,bass,length,pair}=row;
  const of=open(new URLSearchParams({k:cfg.key,m:cfg.meter,n:1,s:cfg.seed,
    b:cfg.text,i:instrument,q:cfg.bpm,g:cfg.style,r:'italian',c:cfg.closing,t:cfg.timing,e:cfg.florid}));
  assert.equal(write(of).text,cfg.text,name);
  const projected=forPlayer(of);
  if (projected.text!==cfg.text) {
    assert.equal(cfg.key,'Cm',name);
    assert.equal(projected.text,cfg.text.replace(/(G[23]):#3\*/,'$1:n3*'),name);
    different.push(name);
  }
  assert.deepEqual(projected.silent,cfg.silent,name);
  assert.deepEqual(projected.hands,[],name);
  if (cfg.light?.length) internalLight.push(name);
  assert.deepEqual(projected.light,[],name);
  assert.deepEqual(open(address(of)),of,name);
  const {bpm,region,florid,timing,closing,genre}=characterOf(of);
  const meter=/^[1-4]\/4$/.test(of.meter)?Number(of.meter[0]):of.meter;
  requests.push({name,cfg:{meter,key:of.key,passes:of.passes,seed:of.seed,instrument:of.instrument,
    text:projected.text,silent:projected.silent,style:genre,school:REGIONS[region].school,
    tries:4,bpm,florid,timing,closing}});
  const playing={notes:[],bass:[],rounds:[],tick(){}};
  Performance.prototype.add.call(playing,{notes,bass,length},{count:of.notes.length,rounds:1,last:true});
  assert.equal(playing.closed,true,name);
  const encoded=pack(last(heard(playing,false),1));
  const replay=unpack(encoded,open(address(of)));
  assert.ok(replay,name);
  const issued=[...notes].sort((a,b)=>a[1]-b[1]||a[0]-b[0]);
  assert.deepEqual(replay.notes,issued.map(([key,on,off,tag])=>[key,tick(on)/200,tick(off)/200,tag]));
  assert.deepEqual(replay.bass,bass.map(x=>tick(x)/200));
  contacts+=notes.length;
  if (!pair) continue;
  const {attack,release,m,partnerOn,partners}=pair;
  const a=tick(attack),lift=tick(release),group=tick(partnerOn);
  const up=replay.notes.find(([key,on,off])=>key===m && tick(off)===lift);
  const down=replay.notes.find(([key,on])=>key===m && tick(on)===a);
  assert.ok(up && down && lift>=group,name);
  for (const key of partners)
    assert.ok(replay.notes.some(([k,on,off])=>k===key && tick(on)===group && tick(off)>a),name);
  const lag=ms(a-group),reset=ms(a-lift),overlap=ms(lift-group);
  assert.ok(reset>=49 && lag<=56 && overlap>=0,name);
  rows.push({name,lag,reset,overlap});
}
console.log(JSON.stringify({cases:readings.length,contacts,rows,different,internalLight,requests}));
"""


def verify(canonical):
    assert __debug__ and preview.PAIRED
    files,meta=preview.snapshot()
    prefix='cb08837e124b'
    resources=digest({k:sha256(v).hexdigest() for k,v in files.items() if k!='checkpoint.json'})
    def panel(folder):
        data=json.loads((folder/f'panel/{prefix}.json').read_bytes())
        check=json.loads((folder/f'compare/{prefix}.json').read_bytes())
        assert resources==data['resources'] and data['session'].startswith(prefix)
        assert not check['errors'] and not check['unavailable'] and check['trial']['session']==data['session']
        result={}
        for row,ref in zip(data['rows'],check['rows'],strict=True):
            name=row['name']
            assert name==ref['name'] and name not in result and len(ref['splits'])<=1
            notes=[[c[k] for k in ('m','on','off','tag')] for c in row['contacts']]
            assert digest(notes)==ref['after']==row['wireSHA256']
            pair=next((s for s in ref['splits'] if s['kind']=='pair'),None)
            result[name]=dict(name=name,cfg=row['cfg'],bass=row['bass'],length=row['length'],notes=notes,pair=pair)
        return result,data['session']
    by_name,session=panel(OUT)
    folder=OUT
    if canonical:
        folder=OUT.parent/'spelling'
        updated,same=panel(folder)
        assert same==session and len(updated)==40
        assert updated.keys()=={name for name,r in by_name.items() if r['cfg']['key']=='Cm'}
        for name,r in updated.items():
            c=by_name[name]['cfg']
            assert dict(c,text=c['text'].replace('G2:#3*','G2:n3*'))==r['cfg']
        by_name.update(updated)
    readings=list(by_name.values())
    modules={k:files[k].decode() for k in ('address.js','audio.js','strings.js','take.js','music.js','figures.js',
                                        'character.js','form.js','presets.js')}
    imports=(HERE/'form_test.mjs').read_text().split('const cases = {};')[0]
    result=json.loads(subprocess.check_output(['node','--input-type=module','--eval',imports+program,'--','--play'],
                       cwd=preview.ROOT,input=json.dumps(dict(modules=modules,readings=readings)),text=True))
    assert len(result['rows'])==sum(r['pair'] is not None for r in readings)
    assert result['cases']==240
    assert len(result['different'])==(0 if canonical else 40)
    assert len(result['internalLight'])==24
    requests=result.pop('requests')
    (folder/'saved.json').write_text(json.dumps(dict(**result,session=session,resources=resources,
        inputs=digest(readings),corrected=canonical),indent=1)+chr(10))
    print(result['cases'],result['contacts'],len(result['rows']))
    for key in ('lag','reset','overlap'):
        print(key,Counter(r[key] for r in result['rows']))
    if canonical and '--play-requests' in sys.argv:
        from unittest.mock import patch
        import form_test
        with patch.object(preview,'snapshot',return_value=(files,meta)):
            api=form_test.bridge()
        # The internal mask controls are not encoded in the page address.
        checked={}
        for req in requests:
            name,c=req['name'],req['cfg']
            if name in result['internalLight']:continue
            r=by_name[name]
            assert dict(r['cfg'],tries=4,meter=c['meter'])==c
            wire=json.loads(api['realize'](json.dumps(c)))
            assert 'error' not in wire and wire['seed']==c['seed'],name
            for k in ('notes','bass','length'):
                assert wire[k]==r[k],(name,k)
            checked[name]=dict(sha256=wire['sha256'],schedule=digest(wire['notes']),meter=c['meter'])
        assert len(checked)==216
        (folder/'requests.json').write_text(json.dumps(dict(session=session,resources=resources,
            requests=digest(requests),checked=checked),indent=1)+chr(10))
        print('Mounted address and native bridge match',len(checked))


if __name__=='__main__':
    verify(False)
    if '--spelling' in sys.argv:
        verify(True)
