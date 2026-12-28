"""Recover continuous Wolfe bass viol strokes and locate one optional matched extension."""
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import sys
import wave
for name in ('VECLIB_MAXIMUM_THREADS','OPENBLAS_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[name]='1'
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import viol_bank as v
import tasto_bank as t

ROOT=v.ROOT/'sustain/calibration'
FS=v.RATE
WIDTH=round(.10*FS)
LENGTHS=(.24,.34,.44,.54,.64,.74,.84,.94,1.04,1.16,1.30,1.48,1.70,1.95,2.25,2.6)
PATCH=.16


def strokes():
    # Compare the catalog and source hashes independently of browser decoding.
    v.source(False)
    t.source(False)
    for bank in (v.BANK,t.BANK):
        seen=set()
        for rows in json.loads((bank/'manifest.json').read_bytes())['notes'].values():
            for row in rows:
                if row['file'] in seen or (bank==t.BANK and not row.get('course')):
                    continue
                seen.add(row['file'])
                yield bank,row


def restore(bank,row):
    import subprocess
    raw=v.read(row['source'])
    orig=raw[round(row['trim']*FS):][:round(row['seconds']*FS)]
    f=bank/row['file']
    if sha256(f.read_bytes()).hexdigest()!=row['sha256']:
        raise ValueError(f)
    data=subprocess.check_output(['flac','-d','-s','-c','--force-raw-format',
                                  '--endian=little','--sign=signed',str(f)])
    old=np.frombuffer(data,'<i2').astype(float)/32768
    b=round(row['loop'][1]*FS)
    if len(old)!=len(orig) or not np.array_equal(old[88:b-int(.105*FS)],orig[88:b-int(.105*FS)]) \
            or not np.array_equal(old[b:-1323],orig[b:-1323]):
        raise ValueError('Unexpected change outside the loop in '+row['file'])
    start=b-round(.13*FS)
    stop=start+round(PATCH*FS)
    assert start>0 and stop<len(old)-1323
    x=old.copy()
    x[start:stop]=orig[start:stop]
    assert np.array_equal(x[88:-1323],orig[88:-1323])
    return x, start, stop


def extensions(x,row):
    # The seam must stay within settled bow, in advance of the release.
    radius=round(.72*FS/row['hz'])
    lo=round(max(.34,(row.get('settle') or row['attack'])+.12)*FS)+WIDTH+radius
    hi=round((row['release']-.18)*FS)
    for length in LENGTHS:
        size=round(length*FS)
        if hi-size<lo:
            break
        best=None
        for dest in np.linspace(lo,hi-size,16).astype(int):
            end=int(dest)+size
            a,corr,quality=v.match(x,int(dest),end,WIDTH,radius)
            if corr<.91:
                continue
            left=x[end-WIDTH:end]
            right=x[a-WIDTH:a]
            rms=lambda y:np.sqrt((y.reshape(5,-1)**2).mean(axis=1))
            delta=float(np.max(np.abs(20*np.log10((rms(left)+1e-10)/(rms(right)+1e-10)))))
            if delta>1.8:
                continue
            # Leave the settling part alone. Prefer similar energy and phase
            # at all five parts of a splice over a perfect single cycle.
            score=quality-.012*delta+.006*(end/hi)
            if best is None or score>best[0]:
                plain=x[dest-WIDTH:dest]
                unmatched=float(left@plain / (np.linalg.norm(left)*np.linalg.norm(plain)+1e-20))
                best=score,dict(end=end,start=a,correlation=round(corr,6),
                                maxDelta=round(delta,4),unmatched=round(unmatched,6))
        if best:
            yield best[1]


def main(check=False):
    table={}
    payload=io.BytesIO()
    total=0
    with wave.open(payload,'wb') as audio:
        audio.setparams((1,2,FS,0,'NONE','not compressed'))
        for bank,row in sorted(strokes(),key=lambda x:x[1]['file']):
            x,start,stop=restore(bank,row)
            opts=list(extensions(x,row))
            table[row['file']]=dict(index=len(table),sample=row['sha256'],patch=start,options=opts)
            total+=len(opts)
            pcm=np.rint(32768*x[start:stop]).astype('<i2')
            audio.writeframes(pcm.tobytes())
    assert len(table)==144
    data=payload.getvalue()
    report=dict(credit='Kristina Wolfe, Orchidea viola da gamba 0.1. Original bow segments aligned to the local bank.',
                license=v.LICENSE,source=v.URL,fs=FS,width=WIDTH,patch=round(PATCH*FS),
                audio=sha256(data).hexdigest(),files=table)
    ROOT.mkdir(exist_ok=True,parents=True)
    for filename,value in [('sustain.wav',data),('sustain.json',json.dumps(report,sort_keys=True,
                                      separators=(',',':'),allow_nan=False).encode()+b'\n')]:
        file=ROOT/filename
        if check:
            assert value==file.read_bytes(),file
        else:
            file.write_bytes(value)
        print(filename,sha256(value).hexdigest(),len(value),flush=True)
    print('sources',len(table),'offers',total,'with offers',sum(bool(t['options']) for t in table.values()))


if __name__=='__main__':
    main('--check' in sys.argv)
