// Run with the project's Python 3.14 environment. Never write test labels
// to an existing server, even when a real listener has another tab open.
import assert from 'node:assert/strict';
import {spawn, execFileSync} from 'node:child_process';
import {createRequire} from 'node:module';
import {mkdtemp, readdir, writeFile, readFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createInterface} from 'node:readline';
import {setTimeout as wait} from 'node:timers/promises';

const root = fileURLToPath(new URL('../../', import.meta.url));
const site = process.env.CONTINUONET_SITE || resolve(root, '../cbassuarez.github.io');
const puppeteer = createRequire(resolve(site, 'package.json'))('puppeteer-core');
const python = resolve(root, '.venv/bin/python');
const args = process.argv.slice(2);
if (!args.includes('--player') || args.some(arg => arg.startsWith('--data') || arg.startsWith('--port')))
  throw new Error('Pass --player DIRECTORY [--site SITE]');
const dir = await mkdtemp(resolve(tmpdir(), 'continuonet-check-'));
const server = spawn(python, ['-IB', 'dev/training/launch.py', ...args, '--data', dir, '--port', '0'],
  {cwd: root, stdio: ['ignore','pipe','inherit']});
let browser;
try {
  const {value} = await createInterface({input:server.stdout})[Symbol.asyncIterator]().next();
  const url = value?.split(' ')[0];
  const sessions = await readdir(resolve(dir,'adapters'));
  assert.equal(sessions.length,1);
  const adapter = resolve(dir,'adapters',sessions[0]);
  const prep = (...args) => execFileSync(python,['-IB','dev/training/prepare.py',...args,'--adapter',adapter],{cwd:root,encoding:'utf8'}).trim();
  const catalog = resolve(dir,'catalog.json'), plan = resolve(dir,'plan.json');
  await writeFile(catalog,JSON.stringify([
    {work:'test',split:'development',basses:['C3*4 | F3*4 | G3*4 | C3*4']},
    {work:'second',split:'holdout',basses:['G2*2 A2*2 B2*2 C3*2']}
  ]));
  const frozen = prep('plan','--catalog',catalog,'--out',plan);
  assert.match(url ?? '', /^http:\/\/127\.0\.0\.1:\d+\/labs\/continuonet\/$/);
  browser = await puppeteer.launch({executablePath:process.env.CHROME_PATH ||
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless:true,
    args:['--mute-audio','--disable-background-networking']});
  const page = await browser.newPage(), errors = [];
  await page.setViewport({width:1420,height:910});
  page.on('pageerror', e => errors.push(e.message));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('request', request => {
    if (!request.url().startsWith(new URL(url).origin + '/') && /^https?:/.test(request.url()))
      errors.push('External request ' + request.url());
  });
  const ready = 'html:not(.loading) body:not([aria-busy]) #training';
  const hit = id => page.locator('[data-target="' + id + '"] rect').setTimeout(4000).click();
  const saved = () => page.waitForFunction(() => document.querySelector('#training-tools span').textContent === 'Saved locally');
  const latest = () => page.evaluate(async () => {
    const {runs} = await (await fetch('/api/training/runs')).json();
    return (await fetch('/api/training/runs/' + runs[0].runId)).json();
  });
  const stopped = () => page.waitForSelector('#play[data-on=false]');
  async function capture(name) {
    if (process.env.TRAINING_CAPTURE)
      await page.screenshot({path:resolve(process.env.TRAINING_CAPTURE,name+'.png'),fullPage:true});
  }
  const score = 'k=C&m=4%2F4&n=2&s=71102&b=C3*4+%7C+F3*4+%7C+G3*4+%7C+C3*4&i=harpsichord&r=mixed&e=1&q=180&t=auto&c=key';
  await page.goto(url + '#' + score);
  await page.waitForSelector(ready);
  await page.click('#play');
  await page.waitForSelector('#training-score [data-target="r1-m1"]');
  await hit('r1-m1');
  await hit('r1-m1-r1-m2');
  await hit('r1-m1-r1-m2');
  await page.type('#tr-note','Beat 4, no trill');
  await page.keyboard.press('Enter');
  await saved();
  await capture('marks');
  const first = await latest();
  assert.equal(first.marks['r1-m1'].rating,'good');
  assert.deepEqual(first.marks['r1-m1-r1-m2'], {rating:'bad',note:'Beat 4, no trill'});
  assert(first.run.segments[0].input.seed && first.run.segments[0].sha256);
  await page.click('#tr-live');
  await page.waitForSelector('[data-target="r2-m1"]');
  // Half-faded staff during a repeat. Rate the old column and its
  // outgoing barline before the ink reaches them, then the new one.
  assert(await page.$('#keys-struck g[opacity]'));
  await hit('r1-m4');
  assert.equal(await page.$eval('#tr-round', e=>e.value),'1');
  await hit('r1-m3-r1-m4');
  await saved();
  const overlap = await latest();
  assert.equal(overlap.marks['r1-m4'].rating,'good');
  assert.equal(overlap.marks['r1-m3-r1-m4'].rating,'good');
  assert(!overlap.marks['r2-m4'] && !overlap.marks['r2-m3-r2-m4']);
  await capture('overlap');
  await hit('r2-m1');
  await hit('r2-m1');
  await page.waitForSelector('[data-target="r2-m4"]');
  await hit('r2-m4');
  await hit('r2-m4');
  await hit('r2-ending');
  await stopped();
  await saved();
  const end = await latest();
  assert.equal(end.marks['r2-m1'].rating,'bad');
  assert.equal(end.marks['r1-m4'].rating,'good');
  assert.equal(end.marks['r2-m4'].rating,'bad');
  assert.equal(end.marks['r2-ending'].rating,'good');
  assert(end.run.completed);
  await page.reload();
  await page.waitForSelector(ready + ' option:nth-child(2)');
  await page.select('#training-tools select',end.runId);
  await page.waitForSelector('#training-score [data-grade=good]');
  await page.select('#tr-round','1');
  await page.waitForSelector('[data-target="r1-m4"][data-grade=good]');
  await page.select('#tr-round','2');
  await page.waitForSelector('[data-target="r2-m4"][data-grade=bad]');
  await page.click('#training-tools button');
  await page.waitForSelector('#play[data-on=true]');
  await wait(400);
  await page.click('#play');
  await stopped();
  await hit('r1-m1');
  await hit('r1-m1');
  await page.click('#stop');
  await saved();
  const replay = await latest();
  assert.equal(replay.runId, end.runId);
  assert(!replay.marks['r1-m1']);
  assert.deepEqual(replay.run.notes, end.run.notes);
  await page.setViewport({width:390,height:844});
  await wait(300);
  await capture('mobile');
  assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  await page.setViewport({width:1260,height:820});
  await page.goto(url + '#' + score.replace('n=2','n=0'));
  await page.waitForFunction(() => !document.body.classList.contains('training-open'));
  await page.click('#play');
  await page.waitForSelector('[data-target="r1-m1"]');
  await page.keyboard.press('y');
  await page.waitForSelector('[data-kind=transition][data-target="r1-m4-r2-m1"]');
  await hit('r1-m4-r2-m1');
  await page.click('#last');
  await page.waitForSelector('[data-kind=ending]');
  await hit(await page.$eval('[data-kind=ending]', e => e.dataset.target));
  await stopped();
  await saved();
  const stream = await latest();
  assert.notEqual(stream.runId, end.runId);
  assert(stream.run.completed && stream.run.segments.length >= 2);
  assert.equal(stream.marks['r1-m4-r2-m1'].rating,'good');
  assert.equal(stream.marks['r1-m1'].rating,'good');
  assert.deepEqual(errors,[]);
  const cmd = ['-IB','dev/training/store.py','export','--directory',dir];
  console.log(execFileSync(python, cmd, {cwd:root,encoding:'utf8'}).trim());
  const verify = ['-IB','dev/training/verify.py','--directory',dir,
    '--adapter',resolve(dir,'adapters',stream.run.session),'--player',args[args.indexOf('--player')+1]];
  const proof = JSON.parse(execFileSync(python,verify,{cwd:root,encoding:'utf8'}));
  assert.equal(proof.runs,2);
  assert.equal(proof.eligible,9);
  assert.deepEqual(proof.scopes,{measure:4,transition:3,ending:2});
  const out = resolve(dir,'review');
  const receipt = JSON.parse(prep('prepare','--plan',plan,'--digest',frozen,'--directory',dir,'--out',out,
    '--player',args[args.indexOf('--player')+1]));
  assert.equal(receipt.eligible,proof.eligible);
  assert.equal(receipt.kept + receipt.overlappingOrRepeated,proof.eligible);
  assert(receipt.kept > 0 && receipt.overlappingOrRepeated >= 2);
  assert.equal(await readFile(resolve(out,'holdout.jsonl'),'utf8'),'');
  const context = (await readFile(resolve(out,'review','overlaps.jsonl'),'utf8')).trim();
  const groups = context.split('\n').map(line=>JSON.parse(line));
  const members = groups.flatMap(group=>group.judgments);
  assert.ok(groups.every(group=>group.fit===false));
  assert.equal(receipt.reviewGroups,groups.length);
  assert.equal(receipt.reviewJudgments,members.length);
  assert.equal(members.length,receipt.overlappingOrRepeated);
  assert.ok(!context.includes('Beat 4, no trill'));
  assert.ok(groups.some(g=>g.judgments.some(r=>r.runId===end.runId && r.target.id==='r2-m4' && r.rating==='bad') &&
                            g.judgments.some(r=>r.runId===end.runId && r.target.id==='r2-ending' && r.rating==='good')));
  assert.ok(!members.some(r=>r.runId===end.runId && r.target.id==='r1-m1'));
  console.log('Verified scope preparation',receipt.kept,receipt.overlappingOrRepeated);
  console.log('Passed vote correction, note, repeated measures, replay, mobile, stream, ending',
              end.checkpoint, end.run.notes.length, stream.run.segments.length);
} finally {
  await browser?.close();
  server.kill();
  await rm(dir, {recursive:true,force:true});
}
