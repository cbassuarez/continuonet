"""Replay the original pedal diagnostics on the mounted sampler's keyboard path."""
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from sustain_test import preview, sustain_patch
from form_test import bridge

ROOT=sustain_patch.CALIBRATION
CONTROL='bd7d67e0fbf3eab281d61f8a87f643f431371cec6f7a8cbd9160181ae065b25f'

TEST="""
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const {Keyboard,Performance}=await import('./player/audio.js');
const {map,shows}=JSON.parse(readFileSync(0,'utf8'));
for (const {label,sources,reading} of shows) {
  let i=0;
  const start=121.013;
  const instrument=Object.create(Keyboard.prototype);
  const context={currentTime:start+reading.length};
  const player=Object.create(Performance.prototype);
  Object.assign(instrument,{map,context,source(sample,rate,gain,on,off,tau,bus){
    const expected=sources[i++];
    assert.equal(bus,player.bus);
    assert.equal(sample,expected.sample);
    for(const [k,x] of Object.entries({on:on-start,off:off?off-start:0,rate,gain,tau}))
      assert.ok(Math.abs(expected[k]-x)<1e-7,label+' '+sample+' '+k);
  }});
  Object.assign(player,{instrument,start,bus:{},notes:[],bass:[],rounds:[],shown:-1,
       next:0,length:0,closed:false,onBass(){}});
  player.add(reading,{count:reading.bass.length,rounds:1,last:true});
  assert.equal(i,sources.length);
  console.log(label,reading.notes.length,i);
}
"""


if __name__=='__main__':
    assert __debug__
    files,info=preview.snapshot()
    assert files['plain/audio.js']==(ROOT/'player/audio.js').read_bytes()
    assert files['strings.js']==(ROOT/'player/strings.js').read_bytes()
    with patch.object(preview,'snapshot',return_value=(files,info)):
        api=bridge()
    shows=[]
    for label in ('pedal-0','pedal-25','pedal-50','pedal-75','pedal-100','bb-50','bb-100'):
        data=json.loads((ROOT.parents[1]/'handoff/listen/8855'/(label+'.json')).read_bytes())
        assert data['session']==CONTROL
        for k in ('bridge.py','instrument.json','samples/room.flac','script.js'):
            assert sha256(files.get('plain/'+k,files[k])).hexdigest()==data['manifest'][k]
        for sample,digest in data['recordings'].items():
            assert sha256(files['samples/'+sample+'.mp3']).hexdigest()==digest
        out=json.loads(api['realize'](json.dumps(data['config'])))
        reading={k:out[k] for k in ('seed','length','bass','notes','sha256')}
        assert all(v==data['bridge'][k] for k,v in reading.items())
        shows.append(dict(label=label,reading=reading,sources=data['sources']))
    subprocess.run(['node','--input-type=module','--eval',TEST],cwd=ROOT,check=True,
          input=json.dumps(dict(shows=shows,map=json.loads(files['instrument.json'])['keys'])),text=True)
    rows=[dict(name=s['label'],sha256=s['reading']['sha256'],sources=len(s['sources'])) for s in shows]
    (ROOT/'keys.json').write_text(json.dumps(dict(parent=CONTROL,session=info['session'],checks=rows),indent=2)+'\n')
