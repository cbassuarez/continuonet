"""Compact payload for the one-step reader. Biases keep their floating precision."""
import base64
import numpy as np

def encode(x):
    return base64.b64encode(np.ascontiguousarray(x).tobytes()).decode('ascii')
def decode(raw,kind):
    return np.frombuffer(base64.b64decode(raw,validate=True),dtype=kind)
def quant(x,bits):
    limit=2**(bits-1)-1
    m=np.max(np.abs(x),axis=0)
    scales=np.where(m==0,1.,m/limit).astype('<f4')
    return np.rint(x/scales).clip(-limit,limit).astype(np.int8),scales
def rounded(x,bits):
    q,s=quant(x,bits)
    return q.astype(np.float32)*s

def store(weights,kind):
    body={}
    for k,x in weights.items():
        fields=body[k]=dict(shape=list(x.shape))
        if kind in (4,8)and x.ndim==2:
            q,s=quant(x,kind)
            if kind==4:
                v=q.ravel()
                if v.size%2:v=np.append(v,np.int8(0))
                q=((v[::2]&15)|((v[1::2]&15)<<4)).astype(np.uint8)
            fields.update(codes=encode(q),scales=encode(s))
        else:
            fields['raw']=encode(x.astype('<f'+str(4 if kind<=8 else kind//8)))
    return dict(bits=kind,weights=body)

def unpack(data):
    bits=data['bits'];result={}
    if bits not in (4,8,16,32,64):raise ValueError('encoding')
    for k,r in data['weights'].items():
        shape=r['shape']
        if bits<=8 and len(shape)==2:
            q=decode(r['codes'],'i1')
            if bits==4:
                raw=q.view('u1')
                pairs=np.stack((raw&15,raw>>4),axis=1).astype('i1').ravel()
                pairs[pairs>=8]-=16
                q=pairs[:shape[0]*shape[1]]
            if q.min()<=-(1<<(bits-1)):raise ValueError('range')
            s=decode(r['scales'],'<f4')
            if s.shape!=(shape[1],)or np.any(s<=0):raise ValueError('scale')
            arr=q.reshape(shape).astype(np.float32)*s
        else:
            arr=decode(r['raw'],'<f'+str(4 if bits<=8 else bits//8)).reshape(shape)
            arr=arr.astype(np.float64 if bits==64 else np.float32)
        if not np.isfinite(arr).all():raise ValueError('nonfinite payload')
        result[k]=arr
    return result
