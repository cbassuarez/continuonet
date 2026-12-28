// node dev/practice/slur_test.mjs
// Compare automation issued by two actual practice snapshots. No audio output or disk cache.
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {fileURLToPath} from 'node:url';

const root = fileURLToPath(new URL('../../', import.meta.url));
const hash = x => createHash('sha256').update(x).digest('hex');

async function snapshot(flag) {
  const env = {...process.env, CONTINUONET_ROUND:'120', CONTINUONET_SPEAK:'2',
    CONTINUONET_BOW_RHYTHM:'1', CONTINUONET_PASSAGGI:'0', CONTINUONET_SLUR:flag};
  const text = execFileSync('.venv/bin/python', ['-IB', '-c', `
import json, sys
sys.path.insert(0, 'dev/practice')
import preview
files, info = preview.snapshot()
print(json.dumps([files['strings.js'].decode(), info['session'], info['checkpoint'],
                  info['recordings']['viol'], info['transportBridge']]))
`], {cwd:root, env, encoding:'utf8'});
  const [code,session,...pins] = JSON.parse(text);
  // A data URL has no parent directory for the constructor's relative asset URL.
  // Only supply that directory. No files are loaded from it.
  const js = code.replace('import.meta.url', JSON.stringify(new URL('strings.js',import.meta.url).href));
  const mod = await import('data:text/javascript;base64,' + Buffer.from(js).toString('base64'));
  return {mod,session,pins,sha:hash(code)};
}

// A quiet first note and a clearly louder arrival. Use true tied-fret rates
// and distinct files on the two courses that can play A2.
function bank(mod, fs) {
  const ready = new Map(), notes = {};
  for (const [key,course] of [[44,5],[45,5],[45,6]]) {
    const file = key+'-'+course, hz = mod.sounding('viol',key,course);
    const x = Float32Array.from({length:fs*2}, (_,i) => {
      const t = i/fs;
      // A short swell at loop entry makes same-key re-entry a real guard, too.
      const strength = key===45 || (t>=.30 && t<.52) ? .3 : .045;
      return strength * Math.sin(2*Math.PI*hz*t);
    });
    ready.set(file,{file, sampleRate:fs, numberOfChannels:1, length:x.length, duration:2,
      getChannelData(channel) { assert.equal(channel,0); return x; }});
    (notes[key] ??= []).push({file, course, hz, layer:'mf', gain:.8, loop:[.30,1.15],
      attack:.06, settle:.14, release:1.58, decay:.18});
  }
  return {ready,notes};
}

function context(fs) {
  const sources = [], gains = [];
  const connect = function(node) { this.to = node.id; return node; };
  return {
    sampleRate:fs, sources, gains,
    createBufferSource() {
      const record = {playbackRate:{value:1}, connect,
        start(...args) { this.startAt=args; }, stop(...args) { this.stopAt=args; }};
      sources.push(record);
      return record;
    },
    createGain() {
      const events = [];
      const gain = {value:1,
        setValueAtTime(v,t) { events.push(['set',v,t]); return this; },
        linearRampToValueAtTime(v,t) { events.push(['ramp',v,t]); return this; },
        setTargetAtTime(v,t,d) { events.push(['target',v,t,d]); return this; },
        setValueCurveAtTime(v,t,d) { events.push(['curve',[...v],t,d]); return this; }};
      const node = {id:gains.length,connect,gain,events};
      gains.push(node);
      return node;
    }
  };
}

function schedule(mod, samples, fs, {out=.72, into=.48, gap=.006, key=45, course=5,
                                   reverse=false, legato=true, bus=false, take=false}) {
  const c = context(fs);
  const instrument = () => Object.assign(new mod.Strings(c,'viol'), samples);
  const a = instrument(), b = take ? instrument() : a;
  const first = {id:'take-1'}, second = bus ? {id:'take-2'} : first;
  const on = out+gap;
  const notes = [[44,0,out,26],[key,on,on+into,16+2*course+Number(reverse)+64*Number(legato)]];
  const files = notes.map(([m,start,end,tag],i) => (i ? b : a).note(m,start,end,i ? second : first,tag));
  assert.deepEqual(files,['44-5',key+'-'+course]);
  assert.equal(c.sources.length,4);
  const sources = c.sources.map(({buffer,to,startAt,stopAt,playbackRate,loop,loopStart,loopEnd},i) => {
    const file = files[i>>1];
    assert.equal(buffer,samples.ready.get(file));
    return {file,to,startAt,stopAt,rate:playbackRate.value,loop,loopStart,loopEnd};
  });
  const gains = c.gains.map(({to,gain,events}) => ({to,value:gain.value,events}));
  return {notes,sources,gains};
}

const controls = {
  detached:{legato:false}, reversal:{key:44,reverse:true,legato:false},
  newBus:{bus:true}, newTake:{take:true}, differentCourse:{course:6},
  differentDirection:{reverse:true}, longGap:{gap:.0351}, overlap:{gap:-.001},
  sameKey:{key:44}, shortIncoming:{into:.1599}, shortOutgoing:{out:.1499}
};

function positive(before,after) {
  const [,on,off] = after.notes[1], release = after.sources[3].startAt[0];
  const body = after.sources[2].to;
  const attack = state => state.gains[body].events.filter(e => e[2]<release);
  const old = attack(before), changed = attack(after);
  assert.deepEqual(old.map(e=>e[0]),['set','ramp']);
  assert.deepEqual(changed[0],old[0]);
  const target = old[1][1];
  assert.equal(changed[1][2],old[1][2]);
  assert.deepEqual(changed[2],['set',changed[1][1],on+.045]);
  const trimDb = 20*Math.log10(changed[1][1]/target);
  assert.ok(Math.abs(trimDb+3)<1e-8, JSON.stringify({on,off,trimDb}));
  assert.equal(changed.at(-1)[1],target);
  assert.ok(Math.abs(changed.at(-1)[2]-Math.min(off-.060,on+.245))<1e-8);
  for (let j=1;j<changed.length;j++) {
    const [method,v,t] = changed[j];
    if (j!==2) assert.equal(method,'ramp');
    assert.ok(t>changed[j-1][2] && v>=changed[j-1][1] && v<=target);
  }
  // Allow only this one envelope to differ. Include the complete release
  // curves, tail, course damper, node wiring and source start/stop positions.
  const restored = structuredClone(after);
  restored.gains[body].events.splice(0,changed.length,...old);
  assert.deepEqual(restored,before);
  return {trimDb, fullLevelMs:(changed.at(-1)[2]-on)*1000};
}

const base = await snapshot('0'), trial = await snapshot('1');
assert.deepEqual(base.pins,trial.pins);
assert.notEqual(base.sha,trial.sha,'slur snapshot must contain different sampler code');
assert.notEqual(base.session,trial.session);
for (const fs of [44100,48000]) {
  const samples = bank(base.mod,fs);
  const fingerprint = () => [...samples.ready.values()].map(b => hash(b.getChannelData(0)));
  const initial = fingerprint();
  const run = (player,options) => schedule(player.mod,samples,fs,options);
  for (const [name,options] of Object.entries(controls))
    assert.deepEqual(run(trial,options),run(base,options),name+' at '+fs);
  const cases = [{},{into:.1601,out:.1501,gap:.0349},{out:1.6}];
  const result = cases.map(c => positive(run(base,c),run(trial,c)));
  assert.deepEqual(fingerprint(),initial);
  console.log({fs,unchanged:Object.keys(controls).length,result});
}
console.log({control:base.sha,trial:trial.sha});
