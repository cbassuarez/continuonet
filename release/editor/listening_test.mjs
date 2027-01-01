// Run on the local release/preview.py URL. The preview keeps generated links on loopback.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {setTimeout as wait} from 'node:timers/promises';

const base = process.argv[2];
assert.match(base, /^http:\/\/127\.0\.0\.1:\d+\/labs\/continuonet\/$/);
const site = process.env.CONTINUONET_SITE || fileURLToPath(new URL('../../../cbassuarez.github.io/', import.meta.url));
const puppeteer = createRequire(resolve(site, 'package.json'))('puppeteer-core');
const browser = await puppeteer.launch({headless:true, pipe:true, executablePath:process.env.CHROME_PATH ||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', args:['--mute-audio','--disable-background-networking']});
try {
  const page = await browser.newPage(), errors = [];
  page.on('pageerror', err => errors.push(err.message));
  page.on('request', req => {
    if (/^https?:/.test(req.url()) && new URL(req.url()).origin !== new URL(base).origin) errors.push(req.url());
  });
  page.setDefaultTimeout(60000);
  const phone = (width,height) => page.setViewport({width,height,isMobile:true,hasTouch:true});
  const state = () => page.evaluate(async () => {
    const {piece} = await import(document.querySelector('script[src*="script.js"]').src);
    return JSON.stringify([piece,location.hash,document.querySelector('#undo').disabled]);
  });
  const ready = () => page.waitForSelector('html:not(.loading) body:not([aria-busy]) #play:enabled');
  // The editor shade and its underline are separate SVG rects. Check both
  // when the playhead is over another note, as well as after returning to edit.
  const highlights = async (active, requireSound = false) => {
    const ink = await page.evaluate(() => {
      const visible = node => node.getClientRects().length > 0;
      const selection = [...document.querySelectorAll('#staff [data-selected], #staff [data-selected] + rect')];
      return {marks:selection.length, selected:selection.filter(visible).length,
        sounding:[...document.querySelectorAll('#staff [data-sounding]')].filter(visible).length};
    });
    assert.equal(ink.selected, active ? 0 : 2, JSON.stringify(ink));
    if (requireSound) {
      assert.equal(ink.marks, 2, 'playhead should be on a different note');
      assert.equal(ink.sounding, 1, JSON.stringify(ink));
    } else if (!active) assert.equal(ink.sounding, 0);
  };
  const moved = async () => {
    await page.waitForSelector('#staff [data-sounding]:not([data-sounding="0"])');
    await highlights(true, true);
  };
  const playing = async () => {
    await page.waitForSelector('.listening #play[data-on=true]');
    await page.waitForSelector('#keys-struck > *');
    await wait(300);
  };
  const check = async () => {
    const result = await page.evaluate(() => {
      const el = id => document.querySelector(id);
      const shown = id => el(id).getClientRects().length > 0;
      return {hidden:['#note','#choose','#back','#setting','footer'].every(id => !shown(id)),
        listening:document.body.classList.contains('listening'), blocked:getComputedStyle(el('#staff')).pointerEvents === 'none',
        width:document.body.scrollWidth <= innerWidth, stop:shown('#stop') && !el('#stop').disabled,
        height:el('#scroll').clientHeight, top:el('#scroll').scrollTop,
        room:el('#scroll').scrollHeight - el('#scroll').clientHeight};
    });
    for (const key of ['hidden','listening','blocked','width','stop']) assert.ok(result[key], JSON.stringify(result));
    return result;
  };
  const swipe = async () => {
    const box = await page.$eval('#scroll', e => e.getBoundingClientRect().toJSON());
    const x = Math.round(box.left + box.width * .55), y = Math.round(box.top + box.height * .78);
    await page.touchscreen.touchStart(x,y);
    for (let i=1; i<=12; i++) await page.touchscreen.touchMove(x,Math.round(y-i*box.height/22));
    await wait(90);
    await page.touchscreen.touchEnd();
    await wait(280);
  };
  const protect = async () => {
    await moved();
    const original = await state(), first = await check();
    assert.ok(first.room > 50, JSON.stringify(first));
    await page.tap('#staff [data-note="1"]');
    await swipe();
    const away = await check();
    assert.ok(away.top > 40, JSON.stringify(away));
    await wait(550);
    assert.ok((await check()).top > 40);
    await page.tap('#play');
    await page.waitForSelector('.listening #play[data-on=false]');
    await highlights(true, true);
    await page.keyboard.press('KeyA');
    await page.keyboard.press('Backspace');
    await page.keyboard.press('Digit6');
    await page.keyboard.down('Meta');
    await page.keyboard.press('KeyZ');
    await page.keyboard.up('Meta');
    await swipe();
    assert.equal(await state(), original);
    await page.tap('#follow');
    await page.waitForFunction(() => {
      const a = document.querySelector('[data-sounding]').getBoundingClientRect();
      const b = document.querySelector('#scroll').getBoundingClientRect();
      return a.top >= b.top - 2 && a.bottom <= b.bottom + 2;
    }, {timeout:3000});
    assert.equal((await check()).listening,true);
    await page.tap('#play');
    await playing();
    assert.equal(await state(), original);
    console.log('Scroll, pause, follow and resume without edits', first.height, away.top);
  };
  const stop = async () => {
    await page.tap('#stop');
    await page.waitForSelector('body:not(.listening) #note:not([inert])',{visible:true});
    await wait(250);
    await highlights(false);
    assert.equal(await page.$eval('#staff', e => e.getAttribute('role')), 'application');
  };
  await phone(320,568);
  const bass = Array(8).fill('C3*1 F3*1 G3*1 C3*1').join(' | ');
  await page.goto(base+'#k=C&m=4%2F4&n=1&b='+encodeURIComponent(bass)+'&i=harpsichord&e=1&q=145');
  await ready();
  assert.ok(await page.evaluate(() => !!document.querySelector('a[href*="model-card.txt"]')), 'Use preview.py');
  await highlights(false);
  const editing = await page.$eval('#scroll', e => e.clientHeight);
  await page.tap('#play');
  await playing();
  assert.ok((await check()).height > editing);
  await protect();
  // Natural completion restores the composer and produces a real saved take.
  await page.waitForSelector('body:not(.listening) #share',{visible:true});
  await highlights(false);
  await page.tap('#share');
  await page.waitForSelector('#copy:enabled');
  const link = await page.$eval('#link', e => e.value);
  assert.ok(link.startsWith(base+'#') && link.includes('&p='));
  await page.goto('about:blank');
  await page.goto(link);
  await ready();
  await page.waitForSelector('#take[data-state=sent]');
  await page.emulateMediaFeatures([{name:'prefers-reduced-motion',value:'reduce'}]);
  await page.tap('#play');
  await playing();
  await protect();
  for (const [width,height] of [[844,390],[390,844],[375,667],[320,568]]) {
    await phone(width,height); await wait(180); await check();
  }
  await stop();
  await page.tap('#again');
  await playing();
  await stop();
  // The user can cancel an open loop even during preparation.
  await page.select('#passes','0');
  await page.tap('#play');
  await page.waitForSelector('.listening #last:not([hidden])');
  await highlights(true);
  await check();
  await stop();
  const beforeEdit = await state();
  await page.tap('#more');
  assert.notEqual(await state(),beforeEdit);
  await page.setViewport({width:1380,height:880,isMobile:false,hasTouch:false});
  await page.goto('about:blank');
  await page.goto(link);
  await ready();
  await highlights(false);
  await page.click('#play');
  await highlights(true);
  await page.waitForSelector('#play[data-on=true]');
  await moved();
  await page.click('#play');
  await page.waitForSelector('#play[data-on=false]');
  await highlights(true, true);
  assert.ok(await page.$('body:not(.listening) #note:not([inert])'));
  assert.equal(await page.$eval('#staff', e => e.getAttribute('role')),'application');
  await page.click('#stop');
  await highlights(false);
  assert.deepEqual(errors,[]);
  console.log('Fresh, received, replay, cancel, end, edit, reduced motion, rotation and desktop passed');
} finally {
  await browser.close();
}
