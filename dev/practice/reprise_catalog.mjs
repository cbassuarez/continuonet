// Use one mounted module graph for the catalogue and the address adapter.
// Does not load a browser or send requests to any of the credited sites.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const modules = JSON.parse(readFileSync(0, 'utf8'));
const site = pathToFileURL(resolve(process.env.CONTINUONET_SITE || '../cbassuarez.github.io',
                                   'public/labs/continuonet') + '/');
const urls = new Map();
function load(file) {
  if (urls.has(file)) return urls.get(file);
  if (!(file in modules)) return new URL(file, site).href;
  const src = modules[file].replace(/from '\.\/([^']+)'/g, (_, dep) => "from '" + load(dep) + "'");
  const url = 'data:text/javascript;base64,' + Buffer.from(src).toString('base64');
  urls.set(file, url);
  return url;
}
const { PRESETS } = await import(load('presets.js'));
const { open, address } = await import(load('address.js'));
const { matchPreset, showSource } = await import(load('source.js'));
const { formOf, atStrain } = await import(load('form.js'));
const { characterOf } = await import(load('character.js'));
const all = Object.values(PRESETS).flat();
assert.equal(all.length, 39);
const result = [];
for (const [group, items] of Object.entries(PRESETS)) {
  for (const p of items) {
    const params = new URLSearchParams({ k:p.k, m:p.m, n:p.n ?? 0, b:p.b, g:p.g, s:73880 });
    for (const k of ['f','r','q']) if (p[k]) params.set(k,p[k]);
    const piece = open(address(open(params)));
    const actual = matchPreset(all,piece);
    assert.equal(actual,p);
    const link = {getAttribute(k){return this[k]},setAttribute(k,v){this[k]=v},removeAttribute(k){delete this[k]}};
    showSource(link,actual);
    assert.equal(link.hidden,false);
    assert.equal(link.href,p.sourceUrl);
    assert.equal(new URL(link.href).protocol,'https:');
    assert.equal(link.textContent,p.comparison?'Model':'Source');
    assert.ok(link['aria-label'].includes(p.name) && link.title===p.sourceLabel && link.title.trim());
    const changed = {...piece,notes:piece.notes.slice(1)};
    assert.equal(matchPreset(all,changed),undefined);
    const form = formOf(piece);
    assert.equal(formOf(changed),undefined);
    if (group==='Dances') {
      assert.deepEqual(form.order,p.form.order);
      assert.equal(form.order.join(''),form.kind==='rondeau'?'ABACA':'AABB');
      assert.equal(form.counts.reduce((a,b)=>a+b),piece.notes.length);
      let start=0;
      const labels = new Set();
      for (const n of form.counts) {
        const tag=atStrain(actual,start);
        assert.ok(tag && !labels.has(tag));
        labels.add(tag);
        assert.equal(atStrain(actual,start+n-1),tag);
        start+=n;
      }
      const second = open(address({...piece,passes:2}));
      assert.deepEqual(formOf(second),form);
      assert.equal(matchPreset(all,second),p);
    } else assert.equal(form,undefined);
    const {genre,region,florid}=characterOf(piece);
    result.push({name:p.name,group,genre,region,florid,credit:link.textContent,
                 link:p.sourceUrl,source:p.sourceLabel,form,pickup:Boolean(p.form?.pickup)});
  }
}
process.stdout.write(JSON.stringify(result));
