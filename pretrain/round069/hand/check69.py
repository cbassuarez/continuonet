"""Reconstruct every reversal and its release from MIDI contacts in physical time."""
from pathlib import Path
import sys,json
from collections import Counter
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from panel69 import pan,PRE,spec,get,jobs,panels
from motion.audit import delta,clock,start
sys.path.insert(0,str(PRE/'round057/brush'))
import measure
assert Path(measure.__file__).resolve()==PRE/'round057/brush/measure.py'

def detect(r):
    ms=clock(r)
    raw=pan.keys(r['rows'])
    notes=[(m,round(1000*ms(0,t)),round(1000*ms(0,u)),t,u)for t,u,m,h in raw if h==2]
    strokes=[]
    for j in range(len(notes)-8):
        slice9=notes[j:j+9]
        proof=list(measure.detect([v[:3]for v in slice9]))
        if 'triple_alternating' not in proof:continue
        pitches,times,ends,ticks,releases=zip(*slice9,strict=True)
        lifts=[(times[x+3]-max(ends[x:x+3]))/1000 for x in (0,3)]
        together=[(min(ends[x:x+3])-times[x+2])/1000 for x in (0,3,6)]
        gaps=[(b-a)/1000 for a,b in zip(times,times[1:])]
        assert min(lifts)>=50 and min(together)>=32 and min(gaps)>60 and min(gaps[2],gaps[5])>=146
        strokes.append(dict(at=times[0]/1.e6,pattern='rising'if pitches[1]>pitches[0]else'falling',
            pitches=pitches,ticks=ticks,releases=releases,lifts=lifts,overlap=together,gaps=gaps,
            length=(times[-1]-times[0])/1000,detected=proof[-1]))
    return strokes
def marks(r):
    return [(i,s,m) for i,(s,l) in enumerate(zip(r['slots'],r['lines'],strict=True))
            if (m:=l.get('flow54',{})).get('brush69')]
def examine(old,now,fail):
    a,b=map(clock,(old,now))
    left=pan.keys(old['rows']);right=pan.keys(now['rows'])
    end=max(u for t,u,m,h in left+right)
    times={t for t,u,m,h in left+right}|{end}
    shift=max(abs(a(0,t)-b(0,t))for t in times)
    earlier,later=map(detect,(old,now))
    if earlier:fail('earlier reversal')
    data=dict(maxTempoShift=round(shift,5),sameVoicing=old['slots']==now['slots'],
              sameContacts=len(left)==len(right),sameEarlierMotion=old['real']==now['real'])
    if not data['sameVoicing']:fail('voicing')
    if not data['sameEarlierMotion']:fail('motion')
    if not data['sameContacts']:fail('contacts',len(left),len(right))
    if not marks(now):
        if later:fail('unmarked stroke')
        changes=[(l,r)for l,r in zip(old['rows'],now['rows'])if l!=r]
        if len(changes)!=1:fail('unexplained',len(changes));return data
        x,y=changes[0]
        if not(dict(x,tick=y['tick'])==y and y['tick']<x['tick'] and y['track']==2):
            fail('unexplained key')
        slot,=[k for k,v in now['support'].items()if v[1]>old['support'][k][1]]
        m=now['slots'][int(slot)]
        if not(old['support'][slot][1]==0 and now['support'][slot][1]>=80
               and y['pitch']%12==(m['b']-1)%12):fail('missed seventh')
        return dict(data,action='support',slot=int(slot),old=x,new=y,at=b(0,y['tick'])/1000,
                    before=old['support'][slot],after=now['support'][slot])
    (i,s,flow),=marks(now)
    if len(later)!=1:fail('detector',len(later));return data
    swipe,=later
    j=flow['brush69']['index']
    if (list(swipe['ticks'])!=flow['times'][j:j+9]or list(swipe['releases'])!=flow['brush69']['release']or
            list(swipe['pitches'])!=flow['pitches'][j:j+9]):fail('different stroke')
    oldFlow=old['lines'][i]['flow54']
    proposal=flow['brush69']
    if proposal['original']!=oldFlow['pitches'][j:j+9] or proposal['before']!=oldFlow['times'][j:j+9]:
        fail('another approach')
    x,y=swipe['ticks'][0],swipe['ticks'][-1]
    def section(ns):return [r for r in ns if r[0]<x or y<r[0]<start(s)+round(960*s['d'])]
    def clean(ns):return [r for r in ns if not x<=r[0]<=y]
    if section(left)!=section(right)or abs(a(0,x)-b(0,x))>.001:fail('outside grip')
    if shift>2.501:fail('moved clock')
    groups=[(v['flow54']['event'],v['flow54']['extra62'])for v in now['lines']if v.get('flow54')]
    oldGroups=[(v['flow54']['event'],v['flow54']['extra62'])for v in old['lines']if v.get('flow54')]
    return dict(data,action='brush',slot=i,bridge=flow.get('bridge'),start=x,stop=y,
                original=proposal['original'],opening=proposal['before'],guide=flow['route64'],
                sameBeyondGrip=clean(left)==clean(right),sameGroups=groups==oldGroups,
                laterChords=flow['event']+flow['count']-s['event']-1,**swipe)
def check(k):
    if k=='confirm':
        import confirm69
        before,after=map(confirm69.get,('068','069'))
        inputs=confirm69.jobs()
    else:
        before=get('068',k);after=get('069',k)
        inputs=jobs(k)
    total=Counter();changes=[];errors=[];warnings=[]
    for (i,arm,cfg),a,b in zip(inputs,before,after,strict=True):
        name=f'{i}-{arm}'
        assert (i,arm)==(a['i'],a['arm'])==(b['i'],b['arm'])
        def fail(*fields):errors.append([name,*fields])
        total['calls']+=1
        if a.get('error')or b.get('error'):
            total['refused']+=1
            if a!=b:fail('refusal')
            continue
        if a['issues']or b['issues']:
            warnings.append((name,a['issues'],b['issues']))
            if a['issues']!=b['issues']:fail('warning')
        aa,bb=a['trace'],b['trace']
        if any(aa.get(x)!=bb.get(x)for x in ('wanted_roll','wanted_end','explicit','status')):fail('request')
        for field in ['roll','ending','link']:
            u,v=aa.get(field),bb.get(field)
            total[field]+=bool(v)
            total['old_'+field]+=bool(u)
            if bool(u)!=bool(v):fail('delivery',field)
            if u and v:
                for tag in ['mode','event','slot','count','bridge','added','attacks','groups','joined']:
                    if u.get(tag)!=v.get(tag):fail(field,tag)
        total['wave']+=aa.get('roll',{}).get('mode')=='wave'
        if a['raw']==b['raw']:
            if marks(b) or (bb.get('roll')and detect(b)):fail('invisible brush')
            continue
        if not a.get('rows'):fail('uncached');continue
        d=delta(a,b)
        for tag in ('bass','left','registration','lost_motion','lost_prior','lost_support'):
            if d[tag]:fail(tag)
        r=examine(a,b,fail)
        total[r.get('action','unknown')]+=1
        total['changed']+=1
        changes.append(dict(name=name,seed=cfg['seed'],source=a['raw'],midi=b['raw'],
                       directed=bb['explicit'],end=bb.get('ending',{}).get('mode'),**r))
    report=dict(panel=k,archive=spec('069')['after_sha256'],parent=spec('068')['after_sha256'],
                detector=pan.sha(Path(measure.__file__).read_bytes()),total=total,changes=changes,
                warnings=warnings,problems=errors)
    (D/(k+'.json')).write_text(json.dumps(report,indent=1)+'\n')
    print(k,total['calls'],total['wave'],total['brush'],total['support'],len(errors),errors[:4],flush=True)
if __name__=='__main__':
    measure.controls()
    for k in sys.argv[1:]or (*panels,'unseen','confirm'):check(k)
