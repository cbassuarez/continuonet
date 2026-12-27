"""Fixed-schedule precision controls independent of reader model selection."""
from pathlib import Path
from unittest.mock import patch
from time import perf_counter,process_time
import gzip,sys,json,struct
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'line'))
from evaluate64 import train,law,read,Data,sha,L,write,sha256
assert sha(D/'PLAN.md')=='7da8062276c23c859b3f1e4423126584132022e321eb52ef459937369cc59ee2'
BANK=L.parent/'precision'
names=('full','half','byte','four','mixed','qat8','qat4','feedback')
sizing=dict(full=64,half=16,byte=8,four=4,mixed=16,qat8=8,qat4=4,feedback=8)
order=('W','U','b','V','a')
def lower(a,bits):
    if bits==8:return train.q8(a)
    assert bits==4
    s=float(np.max(abs(a)))/7. or 1.
    return np.clip(np.rint(a/s),-7,7).astype(np.int8),s
def encode(w,bits):
    buf=bytearray()
    for k in order:
        a=w[k]
        if bits in (16,64):
            buf.extend(a.astype('<f2' if bits==16 else '<f8').tobytes())
        else:
            q,s=lower(a,bits)
            buf.extend(struct.pack('<d',s))
            if bits==8:buf.extend(q.tobytes())
            else:
                v=q.ravel().astype(np.uint8)&15
                if len(v)%2:v=np.r_[v,np.uint8(0)]
                buf.extend((v[::2]|(v[1::2]<<4)).tobytes())
    return bytes(buf)
def decode(blob,bits):
    offset=0
    weights={}
    def take(n):
        nonlocal offset
        b=blob[offset:offset+n];offset+=n
        assert len(b)==n
        return b
    for k,ref in train.create().items():
        assert k==order[len(weights)]
        n=ref.size
        if bits in (16,64):
            v=np.frombuffer(take(bits*n//8),dtype='<f2' if bits==16 else '<f8').astype(float)
        else:
            s,=struct.unpack('<d',take(8))
            if bits==8:q=np.frombuffer(take(n),dtype=np.int8)
            else:
                u=np.frombuffer(take((n+1)//2),dtype=np.uint8)
                q=np.column_stack((u&15,u>>4)).reshape(-1)[:n].astype(np.int8)
                q[q>=8]-=16
            assert abs(q.astype(int)).max()<2**(bits-1)
            v=q.astype(float)*s
        weights[k]=v.reshape(ref.shape)
    assert offset==len(blob)
    return weights
def project(w,bits):
    if bits==64:return w
    if bits==16:return {k:v.astype(np.float16).astype(float)for k,v in w.items()}
    def q(a):
        z,s=lower(a,bits)
        return z*s
    return {k:q(v)for k,v in w.items()}
def mixed(w,batch):
    # Round activations and inputs to binary16, accumulate multiplies as
    # float32 and evaluate output probabilities and feedback at full precision.
    def half(a):return a.astype(np.float16).astype(np.float32)
    p={k:v.astype(np.float32)for k,v in w.items()}
    h=np.zeros((batch.shape[1],len(p['b'])),dtype=np.float32)
    seq=[]
    for v in half(batch):
        mask=(v[:,1:2]!=0)
        g=half(np.tanh(v@p['W']+h@p['U']+p['b']))
        seq.append((v,h,g,mask))
        h=np.where(mask,g,h)
    y=(h@p['V']+p['a']).astype(float)
    z=np.exp(y-y.max(1,keepdims=True))
    return z/z.sum(1,keepdims=True),h,seq
def load():
    meta=json.loads((D/'training.json').read_bytes())
    assert meta['method']==sha(Path(__file__))
    ret={}
    for name in names:
        disk=(BANK/(name+'.bin')).read_bytes()
        assert sha256(disk).hexdigest()==meta['packed'][name]['sha256']
        ret[name]=decode(disk,sizing[name])
    return ret
def run():
    BANK.mkdir(exist_ok=True,parents=True)
    _,learned,meta=read()
    data=Data('fit')
    record={};cost={};specs={}
    for name in names:
        bits=sizing[name]
        if name in ('full','half','byte','four','feedback'):
            w=learned['feedback' if name=='feedback' else 'long']
        else:
            step=train.step
            def fake(w,x,y,byte):return step(project(w,bits),x,y,byte)
            cpu,wall=process_time(),perf_counter()
            with patch.object(train,'step',fake),patch.object(train,'forward',mixed if name=='mixed'else train.forward):
                w,rep=train.fit(data,8)
            cost[name]=dict(cpu=process_time()-cpu,wall=perf_counter()-wall)
            specs[name]=rep
        buf=encode(w,bits)
        runtime=decode(buf,bits)
        assert sum(v.size for v in runtime.values())==515
        assert encode(runtime,bits)==buf
        for k,v in project(w,bits).items():np.testing.assert_array_equal(runtime[k],v)
        if name=='byte':
            for k,p in law.law()[1].items():np.testing.assert_array_equal(p,runtime[k])
        out=BANK/(name+'.bin')
        if out.exists():assert out.read_bytes()==buf
        else:out.write_bytes(buf)
        record[name]=dict(sha256=sha256(buf).hexdigest(),bits=bits,bytes=len(buf),gzip=len(gzip.compress(buf,mtime=0)),
                         decoded=sum(v.nbytes for v in runtime.values()))
        print(name,record[name]['bytes'],cost.get(name,'reference'),flush=True)
    write(D/'training.json',dict(method=sha(Path(__file__)),schedule=sha(D.parent/'line/trained.json'),
               packed=record,specs=specs,jsonSize=(D.parent/'line/line64.json').stat().st_size))
    measured=D/'training-time.json'
    if not measured.exists():write(measured,cost)
if __name__=='__main__':run()
