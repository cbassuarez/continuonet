"""R043 frozen capture only. No reader imports, new calls or edits."""
from bisect import bisect_right
from functools import cache
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OUT=ROOT/'local/round044/support'
SOURCE=ROOT/'pretrain/round043/transfer'
PIN='5274c6a4e195947ecb8774303fa909e138cd655c10cc71e85369bb7f499129d4'
MS=960_000   # microseconds times PPQ per millisecond


def digest(raw):
    return sha256(raw).hexdigest()


def load(path, expected):
    raw=path.read_bytes()
    assert digest(raw)==expected
    return json.loads(raw)


def clock(tempo):
    ticks,mpbs=zip(*tempo)
    assert ticks[0]==0 and tuple(sorted(set(ticks)))==ticks and min(mpbs)>0
    elapsed=[0]
    for j in range(1,len(ticks)):
        elapsed.append(elapsed[-1]+(ticks[j]-ticks[j-1])*mpbs[j-1])
    @cache
    def time(k):
        j=bisect_right(ticks,k)-1
        assert j>=0
        return elapsed[j]+(k-ticks[j])*mpbs[j]
    return time


def spans(lo,hi,*groups):
    # Preserve separate attacks. No acoustic tails or implicit sustains.
    if hi<=lo:
        return []
    out=[(lo,hi)]
    for group in groups:
        out=[(max(x,a),min(y,b)) for x,y in out for a,b in group if x<b and y>a]
    return sorted(out)


def longest(time,group):
    return max((time(b)-time(a) for a,b in group),default=0)


def ms(n):
    return round(n/MS,6)


def measure(time,lo,hi,contacts):
    hits=spans(lo,hi,contacts)
    assert hits and all(a[1]<=b[0] for a,b in zip(hits,hits[1:]))
    width=time(hi)-time(lo)
    total=sum(time(b)-time(a) for a,b in hits)
    return dict(segments=hits,total=ms(total),longest=ms(longest(time,hits)),
                fraction=round(total/width,7),lead=ms(time(hits[0][0])-time(lo)),
                tail=ms(time(hi)-time(hits[-1][1])),
                gaps=[ms(time(b)-time(a)) for (_,a),(b,_) in zip(hits,hits[1:])])


def side(time,lo,hi,notes,held,bass,keys):
    exact={'bass':notes(bass,0),'held':[held],'root':notes(keys['root']),
           'third':notes(keys['third']),'sixth':notes(keys['sixth'])}
    line={name:measure(time,lo,hi,x) for name,x in exact.items()}
    def joint(*labels):
        return spans(lo,hi,*(exact[name] for name in labels))
    common=('bass','third','sixth')
    groups=dict(strict=joint('held',*common),pitch=joint('root',*common),
                upper=joint('held','third','sixth'),bass=joint('held','bass'),
                third=joint('held','third'),sixth=joint('held','sixth'),
                moving=joint(*common),any_upper=joint('root','third','sixth'))
    dur={name:ms(longest(time,g)) for name,g in groups.items()}
    assert dur['pitch']>=dur['strict'] and dur['upper']>=dur['strict']
    # Compare the last release of each other key to the anchored start.
    # This bound ignores late attacks. Only strict intersection proves overlap.
    last={k:line[k]['segments'][-1][1] for k in common}
    cutoff=min(last.values())
    limits=sorted(k for k in last if last[k]==cutoff)
    return dict(width=ms(time(hi)-time(lo)),line=line,joint=dur,strict=groups['strict'],
                pitch=groups['pitch'],first_out=limits,
                last_exit_from_anchor=ms(time(cutoff)-time(max(lo,held[0]))))


def alone(time,lo,t,hi,held,contacts):
    # Continuous time touching only the held key on either side, bounded
    # by the actual crossing contact and clipped to these two events.
    p=max([max(held[0],lo)]+[min(t,b) for a,b in contacts if a<t])
    q=min([min(held[1],hi)]+[max(t,a) for a,b in contacts if b>t])
    return dict(before=ms(time(t)-time(p)),after=ms(time(q)-time(t)),total=ms(time(q)-time(p)))


def motion(time,lo,t,hi,notes,x,y,mark):
    a=max(b for a,b in notes(x) if a<t and b>lo)
    b=min(a for a,b in notes(y) if b>t and a<hi)
    assert mark['start']==x and mark['finish']==y
    through=[]
    if mark['shape']=='through' and mark['interior']==1:
        through=[(start,end,p) for p in range(y+1,x)
                 for start,end in notes(p) if lo<start<t and start<b and end>a]
    residual=None
    if len(through)==1:
        aa,bb,_=through[0]
        residual=ms(max(0,time(aa)-time(a),time(b)-time(bb)))
    return dict(from_key=x,to_key=y,release=ms(time(a)-time(t)),attack=ms(time(b)-time(t)),
                signed_gap=ms(time(b)-time(a)),shape=mark['shape'],
                passing=through,via_max_gap=residual)


def inspect(rec,job,slot,root):
    a,b=rec['structure'][slot:slot+2]
    assert b['b']%12==root and b['b']+1==a['b']
    lo,t,hi=[round(v*960) for v in (a['t'],b['t'],b['t']+b['d'])]
    assert lo<t<hi and lo+round(a['d']*960)==t
    mark,=[r for r in rec['marks'] if r['slot']==slot]
    assert mark['join']==t and not mark['faults'] and rec['by_join'][str(slot)] is True
    right=rec['rows']
    @cache
    def notes(pitch,track=2):
        return sorted((r['tick'],r['end']) for r in right if r['track']==track
                      and r['pitch']==pitch and r['tick']<hi and r['end']>lo)
    before,after,ranks={},{},{}
    shifts={'root':0,'third':-1 if job['degree']=='V' else -2,'sixth':-3}
    for x,y,trace in zip(a['voicing'],b['voicing'],mark['lines'],strict=True):
        name={0:'root',5:'third',10:'sixth'}[(x-root)%12]
        assert y-x==shifts[name] and trace['fixed']==(name=='root')
        before[name],after[name],ranks[name]=x,y,trace
    m=before['root']
    anchor,=[r for r in right if r['track']==2 and r['pitch']==m and r['tick']<t<r['end']]
    held=(anchor['tick'],anchor['end'])
    time=clock(rec['tempo'])
    before_side=side(time,lo,t,notes,held,a['b'],before)
    after_side=side(time,t,hi,notes,held,b['b'],after)
    motion_rows={name:motion(time,lo,t,hi,notes,before[name],after[name],ranks[name])
                 for name in ('third','sixth')}
    def isolated(upper):
        return alone(time,lo,t,hi,held,[(v['tick'],v['end']) for v in right if v is not anchor
                      and (not upper or v['track']==2) and v['tick']<hi and v['end']>lo])
    # Did a previous strike already establish the exact chord?
    early=spans(lo,max(lo,held[0]),notes(a['b'],0),*(notes(p) for p in before.values()))
    assert not early or max(b for _,b in early)<=held[0]
    return dict(index=rec['index'],slot=slot,bounds=[lo,t,hi],anchor=anchor,
                keyboard=job['cfg']['instrument'],degree=job['degree'],role=mark['clause'],
                mode=rec['new'].get('rehearsal43',{}).get('mode','original'),
                root_shape=ranks['root']['shape'],early=ms(longest(time,early)),
                isolated_upper=isolated(True),isolated_all=isolated(False),
                sides={'approach':before_side,'arrival':after_side},motion=motion_rows)


def read():
    raw=load(ROOT/'local/round043/transfer/player-5e8929a885f9.json',PIN)
    info=load(SOURCE/'frozen.json',raw['frozen'])
    jobs=load(SOURCE/'panel.json',info['panel'])
    result=[]
    for i,(rec,job) in enumerate(zip(raw['results'],jobs,strict=True)):
        expected=info['designs'][job['design']]
        assert i==rec['index'] and rec['status']=='played' and rec['complete'] is True
        assert rec['recognized']==expected['approaches']
        assert digest(json.dumps(rec['rows'],sort_keys=True).encode())==rec['fingers']
        for slot in expected['approaches']:
            result.append(inspect(rec,job,slot,expected['root']))
    assert len(result)==240
    return result


if __name__=='__main__':
    assert __debug__ and sys.dont_write_bytecode
    rows=read()
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'joins.json').write_text(json.dumps(rows,sort_keys=True,allow_nan=False)+'\n')
    print('joins',len(rows))
