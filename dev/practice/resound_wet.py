"""Measure two additional bass contacts, using existing --resound room captures.

.venv/bin/python -IB dev/practice/resound_wet.py

Fresh audio drives the measured windows. The saved player has a separate
source and contact check. No browser, fresh inference or sample processing.
"""
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import exchange_wet as wet
from exchange_wet import HOP, WIDTH, FLOOR, MARGINS, mix, np, comparisons, pair, tick, pitch

ROOT=HERE.parents[1]/'local/instrument_practice/resound'
OUT=ROOT/'room'
INPUT='49fa30f1edc126755ea1eedab4b3e19c8018be3db6f2691ef25234abc779b382'
PINS={65445:wet.PIN,57433:'a2f6363a0ffae7f50f0229feb8b2f16902198b647bd6fcdd257acd564ecaffc0'}
NAMES=('73900-active-25','73906-active-25')


def transition(base,trial,offer):
    i,m=offer['slot'],offer['key']
    for k in ('cfg','length','score','grips','bass','tempo','played','seed','transfers','figures'):
        assert base[k]==trial[k]
    assert base['score'][i][0]==m and base['cfg']['florid']==.25
    assert base['sha256']!=trial['sha256'] and base['wireSHA256']!=trial['wireSHA256']
    assert offer['start']<offer['up']<offer['again']<offer['end']
    for key,field in [('contacts','m'),('fingers','pitch')]:
        old,new=base[key],trial[key]
        assert len(new)==len(old)+1
        assert [v for v in old if v['hand']=='R']==[v for v in new if v['hand']=='R']
        prior,=[v for v in old if v not in new]
        first,second=sorted([v for v in new if v not in old],key=lambda n:n['tick'])
        assert prior[field]==m and prior['hand']=='L' and prior['track']==0
        assert (prior['tick'],prior['end'])==(offer['start'],offer['end'])
        original=dict(prior,end=offer['up'])
        again=dict(prior,tick=offer['again'],track=1)
        if key=='contacts':
            assert prior['kind']=='bass' and prior['tag']==0
            assert prior['on']==base['bass'][i]<first['off']<second['on']<prior['off']<=base['bass'][i+1]
            original['off']=first['off']
            again.update(kind='repeat',on=second['on'])
            coincident=[n for n in old if n['on']==second['on']]
            assert all(n['hand']=='R' for n in coincident)
            gap=second['on']-first['off']
            turn=dict(key=m,withRH=[n['m'] for n in coincident],lift=first['off'],on=second['on'],off=prior['off'],
                      start=first['on'],gapMs=1000*gap,savedGapMs=1000*(tick(second['on'])-tick(first['off'])))
        else:
            turn['finger']=prior['finger']
        assert first==original and second==again
    return turn


def db(pcm,t,u):
    piece=pcm[round(t*mix.SR):round(u*mix.SR)]
    return float(10*np.log10(max(1e-20,np.mean(piece**2))))


def analyze(name,base,trial,checkpoint):
    event,=[e for e in trial['events'] if e['status']=='issued']
    slot=event['offer']['slot']
    turn=transition(base,trial,event['offer'])
    # Reuse only the earlier audit's receipt checks, scoped to this process.
    with patch.multiple(wet,OUT=OUT,PINS=PINS):
        old,left,x,a=wet.wet(65445,name,slot,event,base,checkpoint)
        new,right,y,b=wet.wet(57433,name,slot,event,trial,checkpoint)
    compare=comparisons(old,new,x,y)
    assert compare['changed'] and compare['sameBassTimes'] and compare['fullLengthMatched']
    assert old['roles']==new['roles'] and left['probe']['delay']==right['probe']['delay']
    assert old['fresh']['recordings']==new['fresh']['recordings']
    assert x.shape==y.shape and a.shape==b.shape
    assert left['fresh']+1==right['fresh'] and left['sources']+2==right['sources']
    for mode,when in [('fresh',float),('saved',tick)]:
        removed,=compare[mode]['removed']
        first,second=sorted(compare[mode]['added'],key=lambda n:n[1])
        assert list(removed)==[turn['key'],when(turn['start']),when(turn['off']),0]
        assert list(first)==[turn['key'],when(turn['start']),when(turn['lift']),0]
        assert list(second)==[turn['key'],when(turn['on']),when(turn['off']),0]
    begin,end=old['begin'],old['cut']
    start=max(0.,begin-.45)
    clip=pair(OUT,name+'-pair.wav',start,x,y)
    assert start<=compare['firstAbove8Lsb']<turn['on']+.1 and end<=start+5.88
    compare['slotDeltaDbFS']=db(x-y,begin,end)
    compare['nextSecondDeltaDbFS']=db(x-y,end,end+1)
    for stats,pcm in [(left,x),(right,y)]:
        stats['gapRmsDbFS']=db(pcm,turn['lift'],turn['on'])
        stats['attackRmsDbFS']=db(pcm,turn['on'],turn['on']+.1)
    return dict(name=name,slot=slot,config=base['cfg'],roles=old['roles'],begin=begin,end=end,
                probedSeconds=round(a.shape[1]*HOP,6),turn=turn,clip=clip,comparison=compare,
                control=left,trial=right,effects={m:wet.effects(a,b,m) for m in MARGINS})


def urls(rows,totals):
    lines=['# A second touch on a long bass note', '',
           'The first six seconds play the original. The trial begins at 6.600 s after '
           'a 600 ms pause. Both excerpts keep the full stereo mix and original gain, '
           'with short fades at the edges. The right hand keeps every key and finger. '
           'The same left finger lifts and sounds the bass again.', '']
    for r in rows:
        c,clip,t=r['config'],r['clip'],r['turn']
        at=t['on']-clip['start']
        company=('It coincides with the original right-hand ' +
                 ' and '.join(map(pitch,t['withRH']))+'.' if t['withRH'] else
                 'There is no simultaneous right-hand attack.')
        lines.extend([f"## {c['key']}, {c['meter']}, {c['bpm']} BPM, seed {c['seed']}", '',
                      f"[Compare both readings]({clip['file']}) · Sparse. Listen for "
                      f"{pitch(t['key'])} at {at+6.6:.3f} s in the second reading. The matching "
                      f"position in the first reading falls at {at:.3f} s.", '',
                      f"The trial lifts for {t['gapMs']:.1f} ms before returning on finger "
                      f"{t['finger']}. Reopening the take gives a {t['savedGapMs']:.0f} ms gap. {company}",''])
        for field,title in [('control','Earlier'),('trial','Trial')]:
            v=r[field]
            lines.append(f"- {title} [Play](<{v['play']}>) · [Saved take](<{v['saved']}>) · "
                         f"[Full recording]({v['port']}/{v['voice']['file']})")
        lines.extend(['',f"Measured on bass note {r['slot']+1}, {r['begin']:.3f} to {r['end']:.3f} s. "
                      f"Full stereo RMS changes from {r['control']['slotRmsDbFS']:.2f} to "
                      f"{r['trial']['slotRmsDbFS']:.2f} dBFS. The first 100 ms after the return "
                      f"go from {r['control']['attackRmsDbFS']:.2f} to {r['trial']['attackRmsDbFS']:.2f} dBFS.",''])
        lines.extend(wet.table(r['effects'],[12]))
    lines.extend(['## Both bass notes',''])
    lines.extend(wet.table(totals,MARGINS))
    lines.extend(['## Measurement','',
                  'Each 100 ms stereo RMS window represents 25 ms. The full fresh mix sets the '
                  'shared compressor gain. The saved playback checks cover contacts, source '
                  'recordings, rates and gains. The summed roots add bass and octave energies. '
                  'The separate each-root comparison tests the fifth against each register. '
                  'The fifth must exceed −55 dBFS to count. A weak role lies below both others '
                  'by more than the margin, with both others above −55 dBFS. For all three roles '
                  'within the margin, the strongest must exceed −55 dBFS. Gains count windows '
                  'leaving an imbalance or entering the all-roles range. Losses count the '
                  'reverse. These two cases cannot establish a listener preference.', ''])
    return '\n'.join(lines)


def main():
    assert __debug__ and mix.SR==44100 and HOP==.025 and WIDTH==.1
    paired=wet.load(ROOT/'cases/paired.json')
    trial=wet.load(ROOT/'cases/a2f6363a0ffa-room.json')
    assert paired['reference']==trial['reference']==PINS[65445]
    assert trial['session']==PINS[57433] and trial['method']=='room'
    assert paired['inputs']==trial['inputs']==INPUT
    assert paired['checkpoint']==trial['checkpoint']
    rows=[]
    for name in NAMES:
        base,current=[next(r for r in bundle['rows'] if r['name']==name) for bundle in (paired,trial)]
        row=analyze(name,base,current,trial['checkpoint'])
        rows.append(row)
        print(name,row['turn'],{k:(v['before'],v['after']) for k,v in row['effects'][12].items()})
    totals=wet.summary(rows)
    checked=dict(pins=PINS,checkpoint=trial['checkpoint'],inputs=INPUT,sr=mix.SR,width=WIDTH,
                 hop=HOP,floor=FLOOR,columns=wet.COLUMNS+['summedRoots','fullMix'],
                 units='first frame index, stereo shared-gain RMS dBFS, durations in seconds',
                 source='fresh full mix',saved='contact grid and source schedule only',
                 probedSeconds=round(sum(r['probedSeconds'] for r in rows),6),
                 aggregate=totals,results=rows)
    wet.save(OUT/'summary.json',json.dumps(checked,allow_nan=False,separators=(',',':'))+'\n')
    wet.save(OUT/'urls.md',urls(rows,totals))
    for margin in MARGINS:
        print(margin,{k:(v['before'],v['after']) for k,v in totals[margin].items()})


if __name__=='__main__':
    main()
