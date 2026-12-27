"""Post-panel audit of the ten interrupted sevenths, with separate offline contact checks."""
from pathlib import Path
from collections import Counter
import json
import runpy
import types

HERE=Path(__file__).resolve().parent
api=types.SimpleNamespace(**runpy.run_path(str(HERE/'replay.py')))
TARGET='8b73aed4d16c'

def possible(geometry,pairs):
    """Offline diagnostic only. Merge two attacks of one key, leaving every other interval unchanged."""
    import keyaudit,substitution15
    notes=list(map(tuple,geometry['notes']))
    rows={(v['tick'],v['pitch'],v['track']):v for v in geometry['assignments']}
    retained=True
    for (a,b,m,h),(x,y,k,v) in pairs:
        assert m==k and h==v==2 and b<=x
        notes.remove((a,b,m,h))
        notes.remove((x,y,k,v))
        notes.append((a,y,m,h))
        old=rows[a,m,h]
        other=rows.pop((x,k,v))
        retained &= (old['finger']==other['finger'] and 'transfer' not in other and 'transfer' not in old)
        rows[a,m,h]=dict(old,end=y)
    raw=sorted(notes),geometry['tempo'],960
    keys=keyaudit.scan(*raw)['passed']
    keep=retained and substitution15.verify(*raw,list(rows.values()))
    solution=substitution15.solve(*raw)
    fits=solution['passed'] and substitution15.verify(*raw,solution['assignments'])
    return dict(keys=keys,same_fingers=keep,solved=fits,errors=solution['failures'][:1])

def measurement(p,join,geo):
    import keyaudit
    slots=p['structure']
    j,=[i for i,r in enumerate(slots) if round(960*r['t'])==join]
    before,after=slots[j-1:j+1]
    assert before['text']=='763' and before['degrees'][7]==after['b']%12==8
    lo,hi=round(before['t']*960),round(960*(after['t']+after['d']))
    action={(round(x['on']*960),x['m']):x['kind'] for x in p['actions']}
    matching=[n for n in geo['notes'] if n[2]%12==8 and n[0]<hi and n[1]>lo]
    bass=[n for n in matching if n[0]==join and n[3]==0]
    assert len(bass)==1 and bass[0][2]==44
    upper=[n for n in matching if n[3]==2]
    assert not any(a<join<b for a,b,k,h in matching)
    left=[n for n in upper if n[1]<=join]
    right=[n for n in upper if n[0]>=join]
    keys={n[2] for n in left}&{n[2] for n in right}
    assert keys=={68}
    prior=max(n for n in left if n[2]==68)
    next_=min(n for n in right if n[2]==68)
    last=max(left,key=lambda n:n[1])
    ticks=keyaudit.clock(geo['tempo'])
    elapsed=lambda a,b:round((ticks(b)-ticks(a))/960000,3)
    route,=[a for a in p['round024']['details']['approaches'] if a['join']==join]
    assert 'held seventh' in route['faults']
    pitches=[]
    for slot in (before,after):
        i,=[i for i,m in enumerate(slot['voicing']) if m%12==8]
        pitches.append([i,slot['voicing'][i]])
    pair=(prior,next_)
    return dict(join=join,clause=route['clause'],degree=route['degree'],faults=route['faults'],
                ranked_pitch=pitches,bass=bass[0],upper=[[*n,action[n[0],n[2]]] for n in upper],
                last_pitch=last[2],gap_ms=elapsed(prior[1],next_[0]),
                pitch_class_gap_ms=elapsed(last[1],next_[0]),after_ms=elapsed(join,next_[0]),
                before_ms=elapsed(prior[1],join),simple_merge=possible(geo,[pair])),pair

def main():
    player=api.ROOT/('local/round034/player-'+TARGET)
    data=api.OUT/(TARGET+'.jsonl')
    saved=json.loads((HERE/(TARGET+'.json')).read_bytes())
    assert api.file(data)==saved['pins']['observations']
    header,*rows=map(json.loads,data.read_bytes().splitlines())
    assert api.setup(player,list(api.requests()))==header
    import reader
    cases=[]
    for j,row in enumerate(rows):
        result=row['result']
        misses=[s['at'] for s in result['sevenths'] if not s['contacts']]
        if not misses:continue
        q=row['config']
        p=reader.chains(**q)
        midi=reader.verified24(p)
        assert api.hash_bytes(midi)==result['midi']
        audit=p['round024']['ground28']
        assert not audit['selected'] and audit['refusals']
        geo=result['geometry']
        obs,pairs=zip(*(measurement(p,t,geo) for t in misses))
        cases.append(dict(index=j,request=q,midi=result['midi'],refusals=audit['refusals'],
                          missing=obs,all_merged=possible(geo,pairs)))
    windows=[w for c in cases for w in c['missing']]
    assert len(cases)==6 and len(windows)==10
    totals=dict(requests=len(cases),midi=len({c['midi'] for c in cases}),joins=len(windows),
                unique_windows=len({(c['midi'],w['join']) for c in cases for w in c['missing']}),
                ranked_pitch=Counter(str(w['ranked_pitch']) for w in windows),
                same_fingers=sum(w['simple_merge']['same_fingers'] for w in windows),
                physical=sum(w['simple_merge']['keys'] and w['simple_merge']['solved'] for w in windows))
    output=dict(observations=api.file(data),script=api.file(Path(__file__)),totals=totals,cases=cases)
    (HERE/'gaps.json').write_text(json.dumps(output,indent=1,sort_keys=True)+'\n')
    print(totals)
    for c in cases:
        print(c['index'],c['refusals'],c['all_merged'])
        for w in c['missing']:
            print(w['join'],w['gap_ms'],w['pitch_class_gap_ms'],w['after_ms'],w['simple_merge'])

if __name__=='__main__':main()
