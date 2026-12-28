"""Verify the mounted credit and repeat plan from actual written URLs, offline.

Run .venv/bin/python -IB dev/practice/written_catalog.py with the desired
preview flags. No external links are followed.
"""
import json
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import preview


def main():
    files,info=preview.snapshot()
    modules={name:files[name].decode() for name in ('address.js','music.js','character.js',
            'presets.js','form.js','source.js','audio.js','take.js','strings.js')}
    js=(HERE/'form_test.mjs').read_text().split('const cases = {};')[0]+"""
const {matchPreset,showSource}=await use('source');
const all=Object.values(PRESETS).flat();
const link={
  getAttribute(name){return this[name]??null},
  setAttribute(name,val){this[name]=val},
  removeAttribute(name){delete this[name]}
};
const checks=[];
for(const p of all) {
  const params=new URLSearchParams({k:p.k,m:p.m,b:p.b,s:seed,g:p.g,n:p.n??0,i:instrument});
  for(const k of ['f','q','r']) if(p[k]) params.set(k,p[k]);
  const written=open(params);
  const restored=open(address(written));
  for(const piece of [written,restored]) {
    const recognized=matchPreset(all,piece);
    assert.equal(recognized,p,p.name);
    showSource(link,recognized);
    assert.equal(link.hidden,false);
    assert.equal(link.textContent,p.comparison?'Model':'Source');
    assert.equal(link.title,p.sourceLabel);
    assert.equal(link.href,p.sourceUrl);
    assert.equal(new URL(link.href).protocol,'https:');
    assert.ok(link['aria-label'].includes(p.name));
    const plan=formOf(piece);
    assert.deepEqual(plan?.order,p.form?.order,p.name);
    if(p.form) {
      const order=plan.order.join('');
      assert.ok(['AABB','ABACA'].includes(order));
      assert.equal(plan.counts.reduce((a,b)=>a+b,0),piece.notes.length);
    }
    const trimmed={...piece,notes:piece.notes.slice(1)};
    assert.equal(formOf(trimmed),undefined);
    assert.equal(matchPreset(all,trimmed),undefined);
    showSource(link,undefined);
    assert.ok(link.hidden && !link.href && !link.title && !link['aria-label']);
  }
  checks.push({name:p.name,link:p.sourceUrl,label:p.sourceLabel,
    order:p.form?.order.join(''),model:!!p.comparison});
}
process.stdout.write(JSON.stringify(checks));
"""
    result=json.loads(subprocess.check_output(['node','--input-type=module','-e',js,'--','--context'],
            text=True,input=json.dumps(dict(modules=modules,seed=71102,instrument='viol')),cwd=HERE.parents[1]))
    print(info['session'][:12],len(result),'credits,',sum(x['model'] for x in result),'models,',
          sum(x.get('order')=='AABB' for x in result),'binary,',
          sum(x.get('order')=='ABACA' for x in result),'rondeau')
    assert len(result)==(39 if preview.NATIVE_PASSAGES else 38)
    assert sum(x.get('order')=='ABACA' for x in result)>=1
    assert all(any(row['name'].startswith(name) for row in result)
               for name in ['Isabella Leonarda','Francesca Caccini','Barbara Strozzi'])


if __name__=='__main__':
    main()
