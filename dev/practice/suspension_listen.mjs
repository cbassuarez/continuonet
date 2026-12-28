// Listen across the repeated B in three separately verified native readings.
// Run node dev/practice/suspension_listen.mjs SESSION with the 8856 trial up.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile,writeFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';

const root=fileURLToPath(new URL('../../',import.meta.url));
const site=process.env.CONTINUONET_SITE||resolve(root,'../cbassuarez.github.io');
const pup=createRequire(resolve(site,'package.json'))('puppeteer-core');
const out=resolve(root,'local/instrument_practice/bow_slur');
const sha=x=>createHash('sha256').update(x).digest('hex');
const base='http://127.0.0.1:8856/labs/continuonet/';
const pin=process.argv[2];
assert.match(pin,/^[a-f0-9]{12,64}$/);
const info=await (await fetch(base+'checkpoint.json')).json();
assert.ok(info.practice && info.session.startsWith(pin) && info.checkpoint.startsWith('4f134d4cd3f6'));
const sr=44100;
const report={session:info.session,sr,voices:{}};

async function render(page,kind) {
  const receipt=await readFile(resolve(out,'proof_'+kind+'.json'));
  const [cfg,r]=JSON.parse(receipt);
  assert.equal(cfg.instrument,kind);
  assert.equal(cfg.seed,71128);
  assert.deepEqual(r.trace.sections.map(s=>s.first),[0,24,48,65]);
  const cut=r.bass[65], start=r.bass[64], stop=r.bass[67];
  const earlier=r.bass[62];
  const notes=r.notes.filter(n=>n[1]>=earlier && n[1]<stop-.01)
    .map(([m,on,off,t])=>[m,on-earlier,off-earlier,t]);
  const arrival=r.notes.find(n=>n[0]===71 && Math.abs(n[1]-cut)<1e-6);
  if(kind!=='viol') {
    assert.ok(arrival && r.notes.some(n=>n[0]===69 && Math.abs(n[1]-arrival[2])<1e-6));
    assert.ok(arrival[2]>r.bass[66] && arrival[2]<stop);
  }
  const length=Math.max(stop-earlier,...notes.map(n=>n[2]))+1.6;
  const result=await page.evaluate(async({kind,notes,length,sr,trim})=>{
    const {Keyboard}=await import('./audio.js');
    const ctx=new OfflineAudioContext(2,Math.ceil(length*sr),sr);
    const board=new Keyboard(ctx,kind);
    await board.load(new Set(notes.map(n=>n[0])),notes.some(n=>n[3]));
    const bus=ctx.createGain();
    bus.connect(board.input);
    for(const n of notes) board.note(...n,bus);
    const b=await ctx.startRendering(), first=Math.round(trim*sr);
    const pcm=new Int16Array((b.length-first)*2);
    let peak=0;
    for(let ch=0;ch<2;ch++) {
      const channel=b.getChannelData(ch);
      for(let i=first;i<b.length;i++) {
        const x=channel[i]*Math.min(1,(i-first)/(.025*sr),(b.length-i-1)/(.060*sr));
        peak=Math.max(peak,Math.abs(x));
        pcm[2*(i-first)+ch]=Math.round(x*32767);
      }
    }
    let binary='';
    const bytes=new Uint8Array(pcm.buffer);
    for(let i=0;i<bytes.length;i+=16384) binary+=String.fromCharCode(...bytes.subarray(i,i+16384));
    return {peak,data:btoa(binary)};
  },{kind,notes,length,sr,trim:start-earlier-.20});
  const audio=Buffer.from(result.data,'base64'), header=Buffer.alloc(44);
  assert.ok(result.peak>.01 && result.peak<1);
  header.write('RIFF');header.writeUInt32LE(audio.length+36,4);header.write('WAVEfmt ',8);
  header.writeUInt32LE(16,16);header.writeUInt16LE(1,20);header.writeUInt16LE(2,22);
  header.writeUInt32LE(sr,24);header.writeUInt32LE(sr*4,28);header.writeUInt16LE(4,32);
  header.writeUInt16LE(16,34);header.write('data',36);header.writeUInt32LE(audio.length,40);
  const wav=Buffer.concat([header,audio]);
  await writeFile(resolve(out,'join-'+kind+'.wav'),wav);
  report.voices[kind]={receipt:sha(receipt),schedule:r.sha256,sha256:sha(wav),
    peak:result.peak,repeat:cut-start+.20,resolution:arrival && arrival[2]-start+.20};
  console.log(kind,report.voices[kind]);
}
const browser=await pup.launch({headless:true,pipe:true,executablePath:process.env.CHROME_PATH||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking','--disable-extensions',
    '--proxy-server=http://127.0.0.1:1','--proxy-bypass-list=127.0.0.1',
    '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1']});
try {
  const page=await browser.newPage();
  await page.goto(base+'checkpoint.json');
  for(const kind of ['harpsichord','organ','viol']) await render(page,kind);
  await writeFile(resolve(out,'join-clips.json'),JSON.stringify(report,null,2)+'\n');
} finally {await browser.close();}
