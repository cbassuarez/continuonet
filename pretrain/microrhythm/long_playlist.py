"""Build the MR10 playlist from the verified MIDI onset tables."""
from pathlib import Path
import json,re
from division_index import build,DEFAULT as OUT


def load(name):
    return json.loads((OUT/(name+'.json')).read_text())


def figure(text):
    if not text:return '5/3'
    if text in ('#','b','n'):text+='3'
    return '/'.join(re.findall('[♯♮♭]?[2-9]',text.replace('#','♯').replace('n','♮').replace('b','♭')))


def take(name,title,description):
    saved=load('long/'+name.removesuffix('-organ'))
    stages=[]
    for point in saved['points']:
        i=point['stage']
        label=figure(point['sign'])
        if name.startswith('corrette'):
            label={1:'C',2:'G · 4',8:'G ↑',9:'G ↑',10:'Minor',13:'B · ♮7',22:'Major',
                   32:'Tonic · ♯7',35:'Dominant · 7',39:'C'}.get(i,label)
        if name.startswith('heinichen'):
            label={1:'D · 4',9:'D · 4',17:'G',24:'G · end'}.get(i,label)
        if name=='durante':label=['C','E · 6','F · 9','8','G · 7/3','6/4','5/4','3','C'][i-1]
        if name=='cpe':label={1:'G · 8',6:'5',8:'C'}.get(i,label)
        if name=='gasparini6':label=['G · 6/5','F · 7/5','G · 5/4','G₂ · 3','7','C'][i-1]
        if name=='gasparini7':label=['C · 5','6','D · 7/♯3','6/4','5/4','7/3','G'][i-1]
        stages.append(dict(start=point['start'],label=label))
    return dict(title=title,description=description,mp3='long/'+name+'.mp3',stages=stages,
                unit='Column' if name.startswith('corrette') else 'Stage')


def prelude(instrument,desc):
    return dict(title='J. S. Bach · BWV 924 · '+instrument,description=desc,unit='Bar',first=11,
                mp3='long/bwv924/bwv924-'+instrument+'.mp3',
                stages=[dict(start=.13+i*3,label=str(11+i)+' · '+('G' if i<7 else 'C')) for i in range(8)])


def pair(uid,title,desc,start,end):
    path='replay/'+uid+'/'
    rows=load(path+'audit')
    assert rows['runs'] and any(start<=x['seconds']<x['until']<=end for x in rows['runs'])
    return dict(title='Schulenberg '+title,description=desc,reference=path+'reference.mp3',
                mp3=path+'trained.mp3',start=start,end=end)


def playlist():
    long=[
        take('corrette-organ','Corrette · One G, several roles · organ',
             'Start at Minor for 29 changing chords on one held G, or Dominant for the last five stages. The player voices the figures and ornaments the final B–C. The strip follows all 39 printed columns, including the opening C and two changes of register.'),
        take('corrette','Corrette · The same realization · harpsichord',
             'The bass string dies away. No extra attacks were added to keep it sounding. Follow the change from the raised seventh to the natural seventh at B.'),
        take('corrette-print','Corrette · Printed keyboard parts',
             'Compare the register and the return to C. Both parts follow the written pitches, with a fresh upper chord at each position and no added ornament.'),
        take('heinichen','Heinichen · Adagio · player',
             'Sixteen changes of position over repeated D. The inner F♯ rises to G at stage 17. Keep listening for the seven further positions over G.'),
        take('heinichen-print','Heinichen · Adagio · printed parts',
             'The same bass and figures with the written upper parts. The doubling at stage 2 is uncertain in the print.'),
        take('durante','Durante · Double cadence · nine stages',
             'Follow the prepared G down to F. The bass moves under that same F, which becomes the seventh and continues to E and D. The other voice takes C through B back to C.'),
        take('cpe','C. P. E. Bach · Free fantasia · eight stages',
             'One sustained G carries seven positions. At the sixth, E♭ falls to D while the other three keys stay down. The timing within the breve is a performance choice.'),
        take('gasparini7','Gasparini · Prepared seventh · seven stages',
             'C stays down as the bass moves to D. Listen for two different voices at the arrival. F♯ rises to G as C descends to B.'),
        take('gasparini6','Gasparini · Moving bass · six stages',
             'A short close. The bass steps down and back up before dropping an octave. This reading places 3 and 7 in succession over the low G.'),
        prelude('harpsichord','The written close, bars 11–18. Count 28 beats on the G octave. The buttons here mark measures.'),
        prelude('organ','The same attacks and releases with an audible sustained octave. The final B reaches C over the change of bass.')]
    pairs=[
        pair('36','3.6','Three runs between 11.7 and 16.8 seconds. A fourth comes at 37.1 in the full take.',9.5,20.5),
        pair('44','4.4','Two runs at 6.4 and 14.0 seconds. The second has the largest change in attack timing.',4.5,17.5),
        pair('45','4.5','One short run at 13.8 seconds.',11.,17.),
        pair('312','3.12','One run at 28.9 seconds. The surrounding chords and their releases stay fixed.',26.,32.)]
    (OUT/'playlist.json').write_text(json.dumps(dict(long=long,pairs=pairs),indent=1,ensure_ascii=False)+'\n')
    build()


if __name__=='__main__':playlist()
