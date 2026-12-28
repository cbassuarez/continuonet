// Exercise the staged public lab byte-for-byte on loopback with the production
// CDN, including a restart offline. This never posts a take to the shortener.
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {createServer} from 'node:http';
import {createHash} from 'node:crypto';
import {extname,resolve} from 'node:path';
import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';

const site = process.env.CONTINUONET_SITE ?? fileURLToPath(new URL('../../cbassuarez.github.io/',import.meta.url));
const puppeteer = createRequire(resolve(site,'package.json'))('puppeteer-core');
const folder = resolve(process.argv[2],'public/labs/continuonet');
const meta = JSON.parse(await readFile(resolve(folder,'release.json')));
const hash = raw => createHash('sha256').update(raw).digest('hex');
for (const [name,sha] of Object.entries(meta.assets))
  assert.equal(hash(await readFile(resolve(folder,name))),sha,name);
const mime = {'.html':'text/html','.css':'text/css','.js':'text/javascript','.wasm':'application/wasm',
  '.json':'application/json','.svg':'image/svg+xml','.webp':'image/webp','.mp3':'audio/mpeg','.flac':'audio/flac'};
const base = '/labs/continuonet/', requests = new Set();
const server = createServer(async (req,res) => {
  try {
    const url = new URL(req.url,'http://localhost');
    if(url.pathname === '/favicon.ico') return res.writeHead(204).end();
    assert(url.pathname.startsWith(base));
    const name = url.pathname.slice(base.length) || 'index.html';
    assert(/^[a-zA-Z0-9._/-]+$/.test(name) && !name.includes('..'));
    const data = await readFile(resolve(folder,name));
    requests.add(name+url.search);
    res.writeHead(200,{'content-type':mime[extname(name)] ?? 'application/octet-stream'}).end(data);
  } catch { res.writeHead(404).end(); }
});
await new Promise(done => server.listen(0,'127.0.0.1',done));
const origin = 'http://127.0.0.1:' + server.address().port;
let browser;
try {
  browser = await puppeteer.launch({headless:true,executablePath: process.env.CHROME_PATH ||
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',args:['--mute-audio','--disable-background-networking']});
  const page = await browser.newPage(), errors=[];
  page.on('response', r=>{ if(r.status()>=400) errors.push(r.status()+' '+r.url()); });
  page.on('pageerror',e => errors.push(e.message));
  page.on('console',m=>{if (m.type()==='error') console.warn(m.text().slice(0,250));});
  page.on('requestfailed',r=>{if(!r.url().includes('favicon'))console.warn('Failed',r.url().split('?')[0],r.failure());});
  const score = '#k=C&m=4%2F4&n=1&b=C3*4+%7C+F3*4+%7C+G3*4+%7C+C3*4&i=harpsichord&e=1&q=150';
  const ready = async () => page.waitForSelector('html:not(.loading) body:not([aria-busy])',{timeout:70000});
  const checkRelease = async () => {
    if (!meta.releaseVersion) return;
    const about = await page.$eval('#about p a', a => [a.textContent, a.href]);
    assert.deepEqual(about, [
      `ContinuoNet ${meta.releaseVersion} (${meta.name.split(' ').at(-1)})`,
      `https://github.com/cbassuarez/continuonet/tree/v${meta.releaseVersion}`,
    ]);
  };
  await page.goto(origin+base+score);
  await ready();
  await checkRelease();
  const data=await page.evaluate(async () => {
    const {ask,configuration} = await import(document.querySelector('script[src*="script.js"]').src);
    const config=configuration({passes:1,seed:71102});
    const programs=[];
    for (const instrument of ['harpsichord','organ']) {
      const r = await ask({kind:'realize',config:{...config,instrument}});
      programs.push({instrument,notes:r.notes?.length,sha256:r.sha256,error:r.error});
    }
    return {programs,trainer:!!document.querySelector('#training'),presets:document.querySelector('#preset').options.length-1,
      model:document.querySelector('a[href*="huggingface.co/"]')?.href};
  });
  console.log({name:meta.name,archive:meta.archive,...data});
  assert.equal(data.trainer,false);
  assert.equal(data.model,meta.model);
  assert.equal(data.presets,39);
  assert(data.programs.every(r => r.notes>0 && r.sha256 && !r.error));
  await page.click('#play');
  await page.waitForSelector('#play[data-on=true]');
  await page.waitForSelector('#keys-struck > *');
  await page.click('#stop');
  // Wait for the final sample batch as well as the scripts before cutting the network.
  const instruments = JSON.parse(await readFile(resolve(folder, 'instrument.json')));
  const samples = new Set(['room.flac']);
  for (const ranks of Object.values(instruments.keys))
    for (const sample of Object.values(ranks)) if (Array.isArray(sample)) samples.add(sample[0] + '.mp3');
  await page.waitForFunction(async (v, sounds) => {
    const names = (await (await caches.open('continuo-1')).keys()).map(r=>r.url);
    return sounds.every(s=>names.some(n=>n.endsWith('/samples/'+s))) && ['bridge.py','player.zip','source.css','form.js','repeats.js','repeat_menu.js','organ_return.py','worker.js']
      .every(k=>names.some(n=>n.endsWith('/'+k+'?v='+v)));
  }, {timeout:60000},meta.version,[...samples]);
  for (const file of ['worker.js','bridge.py','player.zip','organ_return.py','form.js','source.css','repeats.js','repeat_menu.js'])
    assert(requests.has(file+'?v='+meta.version),file);
  // Restart with an existing service worker controlling a newly loaded document.
  await page.setOfflineMode(true);
  await page.reload({waitUntil:'domcontentloaded'});
  await ready();
  await checkRelease();
  await page.select('#preset','Passepied');
  const order = () => page.evaluate(async () => {
    const {configuration, piece} = await import(document.querySelector('script[src*="script.js"]').src);
    return [piece.notes.length, configuration().text.replaceAll('|',' ').trim().split(/\s+/).length,
      document.querySelectorAll('[data-repeat]').length, document.querySelectorAll('[data-handrepeat]').length];
  });
  assert.deepEqual(await order(), [42,84,4,4]);
  await page.click('#repeat-menu');
  await page.waitForSelector('#repeat-list input');
  await page.evaluate(() => document.querySelector('#repeat-list input').click());
  assert.deepEqual(await order(), [42,63,2,2]);
  await page.keyboard.press('Escape');
  await page.click('#undo');
  assert.deepEqual(await order(), [42,84,4,4]);
  await page.select('#preset','Rondeau');
  await page.click('#play');
  await page.waitForSelector('#play[data-on=true]',{timeout:60000});
  await page.waitForSelector('#keys-struck > *');
  await page.click('#stop');
  assert.deepEqual(errors,[]);
  console.log('Offline preset, visible notes, Play and Stop passed');
} finally {
  server.closeAllConnections();
  server.close();
  await browser?.close();
}
