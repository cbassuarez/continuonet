"""Compare the split keyboard returns with the 65445 pedal recordings.

node dev/practice/balance_browser.mjs PORT SESSION --oriented
.venv/bin/python -IB dev/practice/bass_wet.py PORT
For 73810, append --bass-transfer to each browser invocation instead of
--oriented, then pass the trial port and --bass-transfer to this check.

Each register retains shared full-room compressor gain. When grouping roles
add energies, including that of the two Ds. The actual listening clips are
cropped directly from each full stereo mix, never from a sum of stems.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from balance_wet import FOLDER, FLOOR, WIDTH, np, mix, wave_data, pair_wave, save
from balance_bass import runs

ROOT = FOLDER.parent
REFERENCE = ROOT/'register/65445'
PIN = 'cb08837e124bfde714e2703d7422f4b8a7ac2d70b97af2791d88fa4a52b68624'
NAMES = ['D3','A3','D4','F4','A4']
MIDI = [50,57,62,65,69]
C_NAMES = ['C3','G3','C4','E4','G4']


def combined(*parts):
    power = np.where(np.array(parts) <= -200, 0., 10**(np.array(parts)/10))
    return 10*np.log10(np.maximum(1e-20, power.sum(axis=0)))


def activity(time, db, bass, margin):
    low, a, octave, third, high = db
    # Include tails on either side of the voicing change. Separate the
    # lower fifth from any register-independent imbalance in the triad.
    root = combined(low, octave)
    fifth = combined(a, high)
    chord = np.stack([root, third, fifth])
    peak = chord.max(axis=0)

    def measure(mask):
        spans = runs([float(t) for t in time[mask]], bass)
        spans['byBar'] = [round(float((mask & (time>=lo) & (time<hi)).sum())*mix.HOP, 6)
                          for lo,hi in zip(bass[:5],bass[1:6])]
        return spans

    result = {}
    for i,role in enumerate(['root','third','fifth']):
        other = np.delete(chord, i, axis=0).min(axis=0)
        result[role+'Weak'] = measure((other>FLOOR) & (chord[i]<other-margin))
    result['lowAOverBass'] = measure((a>FLOOR) & (a>low+margin))
    result['highAOverBass'] = measure((high>FLOOR) & (high>low+margin))
    result['fifthOverBass'] = measure((fifth>FLOOR) & (fifth>low+margin))
    result['fifthOverRoot'] = measure((fifth>FLOOR) & (fifth>root+margin))
    result['clear'] = measure((peak>FLOOR) & (chord.min(axis=0)>=peak-margin))
    return result


def read_case(folder, label):
    r = json.loads((folder/(label+'.json')).read_bytes())
    p, fresh, replay = r['probe'],r['fresh'],r['replay']
    transfer = label=='73810-active-100'
    names,keysInOrder = (C_NAMES,[48,55,60,64,67]) if transfer else (NAMES,MIDI)
    bars = 4 if transfer else 5
    assert r['cut']==r['bass'][bars] and r['begin']==0
    assert fresh['bridge']['seed']==r['config']['seed']==(73810 if transfer else 71111)
    opening=[n for n in fresh['notes'] if n[1]<r['cut']]
    assert r['notes']==(fresh['notes'] if transfer else opening)
    assert fresh['recordings']==replay['recordings']
    assert len(fresh['notes'])==len(replay['notes'])==len(fresh['strikes'])==len(replay['strikes'])
    assert max(p[k] for k in ('sharedDb','gainProjectionDb','preDb'))<-100
    if folder==REFERENCE:
        assert r['session']==PIN and p['columns']==['frame',*NAMES[:-1]]
    else:
        assert p['columns']==['frame',*names]+(['other'] if transfer else [])
        for k in ('seed','sha256','notes','length','bass'):
            assert fresh['bridge'][k]==fresh['singleTry'][k]
    keys = {n[0] for n in opening}
    assert keys<=set(keysInOrder)
    assert len(r['notes'])==sum(v['contacts'] for k,v in r['voices'].items() if k!='mix')
    for k,m in zip(names,keysInOrder):
        if m in keys:
            assert r['roles'][k]==[m]
        else:
            assert m==keysInOrder[-1] and (transfer or k not in r['roles'])
    starts,*db = np.array(p['rows']).T
    if transfer:
        assert np.max(db.pop())<=-199
    if len(db)==4:
        db.append(np.full(len(starts),-200.))
    db=np.array(db)
    assert np.all(np.isfinite(db)) and (keysInOrder[-1] in keys)==bool(np.any(db[4]>-200))
    centers=np.round(np.arange(len(starts))*mix.HOP+WIDTH/2,6)
    ix=np.arange(0,r['cut']-WIDTH,mix.HOP)
    assert len(ix)==len(centers) and np.array_equal(np.rint(ix*mix.SR),starts)
    voice = r['voices']['mix']
    pcm = wave_data(folder/voice['file'],voice)
    registers=[]
    for start,end in zip(r['bass'][:bars],r['bass'][1:bars+1]):
        registers.append(dict(start=start,end=end,
                              struck=[n[0] for n in r['notes'] if start<=n[1]<end],
                              carried=[n[0] for n in r['notes'] if n[1]<start<n[2]]))
    margins={m:activity(centers, db, r['bass'][:bars+1], m) for m in (9,12,15)}
    if transfer:
        for stats in margins.values():
            stats['lowGOverBass']=stats.pop('lowAOverBass')
            stats['highGOverBass']=stats.pop('highAOverBass')
    result=dict(port=r['port'],session=r['session'],hash=fresh['bridge']['sha256'],
                bass=r['bass'],cut=r['cut'],contacts=len(fresh['notes']),restored=len(replay['notes']),
                onsetCount=len(opening),bars=registers,margins=margins,voice=voice,
                sampleResidualDb=p['sharedDb'],play=fresh['url'],saved=fresh['link'])
    frames=dict(level=r['config']['florid'],hash=result['hash'],bass=r['bass'],cut=r['cut'],
                receipt=label+'.json', rows=np.column_stack([centers,db.T]).tolist())
    return r,result,pcm,frames


def pair(folder, file, start, a, b):
    start=round(mix.SR*start)/mix.SR
    first=round(mix.SR*start)
    last=first+6*mix.SR
    assert start>=0 and last<=min(len(a),len(b))
    clip=pair_wave(a,b,start)
    path=folder/file
    if path.exists():
        assert path.read_bytes()==clip
    else:
        with path.open('xb') as f:
            f.write(clip)
    power=np.mean((a[first:last]-b[first:last])**2)
    assert power>0
    return dict(file=file,sha256=sha256(clip).hexdigest(),start=start,trialAt=6.6,
                duration=6, gap=.6,residualDb=float(10*np.log10(power)))


def comparisons(a,b,x,y):
    assert a['config']==b['config']
    for key in ['audio.js','strings.js','script.js','instrument.json','samples/room.flac']:
        assert a['manifest'][key]==b['manifest'][key]
    for sample,digest in a['fresh']['recordings'].items():
        if sample in b['fresh']['recordings']:
            assert b['fresh']['recordings'][sample]==digest
    def diff(k):
        def allnotes(r):
            return Counter(tuple(n) for n in r[k]['notes'])
        old,new=allnotes(a),allnotes(b)
        return dict(removed=list((old-new).elements()),added=list((new-old).elements()))
    n=min(len(x),len(y))
    delta=np.abs(x[:n]-y[:n])
    peak=int(delta.max()*32768)
    changed=bool(a['notes']!=b['notes'])
    if not changed:
        assert x.shape==y.shape and peak<=4 and np.mean(delta**2)<10**(-11.5)
    first=np.flatnonzero((delta>8/32768).any(axis=1))
    return dict(changed=changed,sameBassTimes=a['bass']==b['bass'],
                fullLengthMatched=a['fresh']['length']==b['fresh']['length'],
                fresh=diff('fresh'),saved=diff('replay'),peakLsb=peak,
                firstAbove8Lsb=float(first[0]/mix.SR) if len(first) else None,
                residualDb=float(10*np.log10(np.mean(delta**2))) if peak else None)


def main(port):
    folder=ROOT/'oriented'/str(port)
    report,frames=[],[]
    links=['# Register and chord balance', '',
           'Each pair starts with six seconds of the earlier reading. After a 600 ms gap, '
           'the new reading begins at 6.600 s. Both recordings use the original stereo '
           'room and gain. Fades affect only the excerpt edges.', '']
    names={0:'Off',25:'Sparse',50:'Moderate',75:'Rich',100:'Florid'}
    for level,title in names.items():
        label=f'pedal-{level}'
        a,old,x,_=read_case(REFERENCE,label)
        b,new,y,f=read_case(folder,label)
        assert a['port']==65445 and b['port']==port and f['level']==level/100
        frames.append(f)
        tests=comparisons(a,b,x,y)
        clips=[]
        if tests['changed'] and level in (75,100):
            clips.append(pair(folder,title.lower()+'-opening.wav',0,x,y))
            assert max(old['bass'][1],new['bass'][1])<6
            if level==100:
                start=min(old['bass'][4],new['bass'][4])-3
                assert max(old['bass'][4],new['bass'][4])<start+6
                clips.append(pair(folder,'florid-return.wav',start,x,y))
        report.append(dict(level=level/100,control=old,trial=new,comparison=tests,pairs=clips))
        links.extend(['## '+title,''])
        for c in clips:
            i=4 if c['start'] else 1
            first=old['bass'][i]-c['start']
            repeat=new['bass'][i]-c['start']+c['trialAt']
            excerpt='Return to bar five' if i==4 else 'Opening'
            links.extend([f"[{excerpt}]({c['file']}) · D3 in bar {i+1} enters at "
                          f"{first:.3f} and {repeat:.3f} s in the pair.",''])
        if not tests['changed']:
            links.extend(['Both versions issued the same opening contacts.', ''])
        for tag,v in [('Control',old),('Trial',new)]:
            path='../../register/65445/' if tag=='Control' else ''
            links.append(f"- {tag} [Play](<{v['play']}>) · [Saved](<{v['saved']}>) · "
                         f"[Full pedal]({path}{v['voice']['file']})")
        links.extend(['','| Time in seconds | Control | Trial |','| --- | --- | --- |'])
        stats={}
        for k,name in [('rootWeak','Weak D'),('thirdWeak','Weak F'),('fifthWeak','Weak A'),
                       ('lowAOverBass','A3 over D3'),('highAOverBass','A4 over D3'),
                       ('fifthOverBass','Either A over D3, summed'),('clear','All three within 12 dB')]:
            left,right=[v['margins'][12][k]['seconds'] for v in (old,new)]
            stats[k]=[left,right]
            links.append(f'| {name} | {left:.3f} | {right:.3f} |')
        links.append('')
        print(title,new['hash'][:12],tests['changed'],stats)
    links.extend(['## Measurement', '',
      'The measurements use 100 ms stereo RMS windows every 25 ms. Each key keeps the '
      'compressor gain from the full mix. D3 and D4 contribute to the root by summed '
      'energy. A3 and A4 contribute to the fifth in the same way.', '',
      'A weak role is more than 12 dB below both others, with both above −55 dBFS. '
      'An A over D3 is above −55 dBFS and exceeds the bass by more than 12 dB. '
      'Clarity counts windows where all three roles are within 12 dB of the loudest '
      'and that role exceeds −55 dBFS. These are energy comparisons.', ''])
    session=report[0]['trial']['session']
    assert all(row['trial']['session']==session for row in report)
    packet=dict(session=session,sr=mix.SR,width=WIDTH,hop=mix.HOP,
                columns=['center',*NAMES],results=frames,units='center seconds and shared gain stereo RMS dBFS')
    save(folder/'frames.json',json.dumps(packet,allow_nan=False,separators=(',',':'))+'\n')
    data=dict(control=65445,trial=port,width=WIDTH,hop=mix.HOP,floor=FLOOR,
              columns=packet['columns'],roleAggregation='sum of register energies',results=report)
    save(folder/'summary.json',json.dumps(data,indent=2,allow_nan=False)+'\n')
    save(folder/'urls.md','\n'.join(links)+'\n')


def transfer_case(port):
    label='73810-active-100'
    folder=ROOT/'oriented/transfer'
    a,old,x,left=read_case(folder/'65445',label)
    b,new,y,right=read_case(folder/str(port),label)
    assert a['session']==PIN and b['port']==port
    assert a['item']['seal']['inputsSHA256']==b['item']['seal']['inputsSHA256']
    assert a['item']['native']['tempo']==b['item']['native']['tempo']
    for r in (a,b):
        native=r['item']['native']
        assert r['fresh']['bridge']['sha256']==native['sha256']
        assert r['fresh']['bridge']['notes']==[[n[k] for k in ('m','on','off','tag')] for n in native['contacts']]
        assert r['bass']==native['bass']
    check=comparisons(a,b,x,y)
    assert check['changed'] and check['sameBassTimes'] and check['fullLengthMatched']
    clip=pair(folder,label+'-pair.wav',0,x,y)
    lines=['# Four bars on C', '',
           f"[Compare both openings]({clip['file']}) · C major, 55 BPM, Florid, seed 73810.", '',
           'The first six seconds are the earlier reading. The new one begins at 6.600 s '
           'after a 600 ms gap. Both excerpts start at the first attack, at the original gain.', '']
    for r,title in [(old,'Earlier'),(new,'New')]:
        lines.append(f"- {title} [Play](<{r['play']}>) · [Saved take](<{r['saved']}>) · "
                     f"[Complete recording]({r['port']}/{r['voice']['file']})")
    lines.extend(['','| Seconds across the four bars | Earlier | New |',
                  '| --- | --- | --- |'])
    for k,title in [('rootWeak','Weak C'),('thirdWeak','Weak E'),('fifthWeak','Weak G'),
                    ('lowGOverBass','G3 over C3'),('highGOverBass','G4 over C3'),
                    ('fifthOverBass','Combined G over C3'), ('clear','All roles within 12 dB')]:
        before,after=[r['margins'][12][k]['seconds'] for r in (old,new)]
        lines.append(f'| {title} | {before:.3f} | {after:.3f} |')
        print(k,before,after)
    lines.extend(['', 'These measurements use the first four bass notes, with stereo 100 ms windows '
                  'every 25 ms. The full mix sets the compressor gain. Octaves contribute to '
                  'each role by summed energy. A weak role lies more than 12 dB below both '
                  'others, with both above −55 dBFS. A G over the bass exceeds C3 by more '
                  'than 12 dB and is above −55 dBFS. Clarity requires all roles within 12 dB '
                  'of the strongest and the strongest above −55 dBFS.', ''])
    report=dict(name=label,control=old,trial=new,comparison=check,pair=clip,
                sr=mix.SR,width=WIDTH,hop=mix.HOP,floor=FLOOR,columns=['center',*C_NAMES],
                frames=dict(control=left,trial=right))
    save(folder/'summary.json',json.dumps(report,allow_nan=False,separators=(',',':'))+'\n')
    save(folder/'urls.md','\n'.join(lines)+'\n')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('This audit needs assertions enabled')
    (transfer_case if '--bass-transfer' in sys.argv else main)(int(sys.argv[1]))
