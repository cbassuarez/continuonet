"""Audit the paired harpsichord from saved, shared-gain room windows.

.venv/bin/python -IB dev/practice/low_fifth.py [--live]
With --live, verify all previously captured modules and samples against
the loopback mount. No browser, worker realization, fit or playback edit.
"""
from bisect import bisect_right
from hashlib import sha256
from http.client import HTTPConnection
import json
from pathlib import Path
from statistics import median
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from balance_bass import runs

LOCAL=HERE.parents[1]/'local/instrument_practice'
BASE=LOCAL/'balance/register/65445'
OUT=LOCAL/'low_fifth'
PIN='cb08837e124bfde714e2703d7422f4b8a7ac2d70b97af2791d88fa4a52b68624'
FLOOR=-55
MARGIN=12
HOP=.025
CLOSE=.100


def save(name, payload):
    OUT.mkdir(parents=True,exist_ok=True)
    out=OUT/name
    text=json.dumps(payload,indent=1,allow_nan=False)+'\n'
    if out.exists():
        assert out.read_text()==text
    else:
        with out.open('x') as f:
            f.write(text)


def live(digests):
    def get(key):
        con=HTTPConnection('127.0.0.1',65445,timeout=15)
        try:
            con.request('GET','/labs/continuonet/'+key)
            response=con.getresponse()
            assert response.status==200, (key,response.status)
            return response.read()
        finally:
            con.close()
    meta=json.loads(get('checkpoint.json'))
    assert meta['session']==PIN
    for name,digest in digests.items():
        assert sha256(get(name)).hexdigest()==digest,name
    assert meta==json.loads(get('checkpoint.json'))
    save('mount.json',dict(port=65445,session=PIN,files=digests))
    print('Verified',len(digests),'mounted files on',PIN[:12])


def spans(window,flag,bass):
    return runs([t for t,d,a,u,f in window if flag(d,a,u,f)],bass)


def inspect(r,recorded):
    level=r['level']
    raw=json.loads((BASE/r['receipt']).read_bytes())
    assert raw['session']==PIN and raw['config']['seed']==71111 and raw['config']['florid']==level
    assert raw['fresh']['bridge']['sha256']==r['hash']
    assert raw['bass']==r['bass'] and raw['cut']==r['cut']==r['bass'][5]
    assert raw['probe']['columns']==['frame','D3','A3','D4','F4']
    assert raw['probe']['sharedDb']<-100 and r['room']['peakLsb']<=1
    assert sha256((BASE/raw['voices']['mix']['file']).read_bytes()).hexdigest()==r['room']['render']
    files={**raw['manifest'],**{'samples/'+k+'.mp3':v for k,v in raw['fresh']['recordings'].items()}}
    for key,value in files.items():
        assert recorded.setdefault(key,value)==value
    rows,bass,notes=r['rows'],r['bass'],raw['notes']
    for i,((t,*db),(ix,*observed)) in enumerate(zip(rows,raw['probe']['rows'],strict=True)):
        assert db==observed and abs(t-(.05+i*HOP))<1e-7 and abs(ix-(t-.05)*44100)<=.501
    d3=[n for n in notes if n[0]==50]
    assert [n[1] for n in d3]==bass[:5]
    group=[n for n in notes if n[0]==57]
    assert all(n[0] in (50,57,62,65) for n in notes)
    attacks=[]
    for i,(_,on,off,_) in enumerate(group):
        bar=bisect_right(bass,on)-1
        age=on-bass[bar]
        phase=age/(bass[bar+1]-bass[bar])
        near=[dict(midi=m,lag=round(a-on,6)) for m,a,_,_ in notes if m>57 and abs(a-on)<=CLOSE]
        partner='simultaneous' if any(abs(n['lag'])<.001 for n in near) else 'staggered' if near else 'alone'
        # Summarize attack in a single 100 ms stereo window centered 75 ms
        # after the strike. The earlier room probe fixes the grid.
        t,d,a,u,f=min(rows,key=lambda row:abs(row[0]-(on+.075)))
        assert abs(t-(on+.075))<=HOP/2+1e-7
        entry=dict(level=level,index=i,bar=bar+1,on=on,off=off,d3Age=age,phase=phase,
                   upper=near,partner=partner,center=t,d3=d,a3=a,d4=u,f4=f,
                   aOverD3=a-d,aOverD4=a-u)
        attacks.append(entry)
    # Attribute an above-threshold frame to the most recent A3 onset at
    # the window center. Keep carried sounds and releases. This is timing
    # attribution only, not source identity for a window covering two hits.
    starts=[n[1] for n in group]
    windows=[[] for _ in attacks]
    for row in rows:
        i=bisect_right(starts,row[0])-1
        if i>=0:
            windows[i].append(row)
    hot=lambda d,a,u,f:a>FLOOR and a>d+MARGIN
    for event,win in zip(attacks,windows,strict=True):
        event['above']=spans(win,hot,bass)
        event['overAfterD3Reset']=round(
            HOP*sum(hot(d,a,u,f) and t>=bass[event['bar']] for t,d,a,u,f in win),6)
        event['overAfterA3Release']=round(HOP*sum(hot(d,a,u,f) and t>=event['off'] for t,d,a,u,f in win),6)
    total=spans(rows,hot,bass)
    assert abs(sum(v['above']['seconds'] for v in attacks)-total['seconds'])<1e-6
    return dict(level=level,hash=r['hash'],bass=bass[:6],cut=r['cut'],attacks=attacks,
        aOverD3=total,aOverD3ByMargin={k:spans(rows,lambda d,a,u,f:a>FLOOR and a>d+k,bass)['seconds']
                                      for k in (9,12,15)},
        aOverBothDs=spans(rows,lambda d,a,u,f:hot(d,a,u,f) and a>u+MARGIN,bass),
        allUpperOverD3=spans(rows,lambda d,a,u,f:min(a,u,f)>max(FLOOR,d+MARGIN),bass),
        d3BelowFloor=spans(rows,lambda d,a,u,f:d<FLOOR,bass),
        fOverD3=spans(rows,lambda d,a,u,f:f>max(FLOOR,d+MARGIN),bass))


def summary(rows):
    if not rows:
        return dict(n=0)
    def band(key):
        values=[r[key] for r in rows]
        return dict(min=min(values),median=median(values),max=max(values))
    return dict(n=len(rows),exposed=sum(r['above']['seconds']>0 for r in rows),
                aboveSecs=round(sum(r['above']['seconds'] for r in rows),6),
                secondsIntoBar=band('d3Age'), d3=band('d3'), a3=band('a3'), difference=band('aOverD3'))


if __name__=='__main__':
    frameBytes=(BASE/'frames.json').read_bytes()
    frames=json.loads(frameBytes)
    assert frames['session']==PIN and frames['columns']==['center','D3','A3','D4','F4']
    assert frames['hop']==HOP and frames['width']==.1 and frames['sr']==44100
    files={}
    results=[inspect(r,files) for r in frames['results']]
    if '--live' in sys.argv:
        live(files)
    returns=[r for item in results for r in item['attacks'] if r['index']]
    groups={}
    for name,condition in [('all',lambda r:True),('firstHalf',lambda r:r['phase']<.5),
                           ('secondHalf',lambda r:r['phase']>=.5),('firstSecond',lambda r:r['d3Age']<1),
                           ('secondSecond',lambda r:1<=r['d3Age']<2),('later',lambda r:r['d3Age']>=2)]:
        cells=groups[name]={}
        for partner in ['all','alone','simultaneous','staggered']:
            subset=[r for r in returns if condition(r) and (partner=='all' or partner==r['partner'])]
            cells[partner]=summary(subset)
        print(name,{k:[v.get(t) for t in ('n','exposed','aboveSecs')] for k,v in cells.items()})
    for d in results:
        print(d['level'], d['aOverD3ByMargin'],d['aOverBothDs']['seconds'],d['allUpperOverD3']['seconds'])
    save('returns.json',dict(session=PIN,framesSHA256=sha256(frameBytes).hexdigest(),
        description='Stereo RMS over 100 ms, 25 ms hop. Event levels are centered 75 ms after each strike '
                    'at the nearest stored center. A3 exceeds -55 dBFS and D3 by more than 12 dB. '
                    'Groups exclude the first attack. Partner refers to a new D4 or F4 within 100 ms, '
                    'with simultaneous reserved for under 1 ms. Attribution uses latest A3 by window center.',
        groups=groups,results=results))
