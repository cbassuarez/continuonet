"""Paired, 5-pass, single seed per fresh exercise. No fit, retry or grading."""
from run import *
from types import SimpleNamespace as NS
import shadow, assess10

TEST=[
 ('slope','F','4/4','Bb2*2 C3*2 | D3:65*4 | C3:4-3*4 | F2*3 G2*1'),
 ('lift','G','3/4','G2*3 | E3:65*3 | D3:4-3*3 | B2:6*2 C3*1'),
 ('fall','D','2/4','F#3:6*1 D3*1 | B2:65*2 | A2:4-3*2 | G2*2'),
 ('window','Eb','3/4','G2*1 Ab2*2 | C3:65*3 | Bb2:4-3*3 | Eb3*3'),
 ('join','G','4/4','C3*4 | E3:6-5*4 | D3:4-3*4 | B2*2 A2*2'),
 ('return','C','3/4','G2:4-3*3 | D3*2 F3*1 | A2:65*3'),
 ('upper','C','4/4','F3*1 D3*3 | C3:7*4 | G2:4-3*4 | A2*2 F3*2'),
 ('lower','F','2/4','C3*1 D3*1 | F2:7*2 | C3:4-3*2 | A2*1 Bb2*1'),
 ('explicit','F','3/4','F2*3 | D3:65*3 | C3:54-53*3 | G2*3'),
 ('ordinary','D','3/4','A2*2 B2*1 | D3*3 | A2:4-3*3 | G2*3'),
 ('alternative','G','4/4','D3*2 E3*2 | A2:6*4 | D3:4-3*4 | G2*4'),
 ('full','G','3/4','B2*2 A2*1 | G2:753*3 | D3:4-3*3 | C3*3'),
]

def proof(p):
    raw=reader.verified24(p)
    checks=assess10.validate(raw,p)
    notes,tempo,ppq=keyaudit.decode(raw)
    slots=[NS(**s) for s in p['structure']]
    path=[s.voicing for s in slots]
    cp=voices.audit(slots,path)
    assert not cp['unprepared'] and not cp['parallels']
    stats=sonority9.analyze(raw,p)['summary']
    for k in ['missing','hard','unresolved','unprepared']:assert not stats[k],k
    evidence=[]
    for j,(pc,dest) in shadow.mark(slots).items():
        i,k=j-1,j+1
        rank=next(r for x,_,m,n,r in cp['required_motion'] if x==j and m==pc and n==dest)
        x,y=path[j][rank],path[k][rank]
        assert path[i][rank]==x and x-y in (1,2)
        t,u=(round(slots[l].t*ppq) for l in (j,k))
        held=[a for a,b,m,h in notes if h==2 and m==x and a<t and b==u]
        assert len(held)==1 and sum(a==u and h==2 and m==y for a,b,m,h in notes)==1,'key not carried'
        assert not any(t<=a<u and h==2 and m==x for a,b,m,h in notes)
        row=dict(slot=j,rank=rank,grips=path[i:k+1],on=held[0],boundary=t,step=u)
        pair=shadow.support23.dyad(path[j],slots[j])
        if pair:
            fifth=[(a,b,m) for a,b,m,h in notes if h==2 and m==pair[1] and a<u<b]
            assert len(fifth)==1,'fifth not held'
            row['fifth']=fifth[0]
        evidence.append(row)
    assert evidence
    return dict(midi=hashlib.sha256(raw).hexdigest(),proof=evidence,checks=checks)

def study():
    out={'archive':pin['after_sha256'],'cases':{}}
    for i,case in enumerate(TEST):
        c=config(case,76930+i)
        r=trace(c)
        item=out['cases'][case[0]]=dict(setup=c)
        if 'midi' in r:
            item.update(result='unchanged',midi=r['midi'])
        else:
            item.update(failed=r['failed'],initial=r['paths'][:1],stages=r['stages'][:1])
            if not r['stages'] or not any(z['cp'] or z['summary']['unprepared'] for z in r['stages']):
                item.update(result='outside')
            else:
                item['draws']=[]
                try:
                    with shadow.shadow(item['draws']):
                        p=reader.chains(**c)
                    item.update(**proof(p),result='recovered')
                except (ValueError,AssertionError) as exc:item.update(result='refusal',reason=str(exc)[:500])
        print(case[0],item['result'],item.get('reason','')[:240],flush=True)
        (HERE/f'study{VER}.json').write_text(json.dumps(out,default=lambda x:x.item(),indent=1))
if __name__=='__main__':study()
