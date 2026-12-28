// Verify the private review server in an ephemeral browser with no remote requests.
import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {readFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {resolve} from 'node:path';
import {createInterface} from 'node:readline';
import {fileURLToPath} from 'node:url';

const [lab,model] = process.argv.slice(2);
assert(lab && model,'Pass LAB and MODEL output directories');
const root = fileURLToPath(new URL('../', import.meta.url));
const site = process.env.CONTINUONET_SITE || resolve(root,'../cbassuarez.github.io');
const puppeteer = createRequire(resolve(site,'package.json'))('puppeteer-core');
const expected = JSON.parse(await readFile(resolve(model,'evaluation.json')));
const server = spawn(resolve(root,'.venv/bin/python'),['-IB',resolve(root,'release/preview.py'),
  '--port','0','--lab',lab,'--model',model],{stdio:['ignore','pipe','inherit']});
let browser;
try {
  const {value} = await createInterface({input:server.stdout})[Symbol.asyncIterator]().next();
  const base = value?.split(' ')[0];
  assert.match(base ?? '',/^http:\/\/127\.0\.0\.1:\d+\/labs\/continuonet\/$/);
  const errors=[];
  browser = await puppeteer.launch({executablePath:process.env.CHROME_PATH ||
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless:true,
    args:['--mute-audio','--disable-background-networking']});
  const page = await browser.newPage();
  await page.setViewport({width:1320,height:850});
  page.on('pageerror',e=>errors.push(e.message));
  page.on('response',r=>{if(r.status()>=400)errors.push(r.status()+' '+r.url());});
  page.on('request',r=>{
    if (/^https?:/.test(r.url()) && !r.url().startsWith(new URL(base).origin+'/')) errors.push(r.url());
  });
  await page.goto(base+'#k=C&m=4%2F4&n=1&b=C3*4+%7C+F3*4+%7C+G3*4+%7C+C3*4&i=harpsichord&e=1&q=120');
  await page.waitForSelector('html:not(.loading) body:not([aria-busy])',{timeout:60000});
  const details = await page.evaluate(async () => ({
    checkpoint:await (await fetch('./checkpoint.json')).json(),
    card:await (await fetch(document.querySelector('a[href*="model-card"]').href)).text(),
    choices:document.querySelector('#preset').options.length-1,
    trainer:!!document.querySelector('#training'),
    worker:(await navigator.serviceWorker.getRegistrations()).length,
  }));
  assert.equal(details.checkpoint.model,expected.archive);
  assert.equal(details.checkpoint.checkpoint,expected.checkpoint);
  assert.equal(details.choices,39);
  assert.equal(details.trainer,false);
  assert.equal(details.worker,0);
  assert.equal(details.card,await readFile(resolve(model,'README.md'),'utf8'));
  await page.click('#play');
  await page.waitForSelector('#keys-struck > *');
  if (process.env.PREVIEW_SCREEN) await page.screenshot({path:process.env.PREVIEW_SCREEN});
  await page.click('#stop');
  assert.deepEqual(errors,[]);
  console.log('Local player and card, 39 choices, visible keys and Stop',expected.name,expected.archive);
} finally {
  await browser?.close();
  server.kill();
}
