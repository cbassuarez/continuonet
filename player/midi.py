import struct
BPM=72
def vlq(n):
    v=bytes([n&127]);n>>=7
    while n:
        v=bytes([128+(n&127)])+v;n>>=7
    return v
def midi(notes,filename):
    ppq=960
    file=b'MThd'+struct.pack('>IHHH',6,1,3,ppq)
    def track(data):
        data+=b'\0\xff\x2f\x00'
        return b'MTrk'+struct.pack('>I',len(data))+data
    file+=track(b'\0\xff\x51\x03'+round(60e6/BPM).to_bytes(3,'big'))
    for ch,name in enumerate([b'Bass',b'Upper']):
        data=b'\0\xff\x03'+vlq(len(name))+name+b'\0'+bytes([192+ch,6])
        pts=[]
        for p,t,d,a in notes:
            if a!=1-ch:continue
            pts.extend([(round(t*ppq),1,p),(round((t+d)*ppq),0,p)])
        prev=0
        active=set()
        for tick,on,p in sorted(pts):
            if on:
                assert p not in active
                active.add(p)
            else:active.remove(p)
            data+=vlq(tick-prev)+bytes([(144 if on else 128)+ch,p,80 if on else 0])
            prev=tick
        assert not active
        file+=track(data)
    filename.write_bytes(file)
