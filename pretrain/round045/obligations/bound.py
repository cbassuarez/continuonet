"""Fresh-score counterfactual. All patches live inside a private single-job observer."""
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import inspect45 as c
import pivot45
from trial import run
from twice import audible


@contextmanager
def during(report):
    import voice15
    from r044 import back44
    native=voice15.Player.prepare
    def prepare(p,k,protect):
        native(p,k,protect)
        ctx=back44._active.get()
        if not ctx:return
        e=p.env
        for j in (k,k+1):
            before=len(report)
            pivot45.lead_in(e,j,protect,report)
            if len(report)>before:report[-1]['prepared_at']=k
        if k+1 in ctx[0]:
            # The immediately following grip must already be visible to a bind.
            root=e.sl[k+2].b%12
            quality=(e.sl[k+2].degrees[3]-root)%12
            if quality not in (3,4):raise ValueError('Unsupported third')
            back44.plan(e,k+1,dict(local_pc=root,degree='V' if quality==4 else 'v'),protect)
    with patch.object(voice15.Player,'prepare',prepare):yield


def compare_cost(before,after):
    old=before['fingering']['assignments']
    now=after['fingering']['assignments']
    def bass(rows):return [(n['tick'],n['pitch'],n['track']) for n in rows if n['track']!=2]
    earliest=min(r['start'] for r in before['round024']['details']['approaches'] if r['faults'])
    def prefix(rows):return [x for x in rows if x['tick']<earliest]
    def touch(rows):return [(x['tick'],x['pitch'],x['track']) for x in prefix(rows)]
    first=min([x['tick'] for x in old if x not in now]+[x['tick'] for x in now if x not in old])
    assert all(before.get(k)==after.get(k) for k in ('seed','key','registration','expanded','bass','meter','instrument'))
    return dict(bass_attacks=bass(old)==bass(now),cut=earliest,first_change=first,
                same_prior_assignments=prefix(old)==prefix(now),same_prior_attacks=touch(old)==touch(now),
                old_bindings=audible(before)['bindings'],new_grips=sorted(i for i,(s,t) in enumerate(zip(
                    before['structure'],after['structure'],strict=True)) if s['voicing']!=t['voicing']))


def solve(i,first):
    import reader
    from r043 import rehearse43
    from r029 import join29
    chains=reader.chains
    original=rehearse43.compare
    solved=[]
    before=[]
    errors=[]
    def capture(*args,**kwargs):
        p=chains(*args,**kwargs)
        solved.append(p)
        return p
    def guard(a,b,*args,**kwargs):
        info=original(a,b,*args,**kwargs)
        before.append(a)
        invalid=audible(b)['bind_errors']
        if invalid:
            errors.extend(invalid)
            raise ValueError('Unfulfilled ornamental bind')
        if not c.motions(a)<=c.motions(b):
            raise ValueError('A prior direction changed')
        return info
    # Original R044 must be permitted to expose its missing direction before
    # the active replan. The final comparison is performed again outside.
    def checked(a,b,*args,**kwargs):
        from r044 import back44
        if not c.motions(a)<=c.motions(b):
            return original(a,b,*args,**kwargs)
        return guard(a,b,*args,**kwargs)
    with patch.object(pivot45,'earlier',during),patch.object(reader,'chains',capture),patch.object(rehearse43,'compare',checked):
        row=run(i,first)
    p,=solved
    rec=audible(p)
    if row['mode']!='unresolved':
        assert not rec['bind_errors'] and len(rec['joins'])==c.JOBS[i]['cfg']['passes']
        assert all(r['held'] and r['third_offset'] for r in rec['joins'])
        assert c.verified(before[-1])['midi']==first['midi']
        row['cost']=compare_cost(before[-1],p)
    row['prior_bind_refusals']=errors
    row['delivered']=rec
    return row


def main():
    old=json.loads((c.D/'inspection.json').read_bytes())
    report=dict(seal=c.enter(),script=c.sha(Path(__file__).read_bytes()),pivot=c.sha(Path(pivot45.__file__).read_bytes()),
                source=c.sha((c.D/'inspection.json').read_bytes()),rows=[])
    assert old['seal']==report['seal']
    for i in [44,41,47,77,10,14]:
        first=next(x['source'] for x in old['cases'] if x['index']==i)
        row=solve(i,first)
        print(i,row['mode'],row['same_clock'],row['same_lower'],row['net'],row['delivered']['bind_errors'],row['prior_bind_refusals'],flush=True)
        report['rows'].append(row)
        (c.D/'bound.json').write_text(json.dumps(report,indent=1)+'\n')


if __name__=='__main__':main()
