"""Repeat the thirteen failures, preserving the ordinary baseline and all native guards."""
from collections import Counter
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
LOCAL=ROOT/'local/round039/octave'
sys.path[:0]=[str(HERE),str(HERE.parent/'failures')]
import trace39 as t
from commit import policy,commitment,threshold


def sha(obj):return t.sha(t.encoded(obj))


def check(p):
    import reader,keyaudit,substitution15,mr09,legacy06
    from instrument import render
    data=reader.verified38(p)
    notes,tempo,ppq=decoded=keyaudit.decode(data)
    assert keyaudit.scan(*decoded)['passed']
    assert substitution15.verify(*decoded,p['fingering']['assignments'])
    assert legacy06.encode(p)==data
    assert [list(n) for n in notes]==sorted([round(n['on']*960),round(n['end']*960),n['m'],
        0 if n['bass'] else 1 if n['hand']=='L' else 2] for n in p['actions'])
    assert sha(render.tuning(n[2] for n in notes))==sha(p['temperament'])
    assert mr09.verify(p,decoded)==p['mr09']['joined']
    return decoded


def selected(base,p,raw,decoded,held,joins):
    import legacy06
    from r025.anticipate.anticipate25 import commitments
    from r028.ground28 import written
    from r029.join29 import complete
    from r024.physical.physical24 import analyze
    trace=p['round024']['ground28']
    assert trace['selected'] and trace['source']==base['round024']['sha256']
    cut=trace['start']
    assert all(not j['errors'] and not j['detected'] for j in joins)
    complete(p,written(p,{}),p['fingering']['assignments'])
    assert not p['counterpoint']['unprepared'] and not p['counterpoint']['parallels']
    assert not analyze(p,decoded)['summary']['unresolved_exact']
    for k in ('bass','seed','instrument','key','meter','expanded','registration'):
        assert p[k]==base[k],k
    assert raw[1:]==decoded[1:]
    assert commitments(base,cut)==commitments(p,cut)
    assert trace['pinned']==len(commitments(p,cut))
    def prefix(r):
        return ([a for a in r['actions'] if a['hand']=='L' or round(a['on']*960)<cut],
                [s for s in r['structure'] if round(s['t']*960)<cut])
    assert prefix(base)==prefix(p)
    def keep(rows):return [(a,b,k,h) for a,b,k,h in rows if h!=2 or a<cut]
    assert keep(raw[0])==keep(decoded[0])
    # The retry still carries its own forecast. Only the octave choice was held.
    now=commitment(p)
    assert held and now and all(now[k]==held[k] for k in held if k!='width')
    organ=p['instrument']=='organ'
    assert threshold(held['width'],organ)==held['probability']
    assert threshold(now['width'],organ)==p['cadence_pairs'][-1]['octave_committed39']['local']
    note=(held['on'],held['end'],held['key'],1)
    assert note in decoded[0]
    legacy06._check(p,legacy06.encode(p),p['mr06']['exercise'],{})
    old,new=set(raw[0]),set(decoded[0])
    last=p['cadence_pairs'][-1]
    return dict(cut=cut,approach=trace.get('approach',cut),pinned=trace['pinned'],
                suppressed=trace['suppressed'],left=len([n for n in old if n[-1]!=2]),
                old_right_removed=len(old-new),new_right_added=len(new-old),
                left_octave=note,local_probability=last['octave_committed39']['local'],
                added_omissions=sorted(set(p['round024']['omit'])-set(base['round024']['omit'])))


def probe(cfg,ref):
    import reader,cadence11
    from r028 import ground28
    idx=ref['index']
    slots=[s['slot'] for s in ref['slots']]
    before=reader.chains(**cfg)
    raw=check(before)
    assert before['round024']['sha256']==ref['midi']
    assert sha(before['fingering']['assignments'])==ref['fingers']
    assert sha(raw[1])==ref['clock']
    initial=t.joins(before,slots)
    assert all(j['errors']==r['errors'] for j,r in zip(initial,ref['slots'],strict=True))
    current=commitment(before)
    schedule=ground28.schedule
    arrange=cadence11.Player.arrange
    log=[]
    with policy(log):
        trial=reader.chains(**cfg)
    assert schedule is ground28.schedule and arrange is cadence11.Player.arrange
    decoded=check(trial)
    final=t.joins(trial,slots)
    new=trial['round024']['sha256']
    changed=new!=ref['midi']
    decisions=[d for record in log for d in record['decisions']]
    row=dict(index=idx,ordinary=ref['midi'],trial=new,changed=changed,
             base_failed=[j['slot'] for j in initial if j['errors']],slots=slots,
             trial_failed=[j['slot'] for j in final if j['errors']],
             offers=len(log),prior_octave=current and current['key'],
             proposals=Counter(d['decision'] for d in decisions))
    if changed:
        row['checks']=selected(before,trial,raw,decoded,current,final)
        row['choice']=current
        row['joins']=[{k:j[k] for k in ('slot','source','destination','held','crossing','tick')} for j in final]
    else:
        assert ref['fingers']==sha(trial['fingering']['assignments'])
        assert raw==decoded and initial==final
        assert before['actions']==trial['actions'] and before['structure']==trial['structure']
        assert before['round024']['ground28']==trial['round024']['ground28']
    info=dict(log=log,initial=initial,final=final,control=before['round024']['ground28'],
              rescue=trial['round024']['ground28'],assignments=sha(trial['fingering']['assignments']))
    return row,info


def main():
    assert __debug__ and sys.dont_write_bytecode
    t.pinned(t.OUT/'92.json','bf9bde4f0070a606f035897d49a5f6fbd36c6a6c8500f2481e6bddf9d3746f7a')
    assert t.sha(Path(t.__file__).read_bytes())=='a1c1d285ed0f944df516f3f995147c2ae2e9b792d321645b36541a03a83327d5'
    jobs=t.jobs()
    t.enter()
    LOCAL.mkdir(parents=True,exist_ok=True)
    raw=[]
    rows=[]
    for cfg,ref in sorted(jobs,key=lambda item:item[1]['index']!=92):
        row,info=probe(cfg,ref)
        print(row['index'],row['changed'],row['proposals'],row.get('checks'),flush=True)
        rows.append(row)
        raw.append(dict(index=ref['index'],info=info))
    report=dict(archive=t.sha(t.PLAYER.with_suffix('.zip').read_bytes()),panel=sha(jobs),evidence=sha(raw),
                pins={p.name:t.sha(p.read_bytes()) for p in [HERE/'run.py',HERE/'commit.py',HERE/'PLAN.md',Path(t.__file__),t.OUT/'92.json']},
                requests=len(rows),joins=sum(len(r['slots']) for r in rows),changed=[r['index'] for r in rows if r['changed']],
                before=sum(len(r['base_failed']) for r in rows),after=sum(len(r['trial_failed']) for r in rows),
                rows=rows)
    (LOCAL/'observations.json').write_bytes(t.encoded(raw))
    (HERE/'results.json').write_text(json.dumps(report,indent=1,default=lambda z:z.item())+'\n')
    print(report['changed'],report['before'],report['after'])


if __name__=='__main__':
    main()
