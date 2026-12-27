"""Private generation-only policy. The sealed reader still constructs and verifies every note."""
from contextlib import contextmanager
from unittest.mock import patch

WIDTH=('octave','peak_upper_keys')


def threshold(target,organ):
    from cadence11 import clamp
    octave=clamp(target['octave'],.1,.88)
    return clamp(.34+.28*(target['peak_upper_keys']-3.)+.42*octave+.15*organ,.12,.91)


def commitment(base):
    i=len(base['structure'])-1
    s=base['structure'][i]
    contacts=[n for n in base['actions'] if n['i']==i and n['kind']=='cadence-octave' and n['hand']=='L']
    rows=[r for r in base['cadence_pairs'] if r['arrival']==i and r['level']=='terminal']
    if len(contacts)!=1 or len(rows)!=1:return
    action,=contacts
    row,=rows
    m=action['m']
    a,b=round(960*action['on']),round(960*action['end'])
    witness=[f for f in base['fingering']['assignments']
             if (f['tick'],f['end'],f['pitch'],f['track'])==(a,b,m,1)]
    if (len(witness)!=1 or witness[0]['hand']!='L' or row.get('added_octave')!=m
        or m not in (s['b']-12,s['b']+12) or not row['width_draw']<row.get('octave_probability',0)
        or base['fingering'].get('withheld_octave18')):return
    return dict(slot=i,key=m,on=a,end=b,probability=row['octave_probability'],draw=row['width_draw'],
                width={k:row['arrival_target'][k] for k in WIDTH},grip=tuple(s['voicing']),
                score=(s['b'],s['t'],s['d'],s['event'],s['text']),kind=row['kind'])


def gate(commit,player,i,kb):
    from cadence11 import MS
    e=player.e
    row=player.land.get(i)
    if not commit or i!=commit['slot'] or i!=len(e.sl)-1 or not row:return 'other'
    if getattr(e,'withhold_octave18',False):return 'withheld'
    s=e.sl[i]
    if ((s.b,s.t,s.d,s.event,s.text)!=commit['score'] or row['kind']!=commit['kind'] or
        row['level']!='terminal' or tuple(e.path[i])!=commit['grip']):return 'score or grip'
    if row['width_draw']!=commit['draw']:return 'draw'
    old=threshold(commit['width'],e.organ)
    fresh=threshold(row['arrival_target'],e.organ)
    if old!=commit['probability'] or not fresh<=commit['draw']<old:return 'no reversal'
    key=kb.keys.get(commit['key'])
    if key and kb.abs(commit['on'])<max(key['off']+56*MS,key['onset']+155*MS):return 'key unavailable'
    return 'retain'


@contextmanager
def policy(log):
    import cadence11
    from r028 import ground28
    native=ground28.schedule
    original=cadence11.Player.arrange

    @contextmanager
    def schedule(base,required):
        prev=commitment(base)
        record=dict(input=prev,decisions=[])
        log.append(record)
        def arrange(player,i,events,kb):
            if not prev or i!=prev['slot']:return original(player,i,events,kb)
            decision=gate(prev,player,i,kb)
            d=dict(decision=decision)
            record['decisions'].append(d)
            if decision!='retain':return original(player,i,events,kb)
            pair=player.land[i]
            fresh=pair['arrival_target']
            local=threshold(fresh,player.e.organ)
            d.update(local=local,draw=pair['width_draw'],original=prev['probability'])
            # These two fields enter only the native terminal octave test in arrange().
            # No RNG draw, contact or finger is manufactured. The other targets remain current.
            pair['arrival_target']=dict(fresh,**prev['width'])
            try:
                result=original(player,i,events,kb)
            finally:
                pair['arrival_target']=fresh
            d['offered']=[r[:3] for r in result if r[3:5]==('L','cadence-octave')]
            if d['offered']:
                assert d['offered'][0][2]==prev['key']
                assert pair['width_draw']==prev['draw'] and pair['octave_probability']==prev['probability']
                pair['octave_committed39']=dict(local=local,original=prev['probability'])
            return result
        with native(base,required),patch.object(cadence11.Player,'arrange',arrange):
            yield

    with patch.object(ground28,'schedule',schedule):
        yield
