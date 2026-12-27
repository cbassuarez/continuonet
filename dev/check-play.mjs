// node dev/check-play.mjs 8767
// Drive the public-facing lab on the local checkpoint. Capture the winning readings
// at the transport, never substitute a seed or a worker for ordinary Play.
import assert from 'node:assert/strict';
import {mkdir, writeFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {resolve} from 'node:path';
import {setTimeout as wait} from 'node:timers/promises';
import {fileURLToPath} from 'node:url';

const root = fileURLToPath(new URL('../', import.meta.url));
const site = process.env.CONTINUONET_SITE || resolve(root,'../cbassuarez.github.io');
const puppeteer = createRequire(resolve(site,'package.json'))('puppeteer-core');
const port = Number(process.argv[2] || 8767);
assert.ok(Number.isInteger(port) && port > 0 && port <= 65535);
const origin = 'http://127.0.0.1:' + port, lab = origin + '/labs/continuonet/';
const manifest = await (await fetch(lab + 'checkpoint.json',{redirect:'error'})).json();
assert.match(manifest.session,/^[a-f0-9]{64}$/);
const out = resolve(root,'local/round022/play',manifest.session.slice(0,12));
await mkdir(out,{recursive:true});
const browser = await puppeteer.launch({
  executablePath:process.env.CHROME_PATH || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  headless:true, args:['--mute-audio','--disable-background-networking'],
});
const tetrachord = 'Descending tetrachord', lament = 'Chromatic lament';
const query = '?example=major&seed=71102&study=cadence';
const sharedAddress = '#k=Dm&m=3%2F2&n=0&s=71102&b=D3*6+%7C+C%233%3A6*6+%7C+C3%3A6*6+%7C+B2%3A6*6+%7C+Bb2%3A6*6+%7C+A2%3A4-%23*6&f=D3*6&i=harpsichord&g=passacaille';
async function run(name, width, hash = '') {
  const page = await browser.newPage(), errors = [], requests = new Set();
  const shot = phase => page.screenshot({path:resolve(out,name + '-' + phase + '.png')});
  const params = () => page.evaluate(() => Object.fromEntries(new URLSearchParams(location.hash.slice(1))));
  page.on('pageerror', error => errors.push(error.message));
  page.on('request', req => {
    const url = new URL(req.url());
    if (url.protocol.startsWith('http') && url.origin !== origin) errors.push('External request ' + url.href);
    requests.add(url.pathname);
  });
  page.on('response', res => { if (res.status() >= 400) errors.push(res.status() + ' ' + res.url()); });
  try {
    await page.setViewport({width,height:844});
    await page.evaluateOnNewDocument(() => {
      const connect = AudioNode.prototype.connect;
      AudioNode.prototype.connect = function (target,...args) {
        if (target === this.context.destination) {
          window.tap = this.context.createAnalyser();
          connect.call(this,tap);
        }
        return connect.call(this,target,...args);
      };
    });
    await page.goto(lab + hash);
    await page.waitForFunction(() => !document.documentElement.classList.contains('loading'));
    assert.equal(await page.$('#local,#checkpoint,#r22,script[src*="trial.js"]'),null);
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth),true);
    if (!hash) {
      assert.equal(await page.$('g[data-note]'),null);
      await page.select('#instrument','harpsichord');
      await page.select('#preset',name);
      const input = await params();
      assert.equal(input.i,'harpsichord');
      assert.equal(input.n,'0');
      assert.equal(input.m,name === tetrachord ? '3/4' : '3/2');
      assert.equal(input.f,name === tetrachord ? 'A2*3' : 'D3*6');
      if (name === lament) {
        assert.equal(page.url(),lab + sharedAddress);
        await page.goto(lab + query + sharedAddress);
        await page.waitForFunction(() => !document.documentElement.classList.contains('loading'));
        assert.equal(await page.$eval('#preset',e => e.value),lament);
        assert.deepEqual(await params(),input);
      }
    } else {
      await page.click('g[data-note="2"]');
      await page.click('#figure');
      await page.keyboard.type('6');
      assert.equal((await params()).b,'C3*2 r*2 | F3:6*2 C3*2');
    }
    await wait(350);
    console.log(name,page.url());
    await shot('ready');
    await page.evaluate(async () => {
      const {Performance} = await import('./audio.js');
      const add = Performance.prototype.add, samples = new Float32Array(tap.fftSize);
      window.segments = []; window.frames = [];
      Performance.prototype.add = function (reading,opts) {
        window.playing = this;
        const {seed,sha256,entry,reason} = reading;
        segments.push({seed,sha256,entry,reason,...opts});
        return add.call(this,reading,opts);
      };
      window.watch = setInterval(() => {
        if (!window.playing || playing.now < 0 || playing.instrument.context.state !== 'running') return;
        tap.getFloatTimeDomainData(samples);
        const rms = Math.sqrt(samples.reduce((a,x) => a + x*x,0) / samples.length);
        frames.push({time:playing.now,rms,mark:document.querySelector('[data-sounding]')?.dataset.sounding,
          keys:document.querySelectorAll('#keys-struck [data-key]').length});
      },40);
    });
    await page.click('#play');
    await page.waitForSelector('[data-sounding="0"]',{timeout:35000});
    await page.waitForSelector('#keys-struck [data-key]');
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth),true);
    if (name === tetrachord) {
      await page.click('#play');
      await page.waitForFunction(() => playing.instrument.context.state === 'suspended');
      const position = () => page.evaluate(() => [playing.now,document.querySelector('[data-sounding]').dataset.sounding]);
      const paused = await position();
      await wait(750);
      assert.deepEqual(await position(),paused);
      await page.click('#play');
      await page.waitForSelector('[data-sounding="1"]');
      await shot('playing');
      await page.waitForFunction(() => document.getElementById('status').value.includes('Round 2.'));
      await shot('second');
      await page.click('#last');
      await page.waitForFunction(() => document.getElementById('status').value.includes('the last.'),{timeout:35000});
      await shot('last');
    } else {
      await page.waitForSelector('[data-sounding="2"]');
      await wait(320);
      await shot('playing');
      if (!hash) await page.click('#stop');
    }
    await page.waitForFunction(() => document.getElementById('during').hidden,{timeout:30000});
    const report = await page.evaluate(() => {
      clearInterval(watch);
      return {url:location.href,segments,frames,bass:playing.bass,notes:playing.notes,
        organ:playing.instrument.organ,keys:document.querySelectorAll('#keys-struck [data-key]').length,
        stopped:!document.querySelector('[data-sounding]')};
    });
    await writeFile(resolve(out,name + '.json'),JSON.stringify({manifest,errors,...report},null,2));
    const {segments,frames,bass,notes,keys,organ,stopped} = report;
    assert.equal(organ,Boolean(hash));
    assert.ok(stopped && keys > 0);
    if (manifest.entry === 'reader.chains') {
      assert.ok(requests.has('/labs/continuonet/player.zip'));
      assert.ok(![...requests].some(path => path.startsWith('/api/')));
    } else assert.ok(requests.has('/api/' + manifest.session));
    assert.deepEqual(errors,[]);
    const slots = name === lament ? bass.slice(0,3) : bass;
    const peaks = slots.map(([at,index],i) => {
      const rows = frames.filter(f => f.time >= at && f.time < (bass[i+1]?.[0] ?? Infinity) && f.mark === String(index));
      assert.ok(rows.length && rows[0].time - at < .35,'score follows at ' + at);
      return Math.max(...rows.map(f => f.rms));
    });
    assert.ok(peaks.every((p,i) => (hash && i === 1) || p > .001),'Web Audio signal ' + peaks);
    if (hash) assert.ok(!notes.some(([,on,off]) => on < bass[2][0]-.01 && off > bass[1][0]+.01),'rest has no active keys');
    if (name === tetrachord) {
      assert.ok(segments.length >= 3 && segments.at(-1).last);
      assert.notEqual(segments[0].sha256,segments[1].sha256,'new reading on round two');
      assert.equal(bass.at(-1)[1],4,'closing note');
    }
    console.log('pass',name,segments.map(s => [s.seed,s.entry]),'peaks',peaks.map(p => +p.toFixed(4)));
  } catch (error) {
    console.error(name,errors,await page.$eval('#status', node => node.value).catch(() => 'page unavailable'));
    await shot('failure').catch(() => {});
    throw error;
  } finally { await page.close(); }
}
try {
  await run(tetrachord,1340);
  await run(lament,390);
  await run('custom',1340,'#' + new URLSearchParams({k:'C',m:'4/4',n:1,q:90,i:'organ',b:'C3*2 r*2 | F3*2 C3*2'}));
  console.log('Saved',out);
} finally { await browser.close(); }
