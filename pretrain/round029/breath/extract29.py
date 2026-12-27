"""Pinned ACoRD anchors. No raw music is saved."""
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json,sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OUT=ROOT/'local/round029/breath'
sys.path[:0]=[str(HERE),str(ROOT/'pretrain/round022/movement')]
import entry29 as model
import extract22 as source
PINS={
    'pretrain/round022/movement/extract22.py':'737b1c8bcb04a45c9705bb092373420813a73e295fadeecce224dd5336b12a6f',
    'player/align.py':'cd5e7578e85f2f32db9ce0349c51e2f8225802116704a3ee65fee9932bd7ba20',
    'player/corpus.py':'5b50d92d4b4f39f34fec3351490c07cb7409eff9e99eb52fceb85a04312799ec',
    'player/legacy/score.py':'31dc359e9392627590831679d3b958e5d1407ba4b353311b52a1d8633fdd2647',
    'local/work/acord.zip':source.EXPECTED}


def write(path,r):
    path.write_text(json.dumps(r,sort_keys=True,indent=1,allow_nan=False)+'\n')


def score(s):
    return [dict(b=e['b'],d=e['d'],accent=int(e['accent']),connected=e['do'] is not None,
                 family=e['parts'][0]['fam'],pcs=e['parts'][0]['tones'],
                 end_family=e['parts'][-1]['fam'],end_pcs=e['parts'][-1]['tones'],
                 figures=tuple((p['fam'],p['d'],tuple(p['tones'])) for p in e['parts'])) for e in s]


def read():
    for name,digest in PINS.items():
        assert sha256((ROOT/name).read_bytes()).hexdigest()==digest
    scores,events,takes,bass,align=source.inputs(source.ARCHIVE)
    assert len(takes)==175 and len(bass)==35
    for key,raw in sorted(takes.items()):
        w,player,take=key
        links=bass[key] if key in bass else align(events[w],raw)
        linked=defaultdict(list)
        for i,j in links:
            linked[i].append(j)
        marked={j for i,j in links}
        notes=[(m,round(a*1e6),round((a+d)*1e6)) for m,a,d in raw]
        freq=Counter((m,a) for m,a,b in notes if b>a)
        contacts=[v for j,v in enumerate(notes) if j not in marked and v[2]>v[1]]
        plan=score(scores[w])
        anchors=[]
        for s in scores[w]:
            at=None
            if len(linked[s['id']])==1:
                m,a,b=notes[linked[s['id']][0]]
                if m==s['b'] and freq[m,a]==1 and b>a:
                    at=(a,b)
            anchors.append(at)
        yield key,plan,anchors,contacts,notes,key in bass


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    rows=[]
    stats=defaultdict(Counter)
    sites={}
    for (work,player,take),plan,anchors,contacts,notes,manual in read():
        stages=model.phase(plan)
        sites[work]=dict(zip(model.PHRASE,map(sum,zip(*stages))))
        counts=stats[work]
        for i in range(1,len(plan)):
            x,why=model.before(plan,stages,i,anchors,contacts)
            counts[why or 'used']+=1
            if why:
                continue
            cut=anchors[i][0]
            first=model.first(contacts,plan[i]['b'],cut)
            at=max(b for m,a,b in notes if a<cut)
            all_gap=max(0,cut-at)
            lead=x[len(model.CLOCK)]
            gap=None if first is None else lead+first/1000
            rows.append(dict(work=work,player=player,take=take,site=i,x=x,
               y=model.category(first),wait=None if first is None else first/1000,
               gap=gap,all_gap=all_gap/1000,manual=manual))
    raw=json.dumps(rows,separators=(',',':'),allow_nan=False).encode()
    (OUT/'examples.json').write_bytes(raw)
    report=dict(pins=PINS,sha256=sha256(raw).hexdigest(),counts=stats,sites=sites,rows=len(rows),
        labels={w:Counter(model.BINS[r['y']] for r in rows if r['work']==w) for w in sites})
    write(HERE/'inventory.json',report)
    print(stats,report['labels'],sites,flush=True)


if __name__=='__main__':
    main()
