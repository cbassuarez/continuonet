// node dev/practice/source_test.mjs PORT [debug]
// Inspect the actual local editor. All link checks stay on loopback.
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../../', import.meta.url));
const site = process.env.CONTINUONET_SITE || resolve(root, '../cbassuarez.github.io');
const puppeteer = createRequire(resolve(site, 'package.json'))('puppeteer-core');
const port = Number(process.argv[2]);
assert.ok(Number.isInteger(port) && port > 0 && port < 65536);
const route = process.argv[3] === 'debug' ? 'debug' : 'labs/continuonet';
const browser = await puppeteer.launch({
  executablePath: process.env.CHROME_PATH || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  headless: true, pipe: true, args: ['--mute-audio', '--disable-background-networking', '--disable-extensions',
    '--proxy-server=http://127.0.0.1:1','--proxy-bypass-list=127.0.0.1',
    '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1'],
});
try {
  const errors = [], page = await browser.newPage();
  page.on('pageerror', error => { errors.push(error.message); console.error(error); });
  await page.goto(`http://127.0.0.1:${port}/${route}/`, { waitUntil: 'domcontentloaded' });
  await page.waitForSelector('html:not(.loading) #preset', { timeout: 90000 });
  const source = () => page.$eval('#preset-source', a => a.hidden ? a.hasAttribute('href') : a.href);
  assert.equal(await source(), false);
  await page.setViewport({ width: 350, height: 800 });
  const total = await page.evaluate(async () => {
    const { PRESETS } = await import('./presets.js');
    const all = Object.values(PRESETS).flat();
    const menu = document.querySelector('#preset'), a = document.querySelector('#preset-source');
    for (const p of all) {
      menu.value = p.name;
      menu.dispatchEvent(new Event('change', { bubbles: true }));
      if (menu.value !== p.name || a.hidden || a.protocol !== 'https:' || a.href !== new URL(p.sourceUrl).href ||
          a.textContent !== (p.comparison ? 'Model' : 'Source') || !p.sourceLabel || a.title !== p.sourceLabel || !a.ariaLabel.includes(p.name) ||
          a.target !== '_blank' || !a.relList.contains('noreferrer') || !a.relList.contains('noopener'))
        throw new Error('Wrong source for ' + p.name);
      if (p.form?.kind === 'rondeau' || PRESETS['Airs and sonatas'].includes(p)) {
        const line = document.querySelector('#status');
        const start = p.form?.order.join('\u00a0') ?? p.name;
        if (line.scrollHeight > line.clientHeight || !line.value.startsWith(start) ||
            line.value.length > 70 || a.getAttribute('aria-description') !== p.by)
          throw new Error('Clipped or missing credit for ' + p.name);
      }
    }
    return all.length;
  });

  // Once folds a ground's separate ending into the address. Test that exact
  // score after editing, undoing and restoring a packed take from the worker.
  await page.select('#preset', 'Chromatic lament');
  const credit = await source();
  assert.ok(credit);
  await page.select('#preset', '');
  assert.equal(await page.$eval('#preset', menu => menu.value), 'Chromatic lament');
  assert.equal(await source(), credit);
  await page.select('#passes', '1');
  assert.equal(await source(), credit);
  await page.click('#delete');
  assert.equal(await source(), false);
  await page.click('#undo');
  assert.equal(await source(), credit);
  const shared = await page.evaluate(async () => {
    const ui = await import(document.querySelector('script[src*="script.js"]').src);
    const { pack } = await import('./take.js');
    const reading = await ui.ask({ kind: 'realize', config: ui.configuration({ seed: 71102 }) }, { first: true });
    if (reading.error) throw new Error(reading.error);
    const params = new URLSearchParams(location.hash.slice(1));
    params.set('p', pack({ ...reading, rounds: 1 }));
    return params.toString();
  });
  await page.click('#clear');
  assert.equal(await source(), false);
  await page.evaluate(hash => { location.hash = hash; }, shared);
  await page.waitForSelector('#take[data-state="sent"]');
  assert.equal(await source(), credit);
  await page.focus('#preset');
  await page.keyboard.press('Tab');
  assert.equal(await page.evaluate(() => document.activeElement.id), 'preset-source');

  const widths = [320, 350, 390, 460, 461, 760, 761, 861, 999, 1000, 1279, 1280, 1380, 1440, 1512, 1760];
  for (const width of widths) {
    await page.setViewport({ width, height: 900 });
    const fits = await page.evaluate(() => {
      const a = document.querySelector('#preset-source');
      const { x, y, width, height } = a.getBoundingClientRect();
      return width >= 24 && height >= 24 && document.documentElement.scrollWidth <= innerWidth &&
        document.elementFromPoint(x + width / 2, y + height / 2) === a &&
        ['#preset', '#instrument'].every(id => document.querySelector(id).getBoundingClientRect().right <= innerWidth);
    });
    assert.ok(fits, 'Source or preset menu clipped at ' + width + 'px');
  }
  assert.deepEqual(errors, []);
  console.log({ route, sources: total, widths: widths.length, editUndo: true, restoredWorkerTake: true });
} finally {
  await browser.close();
}
