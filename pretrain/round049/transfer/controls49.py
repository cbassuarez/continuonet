"""Freeze additional targeted controls from ordinary R048 only, as specified."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from read49 import jobs,ARCHIVES,FROZEN,HERE,DATA,sha


def main():
    name,pin=next(iter(ARCHIVES.items()))
    raw=(DATA/(Path(name).name+'.json')).read_bytes()
    doc=json.loads(raw)
    assert doc['archive']==pin and doc['frozen']==FROZEN and doc['driver']==sha((HERE/'read49.py').read_bytes())
    data=doc['records']
    controls=[]
    panel=jobs()
    for kind in ('held','ornament'):
        n=0
        for (idx,j,d),rec in zip(panel,data,strict=True):
            assert rec['index']==idx
            p=rec['plain']
            if idx>=16 or 'rows' not in p:continue
            barred=set(r for z in p['cadences'] for r in (z['approach'],z['arrival']))
            for event,(t,u,b) in enumerate(d['bounds']):
                if not 0<event<len(d['bounds'])-1 or event in barred:continue
                if kind=='held':
                    pitches=[r['pitch'] for r in p['rows'] if r['tick']<t<r['end'] and r['track']==2]
                else:
                    pitches=[m for k,m,a,z,h,f in p['actual'] if h=='R' and t<=a<u and f not in ('place','spread','resolution')]
                if pitches:
                    controls.append(dict(index=idx,event=event,kind=kind,pitches=pitches))
                    n+=1
                    break
            if n==4:break
    for k in range(4):
        i=16+k*2
        d=panel[i][2]
        controls.append(dict(index=i,event=d['approaches'][k//2]+k%2,kind=('approach','arrival')[k%2]))
    blob=(json.dumps(dict(frozen=FROZEN,source=sha(raw),method=sha(Path(__file__).read_bytes()),controls=controls),indent=1)+'\n').encode()
    p=HERE/'controls.json'
    if p.exists():assert p.read_bytes()==blob
    else:p.write_bytes(blob)
    print(sha(blob),controls)


if __name__=='__main__':main()
