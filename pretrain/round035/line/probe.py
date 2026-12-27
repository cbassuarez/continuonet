"""Compare coincident pitch class, register and guide rank on the two moving lines."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import types
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
STRESS=ROOT/'pretrain/round034/stress'
PLAYER=ROOT/'local/round034/player-8b73aed4d16c'
replay=types.SimpleNamespace(**runpy.run_path(str(STRESS/'replay.py')))


def acquire():
    assert replay.file(STRESS/'replay.py')=='4e9f0f5ea0a1d763c0458c13f2ec1862e7794802fb597550775e38948d9606f3'
    assert replay.file(STRESS/'gaps.json')=='9677e2292ad4b3df0bb48ec7548f7489441f93c69525b29baed24d602d02a83e'
    selected=json.loads((STRESS/'gaps.json').read_bytes())
    tasks=list(replay.requests())
    data=replay.OUT/'8b73aed4d16c.jsonl'
    assert replay.file(data)==selected['observations']
    header,*records=map(json.loads,data.read_bytes().splitlines())
    assert replay.setup(PLAYER,tasks)==header
    import reader,keyaudit,substitution15
    from r028 import ground28
    from r024.voices import voices24
    for item in selected['cases']:
        index=item['index']
        q=item['request']
        saved=records[index]['result']
        assert q==tasks[index]['config']==records[index]['config']
        p=reader.chains(**q)
        midi=reader.verified24(p)
        assert sha256(midi).hexdigest()==item['midi']==saved['midi']
        notes,tempo,ppq=decoded=keyaudit.decode(midi)
        assert ppq==960 and keyaudit.scan(*decoded)['passed']
        assert substitution15.verify(*decoded,p['fingering']['assignments'])
        assert replay.digest(dict(notes=notes,tempo=tempo,assignments=p['fingering']['assignments']))==replay.digest(saved['geometry'])
        rows=voices24.audit(p)['rows']
        actions={(round(n['on']*960),round(n['end']*960),n['m']):(row,j) for j,(n,row) in enumerate(zip(p['actions'],rows,strict=True)) if n['hand']=='R'}
        assert set(actions)=={(a,b,m)for a,b,m,h in notes if h==2}
        slots=p['structure']
        for missed in item['missing']:
            t=missed['join']
            i,=[j for j,r in ground28.written(p,{}).items() if round(slots[j+1]['t']*960)==t and r['degree']==missed['degree']]
            a,b=slots[i:i+2]
            start,end=round(a['t']*960),round((b['t']+b['d'])*960)
            contacts=[(u,v,m,*actions[u,v,m])for u,v,m,h in notes if h==2 and u<end and v>start]
            yield index,item['midi'],missed,i,a,b,start,t,end,contacts,keyaudit.clock(tempo)


def measure(index,midi,r,i,a,b,l,t,h,keys,clock):
    early=t+(h-t)//5
    root=b['b']%12
    major=r['degree']=='V'
    third=(root+(4 if major else 3))%12
    other=(root+(3 if major else 4))%12
    assert third==b['degrees'][3] and root==8 and early-t==384
    sounding=sorted(m for u,v,m,_,_ in keys if u<=early<v)
    classes={m%12 for m in sounding}
    assert (third in classes and other not in classes)==('arrival third' not in r['faults'])

    def active(m,left,right):
        return sorted(k for k in keys if k[2]==m and k[0]<right and k[1]>left)
    def coverage(m,left,right):
        return sum(min(v,right)-max(u,left) for u,v,*_ in active(m,left,right))
    def delay(tick):
        return round((clock(tick)-clock(t))/960000,2)
    def line(d,e,step,name):
        # The two downward steps of ground28.reserve, independently of any G# hold.
        j,x=next((j,k) for j,k in enumerate(a['voicing']) if k%12==a['degrees'][d])
        y=x+step
        assert y%12==b['degrees'][e] and x%12==(root+(5 if d==3 else 10))%12
        rank,z=next((j,k) for j,k in enumerate(b['voicing']) if k%12==y%12)
        same=b['voicing'][j]
        src=active(x,l,t)[-1]
        arrival=active(z,t,h)[0]
        guide=active(same,t,h)[0]
        assert any(v['slot']==i and v['voice']==f'v{j}' and v['delta']==same-x and v['to']==guide[4]
                   for v in src[3]['links'])
        assert arrival[3]['voice']==f'v{rank}'
        cover=[coverage(x,l,t),coverage(y,t,h)]
        enough=5*cover[0]>=t-l and 5*cover[1]>=h-t
        assert (same==y and enough)==(name not in r['faults'])
        alt=[[m,u-t,v-t,n['voice']] for u,v,m,n,_ in keys
             if u<t and v>l and m%12==x%12 and m!=x]
        return dict(source=x,rank=j,reserved=y,rank_destination=same,
                    degree_destination=z,degree_rank=rank,octave_difference=(z-y)//12,
                    key_at_probe=[m for m in sounding if m%12==y%12],
                    coverage_ticks=cover,meets_duration=enough,
                    departure_off=src[1]-t,arrival_on=arrival[0]-t,arrival_ms=delay(arrival[0]),
                    other_sources=alt)
    # Endpoint test uses the last and first played contacts, including divisions.
    # Do not compress intervening notes as in the guide links above.
    assert all(n['voice'] in ('v0','v1','v2') and not u<t<v for u,v,_,n,_ in keys)
    edges=[]
    for rank in range(3):
        part=sorted(k for k in keys if k[3]['voice']==f'v{rank}')
        assert all(x[1]<=y[0] for x,y in zip(part,part[1:]))
        last=max(k for k in part if k[1]<=t)
        first=min(k for k in part if k[0]>=t)
        edges.append([last[2],first[2],last[1]-t,first[0]-t])
    return dict(index=index,midi=midi,join=t,degree=r['degree'],edges=edges,lengths=[t-l,h-t],
                probe_ms=delay(early),third_ok=third in classes and other not in classes,
                fifth_present=b['degrees'][5] in classes,
                third=line(3,3,-1 if major else -2,'third line'),
                sixth=line(6,5,-3,'sixth line'))


def main():
    rows=[measure(*args) for args in acquire()]
    assert len({r['index'] for r in rows})==6 and len(rows)==10
    print(json.dumps(rows,indent=1,allow_nan=False,default=lambda x:x.item()))


if __name__=='__main__':
    main()
