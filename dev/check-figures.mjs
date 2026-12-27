// node dev/check-figures.mjs 8767 [release port, default 8765]
// Use the three actual figure drawers in the plain lab. For each choice check the
// written bass, reader flags and the reading that reaches the Play transport.
import assert from 'node:assert/strict';
import {mkdir,writeFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';

const root = fileURLToPath(new URL('../',import.meta.url));
const site = process.env.CONTINUONET_SITE || resolve(root,'../cbassuarez.github.io');
const puppeteer = createRequire(resolve(site,'package.json'))('puppeteer-core');
const port = Number(process.argv[2] || 8767), reference = Number(process.argv[3] || 8765);
const address = p => {
  assert.ok(Number.isInteger(p) && p > 0 && p < 65536);
  return 'http://127.0.0.1:' + p + '/labs/continuonet/';
};
const lab = address(port);
const manifest = await (await fetch(lab + 'checkpoint.json',{redirect:'error'})).json();
assert.match(manifest.session,/^[a-f0-9]{64}$/);
const out = resolve(root,'local/round022/figures',manifest.session.slice(0,12));
await mkdir(out,{recursive:true});
const errors = [], results = [];
const save = () => writeFile(resolve(out,'results.json'),JSON.stringify({lab,manifest,errors,results},null,2));
const browser = await puppeteer.launch({
  executablePath:process.env.CHROME_PATH || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  headless:true,args:['--mute-audio','--disable-background-networking'],
});
async function open(url) {
  const page = await browser.newPage();
  page.on('pageerror', error => errors.push(error.message));
  page.on('response',res => { if (res.status() >= 400) errors.push(res.status()+' '+res.url()); });
  await page.setViewport({width:1380,height:860});
  await page.goto(url);
  await page.waitForFunction(() => !document.documentElement.classList.contains('loading'),{timeout:45000});
  assert.equal(await page.$('#checkpoint,#local,#r22'),null);
  await page.evaluate(async () => {
    window.ui = await import(document.querySelector('script[src*="script.js"]').src);
    const {Performance} = await import('./audio.js');
    const add = Performance.prototype.add;
    Performance.prototype.add = function (reading,opts) {
      const {seed,sha256,entry,reason,bass,notes} = reading;
      window.reading = {seed,sha256,entry,reason,bass,notes};
      return add.call(this,reading,opts);
    };
  });
  return page;
}

// Short exercises: the middle note carries the tested figure. Set a final
// written chord so that tasto solo and unison have a definite end.
function score(fig) {
  const sharp = ['#','7#3','4-#','64-#','54-#'].includes(fig);
  const context = {
    '6':'C C3 E3 C3','65':'C C3 B2 C3','43':'C C3 D3 C3','42':'C G2 F3 E3',
    n:'Cm C3 G2 C3','#6':'Am A2 B2 A2','b6':'C C3 E3 D3',n6:'F F3 D3 C3',
    b5:'C C3 B2 C3','6b5':'C C3 B2 C3','#42':'F G2 F3 E3',b7:'C C3 C3 F3',
    '#742':'Dm A2 D3 D3','7-#6':'Am A2 B2 A2',
  };
  const [k,first,middle,last] = (context[fig] || (sharp ? 'Am A2 E3 A2' : 'C C3 G2 C3')).split(' ');
  const b = first+'*1 '+middle+(fig ? '' : ':6')+'*2 '+last+':53*1';
  return new URLSearchParams({k,m:'4/4',n:1,s:71102,i:'harpsichord',q:100,b});
}

async function check(page, item) {
  const {group,fig,index} = item, start = score(fig);
  await page.evaluate(hash => { location.hash = hash; },start.toString());
  await page.waitForFunction((k,text) => ui.piece.key === k && document.querySelector('[data-selected="0"]')
    && new URLSearchParams(location.hash.slice(1)).get('b') === text,{},start.get('k'),start.get('b'));
  await page.click('g[data-note="1"]');
  await page.click('#tabs [aria-controls="'+group+'"]');
  await page.click('#'+group+' label:nth-child('+(index+1)+')');
  const row = await page.evaluate(async () => {
    const config = ui.configuration({passes:1,seed:71102});
    const flags = await ui.ask({kind:'read',key:config.key,text:config.text});
    window.reading = null;
    return {config,flags,hash:location.hash,selection:document.querySelector('#figures :checked')?.value,
      field:document.querySelector('#figure').value,meaning:document.querySelector('#chord').value,
      written:ui.piece.notes[1].fig};
  });
  Object.assign(item,row);
  assert.equal(item.selection,fig);
  assert.equal(item.field,fig);
  assert.equal(item.written,fig);
  assert.ok(Array.isArray(row.flags) && row.flags.length===3 && row.flags.every(Boolean),'reader rejected figure');
  await page.click('#play');
  await page.waitForFunction(() => document.querySelector('[data-sounding="1"]') ||
    document.querySelector('#during').hidden,{timeout:14000});
  const played = await page.evaluate(() => ({reading:window.reading,status:document.querySelector('#status').value,
    reached:document.querySelector('[data-sounding]')?.dataset.sounding}));
  assert.ok(played.reading && played.reached === '1',played.status);
  if (index===11) await page.screenshot({path:resolve(out,group+'.png')});
  await page.click('#stop');
  const {bass,notes,seed,sha256,entry,reason} = played.reading;
  Object.assign(item,{entry,reason,seed,sha256,events:notes.length});
  assert.equal(bass.length,3);
  assert.ok(notes.length>0 && notes.every(n=>n.length===4 && n.every(Number.isFinite) && n[2]>n[1]));
  const keys = notes.filter(([,on,off])=>on<bass[2]-.04 && off>bass[1]+.04).map(n=>n[0]);
  item.keys = [...new Set(keys)].sort((a,b)=>a-b);
  assert.ok(item.keys.length,'empty middle note');
  if (fig==='t.s.') assert.deepEqual(item.keys,[43]);
  if (fig==='unis.') assert.deepEqual(item.keys,[43,55]);
}
try {
  const page = await open(lab+'?seed=71102');
  const buttons = await page.evaluate(() => ['held','signed','moving'].flatMap(group =>
    [...document.querySelectorAll('#'+group+' input[name="fig"]')].map((input,index) =>
      ({group,index,fig:input.value,label:input.getAttribute('aria-label')}))));
  assert.equal(new Set(buttons.map(b=>b.fig)).size,36);
  for (const item of buttons) {
    try { await check(page,item); }
    catch (e) {
      item.error = e.message;
      await page.screenshot({path:resolve(out,'failure-'+item.group+'-'+item.index+'.png')});
      await page.evaluate(() => document.querySelector('#stop').click());
    }
    results.push(item);
    console.log(item.group,item.fig || 'plain',item.error || item.entry || 'pass');
    await save();
    if (results.length === 3 && results.every(row => row.error)) throw Error('First three failed, check selectors');
  }
  await page.close();
  const failures = results.filter(row=>row.error);
  if (failures.length && port!==reference) {
    const released = await open(address(reference));
    for (const row of failures.filter(r=>r.config)) {
      const {study,...config} = row.config;
      row.reference = await released.evaluate(async config => {
        const flags = await ui.ask({kind:'read',text:config.text,key:config.key});
        const {error,note,sha256} = await ui.ask({kind:'realize',config});
        return {flags,error,note,sha256};
      },config);
      console.log('release comparison',row.fig,row.reference);
    }
  }
  await save();
  console.log(results.length-failures.length,'of',results.length,'passed',out);
  if (errors.length || failures.length) process.exitCode=1;
} finally { await browser.close(); }
