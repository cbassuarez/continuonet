"""Opt-in, unmounted experiment on one two-note cell of a binary strain.

Wrap the assembled bridge's _form in guarded(_form). A second complete
reading may replace the first only if the physical comparison succeeds.
The single-line table belongs to the pinned R120 reader.
"""
from copy import deepcopy
from functools import wraps
from hashlib import sha256
from itertools import pairwise
from math import gcd
from unittest.mock import patch

import assess10
import gait12
import numpy as np
import pedal_improv
import play
import reader
import voice12
import voice15
from r120 import open120


class Decline(Exception):
    pass


def require(value,reason):
    if not value:
        raise Decline(reason)


def targets(plan,k,keep):
    """One known written pair at a gesture edge, with two fresh attacks."""
    sig=plan['time_signature']
    bar=3840*sig[0]//sig[1]
    table=open120.cells()
    for line in plan['voicelines']:
        if not (line.get('open_passage') and line.get('division_verified')
                and line.get('action')=='line' and not line.get('prior')
                and line['score']['score']=='passaggio'):
            continue
        slot=line['slot']
        s=plan['structure'][slot]
        if s['event']>=keep or s['part'] or s.get('hemi') or s.get('to_end'):
            continue
        a=round(960*s['t'])
        times=tuple(line['nominal'])+(a+round(960*s['d']),)
        actual=tuple(line['actual_ticks'])
        pitches=tuple(line['keys'])
        if (len(pitches)<3 or actual[0]<a or len(actual)!=len(pitches)
                or tuple(line['onsets'])!=actual
                or tuple(line['score']['written_ticks'])!=tuple(v-u for u,v in pairwise(times))):
            continue
        for j in (0,len(pitches)-2):
            u,m,v=times[j:j+3]
            beat=(round(960*s['beat'])+u-a)%bar
            if beat+v-u>bar or pitches[j]==pitches[j+1]:
                continue
            divisor=gcd(m-u,v-m)
            old=f'{(m-u)//divisor}:{(v-m)//divisor}'
            meter=f'2|{v-u}|{sig[0]}/{sig[1]}'
            ctx=meter+'|'+open120.phase(sig,beat)
            phase=table.get(ctx)
            if not phase or old not in phase['p']:
                continue
            parent=table[meter]['p']
            for new,n in phase['counts'].items():
                if not n or new=='other' or new==old:
                    continue
                left,right=map(int,new.split(':'))
                if (v-u)%(left+right):continue
                at=u+left*((v-u)//(left+right))
                ratio=phase['p'][new]/phase['p'][old]
                gain=ratio*parent[old]/parent[new]
                if ratio>=3 and gain>=1.5 and 0<abs(at-m)<=480:
                    yield dict(strain=k,slot=slot,index=j,rank=line['rank'],seed=plan['seed'],
                               keys=pitches,original=times,actual=actual,context=ctx,
                               pair=pitches[j:j+2],chord=all(q%12 in s['pcs'] for q in pitches[j:j+2]),
                               before=old,after=new,ratio=ratio,gain=gain,observations=n,at=at)


def proposed(p,i,c,t):
    """Replace only the nominal middle attack before native timing and fingering."""
    if (i!=t['slot'] or p.env.seed!=t['seed'] or p.env.organ or c['rank']!=t['rank']
        or c['bind'] or c['previously'] or c['skip'] or c.get('twice') or c.get('revive')
        or tuple(c['keys'])!=t['keys'] or tuple(c['attack'])+(p.b,)!=t['original']
        or c['source']['source'].get('score')!='passaggio' or not p.depth
        or i in p.meter_mask or i in p.hide_rhythm or i in p.omit or i in p.deny15
        or i in p.kb.cad.starts or i in p.kb.cad.land or p.forced.get(i)):
        return
    e=p.env
    if (e.carry[i] or (set(t['pair']) & (e.enter[i]|e.leave[i]))
            or any(m in c['reserve'] for m in t['pair'])):
        return
    j=t['index']+1
    attacks=list(c['attack'])
    attacks[j]=t['at']
    times=attacks+[p.b]
    if min(p.kb.sec(times[j]-times[j-1]),p.kb.sec(times[j+1]-times[j]))<.102:
        return
    on=list(c['on'])
    on[j]=p.kb.sec(attacks[j]-p.a)
    ticks=[v-u for u,v in pairwise(times)]
    src=c['source']
    source_on=list(src['on'])
    source_on[j]*=(attacks[j]-p.a)/(c['attack'][j]-p.a)
    copy=dict(src,on=source_on,source=dict(src['source'],written_ticks=ticks))
    return dict(c,on=on,source=copy,attack=tuple(attacks))


def localized(perform,p,i,c,events,replacement,t):
    """Draw the surrounding gesture once, then place the internal key.

    New equal pairs must not consume a random draw from a later subdivision.
    Keep unrelated timing samples, pitch releases and the final touch state.
    voice12 still validates and plays every contact from this proposal.
    """
    original=p.inflect
    candidate=dict(c)
    def shape(i,ps,steps,span,bound,timing,**kw):
        out=original(i,ps,steps,span,bound,timing,**kw)
        j=t['index']
        if (out.get('feather') or out.get('unequal') or
                any(r['i']<=j+1<=r['i']+2 for r in out['pairs'])):
            return out
        on=list(out['on'])
        off=list(out['off'])
        a=max(kw['start'],on[0]) if not j else on[j]
        b=on[j+2] if j+2<len(on) else span
        u,v=map(int,t['after'].split(':'))
        middle=a+(b-a)*u/(u+v)
        state=dict(out['state'])
        metadata={}
        if u==v:
            # Ask the native pair interpreter for this placement alone. The
            # rest of the proposal keeps its original draw, including any
            # unrelated pair after this window.
            s=p.env.sl[i]
            draw=gait12.phrase(replacement['on'],ps,span,np.random.default_rng([p.seed,i,7821]),
                bind=False,timing=p.kb.memory.feel,feel=(p.kb.memory.previous or {}).get('feel',False),
                last=p.touch,bpm=60*s.d/span,meter=p.env.meter,beat=s.beat,accent=s.beat==0)
            if not draw:return out
            pair=next((q for q in draw['pairs'] if q['i']==j),None)
            if pair:
                if pair['unequal']:return out
                middle=draw['on'][j+1]
                pairs=sorted([*out['pairs'],pair],key=lambda q:q['i'])
                if pairs[-1] is pair:state['residual']=draw['state']['residual']
                metadata=dict(pairs=pairs,eligible=out['eligible']+int(pair['eligible']),
                              moved=out['moved']+int(abs(pair['fraction']-.5)>1e-6))
        gap=middle-a
        if min(gap,b-middle)<.102 or off[j+1]-middle<.048:return out
        # Match the proposed first finger's lift. For the final free
        # release keep the native residual relative to the new gap.
        lift=on[j+1]-off[j]
        if j+2==len(on):
            model=gait12.load()['release']
            base=gait12._mean(model,gait12.release_features(ps[j],ps[j+1]-ps[j],0,gap))
            lift=gap*(base+out['state']['release'])
            if not .004<=lift<=min(.15,gap-.037):return out
        if gap-lift<.048:return out
        on[j+1]=middle
        off[j]=middle-lift
        candidate.update(replacement)
        return dict(out,on=on,off=off,state=state,**metadata)
    with patch.object(p,'inflect',shape):
        return perform(p,i,candidate,events)


def verify(base,trial,old,new,t):
    """Compare the complete form, including later strains and the cut."""
    require(all(base[x]==trial[x] for x in ('seed','bass','length')), 'form clock')
    require(len(base['notes'])==len(trial['notes']), 'contact count')
    require(len(old)==len(new), 'strain count')
    k=t['strain']
    left,right=old[k],new[k]
    for i,(source,result) in enumerate(zip(base['trace']['sections'],trial['trace']['sections'])):
        require(all(source[f]==result[f] for f in ('seed','label','first','stop','pause_ms')),
                'changed boundary')
        if i!=k:require(source['midiSHA256']==result['midiSHA256'],'outside MIDI')
    for i,(a,b) in enumerate(zip(old,new)):
        require(all(a[x]==b[x] for x in ('bass','seed','structure','registration','time_signature')),
                'structure')
        require([w['mpb'] for w in a['trajectory']]==[w['mpb'] for w in b['trajectory']], 'clock')
        if i!=k:
            require(a['fingering']['assignments']==b['fingering']['assignments'], 'other hand')
            require(a['actions']==b['actions'], 'other contacts')
    row=right['voicelines'][t['slot']]
    j=t['index']
    require(row.get('open_passage') and row.get('division_verified') and tuple(row['keys'])==t['keys'],
            'withdrew')
    nominal=list(t['original'][:-1])
    nominal[j+1]=t['at']
    require(list(row['nominal'])==nominal, 'unheard')
    a=t['actual']
    b=tuple(row['actual_ticks'])
    require(a[:j+1]+a[j+2:]==b[:j+1]+b[j+2:], 'other line attacks')
    motion=b[j+1]-a[j+1]
    intended=t['at']-t['original'][j+1]
    require(0<abs(motion)<=480 and motion/intended>=.5,'insufficient or excessive move')
    first,second=t['pair']
    def index(plan):
        return {(r['tick'],r['pitch'],r['hand']):r for r in plan['fingering']['assignments']}
    before,after=index(left),index(right)
    require(len(before)==len(after)==len(left['actions'])==len(right['actions']),'hand length')
    require((a[j],first,'R') in before and (a[j+1],second,'R') in before,'missing finger')
    for key,prior in before.items():
        if key==(a[j],first,'R'):
            other=after[key]
            require('transfer' not in prior and other==dict(prior,end=other['end']),'first finger')
        elif key==(a[j+1],second,'R'):
            require('transfer' not in prior and after.get((b[j+1],second,'R'))==dict(prior,tick=b[j+1]),
                    'second finger')
        else:
            newer=after.get(key)
            if newer!=prior:
                changed=sorted(n for n in prior if not newer or prior[n]!=newer.get(n))
                raise Decline(f'outside hand {key} {changed}')
    changed=[]
    for i,(o,n) in enumerate(zip(base['notes'],trial['notes'])):
        if o==n:continue
        require(o[0]==n[0] and o[3]==n[3] and
                ((o[0]==first and o[1]==n[1]) or (o[0]==second and o[2]==n[2])), 'outside wire')
        changed.append(i)
    require(len(changed)<=2 and any(base['notes'][i][0]==second for i in changed),'wire')
    return dict(issued=b,motion=motion,wire=changed,
                fingers=[before[a[m],t['keys'][m],'R']['finger'] for m in (j,j+1)])


def guarded(form, *, reports=None):
    """Try one supported pair at a time against the original, always at the same seed."""
    @wraps(form)
    def read(c):
        if (not pedal_improv.KEYBOARD.get() or c.get('instrument')!='harpsichord'
                or (c.get('form') or {}).get('kind')!='binary'
                or (c.get('style'),c.get('meter')) not in (('loure','6/4'),('pavane','2/2'))
                or c.get('passes')!=1 or not 0<c.get('florid',0)<=1
                or any(c.get(k) for k in ('continuation','bass','hands','silent','light','upper',
                                          'stroke','pince','rh_options','finish','clauses'))):
            return form(c)
        with reader._LOCK:
            native=reader.chains
            perform=voice12.Player.perform_choice
            def run(target=None):
                plans={}
                calls=[]
                def observe(*args,**kw):
                    if target is not None:
                        require(len(calls)<len(old) and kw.get('seed')==old[len(calls)]['seed'],'retry')
                    calls.append(kw.get('seed'))
                    def choose(p,i,candidate,events):
                        replacement=proposed(p,i,candidate,target)
                        if not replacement:return perform(p,i,candidate,events)
                        return localized(perform,p,i,candidate,events,replacement,target)
                    if target is not None and target['strain']==len(calls)-1:
                        # Clock inputs precede every proposed contact. Retain
                        # actual contact history, including the moved attack.
                        clock=[e['mpb'] for e in old[target['strain']]['trajectory']]
                        original=play.perform
                        def replay(*args,**kwargs):
                            if kwargs.get('clock33') is None:kwargs['clock33']=clock
                            return original(*args,**kwargs)
                        with patch.object(voice12.Player,'perform_choice',choose), \
                                patch.object(play,'perform',replay):
                            plan=native(*args,**kw)
                    else:
                        plan=native(*args,**kw)
                    plans[sha256(assess10.encode(plan)).hexdigest()]=plan
                    return plan
                with patch.object(reader,'chains',observe):
                    config=deepcopy(c)
                    if target is not None:config['tries']=1
                    output=form(config)
                if 'error' in output:return output,[],calls
                return output,[plans[s['midiSHA256']] for s in output['trace']['sections']],calls

            base,old,calls=run()
            if not old or calls!=[p['seed'] for p in old]:return base
            options=[t for k,(p,s) in enumerate(zip(old,base['trace']['sections']))
                     for t in targets(p,k,s['stop']-s['first'])]
            picked=None
            # Bound the number of full-form checks on long custom inputs.
            for t in sorted(options,key=lambda t:-t['ratio'])[:4]:
                report=dict(t)
                if reports is not None:reports.append(report)
                try:
                    require(t['chord'],'nonchord')
                    trial,new,_=run(t)
                    require('error' not in trial,'reader refusal')
                    report.update(verify(base,trial,old,new,t))
                except Decline as error:
                    report['reason']=str(error)
                    continue
                except (ValueError,AssertionError,IndexError,KeyError,RuntimeError,voice15.Blocked) as error:
                    report['reason']=type(error).__name__
                    continue
                report['selected']=picked is None
                if picked is None:picked=trial
                if reports is None:break
            return picked if picked is not None else base
    return read
