// Follow each new saved performance through the unmodified score, key display and sampler.
import assert from 'node:assert/strict';
import {readFile,writeFile} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import {createRequire} from 'node:module';
import {resolve,basename} from 'node:path';
const dir=resolve(process.argv[3]||fileURLToPath(new URL('.',import.meta.url))),root=resolve(dir,'../..');
const site=process.env.CONTINUONET_SITE||resolve(root,'../cbassuarez.github.io');
const pup=createRequire(resolve(site,'package.json'))('puppeteer-core');
const origin='http://127.0.0.1:'+Number(process.argv[2]||8782);
const url=origin+'/labs/continuonet/';
const info=await (await fetch(url+'checkpoint.json')).json();
const id=info.checkpoint.slice(0,12);
const load=async path=>JSON.parse(await readFile(resolve(dir,path)));
const report=await load('takes.json');
const art=await load('../../local/'+basename(dir)+'/takes-player-'+id+'/source.json');
for(const hash of [report.checkpoint,art.checkpoint])assert.equal(hash,info.checkpoint);
assert.equal(info.entry,'reader.chains');
const browser=await pup.launch({headless:true,executablePath:process.env.CHROME_PATH||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking']});
const results={session:info.session,checkpoint:info.checkpoint,examples:{},errors:[]};
try{
  const solved=Object.entries(report.recovered??{}).map(([name,row])=>({ids:[name],slot:row.slot,whole:true}));
  for(const pair of [...report.pulsePairs,...solved])for(const name of pair.ids){
    const {take}=art.takes[name];
    const view=await browser.newPage();
    view.on('pageerror',e=>results.errors.push(e.message));
    await view.goto(origin+'/listen/'+name);
    await view.waitForFunction(()=>document.querySelector('#taking')?.textContent.includes('shared this take')&&
        !document.documentElement.classList.contains('loading'));
    assert.equal(await view.$('#r22,#checkpoint,#local'),null);
    await view.evaluate(async ()=>{
      const {Keyboard,Performance}=await import('./audio.js');
      const note=Keyboard.prototype.note,add=Performance.prototype.add;
      window.hits=[];
      Performance.prototype.add=function(...args){window.music=this;return add.apply(this,args);};
      Keyboard.prototype.note=function(m,on,off,rank,...args){
        hits.push([m,on-music.start,off-music.start,rank]);
        return note.call(this,m,on,off,rank,...args);
      };
    });
    await view.click('#play');
    const i=pair.slot;
    await view.waitForFunction(i=>window.music?.shown===i&&document.querySelector('[data-sounding="'+music.bass[i][1]+'"]')&&
        document.querySelector('#keys-struck [data-key]'),{timeout:60000},i);
    await view.waitForFunction(i=>window.music?.shown===i+1,{timeout:10000},i);
    if(pair.whole)await view.waitForFunction(n=>hits.length>=n,{timeout:5000},take.notes.length);
    const actual=await view.evaluate((i,whole)=>whole?hits:hits.filter(([m,t])=>t>=music.bass[i][0]-.0001&&t<music.bass[i+1][0]-.0001),i,pair.whole);
    const expected=pair.whole?[...take.notes]:take.notes.filter(([m,t])=>t>=take.bass[i]&&t<take.bass[i+1]);
    assert.equal(actual.length,expected.length,name);
    const sort=(a,b)=>a[0]-b[0]||a[1]-b[1];
    actual.sort(sort);expected.sort(sort);
    let error=0;
    for(const [k,v] of actual.entries()){
      assert.equal(v[0],expected[k][0],name);
      assert.equal(v[3],expected[k][3],name);
      for(const j of [1,2])error=Math.max(error,Math.abs(v[j]-expected[k][j]));
    }
    assert.ok(error<.002501,name);
    results.examples[name]={slot:i,actual,error};
    console.log(name,i,error);
    await view.click('#stop');
    await view.close();
  }
  assert.deepEqual(results.errors,[]);
  await writeFile(resolve(dir,'browser.json'),JSON.stringify(results,null,2)+'\n');
}finally{await browser.close();}
