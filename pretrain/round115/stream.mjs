// A literal upbeat through the actual score, worker, decoder and repeat handoff.
import {createRequire} from 'node:module';
import {readFile,writeFile} from 'node:fs/promises';
import {resolve} from 'node:path';
import {context} from '../round093/context.mjs';
import assert from 'node:assert/strict';
const {dir,root}=context('115');
const site=process.env.CONTINUONET_SITE||resolve(root,'../cbassuarez.github.io');
const pup=createRequire(resolve(site,'package.json'))('puppeteer-core');
const url='http://127.0.0.1:'+Number(process.argv[2])+'/labs/continuonet/';
const info=await (await fetch(url+'checkpoint.json')).json();
const book=JSON.parse(await readFile(resolve(dir,'takes.json')));
assert.ok(info.upbeat && info.checkpoint===book.checkpoint);
const params=new URLSearchParams(book.fragments['source-r115-quarter']);
params.delete('p');params.set('n','0');
const browser=await pup.launch({headless:true,executablePath:process.env.CHROME_PATH||
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    args:['--mute-audio','--disable-background-networking']});
try{
  const page=await browser.newPage(),errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.evaluateOnNewDocument(()=>{
    const post=Worker.prototype.postMessage,tracked=new WeakSet();
    window.sent=[];window.got=[];
    Worker.prototype.postMessage=function(job,...args){
      if(job.kind==='realize'){
        const c=job.config;
        sent.push({body:c.text,tail:c.finish,seed:c.seed,passes:c.passes,keep:c.continuation?.keep,prior:c.continuation?.after?.digest});
        if(!tracked.has(this)){
          tracked.add(this);
          this.addEventListener('message',({data})=>{
            const r=data.result,h=r?.join29?.after;
            if(h)got.push({midi:r.sha256,seed:r.seed,phase:h.body.pulse110?.phase,words:h.body.pulse110?.words?.length,
              digest:h.digest,uses:h.body.form106?.past?.length,pause:r.join29.pause_ms});
          });
        }
      }
      return post.call(this,job,...args);
    };
  });
  await page.goto(url+'?seed='+params.get('s')+'#'+params,{timeout:90000});
  await page.waitForFunction(()=>!document.documentElement.classList.contains('loading'),{timeout:60000});
  const layout=await page.evaluate(async()=>{
    const {open,address}=await import('./address.js'),{upbeat,write,forPlayer}=await import('./music.js');
    const {engrave}=await import('./staff.js');
    const q=new URLSearchParams(location.hash.slice(1));const piece=open(q);
    const first=(p)=>{
      const {lines,columns}=engrave(p,{selected:-1,sounding:-1,width:1600,unreadable:new Set()});
      return columns.filter(x=>x.x<lines[0].barlines[0]).length;
    };
    const text=forPlayer(open(address(piece))).text;
    const result={head:upbeat(piece),text,old:first(piece),modern:first({...piece,old:false})};
    const change=open(address(piece));
    change.notes[0].dur=1.5;
    result.reset=upbeat(change);
    q.set('n','1');q.set('f','G2*1');
    result.tail=write(open(address(open(q))));
    q.set('b',text.replaceAll('|',' '));
    result.plain=first(open(q));
    return result;
  });
  console.log(layout);
  assert.equal(layout.head,3);
  assert.equal(layout.reset,0);
  assert.equal(layout.old,1);assert.equal(layout.modern,1);
  assert.equal(layout.plain,3);
  assert.equal(layout.tail.text,layout.text);
  assert.equal(layout.tail.finish,'G2*1');
  await page.click('#play');
  await page.waitForFunction(()=>got.length>=2&&document.querySelector('[data-sounding]'),{timeout:180000});
  const joined=await page.evaluate(()=>({sent,got}));
  await page.click('#stop');
  const [a,b]=joined.got;
  const next=joined.sent.find(req=>req.prior===a.digest);
  assert.ok(next && next.seed===b.seed);
  assert.equal(next.body,layout.text);assert.equal(next.tail,'G2*1 C3*2');
  assert.equal(next.keep,5*next.passes);
  assert.equal(a.phase,2880);assert.equal(b.phase,2880);
  assert.equal(b.uses,a.uses+next.passes);
  assert.equal(errors.length,0);
  console.log(joined.got);
  await writeFile(resolve(dir,'stream.json'),JSON.stringify({checkpoint:info.checkpoint,session:info.session,layout,...joined,errors},null,1)+'\n');
}finally{await browser.close()}
