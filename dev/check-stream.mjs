// The debug meter must follow what reached the audio clock across appended readings.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';

const root = fileURLToPath(new URL('../', import.meta.url));
const site = process.env.CONTINUONET_SITE || resolve(root,'../cbassuarez.github.io');
const puppeteer = createRequire(resolve(site,'package.json'))('puppeteer-core');
const port = Number(process.argv[2] || 8767);
const lab = 'http://127.0.0.1:' + port + '/debug/';
const browser = await puppeteer.launch({
  executablePath:process.env.CHROME_PATH || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  headless:true, args:['--mute-audio','--disable-background-networking'],
});
try {
  const page = await browser.newPage();
  const errors = [];
  page.on('pageerror', err => errors.push(String(err)));
  const ready = () => page.waitForFunction(() => !document.documentElement.classList.contains('loading'));
  await page.goto(lab + '?example=major');
  await ready();
  assert.equal(await page.$eval('#r22-case',e=>e.value),'major');
  await page.select('#preset','Descending tetrachord');
  assert.equal(await page.$eval('#r22-case',e=>e.value),'');
  const bass = new URLSearchParams({k:'C',m:'4/4',n:3,q:120,s:71102,r:'mixed',e:1,t:'micro',i:'harpsichord',
    b:'C3*4 | F3*4 | G3*4 | C3*4'});
  await page.goto(lab + '?study=reference#' + bass);
  await ready();
  await page.evaluate(async () => {
    const {Performance} = await import('./audio.js');
    const add = Performance.prototype.add;
    window.frames = {};
    window.takes = [];
    Performance.prototype.add = function(reading,options) {
      const result = add.call(this,reading,options);
      window.player = this;
      takes.push({entry:reading.entry,seed:reading.seed,last:options.last});
      return result;
    };
    setInterval(() => {
      if (window.player && player.shown >= 0 && player.now < player.length) {
        frames[player.shown] = document.querySelector('#r22-result').textContent;
      }
    },50);
  });
  await page.click('#play');
  await page.waitForSelector('[data-sounding="1"]',{timeout:30000});
  await page.waitForFunction(() => document.getElementById('during').hidden,{timeout:45000});
  const {takes, frames} = await page.evaluate(() => ({takes, frames}));
  console.log({takes,frames});
  assert.deepEqual(errors,[]);
  assert.ok(takes.length >= 2 && takes.every(r => r.entry === 'reader.round022'));
  assert.equal(takes.at(-1).last,true);
  assert.equal(Object.keys(frames).length,12);
  for (let i=0; i<8; i++) assert.doesNotMatch(frames[i],/stop/);
  assert.match(frames[10],/approach/);
  assert.match(frames[11],/arrival.*stop/);
} finally { await browser.close(); }
