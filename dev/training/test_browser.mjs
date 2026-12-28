// Isolated Play and replay. Every test owns a temporary database and loopback port.
import assert from 'node:assert/strict';
import {spawn,execFileSync} from 'node:child_process';
import {createRequire} from 'node:module';
import {mkdtemp, readdir, writeFile, readFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createInterface} from 'node:readline';
import {once} from 'node:events';
import {setTimeout as wait} from 'node:timers/promises';
const root = fileURLToPath(new URL('../../',import.meta.url));
const site = process.env.CONTINUONET_SITE || resolve(root,'../cbassuarez.github.io');
const puppeteer = createRequire(resolve(site,'package.json'))('puppeteer-core');
const python = resolve(root,'.venv/bin/python');
const args = process.argv.slice(2);
if (!args.includes('--player') || args.some(x=>x.startsWith('--data')||x.startsWith('--port')))
  throw new Error('Pass --player DIRECTORY [--site SITE]');
const dir = await mkdtemp(resolve(tmpdir(),'continuonet-lasso-'));
const script = name=>['-IB','dev/training/'+name+'.py'];
const server = spawn(python,[...script('launch'),...args,'--data',dir,'--port','0'],
  {cwd:root,stdio:['ignore','pipe','inherit']});
let browser,page;
try{
  const lines=createInterface({input:server.stdout});
  const [value]=await once(lines,'line');
  lines.close();server.stdout.resume();
  const url=value?.split(' ')[0];
  assert.match(url ?? '', /^http:\/\/127\.0\.0\.1:\d+\/labs\/continuonet\/$/);
  const [session]=await readdir(resolve(dir,'adapters'));
  const adapter=resolve(dir,'adapters',session);
  const prepare=(...a)=>execFileSync(python,[...script('prepare'),...a,'--adapter',adapter],{cwd:root,encoding:'utf8'}).trim();
  const catalog=resolve(dir,'catalog.json'),plan=resolve(dir,'plan.json');
  await writeFile(catalog,JSON.stringify([
    {work:'test',split:'development',basses:['C3*4 | F3*4 | G3*4 | C3*4']},
    {work:'second',split:'holdout',basses:['G2*2 A2*2 B2*2 C3*2']}
  ]));
  const digest=prepare('plan','--lasso','--catalog',catalog,'--out',plan);
  browser=await puppeteer.launch({executablePath:process.env.CHROME_PATH ||
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    headless:true,pipe:true,args:['--mute-audio','--disable-background-networking','--disable-extensions',
    '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1']});
  page=await browser.newPage();
  const errors=[];
  await page.setViewport({width:1420,height:910,hasTouch:true});
  page.on('pageerror',e=>{errors.push(e.message);console.error(e.message)});
  page.on('request',r=>{
    if(!r.url().startsWith(new URL(url).origin+'/')&&/^https?:/.test(r.url()))errors.push('off site');
  });
  const capture=async name=>{
    if(process.env.TRAINING_CAPTURE)await page.screenshot({path:resolve(process.env.TRAINING_CAPTURE,name+'.png'),fullPage:true});
  };
  const score='k=C&m=4%2F4&n=2&s=71102&b=C3*4+%7C+F3*4+%7C+G3*4+%7C+C3*4&i=harpsichord&r=mixed&e=1&q=180&t=auto&c=key';
  const ready='html:not(.loading) body:not([aria-busy]) #training';
  const saved=()=>page.waitForFunction(()=>document.querySelector('#training-tools [role=status]').textContent==='Saved locally',{timeout:7000});
  const latest=()=>page.evaluate(async()=>{
    const {runs} = await (await fetch('/api/training/runs')).json();
    return runs.length? (await fetch('/api/training/runs/'+runs[0].runId)).json():null;
  });
  const heads=()=>page.evaluate(()=>[...document.querySelectorAll('#scroll [data-note-index][data-round]')].map(n=>{
    const r=n.getBoundingClientRect();
    return {i:+n.dataset.noteIndex,round:+n.dataset.round,part:n.dataset.part,
            x:r.left+r.width/2,y:r.top+r.height/2,w:r.width,h:r.height};
  }));
  async function path(points,release=true){
    const [[x,y],...tail]=points;
    await page.mouse.move(x,y);await page.mouse.down();
    for(const [u,v] of tail)await page.mouse.move(u,v,{steps:2});
    if(release)await page.mouse.up();
  }
  const box=({x,y},r=3)=>[[x-r,y-r],[x+r,y-r],[x+r,y+r],[x-r,y+r],[x-r,y-r]];
  const drawn=()=>page.$$eval('#training-score [data-selected=true]',els=>[...new Set(els.map(n=>+n.dataset.contact))].sort((a,b)=>a-b));
  const waitInk=(part,n)=>page.waitForSelector('[data-part="'+part+'"][data-note-index][data-round="'+n+'"]',{timeout:35000});
  const waitColumn=(c,n)=>page.waitForSelector('[data-bass-column="'+c+'"][data-note-index][data-round="'+n+'"]',{timeout:35000});
  const stop=()=>page.waitForSelector('#play[data-on=false]',{timeout:40000});
  const chosen=async()=>page.$eval('#tr-target',s=>s.value);
  const targetBy=(row,id)=>row.run.targets.find(t=>t.id===id);
  const expected=new Map();
  const remember=(row,id,indices,grade,scope)=>{
    const t=targetBy(row,id);
    assert.ok(t && t.kind==='lasso');
    assert.deepEqual(t.noteIndices,indices);
    assert.equal(row.marks[id].rating,grade);
    assert.equal(t.scope,scope);
    expected.set(id,{indices,grade,scope,notes:indices.map(i=>row.run.notes[i])});
  };
  // First group spans upper notes over two basses. Their simultaneous keys
  // on the lower staff must stay outside the selection.
  await page.goto(url+'#'+score);
  await page.waitForSelector(ready);
  await page.click('#play');
  await waitInk('upper',1); await waitColumn(2,1); await wait(100);
  await capture('initial');
  await page.keyboard.press('y');
  assert.equal(await latest(),null);
  let visible=await heads();
  const bass=visible.filter(n=>n.part==='bass');
  const [a,b,c]=bass;
  const low=Math.min(a.y,b.y,c.y)-23;
  const top=Math.min(...visible.map(h=>h.y))-12;
  const left=a.x-15, right=c.x-31;
  const firstIndices=visible.filter(n=>n.x>left && n.x<right && n.y<low && n.y>top).map(n=>n.i).sort((a,b)=>a-b);
  assert.ok(firstIndices.length>=2 && !firstIndices.includes(a.i) && !firstIndices.includes(b.i));
  await path([[left,low],[left,top],[right,top],[right,low],[left,low]],false);
  await capture('loop');
  await page.mouse.up();
  assert.deepEqual(await drawn(),firstIndices);
  await page.focus('#tr-scope');await page.select('#tr-scope','transition');
  await page.keyboard.press('n'); await saved();
  const group=await chosen();
  await page.click('#tr-note');await page.type('#tr-note','Beat 4, no trill');await page.keyboard.press('Enter');await saved();
  const one=await latest();
  remember(one,group,firstIndices,'bad','transition');
  assert.equal(one.marks[group].note,'Beat 4, no trill');
  await capture('picked');
  // During playback, even repeated Undo must never fall through to score history.
  const scoreURL=page.url();
  const undo=async mod=>{
    await page.keyboard.down(mod);await page.keyboard.press('z');await page.keyboard.up(mod);
  };
  await undo('Meta');await undo('Control');
  assert.equal(await chosen(),'');
  assert.deepEqual(await drawn(),[]);
  assert.equal(page.url(),scoreURL);
  assert.equal(await page.$eval('#play',p=>p.dataset.on),'true');
  assert.deepEqual((await latest()).marks,one.marks);
  // Old and new rounds share a staff. Grab the old final bass, keep drawing
  // until the player replaces that very column, then release and rate it.
  await waitColumn(0,2);await wait(90);
  visible=await heads();
  const faded=visible.findLast(n=>n.part==='bass' && n.round===1);
  assert.ok(faded);
  await path(box(faded,2),false);
  await waitColumn(3,2);
  await page.mouse.up(); await page.keyboard.press('y');await saved();
  const previous=await chosen();
  const mixed=await latest();
  remember(mixed,previous,[faded.i],'good','notes');
  assert.equal(targetBy(mixed,previous).round,1);
  assert.equal(await page.$eval('#tr-round',s=>s.value),'1');
  assert.deepEqual(await drawn(),[]);
  await stop();await saved();
  const now=(await heads()).find(n=>n.part==='bass' && Math.abs(n.x-faded.x)<1);
  assert.ok(now && now.round===2 && now.i!==faded.i);
  await path(box(now,2));await page.select('#tr-scope','ending');
  await page.click('button[data-grade=good]');await saved();
  const ending=await chosen();
  remember(await latest(),ending,[now.i],'good','ending');
  await page.click('button[data-grade=bad]');await saved();
  const completed=await latest();
  assert.ok(completed.run.completed);
  remember(completed,ending,[now.i],'bad','ending');
  // Selection alone, empty loops and cancelled gestures supply no feedback.
  await path(box({x:left,y:low+1},1));
  assert.deepEqual(await drawn(),[]);
  await page.keyboard.press('n');
  assert.equal((await latest()).revision,completed.revision);
  await path(box(now,2),false);await undo('Control');await page.mouse.up();
  assert.deepEqual(await drawn(),[]);
  assert.equal(await page.evaluate(()=>document.body.classList.contains('tr-drawing')),false);
  await path(box(now,2));await page.click('#tr-undo');
  assert.deepEqual(await drawn(),[]);
  assert.equal(await chosen(),'');
  assert.equal((await latest()).revision,completed.revision);
  await path(box(now,2),false);await page.keyboard.press('Escape');await page.mouse.up();
  assert.deepEqual(await drawn(),[]);
  await page.reload();await page.waitForSelector(ready);
  await page.waitForFunction(()=>document.querySelector('#training-tools select').options.length===2);
  await page.select('#training-tools select',completed.runId);
  await page.waitForSelector('#tr-target option:nth-child(4)');
  await page.select('#tr-target',group);
  await waitInk('upper',1);await wait(250);
  assert.deepEqual(await drawn(),firstIndices);
  assert.equal(await page.$eval('#tr-note',e=>e.value),'Beat 4, no trill');
  const restoredURL=page.url();
  await page.click('#tr-note');
  await page.$eval('#tr-note',e=>e.setSelectionRange(e.value.length,e.value.length));
  await page.keyboard.type('!');
  assert.equal(await page.$eval('#tr-note',e=>e.value),'Beat 4, no trill!');
  // Headless Chrome receives editing commands directly from its host.
  await page.keyboard.down('Meta');
  await page.keyboard.press('z',{commands:['Undo']});
  await page.keyboard.up('Meta');
  await saved();
  assert.equal(await page.$eval('#tr-note',e=>e.value),'Beat 4, no trill');
  assert.equal(await chosen(),group);
  await page.click('#tr-undo');
  assert.equal(await chosen(),'');
  assert.equal(page.url(),restoredURL);
  assert.deepEqual((await latest()).marks,completed.marks);
  await page.select('#tr-target',group);
  const afterTextUndo=(await latest()).revision;
  console.log('Undo keeps playback, selection history, saved ratings and native text undo separate');
  await page.setViewport({width:390,height:844,hasTouch:true});await wait(460);await capture('mobile');
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  assert.deepEqual(await drawn(),firstIndices);
  // An actual touch sequence on the wrapped staff. Stop before grading,
  // so no additional target or change to the existing votes should persist.
  const phoneBass=(await heads()).find(n=>n.part==='bass');
  const loop=box(phoneBass,5);
  await page.touchscreen.touchStart(...loop.shift());
  for(const p of loop)await page.touchscreen.touchMove(...p);
  await page.touchscreen.touchEnd();
  assert.deepEqual(await drawn(),[phoneBass.i]);
  assert.equal((await latest()).revision,afterTextUndo);
  await page.setViewport({width:1420,height:910,hasTouch:true});await wait(320);
  await page.click('#training-tools button');
  await page.waitForSelector('#play[data-on=true]');
  await waitInk('upper',1);await waitColumn(1,1);await wait(200);await page.click('#stop');await stop();await saved();
  const replay=await latest();
  assert.equal(replay.runId,completed.runId);assert.deepEqual(replay.run.notes,completed.run.notes);
  // A stopped review has its own cursor, independent of the furthest heard release.
  const cursor=replay.run.playhead;
  assert.ok(cursor>0 && cursor<replay.run.heardUntil);
  await page.reload(); await page.waitForSelector(ready);
  await page.waitForFunction(()=>document.querySelector('#training-tools select').options.length===2);
  await page.select('#training-tools select',completed.runId);
  await page.waitForSelector('#tr-position:not([hidden])');
  assert.equal(await page.$eval('#play',e=>e.textContent.trim()),'Resume');
  const inkAtStop=(await heads()).map(h=>h.i);
  assert.ok(inkAtStop.length>1);
  await page.click('#play');
  await page.waitForSelector('#play[data-on=true]');
  await waitColumn(2,1);
  const afterResume=(await heads()).map(h=>h.i);
  assert.ok(inkAtStop.every(i=>afterResume.includes(i)));
  await page.click('#stop'); await stop(); await saved();
  const resumed=await latest();
  assert.equal(resumed.runId,replay.runId);
  assert.deepEqual(resumed.marks,replay.marks);
  assert.deepEqual(resumed.run.notes,replay.run.notes);
  assert.ok(resumed.run.playhead>cursor && resumed.run.heardUntil===replay.run.heardUntil);
  console.log('Stopped, reopened and resumed with the same keyboard contacts and ratings');
  await page.select('#tr-target',ending);
  await page.click('button[data-grade=""]');await saved();
  assert.ok(!(await latest()).marks[ending]);expected.delete(ending);
  console.log('Closed take, old ink, comment, replay, phone and clear verified');
  await page.goto(url+'#'+score.replace('n=2','n=0'));await page.waitForSelector(ready);
  await page.waitForFunction(()=>!document.body.classList.contains('training-open'));
  await page.click('#play');await waitInk('upper',1);await waitColumn(1,1);
  const v=(await heads()).filter(n=>n.part==='upper')[0];
  await path(box(v)); await page.select('#tr-scope','measure');await page.keyboard.press('y');await saved();
  const measure=await chosen();
  remember(await latest(),measure,[v.i],'good','measure');
  await waitColumn(0,2);
  // Two islands of ink, separated by two intentionally excluded basses.
  const basses=(await heads()).filter(n=>n.part==='bass');
  const fresh=basses[0], old=basses.at(-1);
  assert.equal(fresh.round,2);assert.equal(old.round,1);
  const y=Math.max(fresh.y,old.y)+22;
  await path([[fresh.x-2,fresh.y-2],[fresh.x+2,fresh.y-2],[fresh.x+2,y],
    [old.x-2,y],[old.x-2,old.y-2],[old.x+2,old.y-2],[old.x+2,y+10],[fresh.x-2,y+10]]);
  const pair=[old.i,fresh.i];
  assert.deepEqual(await drawn(),pair);
  assert.equal(await page.$eval('#tr-scope',e=>e.disabled && e.value),'transition');
  await page.keyboard.press('n');await saved();
  const join=await chosen();
  remember(await latest(),join,pair,'bad','transition');
  await page.click('#last');
  await stop();await saved();
  const live=await latest();
  assert.ok(live.run.completed && live.run.segments.length>=2);
  remember(live,measure,[v.i],'good','measure');
  assert.notEqual(live.runId,completed.runId);
  const last=(await heads()).findLast(n=>n.part==='bass');
  await path(box(last,2)); await page.select('#tr-scope','ending');await page.keyboard.press('n');await saved();
  const tail=await chosen();
  remember(await latest(),tail,[last.i],'bad','ending');
  await page.select('#tr-target',join);await wait(120);
  assert.deepEqual(await drawn(),[old.i]);
  await page.select('#tr-round','2');await wait(120);
  assert.deepEqual(await drawn(),[fresh.i]);
  assert.equal(await chosen(),join);
  assert.deepEqual(errors,[]);
  const invoke=(name,...opts)=>execFileSync(python,[...script(name),...opts,'--directory',dir],{cwd:root,encoding:'utf8'});
  invoke('store','export');
  const player=args[args.indexOf('--player')+1];
  const check=JSON.parse(invoke('verify','--adapter',adapter,'--player',player));
  assert.deepEqual(check.scopes,{lasso:expected.size});
  const output=resolve(dir,'review');
  const receipt=JSON.parse(prepare('prepare','--plan',plan,'--digest',digest,'--directory',dir,
                                 '--out',output,'--player',player));
  assert.equal(check.runs,2);
  assert.equal(await readFile(resolve(output,'holdout.jsonl'),'utf8'),'');
  assert.equal(receipt.eligible,expected.size);assert.equal(receipt.kept,expected.size);
  const payload=await readFile(resolve(output,'development.jsonl'),'utf8');
  assert.ok(!payload.includes('Beat 4'));
  const items=payload.trim().split('\n').map(line=>JSON.parse(line));
  for(const r of items){
    const item=expected.get(r.target.id);
    assert.deepEqual(r.target.noteIndices,item.indices);
    assert.deepEqual(r.selectedNotes,item.notes);
    assert.equal(r.rating,item.grade);assert.equal(r.target.scope,item.scope);
    expected.delete(r.target.id);
  }
  assert.equal(expected.size,0);
  console.log('Export, exact schedule verification and lasso-only preparation passed',check);
} catch(error) {
  if(page) {
    console.error(await page.evaluate(()=>[document.querySelector('#training')?.innerText,document.querySelector('#status')?.value]).catch(()=>null));
    if(process.env.TRAINING_CAPTURE)await page.screenshot({path:resolve(process.env.TRAINING_CAPTURE,'error.png')}).catch(()=>{});
  }
  throw error;
} finally {
  try {
    await browser?.close();
  } finally {
    if(server.exitCode===null && server.signalCode===null){
      const finished=once(server,'exit');
      server.kill();
      await finished;
    }
    server.stdout.destroy();
    await rm(dir,{recursive:true,force:true});
  }
}
