"""Account for changed releases and narrowed routes without collapsing the hand tracks."""
from pathlib import Path
from collections import Counter
import sys,json,copy
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import capture64,draw64
from capture64 import pan,earlier
from describe64 import cells
from motion.audit import delta,clock
panels=('ordinary','fresh','long','new','draw1','draw2','draw3')
def compare(k):
    mod=draw64 if k.startswith('draw')else capture64
    stats=Counter();notes={}
    for (idx,arm,cfg),a,b in zip(mod.jobs(k),mod.get('063',k),mod.get('064',k),strict=True):
        roll=b['trace'].get('roll')
        if not roll:continue
        assert a['trace'].get('roll')
        name=str(idx)+'-'+arm
        stats['rolls']+=1
        z=delta(a,b)
        def keyset(r,track):
            return sorted((t,m,u)for t,u,m,h in pan.keys(r['rows']) if h==track)
        def timeline(r):
            return [(s['event'],t)for s,f in cells(r)for t in f['times']]
        def partners(r):
            return [(s['event'],t,m)for s,f in cells(r)for t,m in f['extra62']]
        def classify(seq,other):
            if seq==other:return 'same'
            if [v[:2]for v in seq]==[v[:2]for v in other]:return 'release'
            return 'attack'
        bass=classify(keyset(a,0),keyset(b,0));left=classify(keyset(a,1),keyset(b,1))
        assert bass!='attack'
        assert not any(z[j] for j in ('lost_prior','lost_support','lost_motion','bass','registration'))
        assert z['left']==(bass!='same'or left!='same')
        stats['bass_'+bass]+=1;stats['LH_'+left]+=1
        stats['tempo']+=z['tempo']
        stats['timing']+=timeline(a)!=timeline(b)
        stats['samePartners']+=partners(a)==partners(b)
        stats['lossPartners']+=len(set(partners(a))-set(partners(b)))
        stats['newPartners']+=len(set(partners(b))-set(partners(a)))
        stats['sameLeadCount']+=len(timeline(a))==len(timeline(b))
        anchor=roll.get('anchor64')
        for s,f in cells(b):
            if anchor is not None and s['event']>=anchor:
                assert f['route64'] is None and f['guide64']==f['pitches']
        if anchor is not None:
            assert roll['event']<=anchor<roll['event']+roll['count']
            stats['anchored']+=1
            stats['whole']+=anchor==roll['event']
            stats['sameAnchored']+=a['raw']==b['raw']
        if anchor is not None or z['left'] or z['tempo'] or timeline(a)!=timeline(b) or partners(a)!=partners(b):
            rec=dict(anchoredAt=anchor,first=roll['event'],sameMidi=a['raw']==b['raw'],
                sameTempo=not z['tempo'],bass=bass,left=left,
                oldCount=len(timeline(a)),newCount=len(timeline(b)),
                lost=sorted(set(partners(a))-set(partners(b))),extra=sorted(set(partners(b))-set(partners(a))))
            for track in [0,1]:
                prior,after=keyset(a,track),keyset(b,track)
                if prior!=after:
                    rec['track'+str(track)]=dict(old=sorted(set(prior)-set(after)),new=sorted(set(after)-set(prior)))
            notes[name]=rec
    print(k,stats)
    return dict(stats=stats,changes=notes)
def corrupt():
    from r064 import guide64 as g
    n=Counter()
    assert g.context([50,52,53,53,56,60])==(3,4)
    assert g.context([59,61,74,72,71])==(-2,-1)
    assert g.context([50]*4)==()
    for (idx,arm,cfg),b in zip(capture64.jobs('ordinary'),capture64.get('064','ordinary'),strict=True):
        if not b['trace'].get('roll'):continue
        heard=[]
        for s,f in cells(b):
            def test(q):g.verify(cfg['seed'],s['event'],q,heard)
            test(f)
            def rejects(field,value):
                try:test(dict(f,**{field:value}))
                except ValueError:n[field]+=1
                else:raise AssertionError(field)
            rejects('tail64',[])
            if f['route64']is not None:
                rejects('route64',None)
                rejects('limits64',['key']*4)
                rejects('guide64',[1]+f['guide64'][1:])
            heard.extend(zip(f['times'],f['pitches']))
    assert min(n.values())>10 and len(n)==4
    return n
if __name__=='__main__':
    spec=earlier.init('064')
    report=dict(archive=spec['after_sha256'],panels={k:compare(k)for k in panels},rejections=corrupt())
    (D/'guard.json').write_text(json.dumps(report,indent=1)+'\n')
