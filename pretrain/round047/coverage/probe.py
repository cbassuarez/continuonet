"""Replay the rejected whole solve and re-offer one measured strand before hand search."""
from pathlib import Path
from contextlib import ExitStack
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base import *
import keybed,mr09
from r042 import memory42

def check(p):
    raw=keyaudit.decode(reader.verified46(p))
    rows=p['fingering']['assignments']
    assert raw[0]==sorted((n['tick'],n['end'],n['pitch'],n['track']) for n in rows)
    assert keyaudit.scan(*raw)['passed'] and substitution15.verify(*raw,rows)
    assert mr09.verify(p,raw)==p['mr09']['joined']
    req=join29.sevenths(p,None)
    assert len(req)==3
    join29.complete(p,req,rows)
    assert not p['counterpoint']['parallels'] and not p['counterpoint']['unprepared']
    return raw

def observe(index,pin=True):
    job=panel[index]['cfg']
    record=seals[index]
    attempts=[]
    def observer(p,midi,uid,log):
        try:return native(p,midi,uid,log)
        finally:
            if log.get('sha256'):attempts.append((p,log))
    with patch.object(legacy06,'_check',observer):
        try:value=reader.chains(**job)
        except reader.NoReading as exc:
            assert record['status']=='declined' and record['reason']==str(exc)
        else:
            raw=check(value)
            assert record['midi']==value['round024']['sha256']
            assert json.loads(dump(value['fingering']['assignments']))==record['rows']
            assert json.loads(dump(raw[1]))==record['tempo']
            return dict(index=index,intervene=False,midi=record['midi'],matched=True)
    old,reason=attempts[0]
    assert reason['stage']=='coverage'
    miss,=reason['weak']
    i,pc=miss['slot'],miss['pc']
    slot=old['structure'][i]
    assert pc in slot['must']
    assert all(i not in (c['approach'],c['arrival']) for c in old['cadential']['cadences'])
    start=round(960*slot['t'])
    end=round(960*(slot['t']+slot['d']))
    note,=[q for q in old['actions'] if q['hand']=='R' and q['m']%12==pc and
           round(q['on']*960)<end and round(q['end']*960)>start]
    assert note['kind']=='strand' and note['i']==i and round(note['end']*960)==end
    m=note['m']
    onset=round(note['on']*960)
    early=end-(end-start+4)//5
    clock=[int(q['mpb']) for q in old['trajectory']]
    mpb=clock[slot['event']]
    assert start<early<onset and mpb*(onset-early)<=60000*960
    perform=play.perform
    commit=keybed.Bed.commit
    def precommit(b,events,j,u):
        if i==j and end==u and start==b.start:
            if pin:b.right.env.clock33=clock
            events=[(early if (a,z,n,h,k,ob)==(onset,end,m,'R','strand',True) else a,z,n,h,k,ob)
                    for a,z,n,h,k,ob in events]
        return commit(b,events,j,u)
    count=len(attempts)
    with ExitStack() as scope:
        scope.enter_context(patch.object(legacy06,'_check',observer))
        scope.enter_context(patch.object(keybed.Bed,'commit',precommit))
        p=reader.chains(**job)
    raw=check(p)
    corrected=attempts[count][0]
    r=old['fingering']['assignments']
    expected=[dict(n,tick=early) if (n['tick'],n['pitch'])==(onset,m) else n for n in r]
    now=p['fingering']['assignments']
    actual=corrected['fingering']['assignments']
    print('difference',[n for n in actual if n not in expected][:7],[n for n in expected if n not in actual][:7],flush=True)
    if not pin:assert expected==actual
    lower=[n for n in r if n['track']!=2]==[n for n in now if n['track']!=2]
    assert all(p[k]==old[k] for k in ('key','seed','structure','cadential','registration','expanded','bass'))
    assert p['voicelines'][i]['strikes']==corrected['voicelines'][i]['strikes']
    assert any(n['pitch']==m and n['tick']==early and n['end']==end for n in now)
    assert play.perform==perform and keybed.Bed.commit==commit
    changed_clock=[k for k,t in enumerate(p['trajectory']) if t['mpb']!=clock[k]]
    if pin:assert not changed_clock
    lead46.check(old,p)
    prefix=p['round024']['ground28']['start']
    assert [n for n in r if n['tick']<prefix]==[n for n in now if n['tick']<prefix]
    report=dict(index=index,intervene=True,pin=pin,slot=i,pc=pc,midi_key=m,old=onset,new=early,
          ms=(onset-early)*mpb/960000,share=(end-early)/(end-start),clock_changes=changed_clock,
          attempts=[{k:v[k] for k in ('sha256','weak','contacts','literal_hits','reason')} for _,v in attempts[:count]],
          initial=dict(midi=attempts[count][1]['sha256'],contacts=len(r),preserved_except_onset=expected==actual),
          final=dict(midi=p['round024']['sha256'],contacts=len(now),changed_rows=len([n for n in now if n not in r]),
          unchanged_rows=len([n for n in now if n in r]),lower=lower,ground=p['round024']['ground28'],
          written=sorted(join29.sevenths(p,None)),directed=sorted(back44.motions(p)),
          physical=sorted(x for x in back44.motions(p) if back44.physical(p,x)),
          binds=sum(bool(n.get('prior')) for n in p['voicelines']),omit=p['round024']['omit']))
    print(dump(report),flush=True)
    return report

if __name__=='__main__':
    reports=[]
    for i,pin in [(30,True),(30,False),(28,True),(29,True),(31,True)]:
        reports.append(observe(i,pin))
        print(i,pin,flush=True)
        out=dict(pins=refs,script=sha(Path(__file__)),plan=sha(D/'PLAN.md'),rows=reports)
        (D/'evidence.json').write_text(json.dumps(out,indent=1,default=lambda n:n.item())+'\n')
