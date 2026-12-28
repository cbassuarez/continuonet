// node dev/practice/suspension_browser.mjs SESSION
// Fast scheduling check for the opt-in R120 entrance trial. The real Play
// and saved-link routes run on separate pages. No audio is recorded.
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
const receipt=await readFile(resolve(out,'proof_viol.json'));
const [spec,result,evidence]=JSON.parse(receipt);
assert.equal(spec.seed,71128);
assert.equal(spec.instrument,'viol');
assert.equal(spec.passes,1);
assert.deepEqual(spec.form,{kind:'binary',order:['A','A','B','B'],counts:[24,24,17,17]});
assert.ok(evidence.length===2 && evidence.every(e=>e.suffixUnchanged));
const presetName='Sarabanda';
const local=await readFile(new URL('./presets.js',import.meta.url));
const {PRESETS}=await import('data:text/javascript;base64,'+local.toString('base64'));
const p=Object.values(PRESETS).flat().find(item=>item.name===presetName);
const address=base+'?seed='+spec.seed+'#'+new URLSearchParams({
  k:p.k,m:p.m,n:p.n,s:spec.seed,b:p.b,g:p.g,r:p.r,i:spec.instrument,
  e:spec.florid,q:spec.bpm,c:spec.closing,t:spec.timing});

async function get(name) {
  const response=await fetch(base+name,{redirect:'error'});
  assert.equal(response.status,200,name);
  return Buffer.from(await response.arrayBuffer());
}

const info=JSON.parse(await get('checkpoint.json'));
assert.ok(info.practice && info.session.startsWith(pin));
assert.equal(info.checkpoint,'4f134d4cd3f6c2ba8512222fc977adf8a3b8279a822d211ca3a5f7bea99529c2');
const script=await get('script.js');
assert.ok(script.includes("return location.href.split('#')[0] + '#' + query;") && !script.includes('workers.dev'));
const bank=await get('recorded/viol/manifest.json');
assert.equal(info.recordings.viol,sha(bank));
const samples=JSON.parse(bank).notes;

async function play(browser,url,saved) {
  const page=await browser.newPage(),errors=[];
  page.on('pageerror',error=>{errors.push(String(error));console.error(error);});
  page.on('console',m=>{if(['warning','error'].includes(m.type())) console.warn(m.text().slice(0,280));});
  page.on('requestfailed',r=>console.warn(r.url().slice(0,120),r.failure()?.errorText));
  page.on('request',request=>{
    const u=new URL(request.url());
    if(u.origin!==new URL(base).origin && !['data:','blob:'].includes(u.protocol)) errors.push(u.origin);
  });
  try {
    await page.setViewport({width:1440,height:900});
    await page.evaluateOnNewDocument(()=>{
      const send=Worker.prototype.postMessage;
      window.requests=[];
      Worker.prototype.postMessage=function(message,...args) {
        if(message.config) {
          const request={input:structuredClone(message.config)};
          requests.push(request);
          const receive=({data})=>{
            if(data.id!==message.id) return;
            request.sha=data.result?.sha256;
            this.removeEventListener('message',receive);
          };
          this.addEventListener('message',receive);
        }
        return send.call(this,message,...args);
      };
    });
    await page.goto(url,{timeout:90000});
    await page.waitForSelector('html:not(.loading) #preset',{timeout:90000});
    assert.equal(await page.$eval('#preset',el=>el.value),presetName);
    assert.equal(await page.$eval('#instrument',el=>el.value),'viol');
    assert.equal(await page.$eval('#take',el=>el.dataset.state==='sent'),saved);
    const form=await page.evaluate(async()=>{
      const {Performance,Keyboard}=await import('./audio.js');
      const {open}=await import('./address.js');
      const {formOf}=await import('./form.js');
      const add=Performance.prototype.add,note=Keyboard.prototype.note;
      window.calls=[];
      window.follow=[];
      window.added=[];
      Keyboard.prototype.note=function(m,a,b,k,...args) {
        const file=note.call(this,m,a,b,k,...args);
        if(window.playingNow && this===playingNow.instrument)
          calls.push({note:[m,a-playingNow.start,b-playingNow.start,k],file});
        return file;
      };
      Performance.prototype.add=function(r,options) {
        window.playingNow=this;
        const onBass=this.onBass;
        this.onBass=(i,n)=>{follow.push([i,n]);return onBass(i,n);};
        const value=add.call(this,r,options);
        added.push({sha:r.sha256,proposal:r.trace?.proposalSHA256,
          input:r.sha256 && requests.find(x=>x.sha===r.sha256)?.input,
          sections:r.trace?.sections,seed:r.seed,rounds:r.rounds,options});
        return value;
      };
      return formOf(open(new URLSearchParams(location.hash.slice(1))));
    });
    assert.deepEqual(form,spec.form);
    console.log(saved?'Reopening':'Opening',presetName,form.order.join(''));
    await page.click('#play');
    for(let i=0;i<12;i++) {
      try {
        await page.waitForFunction(()=>window.playingNow?.closed && calls.length && follow.length ||
          document.querySelector('#local-error:not([hidden])'),{timeout:8000});
        break;
      } catch(error) {
        const state=await page.evaluate(()=>({
          player:window.playingNow?.closed,calls:calls.length,follow:follow.length,added:added.length,
          status:document.querySelector('#status').value,play:document.querySelector('#play').outerHTML.slice(0,160),
          last:performance.getEntriesByType('resource').slice(-3).map(r=>r.name.slice(0,125))
        }));
        console.warn(state);
        if(i===11 || errors.length || /failed|cannot|could not|unavailable/i.test(state.status)) throw error;
      }
    }
    const r=await page.evaluate(()=>{
      if(!window.playingNow) throw Error(document.querySelector('#local-error')?.textContent||'No performance');
      const player=playingNow;
      // Advance only this transport's read clock after the first live calls.
      // tick issues the rest to the same loaded instrument at its real times
      // and calls the normal end handler, which makes the take available.
      const live=calls.length;
      Object.defineProperty(player,'now',{value:player.now,writable:true});
      for(const [t] of player.bass) {
        if(t<=player.now) continue;
        player.now=t;
        player.tick();
      }
      player.now=player.length+2;
      player.tick();
      return {added,calls,follow,live,notes:player.notes,bass:player.bass.map(v=>v[0]),
        rounds:player.rounds,length:player.length};
    });
    assert.equal(r.added.length,1);
    const [reading]=r.added;
    assert.deepEqual(r.rounds,[0]);
    assert.deepEqual(r.follow,result.bass.map((_,i)=>[i,1]));
    assert.ok(r.live && r.calls.length===r.notes.length);
    const files=r.calls.map(({note,file},i)=>{
      assert.ok(note.every((v,j)=>Math.abs(v-r.notes[i][j])<1e-7),String(i));
      assert.ok(samples[note[0]].some(row=>row.file===file),file);
      return file;
    });
    let link;
    if(saved) {
      assert.equal(reading.sha,undefined);
      assert.equal(reading.rounds,1);
      const tick=t=>Math.round(t*200)/200;
      assert.deepEqual(r.notes,result.notes.map(([m,a,b,k])=>[m,tick(a),tick(b),k]));
      assert.deepEqual(r.bass,result.bass.map(tick));
      assert.equal(r.length,tick(result.length));
    } else {
      assert.deepEqual({hands:[],light:[],...reading.input},spec);
      assert.equal(reading.seed,spec.seed);
      assert.equal(reading.sha,result.sha256);
      assert.equal(reading.proposal,result.trace.proposalSHA256);
      assert.deepEqual(reading.sections,result.trace.sections);
      assert.deepEqual(r.notes,result.notes);
      assert.deepEqual(r.bass,result.bass);
      assert.equal(r.length,result.length);
      await page.waitForSelector('#take[data-state="made"] #share',{visible:true});
      await page.click('#share');
      await page.waitForFunction(()=>document.querySelector('#link').value.includes('&p='));
      link=await page.$eval('#link',el=>el.value);
      assert.ok(link.startsWith(base));
    }
    assert.deepEqual(errors,[]);
    return {url,link,form,reading,live:r.live,scheduled:r.calls.length,bass:r.bass.length,
      length:r.length,files,contactsSha256:sha(JSON.stringify([r.notes,r.bass,r.length]))};
  } finally {await page.close();}
}

const browser=await pup.launch({headless:true,pipe:true,executablePath:process.env.CHROME_PATH||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking','--disable-extensions',
    '--proxy-server=http://127.0.0.1:1','--proxy-bypass-list=127.0.0.1',
    '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1']});
try {
  const fresh=await play(browser,address,false);
  console.log('Play',fresh.reading.sha,fresh.scheduled);
  const replay=await play(browser,fresh.link,true);
  assert.deepEqual(replay.files,fresh.files);
  assert.equal(JSON.parse(await get('checkpoint.json')).session,info.session);
  const report={session:info.session,checkpoint:info.checkpoint,bank:sha(bank),receipt:sha(receipt),
    advancedTransportClock:true,fresh,replay};
  await writeFile(resolve(out,'suspension_browser.json'),JSON.stringify(report,null,2)+'\n');
  console.log('Restored',replay.scheduled,'samples',new Set(replay.files).size);
} finally {await browser.close();}
