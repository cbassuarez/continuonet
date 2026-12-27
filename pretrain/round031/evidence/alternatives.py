"""Count lower returns at previously named training sites and unannotated keyboard resources."""
from collections import Counter
from hashlib import sha256
import gzip,json
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from count import LOCAL,ROOT,load,support,R27
import fit_returns

R01='737969344f43f56b49a81a9ad1f731c05e391d274ccfafa5b8b0529dcdb89070'
R27EVENTS='99ee94fd9dbd57e4b6f8fd33f4c880e3e155063eb25640ecdf0919bb46b7d4c7'


def performance():
    # The strict S01 detector never observes a last attack and excludes bass above 57.
    source=load(LOCAL/'specials/acord-returns.json',R01)
    official=json.loads((ROOT/'pretrain/specials/returns.json').read_bytes())
    assert fit_returns.estimate(source)==official['all']
    lower=[r for r in source if r['interval']<0]
    assert fit_returns.estimate(lower)==official['lower']
    hits={(r['work'],r['player'],r['take'],r['event']) for r in source}
    down={(r['work'],r['player'],r['take'],r['event']) for r in lower}
    assert len(hits)==len(source)
    candidates={1:{'possible_fifth':141,'internal_home':128,'final_home':159},
                2:{'possible_fifth':58,'internal_home':92,'final_home':124}}
    rows={}
    total=0
    for (w,player,take),ns,score,idx,manual in fit_returns.inputs(LOCAL/'work/acord.zip'):
        assert w in (1,2,3)
        events=list(score)
        anchor=set()
        valid=set()
        for i,j in zip(events,events[1:]):
            if i not in idx or j not in idx:
                continue
            k=idx[i]
            pitch,on,_=ns[k]
            assert pitch==score[i][0]
            if pitch<=57 and ns[idx[j]][1]-on>=.30:
                anchor.add(i)
                if not any(p<pitch and t<=on and t+d>on+.015 for p,t,d in ns[:k]):
                    valid.add(i)
        total+=len(anchor)
        assert all(i in valid for wid,m,n,i in hits if (wid,m,n)==(w,player,take))
        for kind,i in candidates.get(w,{}).items():
            for step,role in ((-2,'early'),(-1,'approach'),(0,'arrival')):
                j=events[events.index(i)+step]
                row=rows.setdefault((w,kind,role),Counter())
                row['takes']+=1
                row['anchor']+=j in anchor
                row['eligible']+=j in valid
                row['hits']+=(w,player,take,j) in hits
                row['lower']+=(w,player,take,j) in down
                row['manual_eligible']+=manual and j in valid
    assert total==official['counts']['anchors']
    return dict(source_sha256=fit_returns.DIGEST,rows_sha256=R01,
                lower={k:v for k,v in official['lower'].items()if k!='timing_ms'},
                all={k:v for k,v in official['all'].items()if k!='timing_ms'},
                selected=[dict(work=w,kind=kind,role=role,**c)for (w,kind,role),c in rows.items()])


def unannotated():
    # Check the full source hash but only parse R027 training rows.
    metadata=load(LOCAL/'round027/bass/audit.json',R27)
    allowed={name for name,r in metadata.items() if name.startswith('pdmx/') and r['fold']=='train'
             and not r.get('reject') and r['group']!='BWV906'}
    digest=sha256()
    stack=[]
    with gzip.open(LOCAL/'round027/bass/events.jsonl.gz','rb') as f:
        for raw in f:
            digest.update(raw)
            if b'"fold":"train"' not in raw or b'"file":"pdmx/' not in raw:
                continue
            r=json.loads(raw)
            if r['file'] not in allowed:
                continue
            x=r['x']
            ready=support(x)
            strict=ready and x['bass']<=64 and all(x[k] is not None and 35<=x[k]<=64 for k in ('prev','nxt'))
            stack.append((r['group'],r['label'],ready,strict))
    assert digest.hexdigest()==R27EVENTS
    assert sum(metadata[n]['attacks'] for n in allowed)==len(stack)
    def count(items):
        return dict(hosts=len(items),groups=len({k for k,l,*_ in items}),
                    marked=sum(l!='plain'for k,l,*_ in items),marked_groups=len({k for k,l,*_ in items if l!='plain'}),
                    mordents=sum(l=='mordent'for k,l,*_ in items),mordent_groups=len({k for k,l,*_ in items if l=='mordent'}))
    return dict(rows_sha256=R27EVENTS,files=len(allowed),all=count(stack),
                screen=count([v for v in stack if v[2]]),strict=count([v for v in stack if v[3]]))


if __name__=='__main__':
    assert __debug__
    print(json.dumps(dict(acord=performance(),pdmx=unannotated()),sort_keys=True,indent=1))
