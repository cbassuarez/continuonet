"""Coverage of freshly struck thirds and fifths under the existing one-quarter exclusion rules."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import json
HERE=Path(__file__).resolve().parent
SOURCE=HERE.parents[2]/'local/specials/divisions/contrast'
digest=lambda p:sha256(p.read_bytes()).hexdigest()
PINS={
    'op01':'d96892d373ee3bb77b1705a8921ef12176d4f761a1cc2753aa474e01113edd92',
    'op03':'5062f9981d51ad9fe1009128e09bbfc4dac6e20cc0095f0118edeecdba27680f',
    'peri':'13e5e7f365d15bb2c0866a309f91150a5bf5a80b8d7b25c3e55f8f6c33531942'}
def count(rows):
    c=Counter()
    for r in rows:
        c['cadences']+=1
        if not r['after']:continue
        c['covered']+=1
        root=r['bass'][1]%12
        third=4 if r['quality']=='M' else 3
        parts=r['after']['curves']
        common=any(p['midi'][0]%12==root and p['sounding'][0]<0 for p in parts.values())
        falling=r['descending_mi']
        c['held']+=int(common)
        c['semitone']+=int(falling)
        c['both']+=int(common and falling)
        for q in parts.values():
            m,t=q['midi'],q['sounding']
            assert len(m)==len(t)==q['attacks']+1 and t[0]<=0 and all(0<u<1 for u in t[1:])
            degree=(m[0]-root)%12
            if t[0]!=0 or degree not in (7,third):continue
            c['eligible']+=1
            c['third' if degree==third else 'fifth']+=1
            c['new_attack']+=int(len(m)>1)
            turn=len(m)>2 and m[2]==m[0] and abs(m[1]-m[0]) in (1,2)
            late=turn and t[1]>r['landing']/5
            c['return']+=int(turn)
            c['late']+=int(late)
            c['late_observable']+=int(r['landing']<5)
            for flag,label in ((common,'held'),(falling,'semitone'),(common and falling,'both')):
                if flag:
                    c[label+'_hosts']+=1
                    c[label+'_returns']+=int(turn)
    return c
def main():
    data=[]
    for n,h in PINS.items():
        f=SOURCE/(n+'.jsonl')
        assert digest(f)==h
        data.extend(map(json.loads,f.read_text().splitlines()))
    def breakdown(rows):
        return {a+'-'+q:count([r for r in rows if (r['kind'],r['quality'])==(a,q)])
            for a in ('HC','tonic','localV') for q in ('M','m')}
    assert all(r['kind'] in {'HC','tonic','localV'} and r['quality'] in {'M','m'} for r in data)
    report=dict(total=breakdown(data),sources={k:breakdown([r for r in data if r['source']==k]) for k in PINS},
                pins=PINS,ledger=digest(SOURCE/'sources.json'),code=digest(Path(__file__)),plan=digest(HERE/'PLAN.md'))
    (HERE/'coverage.json').write_text(json.dumps(report,indent=1)+'\n')
    for k,v in report['total'].items():print(k,*(v[x] for x in ('cadences','covered','held','semitone','both','eligible','new_attack','return','late','late_observable')))
if __name__=='__main__':main()
