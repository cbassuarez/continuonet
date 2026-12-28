// Exercise the mounted scheduler and take codec at unrelated device origins.
// The two recordings selected at a boundary can differ even for identical
// nominal durations if the start time on the audio device enters the choice.
import {pathToFileURL} from 'node:url';
import {resolve} from 'node:path';
import {writeFileSync} from 'node:fs';
import assert from 'node:assert/strict';

export async function checkClock(base,load,trace,info) {
  const use=name=>import(pathToFileURL(resolve(base,'calibration/player',name+'.js')));
  const {Performance,Keyboard}=await use('audio');
  const {body,pack,unpack,heard,last}=await use('take');
  const {open,address}=await use('address');
  const {PRESETS}=await use('presets');
  const presets=Object.values(PRESETS).flat();

  function schedule(reading, count, start) {
    const play=trace(), log=[], instrument=Object.create(Keyboard.prototype);
    const perf=Object.create(Performance.prototype);
    instrument.context={currentTime:start};
    instrument.strings={note(m,on,off,bus,tag,span) {
      const [key,a,b,t]=perf.notes[log.length];
      assert.deepEqual([m,on,off,tag],[key,start+a,start+b,t]);
      assert.equal(bus,perf.bus);
      assert.equal(span,(Math.round(b*200)-Math.round(a*200))/200);
      const {body,file}=play([m,on,off,tag],span);
      const extension=info(body.buffer)?.extension;
      log.push({m,tag,on:Math.round(a*200),off:Math.round(b*200),file,span,extension});
    }};
    Object.assign(perf,{instrument,start,bus:{},notes:[],bass:[],rounds:[],shown:-1,
      next:0,length:0,closed:false,onBass(){}});
    perf.add(reading,{count,rounds:1,last:true});
    while(perf.next<perf.notes.length) {
      instrument.context.currentTime=start+perf.notes[perf.next][1];
      perf.tick();
    }
    assert.equal(log.length,reading.notes.length);
    log.sort((a,b)=>a.on-b.on || a.m-b.m);
    return {log,perf};
  }

  const report=[];
  for(const seed of [71102,71107]) {
    const path='inventory/'+(seed===71102?'':'seed-71107/')+'native.json';
    for(const reading of load(path).cases) {
      const p=presets.find(x=>x.name===reading.name);
      const params=new URLSearchParams({k:p.k,m:p.m,n:p.n??0,s:seed,b:p.b,g:p.g,i:'viol'});
      for(const k of ['r','f','q']) if(p[k]) params.set(k,p[k]);
      const of=open(params),count=body(of);
      const {log,perf}=schedule(reading,count,0);
      const saved=pack(last(heard(perf,false),1));
      const replay=unpack(saved,open(address(of)));
      assert.ok(replay,reading.name);
      const live=schedule(reading,count,91.00397);
      const reopened=schedule(replay,count,3651.00231);
      assert.deepEqual(live.log,log,reading.name+' with a different device start');
      assert.deepEqual(reopened.log,log,reading.name+' after reopening the address');
      const row={seed,name:reading.name,count:log.length,changed:log.filter(n=>n.extension!=null).length};
      if(seed===71107 && reading.name==='Gaillarde') {
        row.boundary=log.find(n=>n.on===Math.round(48.52378522236759*200) && n.m===46);
        assert.ok(Math.abs(row.boundary.extension-.236485)<.000001);
      }
      report.push(row);
    }
  }
  const total=report.reduce((n,row)=>n+row.count,0);
  assert.equal(total,4435);
  console.log('Matched original, shifted and reopened performances',report.length,total,
              report.find(row=>row.boundary).boundary);
  writeFileSync(resolve(base,'calibration/clock.json'),JSON.stringify(report,null,2)+'\n');
}
