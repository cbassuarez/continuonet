"""Measure the installed dry attack samples at their mapped rates. Nothing is saved as audio."""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
import json,subprocess,sys
import numpy as np

D=Path(__file__).resolve().parent
ROOT=D.parents[1]
SITE=ROOT.parent/'cbassuarez.github.io/public/labs/continuonet'
RATE=44100
def fp(f):return sha256(f.read_bytes()).hexdigest()
def save(path,obj):path.write_text(json.dumps(obj,indent=1,sort_keys=True)+'\n')

@lru_cache(None)
def energy(name):
    path=SITE/'samples'/(name+'.mp3')
    raw=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(path),'-ac','2','-ar',str(RATE),'-f','f32le','-'])
    samples=np.frombuffer(raw,dtype='<f4').reshape((-1,2))
    assert np.isfinite(samples).all()
    power=np.square(samples,dtype='float64').mean(axis=1)
    return np.concatenate(([0.],power.cumsum())),fp(path)

def measure():
    doc=json.loads((SITE/'instrument.json').read_bytes())
    table={};hashes={};env={}
    for key,k in doc['keys'].items():
        name,rate,gain=k['harpsichord']
        e,hashes[name]=energy(name)
        sr=rate*RATE
        duration=(len(e)-1)/sr
        centers=np.arange(.05,duration,.025)
        edges=np.minimum(len(e)-1,np.rint(sr*(centers[:,None]+[-.05,.05])).astype(int))
        rms=(e[edges[:,1]]-e[edges[:,0]])/(.1*sr)
        db=10*np.log10(np.maximum(1e-10,rms/rms.max()))
        env[int(key)]=(duration,db)
        row=dict(ms=round(duration*1000),sample=name,rate=rate,
                 peak=round(float(10*np.log10(rms.max())+gain),2))
        for threshold in (20,30,40,50):
            idx=np.flatnonzero(db>=-threshold)
            row['last'+str(threshold)]=round(float(centers[idx[-1]])*1000)
        table[int(key)]=row
    assert set(table)==set(range(35,86)) and len(hashes)==25
    return dict(site=fp(SITE/'instrument.json'),keyboard=fp(SITE/'audio.js'),samples=hashes,keys=table),env

def level(env,k,secs):
    duration,db=env[k]
    return -100. if secs>=duration else float(db[max(0,min(len(db)-1,round((secs-.05)/.025)))])

if __name__=='__main__':
    result,env=measure()
    save(D/'decay.json',result)
    for k in (36,50,60,65,69,74,83):print(k,result['keys'][k])
