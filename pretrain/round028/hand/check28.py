"""Independent source replay of each change and a hand-only horizon check."""
from itertools import product
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from bench import *
from designs import freeze
from clauses import cases
from evaluate import old
import hand28 as h
import fingers15

LOCK='f249b921eeac3e75f8f45b4346c35d759b329bc9d60b1044250f2bcf913fef6a'
EXTRA='40c4925bf1ef3be6ee2c474b96dc35982cf392d24504541ca60f4eec91b62990'


def synthetic():
    # Hand-only constraints. The original and the alternative share all notes.
    # Three keys stay down throughout. The last two fingers must change together.
    seq=[(0,2500,60,0,0,1),(0,2500,65,0,1,4),(0,2500,67,0,2,5),
         (0,500,62,0,3,3),(100,930,61,0,4,2),(960,1900,62,1,5,2),(1920,2500,64,2,6,3)]
    tempo=[(0,960000)]
    time=keyaudit.clock(tempo)
    notes=[(a,b,m,2) for a,b,m,*_ in seq]
    def report(pair):
        rows=[dict(tick=a,end=b,pitch=m,hand='R',track=2,finger=f if j<5 else pair[j-5])
              for a,b,m,i,j,f in seq]
        if not fingers15.verify(notes,tempo,960,rows):
            return
        contacts=[dict(n,event=seq[k][3],action=k,transfer=None,segments=[dict(tick=n['tick'],end=n['end'],finger=n['finger'])])
                  for k,n in enumerate(rows)]
        physical24._segments(contacts,time,h.UNIT,None)
        joins=[dict(event=i,R=physical24._posture(contacts,i,[0,960,1920],min(2500,960*(i+1)),time,h.UNIT)) for i in (1,2)]
        return dict(contacts=contacts,joins=joins)
    posture=report((2,3))
    initial=posture['joins'][0]['R']['min_margin_ms']
    assert initial==1
    choices={}
    for pair in product(range(1,6),repeat=2):
        item=report(pair)
        if item:
            margin=item['joins'][0]['R']['min_margin_ms']
            if margin is not None and margin>=initial+10:
                choices[pair]=margin
    assert choices and not any(g==3 for f,g in choices)
    assert not h.assign(posture,sorted(seq),time,1,{5},initial)
    offer=h.assign(posture,sorted(seq),time,1,{5,6},initial)
    pair=offer[(960,62)],offer[(1920,64)]
    assert pair in choices
    return dict(initial=initial,proposed=choices[pair],trials=25,feasible=len(choices),
                old=[2,3],new=pair,held=3)


def witness(spec,r):
    p=reader.round027(**spec['cfg'])
    data=reader.verified27(p)
    assert sha256(data).hexdigest()==r['original']
    decoded=keyaudit.decode(data)
    event=r['chosen']
    marks=[j['event'] for j in r['boundaries']]
    base=physical24.analyze(p,decoded,clauses=marks)
    j=base['joins'][event-1]
    rows=[]
    for n in p['fingering']['assignments']:
        if n['track']!=2:
            rows.append(n)
            continue
        edits=[f for t,m,g,f in r['out']['fingers'] if t==n['tick'] and m==n['pitch'] and g==n['finger']]
        if edits:
            assert n['tick']>=j['tick'] and len(edits)==1 and 'transfer' not in n
            rows.append(dict(n,finger=edits[0]))
        else:
            rows.append(n)
    if r['status']=='fingers':
        assert r['result']==r['original']
    else:
        ref=reader.round027(**spec['cfg'],breath=True)
        assert reader.performance(ref)['midi']==r['result']
        assert digest(OUT/(r['result']+'.mid'))==r['result']
        assert digest(OUT/(r['original']+'.mid'))==r['original']
        decoded=keyaudit.decode(reader.verified27(ref))
        rows=ref['fingering']['assignments']
        p=ref
    assert substitution15.verify(*decoded,rows)
    new=physical24.analyze(dict(p,fingering=dict(p['fingering'],assignments=rows)),decoded,clauses=marks)
    assert physical24.guard(base,new,event,strict=True)['passed']
    here=base['joins'][event-1]['R']
    revised=new['joins'][event-1]['R']
    assert [here['min_margin_ms'],revised['min_margin_ms']]==r['margin']
    assert revised['min_margin_ms']>=here['min_margin_ms']+10-1.e-6
    assert all(n['L']==m['L'] and n['R']['held']==m['R']['held']
             for n,m in zip(base['joins'],new['joins'],strict=True))
    assert all(a==b for a,b in zip(base['contacts'],new['contacts'],strict=True)
               if a['hand']=='L' or a['tick']<j['tick'])
    differences=[]
    for prior,now in zip(base['joins'],new['joins'],strict=True):
        a,b=prior['R']['min_margin_ms'],now['R']['min_margin_ms']
        if a is not None and b is not None and b<a-1.e-7:
            assert b>=10 and prior['event']>event
            differences.append([prior['event'],a,b])
    if r['status']=='fingers':
        # The underlying reader treats these changes as distinct physical evidence.
        assert ledger24.fingerprint(rows)!=ledger24.fingerprint(p['fingering']['assignments'])
        altered=dict(p,fingering=dict(p['fingering'],assignments=rows))
        try:
            reader.verified27(altered)
        except ValueError:
            pass
        else:
            raise AssertionError('Stale witness accepted')
    return dict(seed=r['seed'],name=r['name'],status=r['status'],margin=r['margin'],
                declines=differences,held=[dict(pitch=x['pitch'],finger=x['finger'],tick=x['tick'],end=x['end'])
                     for x in base['contacts'] if x['track']==2 and x['tick']<j['tick']<x['end']],
                finger_edits=r['out']['fingers'],motions=len(j['obligations']))


def aggregate(rows):
    changed=[r for r in rows if r.get('status') in ('fingers','wait')]
    boundaries=[j for r in rows for j in r.get('boundaries',[])]
    return dict(requests=len(rows),played=sum('status'in r for r in rows),
        tight_requests=sum(any(b['tight'] for b in r.get('boundaries',[])) for r in rows),
        joins=len(boundaries),tight=sum(b['tight'] for b in boundaries),
        changes=Counter(r['status'] for r in changed),
        by_scope=Counter(t['range'] for r in rows for t in r['report'] if t['status']=='fingers'),
        upper_held=sum(len(b['held'])>0 for b in boundaries),
        totals={k:sum(r['out'][k] for r in changed) for k in
                ('held','inner','prior','left','transfers','obligations','total','later_lower')})


def safeguards():
    spec=old()[0]
    original=h.wait27.plan
    events=[]
    native=binds26.plan
    def check(base,packet,respond):
        source=native(base,packet,respond)
        def reject(*args,**kw):
            raise AssertionError('No timing fallback on a solver cap')
        log=[]
        with patch.object(h,'MAX_STEPS',0),patch.object(h.wait27,'plan',reject):
            assert h.plan(source,packet,respond,report=log) is source
        assert log[0]['status']=='bounded'
        with patch.object(h.wait27,'plan',reject):
            assert h.plan(source,packet,respond,allow_wait=False) is source
            assert h.plan(source,packet,respond,clauses=[6]) is source
        events.extend(['bounded','wait-off','mark-no-wait'])
        return source
    with patch.object(binds26,'plan',check):
        reader.round027(**spec['cfg'])
    assert h.wait27.plan==original
    return events


def main():
    check()
    assert digest(HERE/'frozen.json')==LOCK and freeze()==json.loads((HERE/'frozen.json').read_bytes())
    assert digest(HERE/'additional.json')==EXTRA and cases()==json.loads((HERE/'additional.json').read_bytes())
    report=dict(test=synthetic(),safeguards=safeguards(),results={},changes=[])
    for group,items,lock in [('old',old(),digest(HERE/'hand28.py')),('new',freeze()['items'],LOCK),
                             ('clauses',cases()['items'],EXTRA)]:
        src=HERE/(group+'.json')
        body=json.loads(src.read_bytes())
        assert body['lock']==lock
        rows=body['rows']
        part=report['results'][group]=dict(hash=digest(src),all=aggregate(rows))
        for sub in sorted({r['group'] for r in rows}):
            part[sub]=aggregate([r for r in rows if r['group']==sub])
        for spec,row in zip(items,rows,strict=True):
            assert spec['name']==row['name'] and spec['cfg']['seed']==row['seed']
            if row['status']=='same':
                assert row['original']==row['result']
            else:
                report['changes'].append(witness(spec,row))
        print(group,part['all'],flush=True)
    save(HERE/'checks.json',report)


if __name__=='__main__':
    main()
