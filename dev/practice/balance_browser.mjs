// node dev/practice/balance_browser.mjs 63814
// node dev/practice/balance_browser.mjs NEW_PORT SESSION_PIN
// Append --panel to either command for the two transfer exercises.
// Append --delayed to check only the repeated-C transfer and Rich D.
// Append --returns to check two cases from the sealed transfer panel.
// Append --spelling for the corrected C minor example and the clarity check.
// Append --register to separate D3 and D4 on an existing pedal capture.
// --register --changed limits that capture to Sparse and Rich.
// --oriented compares a candidate voicing against the 65445 register capture.
// --bass-transfer checks the first changed C major case in the independent panel.
// --exchange replays the first room panel, including changes after the pedal.
// .venv/bin/python -IB dev/practice/balance_wet.py PORT
// Capture each exact Play request and reopen its saved take. Full mixed
// and solo WAVs use the mounted keyboard and room with original gains.
// A separate pre-compressor probe estimates each role's contribution
// with the gain curve of the entire mixed performance.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {resolve} from 'node:path';
import {mkdir,readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';

const root=fileURLToPath(new URL('../../',import.meta.url));
const local=resolve(root,'local/instrument_practice');
const site=process.env.CONTINUONET_SITE || resolve(root,'../cbassuarez.github.io');
const pup=createRequire(resolve(site,'package.json'))('puppeteer-core');


const port=Number(process.argv[2]),trial=port!==63814;
assert.ok(Number.isInteger(port) && port>8859 && port<65536);
const lab='http://127.0.0.1:'+port+'/labs/continuonet/';
const controlPin='6a1dc5aeab3fdc176fbac9673685d80bea6fc95af83bf59bf767c367cf2e7a91';
const pin=trial?process.argv[3]:controlPin;
assert.match(pin,/^[a-f0-9]{12,64}$/);
const register=process.argv.includes('--register');
const oriented=process.argv.includes('--oriented');
const transfer=process.argv.includes('--bass-transfer');
const resound=process.argv.includes('--resound');
const together=process.argv.includes('--paired-third');
const exchange=process.argv.includes('--exchange')||resound||together;
const studyDir=resolve(local,together?'paired_third':resound?'resound':'low_fifth');
const folder=resolve(local,'balance/listen');
const out=resolve(exchange?resolve(studyDir,'room'):transfer?resolve(local,'balance/oriented/transfer'):
  oriented?resolve(local,'balance/oriented'):register?resolve(local,'balance/register'):folder,String(port));
const fileOptions={flag:'wx'};
const sha=x=>createHash('sha256').update(x).digest('hex');
const read=async path=>JSON.parse(await readFile(path,'utf8'));
const {parse,forPlayer}=await import(pathToFileURL(resolve(site,'public/labs/continuonet/music.js')));


const pedal={seed:71111,key:'Dm',bpm:58,closing:'italian',bass:50,
  text:'D3*4 | '.repeat(5)+'C3*2 Bb2:5-6*2 | A2:#*2 B2:6*2 | C3*2 G2*1 A2:#*1 | '+
    'Bb2*4 | Bb2*2 A2:#*2 | G2*2 A2:4-#*2 | D3*4'};
function urlOf({key,seed,text,bpm,closing,level,meter='4/4'}) {
  const params=new URLSearchParams({k:key,m:meter,n:1,s:seed,b:text,i:'harpsichord',q:bpm,
    g:'air',r:'italian',t:'micro',c:closing});
  if(level) params.set('e',level);
  else params.set('o','0');
  return lab+'?seed='+seed+'#'+params;
}
function expected({key,text,bpm,seed,closing,level}) {
  const played=forPlayer({key,meter:'4/4',passes:1,notes:parse(text,key),finish:false});
  assert.ok(!played.hands.length && !played.light.length && !played.silent.length && !played.finish);
  return {text:played.text,key,meter:4,passes:1,seed,tries:4,silent:[],instrument:'harpsichord',
    bpm,timing:'micro',closing,style:'air',school:'diruta',florid:level};
}
const sr=44100;
const hands=resolve(local,'handoff/listen/8855');
const previousPin='bd7d67e0fbf3eab281d61f8a87f643f431371cec6f7a8cbd9160181ae065b25f';
const panelMode=process.argv.includes('--panel'),delayed=process.argv.includes('--delayed');
const returns=process.argv.includes('--returns');
const spelling=process.argv.includes('--spelling'),sealed=returns||spelling;
assert.ok([delayed,panelMode,returns,spelling,register,oriented,transfer,exchange].filter(Boolean).length<=1);
const changed=process.argv.includes('--changed');
assert.ok(!changed||register);
const amounts=changed?[.25,.75]:delayed?[.75]:panelMode||sealed||transfer||exchange?[]:[0,.25,.5,.75,1];
const cases=amounts.map(level=>{
  const item={...pedal,level,label:'pedal-'+Math.round(level*100)};
  return {...item,cfg:expected(item),url:urlOf(item)};
});
const pedalRoles=register||oriented?{D3:[50],A3:[57],D4:[62],F4:[65]}:{D:[50,62],F:[65],A:[57]};
const get=async path=>{
  const response=await fetch(lab+path,{redirect:'error'});
  assert.ok(response.ok,path);
  return Buffer.from(await response.arrayBuffer());
};
const info=JSON.parse(await get('checkpoint.json'));
assert.ok(info.practice && /^[a-f0-9]{64}$/.test(info.session));
assert.equal(info.checkpoint,'4f134d4cd3f6c2ba8512222fc977adf8a3b8279a822d211ca3a5f7bea99529c2');
assert.ok(info.session.startsWith(pin),info.session);
if(exchange) {
  const candidate=await read(resolve(studyDir,together?'0b880dee2167/pair.json':
    resound?'cases/a2f6363a0ffa-room.json':'cases/a291f1e1582c-room.json'));
  const parent=await read(resolve(studyDir,together?'0b880dee2167/off.json':'cases/paired.json'));
  if(together){
    assert.equal(candidate.panel,parent.panel);
    assert.equal(candidate.panel,'ed5e17d5caae47b73abbb6e682c72ec18391e680789ff959a0143a723d22ff72');
    assert.equal(sha(await readFile(resolve(studyDir,'requests.json'))),candidate.panel);
  }else{
    assert.equal(candidate.inputs,parent.inputs);
    assert.equal(candidate.inputs,resound?'49fa30f1edc126755ea1eedab4b3e19c8018be3db6f2691ef25234abc779b382':
      'eeaaccae2a12d0b207d90b4c74083c11e26d778d43eb01286bbe2f7d495065e9');
  }
  const earlier=together ? 'bbf8f41d68201e5529f46f5b2f947d0a5865fa66b2627bd71b0fcac7dbca7dfc' :
    'cb08837e124bfde714e2703d7422f4b8a7ac2d70b97af2791d88fa4a52b68624';
  assert.ok([earlier,candidate.session].includes(info.session));
  for(const r of candidate.rows.filter(r=>r.group==='active')) {
    const choice=r.events.find(e=>e.status==='issued');
    if(!choice) continue;
    if(resound && !['73900-active-25','73906-active-25'].includes(r.name)) continue;
    const native=info.session===earlier?parent.rows.find(o=>o.name===r.name):r;
    assert.deepEqual(native.cfg,r.cfg);
    const {cfg}=native, i=choice.offer.slot;
    const meter=/^[1-4]\/4$/.test(cfg.meter)?Number(cfg.meter[0]):cfg.meter;
    const args={...cfg,level:cfg.florid};
    const workerOnly=together&&cfg.bpm>200;
    cases.push({label:r.name,native:{...native,begin:r.bass[i],end:r.bass[i+1]},
      slot:i,cfg:{...cfg,meter,tries:4},url:workerOnly?null:urlOf(args),choice,
      ...(workerOnly?{workerOnly}: {})});
  }
  assert.equal(cases.length,together?17:resound?2:4);
}
if(panelMode || delayed || sealed || transfer) {
  // 63814 still serves the pre-checkout control. The later native panel
  // used a refreshed session ID. Pin both receipts and check the complete
  // control wire, including tag and seed, in observe() below.
  const session=sealed&&!trial?
    'c89b96f4ce99b13aebb8db2ac800fd45c7e9c92fa9466b0ba96294cd5c4dd084':info.session;
  const names=transfer?['73810-active-100']:spelling?['73769-non-tonic-25','73743-repeated-75']:
    returns?['73741-repeated-25','73746-repeated-75']:
    delayed?['73705-repeated']:['73705-non-tonic','73708-isolated'];
  for(const label of names) {
    const study=label==='73769-non-tonic-25'?'spelling':'returns';
    const path=resolve(folder,'..',sealed?study:'.');
    const panel=await read(resolve(path,transfer?'oriented/cases':'panel',session.slice(0,12)+'.json'));
    assert.equal(panel.session,session);
    if(sealed) {
      assert.equal(panel.checkpoint,info.checkpoint);
      assert.equal(panel.inputsSHA256,(await readFile(resolve(path,'inputs.sha256'),'utf8')).trim());
      if(!trial) assert.equal(panel.resources,'277450ee2fbc8792c05987f2e2951f4f6761becf8d602c931650b648e8f672a1');
    }
    const native=panel.rows.find(r=>r.name===label);
    const {cfg}=native;
    const args={...cfg,level:cfg.florid};
    const played=forPlayer({...cfg,notes:parse(cfg.text,cfg.key),finish:false});
    assert.equal(played.text,cfg.text);
    // Play uses numeric quarter meters and permits three extra retries.
    // Issue the original single-try config separately and compare below.
    const meter=/^[1-4]\/4$/.test(cfg.meter)?Number(cfg.meter[0]):cfg.meter;
    const item={label,native,cfg:{...cfg,meter,tries:4},url:urlOf(args)};
    if(sealed) item.seal={session,resources:panel.resources,inputsSHA256:panel.inputsSHA256};
    if(transfer) {
      assert.equal(panel.checkpoint,info.checkpoint);
      item.seal={session,resources:panel.resources,inputsSHA256:panel.inputs};
    }
    cases.push(item);
  }
}
await mkdir(out,{recursive:true});
const manifest={},samples=new Map();
for(const file of ['audio.js','strings.js','instrument.json','samples/room.flac','worker.js','bridge.py','script.js'])
  manifest[file]=sha(await get(file));
const map=JSON.parse(await get('instrument.json')).keys;

assert.ok((await get('script.js')).includes("return location.href.split('#')[0] + '#' + query;"));
const near=(a,b)=>Math.abs(a-b)<1e-7;
const tick=t=>Math.round(t*200)/200;
const save=(name,data)=>writeFile(resolve(out,name+'.json'),JSON.stringify(data,null,2)+'\n',fileOptions);

// Only in a duplicate OfflineAudioContext, divert the five room sends
// at the point where the dynamics compressor receives the stereo mix.
// The original room and harpsichord are unchanged in all renders.
async function render(page,notes,cut,label,role) {
  const length=Math.max(cut,...notes.map(n=>n[2]))+1.6;
  const {data,peak,rmsDb,sideDb}=await page.evaluate(async({notes,length,sr,role})=>{
    const {Keyboard}=await import('./audio.js');
    const build=async probe=>{
      const context=new OfflineAudioContext(2,Math.ceil(length*sr),sr);
      const connect=AudioNode.prototype.connect;
      let taps=0, board;
      if(probe) AudioNode.prototype.connect=function(dest,...args) {
        if(this.context===context && dest instanceof DynamicsCompressorNode) {
          taps++;
          connect.call(this,context.destination,...args);
          return dest;
        }
        return connect.call(this,dest,...args);
      };
      try { board=new Keyboard(context,'harpsichord'); }
      finally { AudioNode.prototype.connect=connect; }
      // One direct path, three early reflections and the long reverb.
      if(probe && taps!==5) throw Error('Unexpected room layout with '+taps+' sends');
      await board.load(new Set(notes.map(n=>n[0])),notes.some(n=>n[3]));
      const bus=context.createGain();
      bus.connect(board.input);
      for(const n of notes) board.note(...n,bus);
      return context.startRendering();
    };
    const audio=await build(false);
    window.renders??={};
    window.renders[role]={post:audio,pre:await build(true)};
    const pcm=new Int16Array(2*audio.length);
    let peak=0,power=0,side=0;
    for(let channel=0;channel<2;channel++){
      const samples=audio.getChannelData(channel);
      for(let i=0;i<audio.length;i++){
        peak=Math.max(peak,Math.abs(samples[i]));
        power+=samples[i]*samples[i];
        pcm[2*i+channel]=Math.round(samples[i]*32767);
      }
    }
    const left=audio.getChannelData(0),right=audio.getChannelData(1);
    for(let i=0;i<audio.length;i++) side+=(left[i]-right[i])**2;
    const bytes=new Uint8Array(pcm.buffer);
    let binary='';
    for(let i=0;i<bytes.length;i+=16384)
      binary+=String.fromCharCode(...bytes.subarray(i,i+16384));
    return {data:btoa(binary),peak,rmsDb:10*Math.log10(power/pcm.length),sideDb:10*Math.log10(side/power)};
  },{notes,length,sr,role});
  assert.ok(peak>.001 && peak<1 && Number.isFinite(rmsDb) && Number.isFinite(sideDb),peak);
  const audio=Buffer.from(data,'base64'), header=Buffer.alloc(44);
  header.write('RIFF');header.writeUInt32LE(audio.length+36,4);header.write('WAVEfmt ',8);
  header.writeUInt32LE(16,16);header.writeUInt16LE(1,20);header.writeUInt16LE(2,22);
  header.writeUInt32LE(sr,24);header.writeUInt32LE(sr*4,28);header.writeUInt16LE(4,32);
  header.writeUInt16LE(16,34);header.write('data',36);header.writeUInt32LE(audio.length,40);
  const wav=Buffer.concat([header,audio]);

  // The register check retains the fresh mix for independent comparison.
  // The role windows and hashes suffice for its four isolated renders.
  const file=(register||exchange) && role!=='mix'?undefined:label+'-'+role+'.wav';
  if(file) await writeFile(resolve(out,file),wav,fileOptions);
  return {file,peak,rmsDb,sideDb,sha256:sha(wav),pcmSHA256:sha(audio),sr,seconds:audio.length/(sr*4),
    end:cut,contacts:notes.length};
}

// The compressor has a common stereo gain and a short lookahead. Estimate
// its delay by alignment, then project the post signal onto the delayed
// pre signal frame by frame. This method is useful only if both the summed
// pre signals and the shared-gain reconstruction actually null.
async function levels(page,cut,names,begin) {
  const report=await page.evaluate(({sr,cut,roles,begin})=>{
    const frames=Math.floor(cut*sr);
    const stereo=b=>[b.getChannelData(0),b.getChannelData(1)];
    const pre=stereo(renders.mix.pre),post=stereo(renders.mix.post);
    const parts=roles.map(r=>stereo(renders[r].pre));
    const alone=roles.map(r=>stereo(renders[r].post));
    let delay=0,best=-Infinity;
    for(let d=0;d<.015*sr;d++) {
      let xy=0,xx=0;
      for(let i=0;i<2*sr;i+=4) for(let c=0;c<2;c++) {
        xy+=pre[c][i]*post[c][i+d];
        xx+=pre[c][i]**2;
      }
      const score=xy/Math.sqrt(xx);
      if(score>best) {delay=d;best=score;}
    }
    let preError=0,scaledError=0,soloError=0,mixError=0,min=Infinity,max=0,gain=0;
    const wet=roles.map(()=>new Float64Array(frames));
    for(let t=0;t<frames;t++) {
      const i=t-delay;
      if(i>=0) {
        const p=pre[0][i]**2+pre[1][i]**2;
        if(p>1e-12) {
          gain=(pre[0][i]*post[0][t]+pre[1][i]*post[1][t])/p;
          min=Math.min(min,gain);
          max=Math.max(max,gain);
        }
      }
      for(let c=0;c<2;c++) {
        let sum=0,solo=0;
        for(let k=0;k<roles.length;k++) {
          const x=i>=0?parts[k][c][i]:0;
          sum+=x;
          solo+=alone[k][c][t];
          wet[k][t]+=(x*gain)**2/2;
        }
        const x=i>=0?pre[c][i]:0,y=post[c][t];
        preError+=(sum-x)**2;
        mixError+=(x*gain-y)**2;
        scaledError+=(gain*sum-y)**2;
        soloError+=(solo-y)**2;
      }
    }
    const db=p=>10*Math.log10(Math.max(1e-20,p));
    const residual=[preError,mixError,scaledError,soloError].map(v=>db(v/(2*frames)));
    const n=Math.round(.1*sr),rows=[];
    for(let j=0;begin+j*.025<cut-.1;j++) {
      // Round half-frame ties to even, as in the existing band analyzer.
      const x=(begin+j*.025)*sr;
      const start=x%1===.5?2*Math.round((x-.5)/2):Math.round(x);
      const row=[start];
      for(let k=0;k<roles.length;k++) {
        let power=0;
        for(let i=start;i<start+n;i++) power+=wet[k][i];
        row.push(db(power/n));
      }
      rows.push(row);
    }
    return {delay,min,max,preDb:residual[0],gainProjectionDb:residual[1],sharedDb:residual[2],
      soloDb:residual[3],columns:['frame',...roles],rows};
  },{sr,cut,roles:names,begin});
  const {delay,min,max,preDb,gainProjectionDb,sharedDb,soloDb}=report;
  console.log({delay,min,max,preDb,gainProjectionDb,sharedDb,soloDb});
  assert.ok([preDb,gainProjectionDb,sharedDb].every(db=>db< -100));
  return report;
}
async function observe(page,item,saved) {
  const {label,cfg}=item,url=saved||item.url;
  const errors=[],blocked=[];
  // The browser has a closed proxy outside loopback. Pausing requests in
  // Puppeteer would also pause the worker's own local WASM downloads.
  page.on('request',request=>{
    const target=new URL(request.url());
    if(target.origin!==new URL(lab).origin && !['blob:','data:'].includes(target.protocol))
      blocked.push(target.origin);
  });
  page.on('pageerror',error=>{errors.push(String(error));console.error(String(error));});
  page.on('console',message=>{if(['error','warning'].includes(message.type())) console.warn(message.text().slice(0,220));});
  page.on('requestfailed',request=>console.warn(request.url().slice(0,155),request.failure()?.errorText));
  await page.setViewport({width:1440,height:900});
  // The player can prepare the first reading before the button is clicked.
  await page.evaluateOnNewDocument(()=>{
    window.requests=[];
    const send=Worker.prototype.postMessage;
    Worker.prototype.postMessage=function(message,...args){
      if(message.config){
        const row={id:message.id,config:structuredClone(message.config)};
        requests.push(row);
        const listen=({data})=>{
          if(data.id===row.id){
            row.result=structuredClone(data.result);
            this.removeEventListener('message',listen);
          }
        };
        this.addEventListener('message',listen);
      }
      return send.call(this,message,...args);
    };
  });
  await page.goto(url,{timeout:180000});
  console.log(label,'opened',await page.title());
  try {
    await page.waitForSelector('html:not(.loading) #preset',{timeout:45000});
  } catch(error) {
    console.log(await page.evaluate(()=>({classes:document.documentElement.className,
      text:document.body.innerText.slice(-350),last:performance.getEntriesByType('resource').slice(-10).map(r=>r.name)})));
    throw error;
  }
  assert.equal(await page.$eval('#instrument',el=>el.value),'harpsichord');

  assert.equal(await page.$eval('#take',el=>el.dataset.state==='sent'),Boolean(saved));
  let spellingProof;
  if(label==='73769-non-tonic-25') {
    const selector='#staff g[data-note="5"] [data-fig]';
    await page.waitForSelector(selector,{visible:true,timeout:15000});
    spellingProof=await page.$eval(selector,group=>[...group.querySelectorAll('[data-pen]')].map(g=>{
      const {x,y,width,height}=g.getBoundingClientRect();
      return {pen:g.dataset.pen,x,y,width,height,
        visible:g.checkVisibility({opacityProperty:true,visibilityProperty:true})};
    }));
    console.log(label,'dominant figure',spellingProof);
    assert.ok(spellingProof.some(g=>['natural','fn'].includes(g.pen)&&g.visible&&g.width>0&&g.height>0));
    assert.ok(!spellingProof.some(g=>['sharp','fsharp','fb','flat'].includes(g.pen)));
  }
  await page.evaluate(async()=>{
    const {Performance,Keyboard}=await import('./audio.js');
    const add=Performance.prototype.add,note=Keyboard.prototype.note;
    window.strikes=[];
    window.sources=[];
    const source=Keyboard.prototype.source;
    Keyboard.prototype.source=function(sample,rate,gain,at,until,tau,...args){
      if(window.player && this===player.instrument)
        sources.push({sample,rate,gain,on:at-player.start,off:until?until-player.start:0,tau});
      return source.call(this,sample,rate,gain,at,until,tau,...args);
    };
    Keyboard.prototype.note=function(m,a,b,k,...rest){
      if(window.player && this===player.instrument)
        strikes.push([m,a-player.start,b-player.start,k]);
      return note.call(this,m,a,b,k,...rest);
    };
    Performance.prototype.add=function(r,...args){
      window.player=this;
      const ret=add.call(this,r,...args);
      window.reading={bridge:structuredClone(r),notes:structuredClone(this.notes),
        bass:this.bass.map(b=>b[0]),length:this.length,closed:this.closed};
      return ret;
    };
  });
  await page.click('#play');
  console.log(label,'play');
  try {
    await page.waitForFunction(()=>window.reading || requests.some(r=>r.result?.error),{timeout:180000});
  } catch(error) {
    console.log(await page.evaluate(()=>({requests:requests.map(r=>[r.id,r.config.florid,r.result?.sha256,r.result?.error]),
      footer:document.querySelector('#local-error')?.textContent,text:document.body.innerText.slice(-400)})));
    throw error;
  }
  const r=await page.evaluate(()=>({...window.reading,requests:window.requests}));
  assert.ok(r.bridge,JSON.stringify(r.requests.map(x=>x.result?.error)));

  assert.ok(r.closed && r.notes.length>0 && r.bass.length>=(item.native?4:6));
  if(spellingProof) {
    const dominant=r.notes.filter(n=>n[1]>=r.bass[5]&&n[1]<r.bass[6]);
    assert.ok(dominant.some(n=>n[0]===43)&&dominant.some(n=>n[0]===71));
    assert.ok(!dominant.some(n=>n[0]%12===10));
  }
  if(!saved) {
    const request=r.requests.find(x=>x.result?.sha256===r.bridge.sha256);
    assert.ok(request);
    assert.deepEqual(request.config,cfg);
    assert.ok(r.bridge.sha256 && r.bridge.seed===cfg.seed);
    assert.deepEqual(request.result.notes,r.bridge.notes);
    assert.deepEqual(r.bridge.notes.slice().sort((a,b)=>a[1]-b[1]),r.notes);
    assert.deepEqual(r.bass,r.bridge.bass);
    assert.equal(r.length,r.bridge.length);
  } else {
    assert.equal(r.bridge.sha256,undefined);
    assert.equal(r.bridge.rounds,1);
  }
  // The lookahead clock advances after the first live contacts. AudioContext
  // timestamps are unchanged, so the scheduler still issues the entire take.
  await page.waitForFunction(()=>player.now>=.1 && strikes.length>0,{timeout:15000});
  const {strikes,sources,live}=await page.evaluate(()=>{
    const live=window.strikes.length;
    Object.defineProperty(player,'now',{value:player.length+2});
    player.tick();
    return {strikes:window.strikes,sources:window.sources,live};
  });

  assert.equal(strikes.length,r.notes.length);
  let sourceIndex=0;
  const recordings={};
  for(const [i,n] of r.notes.entries()) {
    const [m,on,off,octave]=n;
    assert.ok(n.every((v,k)=>Math.abs(v-strikes[i][k])<1e-7),String(i));
    const key=map[m], [name,rate,gain]=key.harpsichord;
    const db=value=>10**(value/20);
    const expectedSources=[[name,rate,db(gain),on,off]];
    if(octave) expectedSources.push([name,rate*key.octave,.38*db(gain),on+.0017,off]);
    expectedSources.push([key.release[0],key.release[1],.36*db(key.release[2]),off,0]);
    for(const [sample,rate,gain,a,b] of expectedSources) {
      const s=sources[sourceIndex++];
      assert.equal(s.sample,sample);
      assert.ok(Math.abs(s.rate-rate)<1e-7 && Math.abs(s.gain-gain)<1e-7);
      assert.ok(Math.abs(s.on-a)<1e-7 && Math.abs(s.off-b)<1e-7);
      if(!samples.has(sample)) samples.set(sample,sha(await get('samples/'+sample+'.mp3')));
      recordings[sample]=samples.get(sample);
    }
  }
  assert.equal(sources.length,sourceIndex);

  let link;
  if(!saved) {
    await page.waitForSelector('#take[data-state="made"] #share',{visible:true,timeout:30000+r.length*1000});
    await page.click('#share');
    await page.waitForFunction(()=>document.querySelector('#link').value.includes('&p='));
    link=await page.$eval('#link',el=>el.value);
    assert.ok(link.startsWith(lab));
  }
  let singleTry;
  if(!saved && (item.native || oriented)) {
    const native=item.native;
    singleTry=await page.evaluate(async config=>{
      const url=performance.getEntriesByType('resource').map(r=>new URL(r.name))
        .find(u=>u.origin===location.origin && u.pathname.endsWith('/players.js'));
      if(!url) throw Error('Missing initialized player');
      const {ask}=await import(url.href);
      return Promise.race([ask({kind:'realize',config}),
        new Promise((_,reject)=>setTimeout(()=>reject(Error('Worker timeout')),60000))]);
    },native?.cfg??{...cfg,tries:1});
    for(const k of ['sha256','notes','bass','length','seed'])
      assert.deepEqual(singleTry[k],r.bridge[k],label+' single try vs Play '+k);
    if(native) {
      assert.equal(r.bridge.sha256,native.sha256);
      assert.equal(r.bridge.seed,native.played);
      assert.equal(r.length,native.length);
      assert.deepEqual(r.bass,native.bass);
      assert.deepEqual(r.bridge.notes,native.contacts.map(c=>[c.m,c.on,c.off,c.tag]));
    }
  }
  assert.deepEqual(errors,[]);
  assert.deepEqual(blocked,[]);
  return {url,link,bridge:r.bridge,notes:r.notes,length:r.length,bass:r.bass,
    strikes,sources,recordings,live,advancedTransportClock:true,singleTry,spellingProof};
}
async function perform(browser,item) {
  const page=await browser.newPage();
  if(item.workerOnly) {
    // The page caps tempo at 200. Preserve the two sealed 205 BPM requests
    // through the actual worker and sampler without claiming Play or replay.
    try {
      await page.goto(lab);
      await page.waitForSelector('html:not(.loading) #preset',{timeout:90000});
      const bridge=await page.evaluate(async config=>{
        const module=performance.getEntriesByType('resource').map(e=>new URL(e.name))
          .find(u=>u.origin===location.origin && u.pathname.endsWith('/players.js'));
        const {ask}=await import(module.href);
        return ask({kind:'realize',config});
      },item.native.cfg);
      assert.equal(bridge.sha256,item.native.sha256);
      assert.deepEqual(bridge.notes,item.native.contacts.map(c=>[c.m,c.on,c.off,c.tag]));
      assert.deepEqual(bridge.bass,item.native.bass);
      const notes=bridge.notes.slice().sort((a,b)=>a[1]-b[1]);
      return await renderTake(page,item,{bridge,notes,bass:bridge.bass,length:bridge.length},null);
    } finally {await page.close();}
  }
  let fresh;
  try {fresh=await observe(page,item);} finally {await page.close();}
  const saved=await browser.newPage();
  try {
    const replay=await observe(saved,item,fresh.link);
    const sorted=fresh.notes.slice().sort((a,b)=>a[1]-b[1]||a[0]-b[0]);
    assert.deepEqual(replay.notes,sorted.map(([m,a,b,k])=>[m,tick(a),tick(b),k]));
    assert.deepEqual(replay.bass,fresh.bass.map(tick));
    assert.equal(replay.length,tick(fresh.length));
    assert.deepEqual(replay.recordings,fresh.recordings);
    if(register) {
      const original=await read(resolve(folder,String(port),item.label+'.json'));
      assert.equal(original.session,info.session);
      assert.deepEqual(original.item,item);
      assert.deepEqual(original.manifest,manifest);
      for(const [before,after] of [[original.fresh,fresh],[original.replay,replay]]) {
        for(const key of ['bridge','notes','bass','length','recordings','url','link'])
          assert.deepEqual(before[key],after[key],item.label+' '+key);
      }
    } else if(oriented) {
      const prior=await read(resolve(local,'balance/register/65445',item.label+'.json'));
      assert.equal(prior.session,'cb08837e124bfde714e2703d7422f4b8a7ac2d70b97af2791d88fa4a52b68624');
      assert.deepEqual(prior.config,item.cfg);
      for(const f of ['audio.js','strings.js','instrument.json','samples/room.flac','script.js'])
        assert.equal(manifest[f],prior.manifest[f],f);
      for(const [sample,hash] of Object.entries(prior.fresh.recordings))
        if(sample in fresh.recordings) assert.equal(fresh.recordings[sample],hash);
    } else if(!transfer && !exchange && (trial||!item.native)) {
      const prior=await read(resolve(trial?resolve(folder,'63814'):hands,item.label+'.json'));
      assert.equal(prior.session,trial?controlPin:previousPin);
      assert.deepEqual(prior.config,item.cfg);
      const ref=trial?prior.fresh:prior;
      for(const f of ['instrument.json','samples/room.flac'])
        assert.equal(manifest[f],prior.manifest[f]);
      for(const [sample,hash] of Object.entries(ref.recordings))
        if(sample in fresh.recordings) assert.equal(fresh.recordings[sample],hash);
      if(!trial || item.level===0) {
        for(const k of ['sha256','seed','notes','length','bass'])
          assert.deepEqual(fresh.bridge[k],ref.bridge[k],item.label+' '+k);
        assert.deepEqual(fresh.recordings,ref.recordings);
      }
    }
    return await renderTake(saved,item,fresh,replay);
  } finally {await saved.close();}
}
async function renderTake(saved,item,fresh,replay) {
    // Keep the previous harmony and the whole cadence in both transfers.
    // Classify every pitch by its relation to the target harmony. Retain
    // the remaining pitches as a fourth stem to verify the complete sum.
    const begin=item.native?.begin??0,cut=item.native?.end??fresh.bass[5];
    const notes=item.native?fresh.notes:fresh.notes.filter(n=>n[1]<cut);
    const voices={},keysPlayed=[...new Set(notes.map(n=>n[0]))];
    let roles=pedalRoles;
    if(oriented && keysPlayed.includes(69)) roles={...pedalRoles,A4:[69]};
    if(exchange) {
      const bass=item.native.score[item.slot][0];
      assert.equal(begin,fresh.bass[item.slot]);
      assert.equal(cut,fresh.bass[item.slot+1]);
      const third=item.native.grips[item.slot].filter(m=>m!==bass+7 && m!==bass+12);
      assert.equal(third.length,1);
      roles={bass:[bass],fifth:[bass+7],octave:[bass+12],third};
      roles.other=keysPlayed.filter(m=>!Object.values(roles).flat().includes(m));
      assert.ok(!notes.some(n=>n[1]>=begin && n[1]<cut && roles.other.includes(n[0])));
    } else if(transfer) {
      assert.equal(begin,fresh.bass[0]);
      assert.equal(cut,fresh.bass[item.native.stop]);
      roles={C3:[48],G3:[55],C4:[60],E4:[64],G4:[67]};
      roles.other=keysPlayed.filter(m=>!Object.values(roles).flat().includes(m));
      assert.ok(!notes.some(n=>n[1]<cut && roles.other.includes(n[0])));
    } else if(item.native) {
      roles={};
      for(const [name,pc] of Object.entries(item.native.roles))
        roles[name]=keysPlayed.filter(k=>k%12===pc);
      roles.other=keysPlayed.filter(k=>!Object.values(item.native.roles).includes(k%12));
      assert.equal(begin,fresh.bass[item.native.first]);
      assert.equal(cut,fresh.bass[item.native.stop]);
    } else {
      for(const i of fresh.bass.slice(0,5)) assert.ok(notes.some(([m,t])=>m===50 && near(t,i)));
    }
    assert.deepEqual(new Set(keysPlayed),new Set(Object.values(roles).flat()));
    for(const [role,keys] of Object.entries({mix:null,...roles})) {
      const group=keys?notes.filter(n=>keys.includes(n[0])):notes;
      voices[role]=await render(saved,group,item.native?fresh.length:cut,item.label,role);
    }
    const probe=await levels(saved,cut,Object.keys(roles),begin);
    // Represent an absent A4 as the same −200 dB numerical silence used
    // in the window probe. No source or recording is created for it.
    if(oriented && !roles.A4) {
      probe.columns.push('A4');
      for(const row of probe.rows) row.push(-200);
    }
    assert.equal(JSON.parse(await get('checkpoint.json')).session,info.session);
    const run={session:info.session,checkpoint:info.checkpoint,manifest,config:item.cfg,
      port,roles,item,begin,cut,notes,bass:fresh.bass,fresh,replay,voices,probe};
    await save(item.label,run);
    return run;
}
async function registerFrames() {
  const results=[];
  for(const item of cases) {
    const name=item.label+'.json', priorDir=resolve(folder,String(port));
    const original=await read(resolve(priorDir,name)),run=await read(resolve(out,name));
    assert.deepEqual(original.fresh.notes,run.fresh.notes);
    assert.deepEqual(original.replay.notes,run.replay.notes);
    assert.deepEqual(original.bass,run.bass);
    assert.deepEqual(run.probe.columns,['frame',...Object.keys(pedalRoles)]);
    const a=await readFile(resolve(priorDir,original.voices.mix.file));
    const b=await readFile(resolve(out,run.voices.mix.file));
    assert.equal(sha(a),original.voices.mix.sha256);
    assert.equal(sha(b),run.voices.mix.sha256);
    assert.deepEqual(a.subarray(0,44),b.subarray(0,44));
    assert.equal(a.length,b.length);
    let power=0,peakLsb=0;
    for(let k=44;k<a.length;k+=2) {
      const d=a.readInt16LE(k)-b.readInt16LE(k);
      power+=d*d;
      peakLsb=Math.max(peakLsb,Math.abs(d));
    }
    const rmsDb=power?10*Math.log10(power/((a.length-44)/2*32768**2)):null;
    assert.ok(peakLsb<=4 && (rmsDb??-Infinity)<-115);
    const rows=run.probe.rows.map(([start,...db],i)=>{
      assert.equal(start,original.probe.rows[i][0]);
      assert.ok(db.length===4 && db.every(Number.isFinite));
      return [(50+i*25)/1000,...db];
    });
    assert.equal(rows.length,original.probe.rows.length);
    results.push({level:item.level,hash:run.fresh.bridge.sha256,bass:run.bass,cut:run.cut,
      receipt:name,playContacts:run.fresh.notes.length,replayContacts:run.replay.notes.length,
      room:{original:sha(a),render:sha(b),peakLsb,rmsDb,sharedDb:run.probe.sharedDb},rows});
    console.log(item.label,rows.length,{peakLsb,rmsDb});
  }
  const packet={session:info.session,sr,width:.1,hop:.025,columns:['center',...Object.keys(pedalRoles)],
    units:'seconds, stereo RMS dBFS with the full mix compressor gain',results};
  const file=resolve(out,'frames.json');
  const prior=await read(file).catch(e=>{if(e.code!=='ENOENT') throw e;});
  if(prior) assert.deepEqual(prior,packet);
  else await writeFile(file,JSON.stringify(packet)+'\n',fileOptions);
}
const browser=await pup.launch({headless:true,pipe:true,executablePath:process.env.CHROME_PATH||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking','--disable-extensions',
    '--proxy-server=http://127.0.0.1:1','--proxy-bypass-list=127.0.0.1',
    '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1']});
try {
  for(const item of cases) {
    const previous=await read(resolve(out,item.label+'.json')).catch(e=>{if(e.code!=='ENOENT') throw e;});
    if(previous) {
      assert.equal(previous.session,info.session);
      assert.deepEqual(previous.item,item);
      for(const v of Object.values(previous.voices).filter(v=>v.file))
        assert.equal(sha(await readFile(resolve(out,v.file))),v.sha256);
    }
    const run=previous||await perform(browser,item);
    console.log(item.label,run.fresh.bridge.sha256,run.notes.length);
  }
} finally {await browser.close();}
if(register) await registerFrames();
// The standalone Puppeteer runner can keep open handles after Chrome exits.
// All captures, writes and proofs above are awaited before ending this CLI.
if(exchange || oriented) process.exit(0);
