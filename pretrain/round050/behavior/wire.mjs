// Pure configuration only. No DOM, worker, player, network or browser.
import {readFileSync as read} from 'node:fs';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {dirname,resolve} from 'node:path';
const self=dirname(fileURLToPath(import.meta.url));
const site=process.argv[2] || '/Users/seb/cbassuarez.github.io/public/labs/continuonet';
const {forPlayer,parse}=await import(pathToFileURL(resolve(site,'music.js')));
const {REGIONS,characterOf}=await import(pathToFileURL(resolve(site,'character.js')));
const script=read(resolve(site,'script.js'),'utf8');
const f=script.slice(script.indexOf('function configuration('));
const configuration=Function('forPlayer','REGIONS','characterOf','return '+f.slice(0,f.indexOf('\n}')+2))(forPlayer,REGIONS,characterOf);
const panel=JSON.parse(read(resolve(self,'panel.json')));
const pairs=[];
for(const [id,{text,key,seed,finish}] of panel.entries())
 for(const [meter,genres] of [['3/4',['chaconne','passacaille']],['6/8',['sicilienne','gigue']]])
  for(const instrument of ['harpsichord','organ']){
   const pair={id,meter,instrument,genres};
   for(const [profile,overrides] of Object.entries({automatic:{},bpm:{bpm:80},fixed:{bpm:80,region:'mixed',florid:1,timing:'micro',closing:'key'}}))
    pair[profile]=genres.map(genre=>{
      const of={meter,key,seed,instrument,notes:parse(text+' | '+finish,key),passes:2,finish:true,ornaments:true,set:{...overrides,genre}};
      return configuration({of,seed,passes:2});
    });
   pairs.push(pair);
  }
console.log(JSON.stringify(pairs));
