"""One existing arrangement decision per test. Do not change the chord constructor or proposal weights."""
from pathlib import Path
from unittest.mock import patch
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import sys,json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from round036 import replay as batch
from round036.replay import panel,replay
PLAYER=batch.LOCAL/'player-cda27cae649a'
BASIC={'place','resolution','spread'}

def assess(b,p,job,slot):
    import reader,keyaudit,mr09,record
    from r025.anticipate.anticipate25 import commitments
    from r024.physical.physical24 import analyze
    a=p['structure'][slot]
    t,u=round(960*a['t']),round(960*(a['t']+a['d']))
    probe=t+(u-t)//5
    expected={a['degrees'][3],a['degrees'][5]}
    root=a['b']%12
    def facts(v):
        data=reader.verified36(v)
        raw=keyaudit.decode(data)
        assert mr09.verify(v,raw)==v['mr09']['joined']
        return data,raw
    old,x=facts(b)
    new,y=facts(p)
    checks=panel.inspect(p,job['item'])
    active={m%12 for l,r,m,h in y[0] if l<=probe<r and h==2}
    prefix=lambda data:[n for n in data[0] if n[0]<t or n[3]!=2]
    suffix=lambda data:[n for n in data[0] if n[0]>=u]
    missing=[]
    def need(ok,why):
        if not ok:missing.append(why)
    need(checks['correct']==len(checks['joins']),'cadence')
    need(x[1:]==y[1:],'clock')
    need(b['structure']==p['structure'],'plan')
    need(all(b[k]==p[k] for k in ('bass','seed','key','registration','expanded','meter','instrument')),'score')
    need(prefix(x)==prefix(y),'prefix or left')
    need(commitments(b,t)==commitments(p,t),'assigned')
    need(p['round024']['omit']==b['round024']['omit'],'omit')
    need(not p['counterpoint']['unprepared'] and not p['counterpoint']['parallels'] and
         not analyze(p,y)['summary']['unresolved_exact'],'counterpoint')
    need(expected<=active and (root+7-(a['degrees'][3]-root)%12)%12 not in active,'probe')
    lines=[(round(960*n['on']),round(960*n['end']),n['m'],n['kind']) for n in p['actions']
           if n['hand']=='R' and t<=round(960*n['on'])<u]
    assert sorted((l,r,k,2) for l,r,k,kind in lines)==sorted(n for n in y[0] if t<=n[0]<u and n[3]==2)
    marked=[v for v in lines if v[-1] not in BASIC]
    outside=[v for v in lines if v[2]%12 not in a['pcs']]
    need(bool(marked) and (len(lines)>2 or bool(outside)),'plain')
    def first(values):return min((v[0]-t for v in values),default=None)
    original=[k for k in b['structure'][slot]['voicing'] if k%12 in expected]
    settled=all(any(l<=probe<r and k==m and h==2 for l,r,k,h in y[0]) for m in original)
    other=(root+7-(a['degrees'][3]-root)%12)%12
    opposite=any(l<u and r>t and k%12==other and h==2 for l,r,k,h in y[0])
    need(not opposite,'opposite')
    return dict(changed=old!=new,midi=checks['midi'],faults=missing,accepted=not missing,notes=lines,
        tick=t,length=u-t,early=probe-t,marked=len(marked),first_outside=first(outside),settled=settled,
        suffix_identical=suffix(x)==suffix(y),role=p['voicelines'][slot].get('family'))

def run(job):
    import reader,voice15
    q=job['item']['cfg']
    b=reader.chains(**q)
    assert reader.verified36(b) and b['round024']['sha256']==job['expected']['earlier']['midi']
    rows=[]
    for fault in job['expected']['base']['joins']:
        if not fault['errors']:continue
        slot=fault['slot']+1
        assert 'reserved28' in b['voicelines'][slot-1]
        meta=dict(panel=job['group'],index=job['index'],line=job['item']['design'],degree=job['item']['degree'],
            slot=slot,instrument=q['instrument'],school=q['school'],seed=q['seed'],original=b['round024']['sha256'])
        records=[]
        native=voice15.Player.arrange
        def offer(r,i,events,quiet,mode):
            if i!=slot or len(r.log)<2 or 'reserved28' not in r.log[-2]:
                return native(r,i,events,quiet,mode)
            s=r.env.sl[i]
            hold=r.log[-2]['reserved28']
            veto=[name for name,test in [
                ('ordinary',not quiet),('terminal',i+1>=len(r.env.sl)),('omitted',i in r.omit),
                ('hemiola',bool(getattr(s,'hemi',0))),('to_end',bool(getattr(s,'to_end',False))),
                ('phrygian',getattr(s,'arrival','')=='phrygian'),('other_carry',r.env.carry[i]!={hold}),
                ('unguarded',not r.env.guarded),('unwritten',set(s.degrees)!={8,5,3} or s.b%12!=hold%12)] if test]
            d=dict(veto=veto)
            records.append(d)
            output=native(r,i,events,quiet if veto else False,mode)
            if not veto:
                d['proposed']=sum(1 for _,_,_,h,k,_ in output if h=='R' and k not in BASIC)
                d['entry']=r.log[-1].get('entry14')
            return output
        with patch.object(voice15.Player,'arrange',offer):
            try:p=reader.chains(**q)
            except reader.NoReading:
                result=dict(faults=['declined'],accepted=False)
            else:result=assess(b,p,job,slot)
        rows.append(dict(meta,records=records,**result))
    return rows

def main():
    assert replay.file(PLAYER.with_suffix('.zip'))==batch.read(batch.HERE/'replay.json')['archive']
    jobs=[j for j in batch.cases() if j['expected'].get('earlier',{}).get('selected')]
    rows=[]
    with ProcessPoolExecutor(max_workers=2,initializer=batch.init,initargs=(PLAYER,)) as pool:
        for i,part in enumerate(pool.map(run,jobs)):
            rows.extend(part)
            if i%10==0:print(i,len(rows),flush=True)
    assert len(rows)==76
    summary=Counter()
    for r in rows:
        summary['requested']+=1
        summary['offered']+=int(any(not x['veto'] for x in r['records']))
        summary['proposed']+=int(any(x.get('proposed') for x in r['records']))
        summary['changed']+=int(r.get('changed',False))
        summary['accepted']+=int(r['accepted'])
        summary.update(r['faults'])
        if r['accepted']:
            summary['unchanged_suffix']+=int(r['suffix_identical'])
            summary['settled']+=int(r['settled'])
            summary['late_outside']+=int(r['first_outside'] is not None and r['first_outside']>r['early'])
    print(summary)
    out=dict(summary=summary,cases=rows,archive=replay.file(PLAYER.with_suffix('.zip')),
        pins={name:replay.file(HERE/name) for name in ['invite.py','PLAN.md','../round036/replay.json']})
    (HERE/'results.json').write_text(json.dumps(out,indent=1,default=lambda v:v.item())+'\n')
if __name__=='__main__':main()
