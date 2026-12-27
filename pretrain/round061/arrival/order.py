"""Post-hoc matched positive controls with the literal upper order in both qualities."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from check import *

def main():
    meta=get(D.parent/'candidate.json')
    assert meta['parent']==SEAL
    pth=ROOT/'local/round061'/meta['source']
    init(pth,meta['after_sha256'])
    import reader,keyaudit
    from r061 import arrival61 as a
    inputs=get(PRE/'round045/transfer/panel.json')
    examples=[]
    for k in (56,57,58,59):
        cfg=inputs[k]['cfg']
        _,old,_=load('prior')[k]
        q=reader.chains(**cfg)
        test=compare(old,q,None)
        assert not test['edits'] and not test['after']['checks']
        i=5
        s,r=q['structure'][i:i+2]
        assert s['b']==44 and r['b']==43
        assert tuple(s['voicing'])==(55,60,65)
        assert tuple(r['voicing'])==(55,71-12 if inputs[k]['degree']=='V' else 70-12,62)
        doc=reader.performance(q)
        start,edge,end=[round(960*v) for v in (s['t'],r['t'],r['t']+r['d'])]
        t,=[n for n in doc['contacts'] if n['pitch']==55 and n['track']==2 and n['start']<edge<n['stop']]
        join=next(x for x in test['after']['joins'] if x['i']==i)
        assert join['passed'] and join['carry']==(t['start'],t['stop'],t['pitch'])
        assert join['quality']==inputs[k]['degree']
        before,after=[round(v/a.MS,3) for v in a.guard55.coverage(q,i)]
        mm=a.keyaudit.clock(keyaudit.decode(reader.verified24(q))[1])
        window=[round((mm(edge)-mm(t['start']))/a.MS,3),round((mm(t['stop'])-mm(edge))/a.MS,3)]
        motion=[]
        for j in (1,2):
            left=q['voicelines'][i]['voices'][j][-1]
            right=q['voicelines'][i+1]['voices'][j][0]
            motion.append((left[0],right[0])==(s['voicing'][j],r['voicing'][j]))
        report=dict(case=k,slot=i,meter=cfg['meter'],instrument=cfg['instrument'],degree=join['quality'],
            midi=doc['midi'],held_key=t['pitch'],held_finger=t['physical']['finger'],held_ms=window,
            grip_ms=[before,after],directions_adjacent=motion)
        examples.append(report)
        print(report,flush=True)
    out=dict(player=meta['source'],seal=meta['after_sha256'],reference=SEAL,rows=examples)
    target=D/(pth.name+'-order.json')
    if target.exists():assert get(target)==out
    else:target.write_text(json.dumps(out,indent=1)+'\n')
if __name__=='__main__':main()
