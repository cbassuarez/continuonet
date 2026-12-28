// Reuse the existing browser transport harness, retaining both fresh Play
// and saved replay. Compare only its bow-rest arm against the repair.
import assert from 'node:assert/strict';
import { readFile, mkdir } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
const script = new URL('./viol_transition_browser.mjs',import.meta.url);
const original = new URL('../../local/instrument_practice/viol_transitions/click/',import.meta.url);
const rate = Number(process.argv[2] || 44100);
assert.ok([44100,48000,88200,96000].includes(rate));
const folder = rate===44100 ? original : new URL(rate+'/',original);
await mkdir(folder,{recursive:true});
let source = await readFile(script,'utf8');
function edit(old,value) {
  assert.equal(source.split(old).length,2,old);
  source=source.replace(old,value);
}
const start=source.indexOf('const mounts=['), end=source.indexOf('const emit=');
assert.ok(start>0 && end>start);
const inputs=JSON.parse(await readFile(new URL('../listen/native.json',original),'utf8'));
const input=inputs.filter(c=>c.name==='Allemanda' && c.seed===71107);
assert.equal(input.length,1);
source=source.slice(0,start)+`
const mounts=[
  [56084,'4b0a54f1f7bedcd14809a24b5ceb5ff83f651a48ad56117c8369273c1068aa88'],
  [58501,'af7f4cbcedecbe82d21e57b2f8d47a8ef972e19205273a2c0818fea7c96a5db7']
];
const out=${JSON.stringify(fileURLToPath(folder))};
const cases=JSON.parse(await readFile(${JSON.stringify(fileURLToPath(new URL('../listen/native.json',original)))},'utf8'))
  .filter(c=>c.name==='Allemanda' && c.seed===71107);
`+source.slice(end);
edit('i?req.trial:req.first','req.trial');
// The rate here belongs to the browser's offline stereo context. Keep
// ordinary Play, the saved take and the source FLAC at their own rates.
edit('const sr=44100,','const sr='+rate+',');
if (rate!==44100) {
  // Chrome resamples the original file before the decoder sees it. Capture
  // just the affected region of that real cached mono buffer, and bind the
  // remaining frames by hash. Its whole hash must match the actual nodes.
  edit('return {peak,rmsDb:', `
      const buffer=board.strings.ready.get('viol-ordsulG-Gs2-mf.flac');
      const samples=buffer.getChannelData(0);
      const lo=Math.floor(67000*sr/44100),hi=Math.ceil(68800*sr/44100);
      const hash=async v=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',v)),
        x=>x.toString(16).padStart(2,'0')).join('');
      const windowPCM={lo,hi,sampleRate:buffer.sampleRate,channels:buffer.numberOfChannels,
        length:buffer.length,sha:await hash(samples),prefix:await hash(samples.subarray(0,lo)),
        suffix:await hash(samples.subarray(hi)),region:Array.from(samples.subarray(lo,hi))};
      return {windowPCM,peak,rmsDb:`);
}
edit('assert.deepEqual(players[0].modules,players[1].modules);',`
assert.equal(players[0].modules['strings.js'],'c46bd770e1d89d9c8f1d1477798255cb9de323e937cc0574fb8a95cad0df400f');
assert.equal(players[1].modules['strings.js'],'2b669e20b1c9674a91ddca85604a073c84f7eea64ee746e452df0ab44b69a106');
assert.deepEqual({...players[0].modules,'strings.js':null},{...players[1].modules,'strings.js':null});`);
edit('sustain:players[0].index,runs:[]','sustain:players[0].index,trialModules:players[1].modules,runs:[]');
edit('    const delta=difference(a.pcm,b.pcm);',`
    assert.equal(changes.length,0);
    assert.ok(data.every(d=>d.report.exact && d.report.keyboardExact));
    for (const key of ['config','notes','bass','grips','length','proposal','sha','files'])
      assert.deepEqual(a.report.fresh[key],b.report.fresh[key],key);
    for (const key of ['notes','bass','length','files'])
      assert.deepEqual(a.report.replay[key],b.report.replay[key],key);
    assert.equal(new URL(a.report.fresh.link).hash,new URL(b.report.fresh.link).hash);
    const delta=difference(a.pcm,b.pcm);`);
source=source.replaceAll('import.meta.url',JSON.stringify(script.href));
try {
  await import('data:text/javascript;base64,'+Buffer.from(source).toString('base64'));
  // This standalone CLI has no more work after the imported harness
  // has awaited all writes and browser.close(). Ignore leftover Node timers.
  if (rate!==44100) process.exit(0);
} catch(e) {
  console.error(String(e).slice(0,600));
  process.exitCode=1;
}
