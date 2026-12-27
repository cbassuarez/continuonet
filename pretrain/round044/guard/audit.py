"""Inspect revisions to physical, marked cadence directions using frozen pre-rehearsal records."""
from copy import deepcopy
from pathlib import Path
import sys,json,traceback
sys.path.insert(0,str(Path(__file__).resolve().parent))
import inputs as f


def reset():
    from r044 import back44
    f.oldguard.reset()
    assert back44._active.get() is None


def fp(x):
    return f.sha(json.dumps(x,sort_keys=True,allow_nan=False,default=lambda v:v.item()).encode())


def marks(structure,cadences,rows):
    result={}
    for c in cadences:
        i,j=c['approach'],c['arrival']
        edge=round(960*structure[j]['t'])
        for kind,r,x,y in c['motions']:
            assert structure[i]['voicing'][r]==x and structure[j]['voicing'][r]==y
            old=[a for a in rows if a['track']==2 and a['pitch']==x and a['end']==edge]
            new=[a for a in rows if a['track']==2 and a['pitch']==y and a['tick']==edge]
            assert len(old)==len(new)==1,(c,r,x,y,old,new)
            key=(i,j,kind,r,x,y)
            assert key not in result
            result[key]=(edge,c['level'],old[0]['finger'],new[0]['finger'])
    return result


def original(version):
    return marks(version['structure'],version['cadences'],version['rows'])


def lower(rows):
    return [r for r in rows if r['track']!=2]


def review(i,p,v):
    import reader
    from r029 import join29
    assert reader.verified44(p)
    meta=p['round024']
    pair=meta.get('back44')
    old,ref=f.OLD[i],f.CURRENT[i]
    s=f.prior.snap(p,v)
    a,b=original(old),original(ref)
    q=marks(p['structure'],p['cadential']['cadences'],v['assignments'])
    assert not s['failures'] and all(x['ok'] for x in s['actual'].values())
    assert s['required']==old['recognized']==ref['recognized']
    assert len(s['required'])==len(s['actual'])==f.CASES[i]['cfg']['passes']
    assert fp(p['registration'])==ref['registration']==old['registration']
    assert not p['counterpoint']['parallels'] and not p['counterpoint']['unprepared']
    if v['trace']:
        assert v['trace']['pause_ms']==0 and not v['trace']['edits']
        assert v['trace']['after']['body']['starts']==[0]
        assert f.prior.proof.serial(v['physical']['rows'])==f.prior.proof.serial(v['assignments'])
        assert marks(p['structure'],p['cadential']['cadences'],v['physical']['rows'])==q
        join29.complete(p,join29.sevenths(p,None),v['physical']['rows'])
    for k in s['required']:
        slot=p['structure'][k+1]
        point=round(slot['t']*960)+round(slot['d']*960)//5
        heard={(m-slot['b'])%12 for t,u,m,h in v['notes'] if h==2 and t<=point<u}
        third=4 if f.CASES[i]['degree']=='V' else 3
        assert third in heard and 7-third not in heard
    same_clock=f.prior.proof.serial(v['tempo'])==ref['tempo']
    same_lower=f.prior.proof.serial(lower(v['assignments']))==lower(ref['rows'])
    if i not in f.TARGETS:
        assert not pair and b==q and s['midi']==ref['midi'] and fp(v['assignments'])==ref['fingers']
        return dict(index=i,midi=s['midi'],marks=len(q),joins=len(s['required']))
    assert pair and not pair.get('unresolved')
    promised={k for k in a if k[0]-1 in old['recognized'] and k[0]+1==k[1]}
    assert sorted(promised)==sorted(map(tuple,pair['protected']))
    assert sorted(a.keys()-b.keys())==sorted(map(tuple,pair['directions']))
    assert ref['midi'] in pair['discarded'] and meta['rehearsal43']['reference']==old['midi']
    assert a.keys()<=q.keys() and all(a[k][:2]==q[k][:2] for k in a)
    if ref['new']['rehearsal43']['pinned']:assert same_lower and same_clock
    bad=deepcopy(p)
    bad['round024']['back44']['directions']=[]
    try:reader.verified44(bad)
    except ValueError:pass
    else:raise AssertionError('Altered backward evidence survived')
    detail=dict(index=i,midi=s['midi'],joins=len(s['required']),
         original_marks=len(a),final_marks=len(q),preserved_originals=len(a.keys()&q.keys()),
         restored=[dict(edge=q[k][0],level=q[k][1],motion=k,fingers=q[k][2:]) for k in sorted(a.keys()-b.keys())],
         substituted=sorted(b.keys()-q.keys()),added=sorted(q.keys()-a.keys()),
         same_time_as_43=same_clock,same_lower_as_43=same_lower,
         direction_fingers_changed=sum(q[k][2:]!=a[k][2:] for k in a),
         mode=meta['rehearsal43']['mode'],pinned=meta['rehearsal43']['pinned'])
    return detail


def target(i):
    cfg=f.CASES[i]['cfg']
    reset()
    hooks=f.oldguard.hooks()
    p,v=f.prior.proof.request(cfg,None)
    report=review(i,p,v)
    reset()
    if i in f.TARGETS:
        q,w=f.prior.proof.request(dict(cfg,continuation={}),None)
        assert review(i,q,w)==report
        src,dst=f.prior.snap(p,v),f.prior.snap(q,w)
        for k in ('midi','hands','tempo','keys','action','structure','registration','counterpoint',
                  'cadences','memory','decision','omit','actual'):
            assert src[k]==dst[k],k
        report['paired']=True
        reset()
    assert hooks==f.oldguard.hooks()
    return report


def main(player):
    pin=f.sha(Path(player).resolve().with_suffix('.zip').read_bytes())
    seal=f.enter(player)
    result=dict(seal=seal,archive=pin,script=f.sha(Path(__file__).read_bytes()),rows=[],errors={})
    name=f.HERE/(seal[:12]+'-directions.json')
    for i in f.TARGETS+[73,75,91,95]:
        try:
            data=target(i)
            print(i,data.get('mode'),data.get('restored'),flush=True)
            result['rows'].append(data)
        except Exception:
            result['errors'][str(i)]=traceback.format_exc()
            print(i,result['errors'][str(i)],flush=True)
        name.write_text(json.dumps(result,indent=1)+'\n')
    assert not result['errors']


if __name__=='__main__':main(sys.argv[1])
