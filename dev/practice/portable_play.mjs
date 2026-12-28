// Check actual fresh and restored instrument calls in a muted local browser.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';
import {resolve} from 'node:path';
import {mkdir,readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';

const root=fileURLToPath(new URL('../../',import.meta.url));
const site=process.env.CONTINUONET_SITE||resolve(root,'../cbassuarez.github.io');
const pup=createRequire(resolve(site,'package.json'))('puppeteer-core');
const [base,pin,mode]=process.argv.slice(2);
assert.ok(!mode||mode==='--forms');
const lab=new URL(base);
assert.equal(lab.hostname,'127.0.0.1');
assert.match(pin,/^[0-9a-f]{12,64}$/);
const get=async path=>{
  const url=new URL(path,lab);
  assert.equal(url.origin,lab.origin);
  const response=await fetch(url,{redirect:'error'});
  assert.ok(response.ok);
  return response.text();
};
const digest=s=>createHash('sha256').update(s).digest('hex');
const meta=JSON.parse(await get('checkpoint.json'));
assert.ok(meta.session.startsWith(pin));
const script=await get('script.js');
assert.ok(!script.includes('workers.dev') && script.includes("return location.href.split('#')[0] + '#' + query;"));
const source=await get('presets.js');
assert.equal(digest(source),meta.catalog);
const {PRESETS}=await import('data:text/javascript;base64,'+Buffer.from(source).toString('base64'));
const entries=Object.values(PRESETS).flat(),seed=71102;
const out=resolve(root,'local/instrument_practice/portable',meta.checkpoint.slice(0,12));
await mkdir(out,{recursive:true});
const folder=resolve(out,meta.session.slice(0,12));
await mkdir(folder,{recursive:true});
const audit=[];
async function perform(browser,p,instrument,saved) {
  const params=new URLSearchParams({k:p.k,m:p.m,n:1,b:p.b,g:p.g,i:instrument,s:seed});
  for(const k of ['r','q','f'])if(p[k])params.set(k,p[k]);
  const page=await browser.newPage();
  const errors=[];
  try{
    await page.setViewport({width:1400,height:890});
    page.on('request',r=>{
      if(!r.url().startsWith(lab.origin)&&!r.url().startsWith('blob:')&&!r.url().startsWith('data:'))
        errors.push('external '+r.url().slice(0,100));
    });
    page.on('pageerror',e=>errors.push(e.message));
    const url=saved||base+'?seed='+seed+'#'+params;
    await page.goto(url,{timeout:90000});
    await page.waitForSelector('html:not(.loading) #preset',{timeout:60000});
    assert.equal(await page.$eval('#preset',e=>e.value),p.name);
    assert.equal(await page.$eval('#instrument',e=>e.value),instrument);
    assert.equal(await page.$eval('#preset-source',e=>e.getAttribute('href')),p.sourceUrl);
    assert.equal(await page.$eval('#take',e=>e.dataset.state==='sent'),Boolean(saved));
    await page.evaluate(async()=>{
      const {Performance,Keyboard}=await import('./audio.js');
      const add=Performance.prototype.add,note=Keyboard.prototype.note;
      window.strikes=[];
      Keyboard.prototype.note=function(m,a,b,k,...rest){
        if(window.player && this===player.instrument)
          strikes.push([m,a-player.start,b-player.start,k]);
        return note.call(this,m,a,b,k,...rest);
      };
      Performance.prototype.add=function(r,...args){
        window.player=this;
        const ret=add.call(this,r,...args);
        window.receipt={sha:r.sha256,seed:r.seed,trace:r.trace,closed:this.closed,
          notes:structuredClone(this.notes),bass:this.bass.map(b=>b[0]),length:this.length};
        return ret;
      };
    });
    await page.click('#play');
    await page.waitForFunction(()=>window.receipt && player.now>=.15 && strikes.length && document.querySelector('[data-sounding]'),
      {timeout:150000});
    const result=await page.evaluate(()=>{
      const live=strikes.length, message=document.querySelector('#status').value;
      Object.defineProperty(player,'now',{value:player.length+2});
      player.tick();
      return {...receipt,strikes,live,message};
    });
    assert.ok(result.closed && result.live>0);
    assert.equal(result.notes.length,result.strikes.length);
    for(const [i,n] of result.notes.entries())
      assert.ok(n.every((x,j)=>Math.abs(x-result.strikes[i][j])<1e-6),'Strike '+i);
    if(!saved) {
      assert.equal(result.seed,seed);
      await page.waitForSelector('#take[data-state="made"] #share',{visible:true,timeout:30000});
      await page.click('#share');
      await page.waitForFunction(()=>document.querySelector('#link').value.includes('&p='));
      result.link=await page.$eval('#link',e=>e.value);
      assert.ok(result.link.startsWith(base));
    }
    assert.deepEqual(errors,[]);
    return {url,...result};
  } catch(e) {
    console.error(p.name,instrument,saved?'restored':'live',errors,await page.evaluate(()=>document.querySelector('#status')?.value));
    throw e;
  } finally {await page.close();}
}

const targets=mode ? entries.filter(p=>p.form).flatMap(p=>['harpsichord','organ'].map(i=>[p.name,i])) :
    [['Rondeau','harpsichord'],['Courante','organ'],['Gavotta','harpsichord'],
     ['Francesca Caccini','harpsichord'],['Barbara Strozzi','organ'],['Isabella Leonarda','harpsichord']];
assert.equal(targets.length,mode?34:6);
const browser=await pup.launch({headless:true,pipe:true,executablePath:process.env.CHROME_PATH||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',args:['--mute-audio','--disable-extensions',
  '--disable-background-networking','--proxy-server=http://127.0.0.1:1','--proxy-bypass-list=127.0.0.1',
  '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1']});
try {
  for(const [id,instrument] of targets){
    const p=entries.find(r=>r.name===id||r.name.startsWith(id+','));
    const ref=JSON.parse(await readFile(resolve(out,instrument+'-'+seed+'.json')));
    const native=ref.rows[p.name];
    const label=p.form?p.name:id.split(' ').at(-1);
    assert.ok(!label.includes('/'));
    const target=resolve(folder,label+'-'+instrument+'.json');
    let receipt=await readFile(target,'utf8').then(JSON.parse,e=>{if(e.code!=='ENOENT')throw e;});
    if(!receipt){
      const fresh=await perform(browser,p,instrument);
      const replay=await perform(browser,p,instrument,fresh.link);
      receipt={session:meta.session,name:p.name,instrument,fresh,replay};
    }
    const {fresh,replay}=receipt;
    assert.equal(receipt.name,p.name);
    assert.equal(receipt.instrument,instrument);
    assert.equal(receipt.session,meta.session);
    assert.equal(fresh.sha,native.midi);
    assert.equal(fresh.notes.length,native.notes);
    if(p.form){
      assert.deepEqual(fresh.trace.sections.map(s=>s.label),p.form.order);
      assert.deepEqual(fresh.trace.sections.map(s=>s.midiSHA256),native.segments.map(s=>s.midiSHA256));
    }
    const grid=t=>Math.round(t*200)/200;
    assert.deepEqual(replay.bass,fresh.bass.map(grid));
    assert.deepEqual(replay.notes,[...fresh.notes].sort((a,b)=>a[1]-b[1]||a[0]-b[0])
      .map(([m,a,b,k])=>[m,grid(a),grid(b),+k]));
    await writeFile(target,JSON.stringify(receipt)+'\n');
    audit.push({name:p.name,instrument,notes:fresh.notes.length,bass:fresh.bass.length,sha:fresh.sha,
      live:fresh.live,restored:replay.live,location:fresh.message,url:fresh.url,saved:fresh.link});
    console.log(id,instrument,fresh.notes.length,fresh.message);
  }
} finally {await browser.close();}
assert.equal(meta.session,JSON.parse(await get('checkpoint.json')).session);
await writeFile(resolve(folder,mode?'forms.json':'play.json'),JSON.stringify(audit,null,2)+'\n');
process.exit(0);
