"""Measure selected sustain joins and newly exposed bow, at 44.1 kHz.

Run .venv/bin/python -IB dev/practice/sustain_quality.py [71102|71107]. Actual JS selection,
sample restoration and release search, then mono analysis in source time.
No playback, browser, fitting, mix, resampler, or assessment of audibility.
"""
import argparse
from base64 import b64decode
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from sustain_margin import FS, OUT, bank, features, np

ROOT = bank.ROOT/'sustain'
CAL = ROOT/'calibration'

NODE = r'''
import assert from 'node:assert/strict';
import {readFileSync as read} from 'node:fs';
import {execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';
const sha = x=>createHash('sha256').update(x).digest('hex');
const seed=Number(process.argv[1]), inv=process.argv[2];
const mod = async (path,name) => import('data:text/javascript;base64,' +
    Buffer.from(read(path,'utf8')+'\nexport {'+name+'};').toString('base64'));
const {sustainStroke,sustainInfo} = await mod('../../../dev/practice/sustain.js','sustainStroke');
const {releaseAt} = await mod(inv+'/strings.mjs','releaseAt');
const map=JSON.parse(read('calibration/sustain.json')), wav=read('calibration/sustain.wav');
const contacts=JSON.parse(read(inv+'/contacts.json')), manifest=read(inv+'/manifest.json');
const panel=JSON.parse(read(inv+'/native.json')).cases;
assert.equal(sha(wav),map.audio);
assert.equal(sha(manifest),contacts.bank);
assert.equal(map.fs,44100);
assert.equal(wav.readUInt32LE(24),map.fs);
assert.equal(wav.toString('ascii',36,40),'data');
const rows=Object.values(JSON.parse(manifest).notes).flat();
const buf=x=>({duration:x.length/map.fs,numberOfChannels:1,sampleRate:map.fs,getChannelData:()=>x});
const decoded=b=>buf(Float32Array.from(new Int16Array(b.buffer,b.byteOffset,b.length/2),i=>i/32768));
const context={createBuffer:(channels,n,rate)=>buf(new Float32Array(n))};
const original=new Map(), bank={map,sound:decoded(wav.subarray(44)),cache:new Map()};
const seen=new Set();
for(const [j,c] of contacts.cases.entries()) {
  assert.equal(panel[j].spec.seed,seed);
  assert.equal(c.seed,panel[j].seed);
  assert.equal(c.sha256,panel[j].sha256);
  for(const t of c.contacts) {
    if(!t.loop)continue;
    const row=rows.find(r=>r.file===t.file && r.sha256===t.sha256);
    const name='../banks/'+(t.tasto?'tasto/':'viol/')+t.file;
    if(!original.has(t.file)){
      assert.equal(sha(read(name)),row.sha256);
      original.set(t.file,decoded(execFileSync('flac',['-d','-s','-c','--force-raw-format',
          '--endian=little','--sign=signed',name],{maxBuffer:3000000})));
    }
    const input=original.get(t.file);
    const savedSpan=(Math.round(t.off*200)-Math.round(t.on*200))/200;
    const result=sustainStroke(bank,context,row,input,t.offset,t.rate,t.seconds,savedSpan);
    const width=Math.min(.055,t.seconds*.38)*t.rate, at=t.offset+(t.tailOn-t.on)*t.rate;
    const previous=releaseAt(input,row,at,width,true);
    assert.equal(previous[0],t.tailOffset);
    const out={t,row,previous};
    if(result){
      const meta=sustainInfo(result.buffer);
      assert.ok(t.offset+savedSpan*t.rate+.025<=result.row.release+1e-12);
      assert.ok(t.offset+t.seconds*t.rate<result.row.release);
      const release=releaseAt(result.buffer,result.row,at,width,false);
      const id=t.file+'/'+meta.extension+'/'+meta.seam;
      const body=result.buffer.getChannelData(0);
      const pcm=seen.has(id)?null:Buffer.from(body.buffer).toString('base64');
      seen.add(id);
      Object.assign(out,{meta,release,id,pcm});
    }
    process.stdout.write(JSON.stringify(out)+'\n');
  }
}
'''


def db(ratio):
    return float(20*math.log10(ratio))


def describe(x, row, ref):
    rms, cents, strength, color = features(x, row['hz'])
    return dict(db=db(rms/ref), cents=cents, strength=strength, color=color/row['brightnessHz'])


def ranges(windows):
    return {k: [min(w[k] for w in windows), max(w[k] for w in windows)]
            for k in ('db', 'cents', 'strength', 'color')}


def splice(x, orig, row, ref, meta, options):
    end = round((meta['seam']+meta['width'])*FS)
    size = round(meta['extension']*FS)
    width = round(meta['width']*FS)
    start = end-size
    spec = next(o for o in options if o['end'] == end and o['start'] == start)
    before, after = orig[end-width:end], orig[start-width:start]
    assert np.array_equal(x[end:-1323], orig[start:-1323])
    assert np.array_equal(x[88:end-width], orig[88:end-width])
    a = describe(before, row, ref)
    b = describe(after, row, ref)
    mixed = describe(x[end-width:end], row, ref)
    rho = float((before@after)/(np.linalg.norm(before)*np.linalg.norm(after)))
    assert abs(rho-spec['correlation']) <= .00000051
    # Local level error relative to the same five bins on the actual
    # source segments. Measure if any mixed bin drifts outside both levels.
    excursions = []
    for j in range(5):
        s = slice(j*width//5,(j+1)*width//5)
        lo, hi = sorted(bank.rms(y[s]) for y in (before, after))
        y = bank.rms(x[end-width:end][s])
        excursions.append(max(0,db(y/hi),db(lo/y)))
    return dict(spec=spec, left=a, right=b, mixed=mixed,
                diffDb=b['db']-a['db'], diffCents=b['cents']-a['cents'],
                ratioColor=b['color']/a['color'], excessDb=max(excursions))


def analysis(record, buffers, specs):
    t = record['t']
    row = record['row']
    out = dict(piece=t['name'], index=t['index'], file=t['file'], oldBody=t['beforeTail'])
    if 'meta' not in record:
        return dict(out, mode='declined')
    meta = record['meta']
    if record['pcm']:
        buffers[record['id']] = np.frombuffer(b64decode(record['pcm']), '<f4').astype(float)
    x = buffers[record['id']]
    a,b = [round(v*FS) for v in row['loop']]
    orig = bank.read(row['source'])[round(row['trim']*FS):][:round(row['seconds']*FS)]
    ref = bank.rms(orig[a:b])
    extra = round(meta['extension']*FS)
    end = round((t['offset']+t['seconds']*t['rate'])*FS)
    head = round((t['offset']+(t['tailOn']-t['on'])*t['rate'])*FS)
    assert end <= round((row['release']-.025+.005001*t['rate'])*FS)+extra
    out.update(mode='insert' if extra else 'restored', extra=extra/FS,
               oldWrap=b/FS, newMaterial=(end-extra-b)/FS, beforeFade=(head-extra-b)/FS)
    if extra:
        out['seam'] = splice(x, orig, row, ref, meta, specs[t['file']]['options'])
    else:
        assert np.array_equal(x[88:-1323],orig[88:-1323])
    # Exclude the contact's 55 ms ending overlap from exposed body windows.
    # Distinguish the time of the old wrap from actual source beyond b,
    # which begins later when the loop is lengthened by an inserted section.
    width = 12*bank.HOP
    def windows(first, stop, wave):
        if first >= stop:
            return []
        positions = list(range(first+2*bank.HOP, stop, 2*bank.HOP)) + [stop]
        return [dict(after=(i-first)/FS, **describe(wave[i-width:i], row, ref)) for i in positions]
    new = windows(b+extra, head, x)
    body = windows(b, head, x)
    out['afterWrap'] = ranges(body) if body else None
    out['exposed'] = ranges(new) if new else None
    out['frames'] = new
    # Evaluate the actual release lookup, including its 33 gain points
    # (linear interpolation in source time, rounded sample endpoints).
    tail, coherence, scale = record['release']
    at = round(tail*FS)
    blend = end-head
    q = .5-.5*np.cos(np.linspace(0, np.pi, 33))
    gain = 1/np.sqrt(1-2*(1-coherence)*q*(1-q))
    curve = lambda v: np.interp(np.linspace(0,32,blend), np.arange(33), v)
    left, right = x[head:end], x[at:at+blend]
    mixed = left*curve(gain*(1-q))+right*curve(gain*q*scale)
    out['ending'] = dict(coherence=coherence, scale=scale, previous=record['previous'][1],
                         headDb=db(bank.rms(left)/ref), tailDb=db(scale*bank.rms(right)/ref),
                         mixDb=db(bank.rms(mixed)/ref),
                         pitch=describe(np.r_[x[end-width:head],mixed],row,ref)['cents'])
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('seed', type=int, nargs='?', choices=(71102,71107), default=71102)
    seed = parser.parse_args().seed
    inv = ROOT/'inventory' if seed == 71102 else ROOT/'inventory'/f'seed-{seed}'
    def hashed(path):
        return sha256(path.read_bytes()).hexdigest()
    specs = json.loads((CAL/'sustain.json').read_bytes())['files']
    reference = next(p for p in json.loads((CAL/'compared.json').read_bytes()) if p['seed']==seed)
    expected = {(r['name'], r['i']): r for r in reference['changes']}
    modes = {'restored':'original', 'insert':'extend', 'declined':'fallback'}
    rows, buffers = [], {}
    with subprocess.Popen(['node', '--v8-pool-size=1', '--input-type=module', '-e', NODE,
                           str(seed), str(inv.relative_to(ROOT))],
                          cwd=ROOT, stdout=subprocess.PIPE) as child:
        for entry in child.stdout:
            item = json.loads(entry)
            row = analysis(item, buffers, specs)
            check = expected.pop((row['piece'], row['index']))
            assert check['file'] == row['file'] and check['choice'] == modes[row['mode']]
            assert check['info'] == item.get('meta')
            rows.append(row)
        assert child.wait() == 0
    contacts = [t for c in json.loads((inv/'contacts.json').read_bytes())['cases'] for t in c['contacts']]
    assert len(contacts) == reference['count'] and not expected
    assert len(rows) == sum(t['loop'] for t in contacts) == reference['totalLoops']
    OUT.mkdir(parents=True, exist_ok=True)
    report = dict(audit=hashed(Path(__file__)), contacts=hashed(inv/'contacts.json'),
                  panel=hashed(inv/'native.json'), margin=hashed(HERE/'sustain_margin.py'),
                  index=hashed(CAL/'sustain.json'), helper=hashed(HERE/'sustain.js'),
                  baseline=hashed(inv/'strings.mjs'), counts=Counter(r['mode'] for r in rows), rows=rows,
                  seed=seed, comparison=hashed(CAL/'compared.json'))
    (OUT/f'quality-{seed}.json').write_text(json.dumps(report, indent=2, allow_nan=False)+'\n')
    print(seed,'44.1 kHz',report['counts'])
    for r in rows:
        if 'seam' in r:
            s = r['seam']
            print(r['piece'],r['index'],'join, dB / cents / color ratio / mix excursion dB',
                  *(round(s[k],3) for k in ('diffDb','diffCents','ratioColor','excessDb')))
        if r.get('exposed') and (r['exposed']['db'][0]<-4 or r['exposed']['color'][1]>1.30):
            print(r['piece'],r['index'],'exposed',r['exposed'])


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    main()
