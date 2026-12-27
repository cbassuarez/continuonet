"""Audit decoded contacts and rederive the grouped-attack law from the reloadable asset."""
from pathlib import Path
from collections import Counter,defaultdict
import numpy as np
import sys,json,math
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
from motion import run as library
from motion.run import pan,PRE,init,recover,jobs,path
import audit as base
assert Path(base.__file__).parent==PRE/'round060/long'
from audit import delta,clock,stats,simultaneous,stop,start,hits

def recompute(model,mem):
    h=mem[::-1][:8]
    b=[int(len(g)>1)for g in h]
    feats=[1,int(max(h[0])!=max(h[1]))]
    feats+=b+[0]*(8-len(b))
    feats+=[int(len(h)<j)for j in range(4,9)]
    feats+=[int(len(h)>k+j and b[j] and b[j+k])for k in range(2,5)for j in range(8-k)]
    score=sum(x*y for x,y in zip(feats,model['codes'],strict=True))*model['scale']
    return 1/(1+math.exp(-score))

def coverage(row):
    ns=pan.keys(row['rows']); ms=clock(row)
    for ix,(quality,a,b)in row['support'].items():
        l,v=row['slots'][int(ix):int(ix)+2]
        t0=start(v)
        cross=[(t,u)for t,u,m,h in ns if h==2 and t<t0<u and m in l['voicing']and m in v['voicing']and m%12==v['b']%12]
        assert len(cross)==1 and [simultaneous(ns,x,cross[0],ms)for x in(l,v)]==[a,b]
        assert any(h==2 and t<stop(v) and u>t0 and (m-v['b'])%12==(4 if quality=='V'else 3)for t,u,m,h in ns)

def profile(row,cfg,model):
    tr=row['trace']
    meta=tr.get('roll')
    if not meta:return {}
    ns=pan.keys(row['rows']); ms=clock(row)
    allhits={}; tempo=row['tempo']
    seen=[]; strikes=[];times=[];controls=Counter();seams=[];checks=[];lastpitch=None
    event_ids=[];additions=[];supports=[];sounding=[];anchors=[];directions=[]
    for s,v in zip(row['slots'],row['lines'],strict=True):
        f=v.get('flow54')
        if not f:continue
        ix=s['event'];event_ids.append(ix)
        entries=hits(ns,s)
        g=defaultdict(list)
        for t,u,m in entries:
            g[t].append(m)
            assert m%12 in s['pcs']or(t==(f.get('outgoing')or{}).get('left') and f['outgoing']['kind']=='neighbor')
            allhits[t,m]=u
        schedule=sorted(g)
        assert schedule==f['times'] and seen[-8:]==f['history62']
        assert set(s['voicing'])<={m for _,_,m in entries}
        assert lastpitch==f['from_pitch']
        draws=np.random.default_rng([cfg['seed'],ix,62236]).random(len(schedule))
        if times:
            t=times[-1];new=schedule[0]
            assert len(g[new])==1
            seams.append(ms(t,new))
            incoming=f.get('incoming')
            if incoming:
                x=allhits[t,lastpitch]; pitch=g[new][0];bar=start(s)
                assert t<bar<new and pitch==incoming['m'] and t==incoming['left']
                assert any(a==bar and track==0 for a,b,m,track in ns)
                if incoming['kind']=='repeat':assert lastpitch==pitch and ms(x,new)>=49 and x<bar
                else:assert anchors[-2]==pitch and 0<abs(lastpitch-pitch)<3 and bar<x<new
                controls['bridge']+=1
        for j,t in enumerate(schedule):
            group=sorted(g[t])
            lead=f['pitches'][j]
            assert lead in group and len(set(group))==len(group)<=2
            assert not seen or not set(seen[-1])&set(group)or (f['incoming']and j==0 and f['incoming']['kind']=='repeat')
            extra=set(group)-{lead}
            if not f.get('outgoing'):
                assert lead==f['cycle'][j%len(f['cycle'])]
            if len(seen)>=3 and j>0 and j<len(schedule)-(3 if f['outgoing']else 1):
                prob=recompute(model,seen)
                controls['eligible']+=1
                older=seen[-8:]
                prompt=''.join(str(int(len(u)>1)) for u in older)
                move=int(max(older[-1])!=max(older[-2]))
                if draws[j]<prob:
                    checks.append([t,prompt,move,prob,float(draws[j])])
                    if not extra:controls['declined']+=1
                    else:controls['joined_after_join' if len(older[-1])>1 else 'joined_after_one']+=1
                else:assert not extra
            else:assert not extra
            if extra:
                x,=extra
                assert 3<=abs(x-lead)<=8
                assert ms(t,min(allhits[t,m]for m in group))>=32
                assert allhits[t,x]<=stop(s)
                additions.append([ix,t,x])
                supports.append(ms(t,min(allhits[t,m]for m in group)))
                sounding.append(sum(a<=t<b and h==2 for a,b,m,h in ns))
            seen.append(group);strikes+=group;times.append(t)
            if lastpitch is not None:directions.append(int(np.sign(lead-lastpitch)))
            lastpitch=lead;anchors.append(lead)
        assert [[t,x]for i,t,x in additions if i==ix]==f['extra62'] and checks==f['draws62']
        checks=[]
    assert event_ids==list(range(meta['event'],meta['event']+meta['count']))
    assert meta['attacks']==len(strikes) and meta['joined']==len(additions) and meta['groups']==len(seen)
    gaps=[ms(a,b)for a,b in zip(times,times[1:])]
    assert 77<=min(gaps)<=max(gaps)<=236
    assert controls['bridge']==int(bool(meta['bridge']))
    return dict(**controls,mode=meta['mode'],groups=len(seen),added=len(additions),seams=seams,
            attacks=len(strikes),contact_ms=stats(supports),gaps=stats(gaps),extras=additions,
            events_with_join=sorted({z[0]for z in additions}),max_held=max(sounding,default=0),
            directions=sum(a*b<0 for a,b in zip(directions,directions[1:])),anchors=pan.fp(anchors))
def report(panel):
    spec=init('062')
    import reader
    assert reader.chains is reader.round062
    model=json.loads(Path('r062/group62.json').read_bytes())
    old=recover('061',panel);new=recover('062',panel)
    issues=[];notes=[];stats=Counter();stats_b=Counter();changes=[]
    configs=list(jobs(panel))
    for k,((idx,arm,cfg),o,r)in enumerate(zip(configs,old,new,strict=True)):
        assert (idx,arm)==(r['i'],r['arm'])==(o['i'],o['arm'])
        job=str(idx)+'-'+arm;stats['jobs']+=1
        if 'error' in o or 'error' in r:
            issues.append([job,'error',o.get('reason'),r.get('reason')]);continue
        if o.get('issues')or r.get('issues'):issues.append([job,'check',o.get('issues'),r.get('issues')])
        if o['raw']!=r['raw']:stats['changed']+=1
        if 'rows'in r:
            coverage(r)
            if 'rows'in o:
                diff=delta(o,r)
                for q in diff:stats_b[q]+=int(diff[q])
                faults=[name for name in ('bass','lost_motion','lost_support','lost_prior','registration')if diff[name]]
                if faults:issues.append([job,'loss',faults])
        for key in ['roll','ending','link']:
            if key in r['trace']:stats[key]+=1
            if key in o['trace']:
                prior=o['trace'][key];now=r['trace'].get(key)
                fields={'roll':['event','count','mode','bridge'],'ending':['slot','mode'],'link':['event','bridge']}[key]
                if not now or any(prior.get(x)!=now.get(x)for x in fields):issues.append([job,'missing',key])
        if 'roll' in r['trace']:
            prof=profile(r,cfg,model)
            if prof['added']:stats['with_join']+=1
            if prof['added']>=2:stats['multiple']+=1
            if len(prof['events_with_join'])>=2:stats['multiple_basses']+=1
            for key in ('groups','added','attacks','declined','eligible','joined_after_join','joined_after_one','bridge'):stats[key]+=prof.get(key,0)
            if 'roll' in o['trace']:
                before=pan.fp([m for s in o['lines']for m in s.get('flow54',{}).get('pitches',[])])
                stats['turn_changed']+=int(prof['anchors']!=before)
            notes.append(dict(job=job,index=k,old=o['raw'],new=r['raw'],**prof))
        if o['raw']!=r['raw']:changes.append(job)
    out=dict(seal=spec['after_sha256'],parent=spec['parent'],panel=panel,summary=stats,deltas=stats_b,issues=issues,changed=changes,rolls=notes)
    (D/(panel+'.json')).write_text(json.dumps(out,indent=1)+'\n')
    print(panel,stats,stats_b,len(issues),issues[:5])
if __name__=='__main__':report(sys.argv[1])
