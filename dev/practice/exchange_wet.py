"""Check the four recorded exchanges after both balance_browser.mjs --exchange captures.

.venv/bin/python -IB dev/practice/exchange_wet.py

Probe windows come from the fresh reading through the actual shared compressor.
The packed replay check covers source choice and schedule. No saved-take audio
or stem is synthesized here. The A/B excerpts use the original full mixes.
"""
from collections import Counter
from hashlib import sha256
import json
from math import floor
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from bass_wet import PIN, FLOOR, WIDTH, mix, np, combined, comparisons, pair, save, wave_data
from balance_wet import frame_levels

BASE = HERE.parents[1]/'local/instrument_practice/low_fifth'
OUT = BASE/'room'
INPUT = 'eeaaccae2a12d0b207d90b4c74083c11e26d778d43eb01286bbe2f7d495065e9'
PINS = {65445:PIN, 56759:'a291f1e1582ce23cc8e0ca3647cbea44b073e39715027624957f66fe2bdd8813'}
COLUMNS = ['frame','bass','fifth','octave','third','other']
MARGINS = (9,12,15)
HOP = mix.HOP


def load(path):
    return json.loads(path.read_bytes())


def panels():
    base = load(BASE/'cases/paired.json')
    trial = load(BASE/'cases/a291f1e1582c-room.json')
    assert base['reference'] == trial['reference'] == PIN
    assert trial['session'] == PINS[56759] and trial['method'] == 'room'
    assert base['checkpoint'] == trial['checkpoint']
    assert base['inputs'] == trial['inputs'] == INPUT
    rows = []
    for r in trial['rows']:
        choices = [e for e in r.get('events',[]) if e['status']=='issued']
        if r['group']!='active' or not choices:
            continue
        event, = choices
        old, = [a for a in base['rows'] if a['name']==r['name']]
        for k in ('cfg','seed','length','bass','score','grips'):
            assert old[k] == r[k]
        slot = event['offer']['slot']
        assert old['sha256'] != r['sha256']
        rows.append((r['name'],slot,event,old,r))
    assert len(rows)==4
    return rows,trial['checkpoint']


def tick(x):
    return floor(x*200+.5)/200


def schedule(r,native):
    f,q = r['fresh'],r['replay']
    for k in ('sha256','notes','seed','length','bass'):
        assert f['bridge'][k]==f['singleTry'][k]
    assert f['bridge']['sha256']==native['sha256']
    assert f['bridge']['seed']==native['played']==native['seed']
    assert f['bridge']['notes']==[[c[k] for k in ('m','on','off','tag')] for c in native['contacts']]
    assert r['notes']==f['notes']==sorted(f['bridge']['notes'],key=lambda n:n[1])
    assert q['bridge']['rounds']==1 and 'sha256' not in q['bridge']
    assert f['bass']==r['bass']==native['bass'] and q['bass']==list(map(tick,f['bass']))
    assert f['length']==native['length'] and q['length']==tick(f['length'])
    assert q['url']==f['link'] and q['recordings']==f['recordings']
    source_rows=[]
    for item in (f,q):
        assert item['advancedTransportClock'] and item['live']>0
        assert np.allclose(item['notes'],item['strikes'],rtol=0,atol=1.e-7)
        cursor=0
        stamps=[]
        for m,t,v,k in item['notes']:
            sources=item['sources'][cursor:cursor+2+bool(k)]
            cursor+=len(sources)
            expected=[(t,v)]+([(t+.0017,v)] if k else [])+[(v,0)]
            for source,(a,b) in zip(sources,expected,strict=True):
                assert source['sample'] in item['recordings']
                assert abs(source['on']-a)<1.e-7 and abs(source['off']-b)<1.e-7
            stamps.append((m,t,v,k,[(x['sample'],x['rate'],x['gain']) for x in sources]))
        assert cursor==len(item['sources'])
        source_rows.append(stamps)
    old=sorted(source_rows[0],key=lambda n:(n[1],n[0]))
    assert source_rows[1]==[(m,tick(a),tick(b),k,s) for m,a,b,k,s in old]
    error=max(abs(x-tick(x)) for _,a,b,_,_ in old for x in (a,b))
    assert error<=.002500001
    return dict(fresh=len(f['notes']),restored=len(q['notes']),sources=len(f['sources']),
                maxSavedErrorMs=error*1000,hash=f['bridge']['sha256'],play=f['url'],saved=f['link'])


def wet(port,name,slot,event,native,checkpoint):
    folder=OUT/str(port)
    path=folder/(name+'.json')
    r=load(path)
    assert r['port']==port and r['session']==PINS[port] and r['checkpoint']==checkpoint
    assert r['item']['choice']==event and r['item']['slot']==slot
    begin,cut=r['bass'][slot:slot+2]
    assert (r['begin'],r['cut'])==(begin,cut)
    checked=schedule(r,native)
    low=native['score'][slot][0]
    third,=set(native['grips'][slot])-{low+7,low+12}
    assert third-low in (3,4,15,16)
    roles=dict(bass=[low],fifth=[low+7],octave=[low+12],third=[third])
    assert all(r['roles'][k]==v for k,v in roles.items())
    role_keys=set(sum(roles.values(),[]))
    other=set(r['roles']['other'])
    assert other==set(n[0] for n in r['notes'])-role_keys
    assert all(m in role_keys for m,t,*_ in r['notes'] if begin<=t<cut)
    for k,keys in r['roles'].items():
        assert r['voices'][k]['contacts']==sum(n[0] in keys for n in r['notes'])
    probe=r['probe']
    assert probe['columns']==COLUMNS and max(probe[k] for k in ('preDb','sharedDb','gainProjectionDb'))<-100
    frames=np.asarray(probe['rows']).T
    indices=frames[0].astype(int)
    start=begin+np.arange(len(indices))*HOP
    assert start[-1]+WIDTH<cut<=begin+len(start)*HOP+WIDTH
    assert np.array_equal(indices,np.rint(start*mix.SR)) and np.isfinite(frames).all()
    voice=r['voices']['mix']
    assert voice['contacts']==len(r['notes']) and voice['end']==native['length']
    pcm=wave_data(folder/voice['file'],voice)
    assert len(pcm)==round(voice['seconds']*mix.SR)
    assert voice['peak']<1 and voice['sideDb']<0
    body=frame_levels(pcm,indices)
    start,stop=round(begin*mix.SR),round(cut*mix.SR)
    checked['slotRmsDbFS']=float(10*np.log10(np.mean(pcm[start:stop]**2)))
    db=frames[1:]
    wet_root=combined(db[0],db[2])
    checked.update(port=port,receiptSHA256=sha256(path.read_bytes()).hexdigest(),voice=voice,
                   probe={k:v for k,v in probe.items() if k!='rows'},
                   otherPeakDb=float(db[4].max()),otherAboveFloor=seconds(db[4]>FLOOR),
                   rows=np.column_stack((frames.T,wet_root,body)).tolist())
    return r,checked,pcm,db


def seconds(mask):
    return round(int(np.count_nonzero(mask))*HOP,6)


def masks(db,margin):
    bass,fifth,octave,third,_=db
    root=combined(bass,octave)
    both=np.stack([root,third,fifth])
    peak=both.max(axis=0)
    flags=dict(low=(fifth>FLOOR)&(fifth>bass+margin),
               combined=(fifth>FLOOR)&(fifth>root+margin),
               each=(fifth>FLOOR)&(fifth>np.maximum(bass,octave)+margin),
               clear=(peak>FLOOR)&(both.min(axis=0)>=peak-margin))
    for i,k in enumerate(('rootWeak','thirdWeak','fifthWeak')):
        other=np.delete(both,i,axis=0).min(axis=0)
        flags[k]=(other>FLOOR)&(both[i]<other-margin)
    assert np.all(~flags['combined']|flags['each']) and np.all(~flags['each']|flags['low'])
    return flags


def effects(a,b,margin):
    before,after=masks(a,margin),masks(b,margin)
    tails=(a[4]>FLOOR)|(b[4]>FLOOR)
    stats={}
    for role,x in before.items():
        y=after[role]
        good,bad=(y&~x,x&~y) if role=='clear' else (x&~y,y&~x)
        stats[role]=dict(before=seconds(x),after=seconds(y),gain=seconds(good),loss=seconds(bad),
                          net=round(seconds(good)-seconds(bad),6),flipsWithTail=seconds((x^y)&tails))
    return stats


def summary(rows):
    result={}
    for m in MARGINS:
        result[m]={}
        for k in rows[0]['effects'][m]:
            data=[row['effects'][m][k] for row in rows]
            totals={field:round(sum(item[field] for item in data),6) for field in data[0]}
            totals['worse']=[r['name'] for r,x in zip(rows,data) if x['net']<0]
            result[m][k]=totals
    return result


def analyze(name,slot,event,base,trial,checkpoint):
    old,left,x,a=wet(65445,name,slot,event,base,checkpoint)
    new,right,y,b=wet(56759,name,slot,event,trial,checkpoint)
    comparison=comparisons(old,new,x,y)
    assert comparison['changed'] and comparison['sameBassTimes'] and comparison['fullLengthMatched']
    assert old['fresh']['recordings']==new['fresh']['recordings']
    assert left['probe']['delay']==right['probe']['delay']
    assert old['roles']==new['roles']
    assert x.shape==y.shape and a.shape==b.shape
    for mode in ('fresh','saved'):
        diff=comparison[mode]
        assert len(diff['removed'])==len(diff['added'])==4
        assert Counter(n[0] for n in diff['removed'])==Counter(n[0] for n in diff['added'])
        assert Counter(n[1] for n in diff['removed'])==Counter(n[1] for n in diff['added'])
    removed,added=(comparison['fresh'][k] for k in ('removed','added'))
    old_attacks=Counter(tuple(n[:2]) for n in removed)
    new_attacks=Counter(tuple(n[:2]) for n in added)
    first,second=sorted(t for m,t in (old_attacks-new_attacks).elements())
    assert old['begin']<=first<second<old['cut']
    start=max(0,first-2.25)
    clip=pair(OUT,name+'-pair.wav',start,x,y)
    assert start<=comparison['firstAbove8Lsb']<first+.03 and second<start+5.8
    lo,hi=round(old['begin']*mix.SR),round(old['cut']*mix.SR)
    def residual(start,stop):
        power = np.mean((x[start:stop]-y[start:stop])**2)
        return float(10*np.log10(power)) if power else None
    comparison['slotDeltaDbFS']=residual(lo,hi)
    comparison['nextSecondDeltaDbFS']=residual(hi,hi+mix.SR)
    comparison['heldAfterSlot']=max(0,max(n[2] for n in removed+added)-old['cut'])
    return dict(name=name,slot=slot,config=base['cfg'],opening=slot<base['stop'],roles=old['roles'],
                begin=old['begin'],end=old['cut'],probedSeconds=round(a.shape[1]*HOP,6),
                swaps=[first,second],clip=clip,comparison=comparison,control=left,trial=right,
                effects={m:effects(a,b,m) for m in MARGINS})


def table(stats,margins):
    names={'low':'Fifth above bass','combined':'Fifth above summed roots',
           'each':'Fifth above each root','clear':'All roles within margin',
           'rootWeak':'Weak root','thirdWeak':'Weak third','fifthWeak':'Weak fifth'}
    out=['| Margin | Measure | Earlier, s | Trial, s | Gained, s | Lost, s |',
         '| ---: | --- | ---: | ---: | ---: | ---: |']
    for m in margins:
        for tag,title in names.items():
            v=stats[m][tag]
            out.append(f"| {m} dB | {title} | {v['before']:.3f} | {v['after']:.3f} | "
                       f"{v['gain']:.3f} | {v['loss']:.3f} |")
    return out+['']


def pitch(n):
    name='C C♯ D E♭ E F F♯ G A♭ A B♭ B'.split()[n%12]
    return name+str(n//12-1)


def urls(rows,totals):
    lines=['# Exchanging two attacks on the harpsichord', '',
           'Each recording plays six seconds of the earlier version, then six seconds of the '
           'trial beginning at 6.600 s. The original stereo room mix keeps its gain. The edges '
           'have a 25 ms fade in for cuts inside a phrase and a 120 ms fade out.', '',
           'The tables count the complete changed bass note in each reading. Gained time '
           'counts windows leaving an imbalance, or entering the all-roles range. Lost time '
           'counts the opposite change. A window contributes 25 ms. Gains and losses can '
           'occur in different windows of one reading.', '']
    for r in rows:
        c,clip=r['config'],r['clip']
        first,second=[t-clip['start'] for t in r['swaps']]
        bass,fifth,octave,third=[pitch(r['roles'][k][0]) for k in COLUMNS[1:-1]]
        where='during the initial pedal' if r['opening'] else 'after the initial pedal'
        lines.extend([f"## {c['key']}, {c['meter']}, {c['bpm']} BPM, seed {c['seed']}", '',
                      f"[Compare the two readings]({clip['file']}) · "
                      f"{'Florid' if c['florid']==1 else 'Rich'}, bass note {r['slot']+1} {where}. "
                      f"Over {bass} with {third}, {octave} followed by {fifth} becomes "
                      f"{fifth} followed by {octave}. The two attacks fall at "
                      f"{first:.3f} and {second:.3f} s in the first clip, "
                      f"{first+6.6:.3f} and {second+6.6:.3f} s in the trial.",''])
        for field,title in [('control','Earlier'),('trial','Trial')]:
            v=r[field]
            lines.append(f"- {title} [Play](<{v['play']}>) · [Saved take](<{v['saved']}>) · "
                         f"[Full recording]({v['port']}/{v['voice']['file']})")
        lines.extend(['',f"Measured from {r['begin']:.3f} through {r['end']:.3f} s. "
                      f"Full stereo RMS changes from {r['control']['slotRmsDbFS']:.2f} to "
                      f"{r['trial']['slotRmsDbFS']:.2f} dBFS. Other pitches exceed −55 dBFS "
                      f"for {r['control']['otherAboveFloor']:.3f} s "
                      f"in the earlier version and {r['trial']['otherAboveFloor']:.3f} s in the trial.",''])
        if r['comparison']['heldAfterSlot']:
            t=r['comparison']['heldAfterSlot']
            lines.extend([f"One of the changed keys holds for another {t:.3f} s beyond this bass note. "
                          "The clip includes the continuation. The role measurements stop at the next bass.",''])
        lines.extend(table(r['effects'],[12]))
    lines.extend(['## All four changed bass notes',''])
    lines.extend(table(totals,MARGINS))
    lines.extend(['## How to read the measurements','',
                  'The probes measure stereo RMS over 100 ms every 25 ms while the full '
                  'mix determines the compressor gain. The summed roots add the energies '
                  'of the bass and its octave. The separate each-root comparison requires '
                  'the fifth to exceed both registers individually. A fifth must exceed '
                  '−55 dBFS to count. A weak role falls below both others by more than '
                  'the stated margin, with both others above −55 dBFS. For all three roles '
                  'within the margin, the strongest must exceed −55 dBFS. Other pitches '
                  'retain their room decay in the full recording.', '',
                  'Only fresh playback was rendered through the room. The saved links '
                  'were reopened and checked for pitch, source, gain, playback rate and '
                  'contact times on the 5 ms storage grid. Measurements cover four '
                  'selected exchanges. They cannot establish preference or a rate over '
                  'the full repertory.', ''])
    return '\n'.join(lines)


def main():
    assert __debug__ and mix.SR==44100 and HOP==.025 and WIDTH==.1
    cases,checkpoint=panels()
    pending=[]
    rows=[]
    for request in cases:
        missing=[str(p)+'/'+request[0] for p in PINS if not (OUT/str(p)/(request[0]+'.json')).exists()]
        if missing:
            pending.extend(missing)
            continue
        row=analyze(*request,checkpoint)
        rows.append(row)
        print(row['name'],{k:(v['before'],v['after']) for k,v in row['effects'][12].items()})
    if pending:
        raise SystemExit('Waiting for capture of '+', '.join(pending))
    totals=summary(rows)
    pedal=summary([r for r in rows if r['opening']])
    checked=dict(pins=PINS,checkpoint=checkpoint,inputs=INPUT,sr=mix.SR,width=WIDTH,hop=HOP,
                 floor=FLOOR,columns=COLUMNS+['summedRoots','fullMix'],
                 units='first frame index, stereo shared-gain RMS dBFS, durations in seconds',
                 source='fresh full mix',saved='contact grid and source schedule only',
                 probedSeconds=round(sum(r['probedSeconds'] for r in rows),6),
                 aggregate=totals,pedal=pedal,results=rows)
    save(OUT/'summary.json',json.dumps(checked,allow_nan=False,separators=(',',':'))+'\n')
    save(OUT/'urls.md',urls(rows,totals))
    for margin in MARGINS:
        print(margin,{k:(v['before'],v['after']) for k,v in totals[margin].items()})


if __name__=='__main__':
    main()
