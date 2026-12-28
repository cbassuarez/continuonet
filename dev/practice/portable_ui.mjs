// Isolated menu, source and repeat checks on one mounted keyboard catalogue.
// node dev/practice/portable_ui.mjs http://127.0.0.1:PORT/labs/continuonet/ [SESSION_PREFIX]
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {mkdir,readFile,writeFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';

const root=fileURLToPath(new URL('../../',import.meta.url));
const site=process.env.CONTINUONET_SITE||resolve(root,'../cbassuarez.github.io');
const pup=createRequire(resolve(site,'package.json'))('puppeteer-core');
const lab=new URL(process.argv[2]),pin=process.argv[3];
assert.equal(lab.protocol,'http:');
assert.equal(lab.hostname,'127.0.0.1');
assert.ok(lab.port && lab.pathname.endsWith('/') && !lab.username && !lab.password && !lab.hash);
if(pin) assert.match(pin,/^[a-f0-9]{12,64}$/);
const sha=x=>createHash('sha256').update(x).digest('hex');
const local=resolve(root,'local/instrument_practice/portable/ui');
const files=await Promise.all(['presets.js','pickup_dances.js','courante.js'].map(p=>readFile(new URL(p,import.meta.url),'utf8')));
const expected=files.join('\n');
const catalogue=(await import('data:text/javascript;base64,'+Buffer.from(expected).toString('base64'))).PRESETS;
const all=Object.values(catalogue).flat();
const names=all.map(p=>p.name);
assert.equal(new Set(names).size,39);
assert.equal(all.length,39);
const models=all.filter(p=>p.comparison).map(p=>p.name);
assert.equal(models.length,7);
const composed=catalogue['Airs and sonatas'].map(p=>p.name);
assert.deepEqual(composed,['Francesca Caccini, O chiome belle','Barbara Strozzi, Lagrime mie',
  'Isabella Leonarda, Sonata duodecima']);
const byName=new Map(all.map(p=>[p.name,p]));
const localGet=async path=>{
  const response=await fetch(new URL(path,lab),{redirect:'error'});
  assert.ok(response.ok,path);
  return Buffer.from(await response.arrayBuffer());
};
const report={url:lab.href,modules:{},models,composed,errors:[],blocked:[],failures:[],menus:[],widths:[],edits:[],accessibility:[]};
if(pin) {
  const meta=JSON.parse(await localGet('checkpoint.json'));
  assert.ok(meta.session.startsWith(pin),meta.session);
  report.session=meta.session;
  report.checkpoint=meta.checkpoint;
}
for(const name of ['presets.js','script.js','source.js','source.css','form.js','music.js','audio.js','take.js']){
  const data=await localGet(name);
  report.modules[name]=sha(data);
  if(name==='presets.js') assert.equal(sha(data),sha(expected),'Mounted catalogue differs from the portable input');
}
const id=lab.port+'-'+(report.session||report.modules['script.js']).slice(0,12);
const out=resolve(local,id+'-'+Date.now());
await mkdir(out,{recursive:true});
const check=(condition,detail)=>{if(!condition) report.failures.push(detail);};
const tests=await pup.launch({headless:true,pipe:true,
  executablePath:process.env.CHROME_PATH||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking','--disable-extensions',
    '--proxy-server=http://127.0.0.1:1','--proxy-bypass-list=127.0.0.1',
    '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1']});
try {
  const page=await tests.newPage();
  page.on('pageerror',e=>report.errors.push(String(e)));
  page.on('console', msg=>{if(['warning','error'].includes(msg.type())) console.log(msg.type(),msg.text().slice(0,140));});
  page.on('requestfailed',r=>console.log('failed',r.url().slice(0,130),r.failure()?.errorText));
  page.on('request',r=>{
    const u=new URL(r.url());
    if((u.origin===lab.origin || ['data:','blob:'].includes(u.protocol))&&['GET','HEAD'].includes(r.method()))
      return;
    report.blocked.push([r.method(),u.origin,u.pathname]);
    void page.close();
  });
  await page.setViewport({width:1440,height:900});
  await page.goto(lab.href,{waitUntil:'domcontentloaded',timeout:90000});
  console.log('navigated',lab.href);
  await page.waitForSelector('html:not(.loading) #preset',{timeout:30000}).catch(async e=>{
    report.last=await page.evaluate(()=>({title:document.title,status:document.querySelector('#status')?.value,modules:performance.getEntriesByType('resource').slice(-6).map(e=>e.name)}));
    console.log(report.last);
    throw e;
  });
  console.log('ready');
  const initial=await page.evaluate(async()=>{
    await document.fonts.ready;
    const ui=await import(document.querySelector('script[src*="script.js"]').src);
    const {PRESETS}=await import('./presets.js');
    const {phoneCredit}=await import('./source.js');
    const {write}=await import('./music.js');
    const {formOf}=await import('./form.js');
    const {open}=await import('./address.js');
    const {characterOf}=await import('./character.js');
    const piece=()=>ui.piece??open(new URLSearchParams(location.hash.slice(1)));
    const $=id=>document.getElementById(id);
    const menu=$('preset'),a=$('preset-source'),status=$('status');
    window.audit={
      credit(){
        return {name:menu.value,credit:status.value,creditHeight:status.clientHeight,needed:status.scrollHeight,
          creditWidth:status.clientWidth,neededWidth:status.scrollWidth,
          word:a.textContent,hidden:a.hidden,href:a.href,hrefSet:a.hasAttribute('href'),title:a.title,
          aria:a.getAttribute('aria-label'),description:a.getAttribute('aria-description'),
          target:a.target,secure:a.relList.contains('noopener')&&a.relList.contains('noreferrer')};
      },
      state(){
        const p=piece(),plan=formOf(p);
        const char=characterOf(p);
        const c=ui.configuration?.()??{florid:p.ornaments?char.florid:0,style:char.genre,form:plan};
        return {...this.credit(),
          key:p.key,meter:p.meter,passes:p.passes,seed:p.seed,instrument:p.instrument,
          old:p.old,ornaments:p.ornaments,florid:c.florid,style:c.style,school:c.school,
          instrumentField:$('instrument').value,oldField:$('old').value,amountField:$('florid').value,
          notes:p.notes.length,written:write(p),form:c.form||null,direct:plan||null};
      },
      pick(name){
        menu.value=name;
        menu.dispatchEvent(new Event('change',{bubbles:true}));
      },
      fit(){
        const rect=el=>{
          const {x,y,width,height}=el.getBoundingClientRect();
          return {x,y,width,height};
        };
        const link=rect(a),preset=rect(menu),instrument=rect($('instrument')),line=rect(status);
        const hit=(el,r)=>document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)===el;
        const visible=r=>r.x>=-.5 && r.x+r.width<=innerWidth+.5 && r.width>=24 && r.height>=24;
        const right=r=>r.x+r.width,bottom=r=>r.y+r.height;
        const order=(innerWidth<1000?right(link)<=preset.x+.5:
          innerWidth<1280?right(preset)<=link.x+.5&&right(link)<=instrument.x+.5:
          bottom(link)<=preset.y+.5&&link.x>=preset.x-.5&&link.x+link.width/2<=right(preset)+.5)&&
          (innerWidth<=760?bottom(preset)<=instrument.y+.5:right(preset)<=instrument.x+.5);
        const range=document.createRange();
        range.selectNodeContents(status);
        const text=[...range.getClientRects()].filter(r=>r.width>0);
        const readable=status.checkVisibility({opacityProperty:true,visibilityProperty:true})&&
          line.x>=-.5&&right(line)<=innerWidth+.5&&line.y>=-.5&&bottom(line)<=innerHeight+.5&&
          text.length>0&&text.every(r=>status.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)));
        return {link,preset,instrument,line,order,readable,doc:document.documentElement.scrollWidth,
          width:innerWidth,within:[link,preset,instrument].every(visible),
          unobscured:hit(a,link)&&hit(menu,preset)&&hit($('instrument'),instrument)};
      },
    };
    return {catalogue:PRESETS,short:Object.fromEntries(Object.values(PRESETS).flat().map(p=>[p.name,phoneCredit(p)])),
      groups:[...menu.querySelectorAll('optgroup')].map(g=>[g.label,[...g.children].map(o=>o.value)]),
      instruments:[...$('instrument').options].map(o=>o.value).sort(),
      options:[...menu.options].filter(o=>o.value&&!o.disabled&&!o.closest('optgroup')?.disabled).map(o=>o.value),
      blank:menu.value===''&&a.hidden&&!a.hasAttribute('href'),seed:piece().seed,inferenceExport:typeof ui.configuration==='function'};
  });
  assert.deepEqual(initial.catalogue,catalogue);
  assert.deepEqual(initial.groups,Object.entries(catalogue).map(([k,v])=>[k,v.map(p=>p.name)]));
  assert.deepEqual(initial.options,names);
  assert.deepEqual(initial.instruments,['harpsichord','organ']);
  assert.ok(initial.blank);
  report.inferenceExport=initial.inferenceExport; report.presets=initial.options.length;
  report.groups=initial.groups.map(([k,v])=>[k,v.length]);
  const state=()=>page.evaluate(()=>audit.state());
  function source(s,p){
    return s.name===p.name&&!s.hidden&&s.hrefSet&&s.href===new URL(p.sourceUrl).href&&s.href.startsWith('https:')&&
      s.word===(p.comparison?'Model':'Source')&&s.title===p.sourceLabel&&s.title.length>0&&
      s.aria?.includes(p.name)&&s.aria.includes(p.sourceLabel)&&s.target==='_blank'&&s.secure&&
      !!p.by&&s.description===p.by;
  }
  const plan=p=>p.form?{kind:p.form.kind,order:p.form.order,
    counts:p.form.order.map(k=>p.form.sections[k].replaceAll('|',' ').trim().split(/\s+/).length)}:null;
  function checkMenu(s,p,settings){
    const issue=why=>[p.name,settings,why];
    check(source(s,p),issue('missing or stale source metadata'));
    check(s.instrument===settings.instrument&&s.instrumentField===settings.instrument&&s.seed===initial.seed&&
      s.old===settings.old&&s.oldField===String(Number(settings.old))&&
      s.ornaments===settings.ornaments&&(settings.ornaments?s.florid>0:s.florid===0&&s.amountField==='0'),issue('settings'));
    check(s.key===p.k&&s.meter===p.m&&s.passes===(p.n??0)&&s.written.text===p.b&&
      (s.written.finish??'')===(p.f??'')&&s.style===p.g,issue('score or genre'));
    check(JSON.stringify(s.form)===JSON.stringify(plan(p))&&
      JSON.stringify(s.direct)===JSON.stringify(plan(p)),issue('inferred plan'));
  }
  // Check the browser's actual accessible description independently of the
  // attribute. The AX tree can collapse the nonbreaking spaces in a form.
  const cdp=await page.createCDPSession();
  const {root:doc}=await cdp.send('DOM.getDocument');
  const {nodeId}=await cdp.send('DOM.querySelector',{nodeId:doc.nodeId,selector:'#preset-source'});
  const spoken=s=>s?.replace(/\s+/gu,' ').trim();
  async function checkDescription(s,p){
    const {nodes:[link]}=await cdp.send('Accessibility.getPartialAXTree',{nodeId,fetchRelatives:false});
    const name=link?.name?.value,description=link?.description?.value;
    check(!link?.ignored&&link?.role?.value==='link'&&spoken(name)===spoken(s.aria)&&
      spoken(description)===spoken(p.by),['accessible source',p.name,name,description]);
    report.accessibility.push({preset:p.name,name,description,compact:s.credit!==p.by});
  }
  for(const settings of [
    {instrument:'organ',old:true,ornaments:true,width:1440},
    {instrument:'harpsichord',old:false,ornaments:false,width:350},
  ]) {
    await page.setViewport({width:settings.width,height:900});
    if(!settings.old) {
      await page.select('#instrument',settings.instrument);
      await page.select('#old','0');
      await page.select('#florid','0');
    }
    const rows=[];
    for(const p of all){
      const s=await page.evaluate(n=>{audit.pick(n);return audit.state();},p.name);
      if(!settings.old) await checkDescription(s,p);
      rows.push(s);
    }
    rows.forEach((s,i)=>checkMenu(s,all[i],settings));
    report.menus.push({settings,rows}); console.log(settings,rows.length,report.failures.slice(0,3));
  }
  await cdp.detach();
  await page.focus('#preset');
  await page.keyboard.press('Tab');
  report.tab=await page.evaluate(()=>document.activeElement.id);
  check(report.tab==='preset-source','Tab order');
  await page.keyboard.press('Tab');
  check(await page.evaluate(()=>document.activeElement.id)==='instrument','Tab to instrument');
  for(const [name,action,width] of [['Rondeau','delete',350],['Gavotta','figure',768],
      ['Loure','delete',1440],['Courante','figure',1440]]){
    await page.setViewport({width,height:900});
    await page.select('#preset',name);
    const p=all.find(p=>p.name===name);
    const before=await state();
    check(source(before,p)&&before.form,['before edit',name]);
    if(action==='figure'){
      await page.focus('#figure');
      await page.$eval('#figure',el=>el.select());
      await page.keyboard.type('6');
    } else await page.click('#delete');
    const changed=await state();
    check(changed.written.text!==before.written.text&&changed.notes===before.notes-(action==='delete'?1:0),['changed score',name]);
    check(!changed.name&&!changed.form&&!changed.direct&&changed.hidden&&!changed.hrefSet&&changed.credit!==before.credit&&
      !changed.title&&!changed.aria&&!changed.description,['stale source or form',name]);
    await page.click('#undo');
    const restored=await state();
    check(source(restored,p)&&restored.credit===before.credit&&restored.written.text===before.written.text&&
      JSON.stringify(restored.form)===JSON.stringify(before.form),['undo',name]);
    report.edits.push({name,action,width,before,changed,restored});
  }
  await page.select('#preset','Chromatic lament');
  const ground=all.find(p=>p.name==='Chromatic lament');
  await page.select('#preset','');
  check(source(await state(),ground),'blank menu entry');
  await page.select('#passes','1');
  check(source(await state(),ground),'folded ending');
  await page.click('#delete');
  check(!(await state()).hrefSet,'folded ending edit');
  await page.click('#undo');
  check(source(await state(),ground),'folded ending undo');
  await page.click('#clear');
  const clear=await state();
  check(!clear.hrefSet&&clear.hidden&&!clear.name&&!clear.form&&!clear.description&&!clear.aria&&!clear.title,'clear');
  report.folded=true;

  // A long credit stays selected between viewports. Check it before any new
  // change event so a stale resize cannot pass by reselecting the preset.
  const sentinel=composed.at(-1),order=[...names.filter(n=>n!==sentinel),sentinel];
  await page.select('#preset',sentinel);
  const widths=[320,349,350,390,460,461,600,720,760,761,768,861,999,1000,1024,1279,1280,1379,1380,1440,1512,1760];
  for(const width of widths){
    await page.setViewport({width,height:900});
    const {resize,result}=await page.evaluate(async names=>{
      await new Promise(ok=>requestAnimationFrame(()=>requestAnimationFrame(ok)));
      const read=()=>({...audit.credit(),fit:audit.fit()});
      const resize=read();
      // Avoid a worker call or a score reconstruction for each layout check.
      const result=names.map(n=>{audit.pick(n);return read();});
      return {resize,result};
    },order);
    check(resize.name===sentinel&&resize.credit===result.at(-1).credit,['stale after resize',width,resize.credit,result.at(-1).credit]);
    const compact=[];
    for(const [i,row] of [resize,...result].entries()){
      const p=byName.get(i===0?sentinel:order[i-1]),{fit}=row;
      check(source(row,p),['source',width,p.name]);
      check(fit.within&&fit.width===width&&fit.doc<=width&&fit.unobscured&&fit.order,['geometry or order',width,p.name]);
      check(fit.readable&&row.needed<=row.creditHeight&&row.neededWidth<=row.creditWidth,
        ['credit clipped or hidden',width,p.name,row.neededWidth,row.creditWidth,row.needed,row.creditHeight]);
      const prefix=p.form?.order.join('\u00a0')??(composed.includes(p.name)?p.name:'');
      const short=row.credit!==p.by;
      check(row.credit.startsWith(prefix)&&row.credit.slice(prefix.length).trim()&&
        (!short||row.credit===initial.short[p.name]&&row.credit.length<p.by.length),
        ['wrong credit or repeat order',width,p.name,row.credit]);
      if(i&&short) compact.push(p.name);
    }
    report.widths.push({width,resize,result,compact});
  }
  console.log('Credit checks',report.widths.length*names.length,'compact counts by width',
    report.widths.map(w=>[w.width,w.compact.length]),'accessible descriptions',report.accessibility.length);
  if(pin) assert.equal(JSON.parse(await localGet('checkpoint.json')).session,report.session);
} catch(err){
  report.errors.push(String(err.stack));
} finally {
  await tests.close();
  await writeFile(resolve(out,'report.json'),JSON.stringify(report,null,1)+'\n',{flag:'wx'});
}
console.log(out,report.presets,'presets',report.widths.length,'widths',report.edits.length,'edits',
            report.errors.map(e=>e.slice(0,240)),report.blocked,report.failures.length,'failures',report.failures.slice(0,5));
if(report.errors.length||report.blocked.length||report.failures.length) process.exitCode=1;
