"""Render MR07 in a separate process and bundle a local comparison with MR06."""
from schulenberg import ROOT,rendered,store,r,record,save
import schulenberg_view as view
import json,shutil

OUT=ROOT/'local/rhythm/micro-07'
LIVE=OUT/'live'
OLD=OUT.parent/'micro-06'
CUTS={'45':[0,16,28,36,52,60],'51c':[0,36,72,102],'44':[0,16,32,48],
      '38':[0,24,48,84],'312':[0,12,24,36],'36':[0,16,32,52],'series':[0,15,24]}
NOTES={'51c':'Listen for two shakes on B, an octave apart. The prepared fourths hold across their bass changes.',
       '44':'In bar 6 the figure turns back to F♯ on the arrival. At the last return, listen for the lower neighbour under D.',
       '38':'The last C dips to B♭ and comes back. Hear how much the chain of sixths has already done to prepare the close.',
       '312':'Listen for the A♯ rising to B and turning back just before the opening returns.',
       '36':'Listen for G reaching twice for A in bar 4. The returning bass continues beneath the change of texture.',
       '45':'A control. The player kept its earlier reading intact through both descents.'}


def read(path):return json.loads(path.read_text())


def note(m,uid,octave=False):
    names='C C♯ D E♭ E F F♯ G G♯ A B♭ B'.split()
    if uid=='312':names[10]='A♯'
    return names[m%12]+(str(m//12-1) if octave else '')


def track(uid,folder,base,raised=False):
    path=LIVE/uid/folder
    check=read(path/'checks.json')
    assert check['passed']
    p=read(path/'performance.json')
    p['registration']=dict(rank='8',from_event=0)
    x=rendered(p,(path/'piece.mid').read_bytes())
    loud,pk=r.meter(x)
    info=store(path/'listen',x*10**(min(-19.8-loud,-2.4-pk)/20),True)
    save(path/'audio.json',info)
    seconds=info['seconds']
    _,sec=record.clock(p)
    item={key:base[key] for key in ['title','subtitle','id']}
    ts=[.03+sec(q) for q in CUTS[uid]]+[seconds]
    cues=[dict(start=a,end=b,label=q['label']) for a,b,q in zip(ts[:-1],ts[1:],base['cues'],strict=True)]
    gestures=[]
    for h in check['heard']:
        gestures.append(dict(start=h['seconds'],end=min(.13+sec(h['committed_end']/960),seconds),
                    label='On the approach' if h['role']=='approach' else 'On the arrival',
                    note=note(h['principal'],uid,True),bar=h['bar'],
                    detail='–'.join(note(m,uid) for m in h['keys'])))
    if uid=='series':
        detail=('The middle D takes F♯ after a suspended fourth resolves over A.' if raised else
                'The middle D keeps F natural. Listen to the common tone that carries into B♭.')
        detail+=' Both readings are improvised. The first and last returns stay minor.'
        for beat,bar,label,pitch,why in [(9,4,'In passing','F','The bass moves on to E and F.'),
                (21,8,'Inside the series','F♯' if raised else 'F','A full bar on D, then B♭.'),
                (36,13,'Final close','F','The bass specifies the minor third.')]:
            gestures.append(dict(start=.13+sec(beat),end=.13+sec(beat+(1 if beat==9 else 3)),
                                 label=label,note=pitch,bar=bar,detail=why))
    else:detail=NOTES[uid]
    item.update(seconds=seconds,mp3=str((path/'listen.mp3').relative_to(LIVE)),cues=cues,detail=detail,
                gestures=sorted(gestures,key=lambda x:x['start']))
    print(uid,folder,info,flush=True)
    return item


def counterpart(uid):
    # Follow the same written harmony even if the earlier clock has drifted.
    p=read(LIVE/uid/'off/performance.json')
    _,sec=record.clock(p)
    moments=[]
    for h in read(LIVE/uid/'auto/checks.json')['heard']:
        s=p['structure'][h['slot']]
        moments.append(dict(start=.13+sec(s['t']),end=.13+sec(s['t']+s['d']),bar=h['bar'],
                            label='On the approach' if h['role']=='approach' else 'On the arrival',
                            note=note(h['principal'],uid,True),detail='Same place in the earlier reading.'))
    return moments


def page():
    view.HTML=(view.HTML.replace('Schulenberg','Continuo').replace('Free ornaments','At the close')
        .replace('>Free<','>New reading<').replace('Earlier weights','Earlier reading')
        .replace('The count includes melodic ornaments, chord touches and fast alternation in the accompaniment. Ordinary runs are omitted. Choose a gesture to hear its approach.',
                 'Choose a moment to hear its approach. This guide singles out the closes under study.')
        .replace('Ornament guide','Cadence guide')
        .replace('Changing versions restarts the exercise.','Switch readings to replay the selected phrase or moment.')
        .replace('<span>Offline listening · Embedded audio</span>','<a style="color:inherit" href="listen.html">Compare the four isolated closes →</a>'))
    view.APP=(view.APP.replace('Play all uses the Free performances.','Play all uses the new readings.')
        .replace("?'gesture':'gestures'","?'moment':'moments'")
        .replace("$('takes').hidden=!main[index].other", """$('takes').hidden=!main[index].other
 $('free').textContent=item.id==='series'?'Raised third':'New reading'
 $('earlier').textContent=item.id==='series'?'Minor third':'Earlier reading'""")
        .replace("const token=++version,item=earlier?", """const switching=i===index&&earlier!==(items[index]!==main[index])&&!all
 const mark=switching?items[index].gestures.indexOf(gesture):-1
 const phrase=switching?items[index].cues.indexOf(cue):-1,repeat=looping
 const token=++version,item=earlier?""")
        .replace("spans(item);controls();envelope();draw()", """spans(item)
  if(mark>=0&&item.gestures[mark]){
   gesture=item.gestures[mark];offset=Math.max(0,gesture.start-1.15)
  }else if(phrase>=0&&item.cues[phrase]){
   cue=item.cues[phrase];offset=cue.start;looping=repeat
  }
  controls();envelope();draw()"""))
    view.build(LIVE)
    (LIVE/'listen.html').replace(OUT/'readings.html')


def main():
    summary=read(LIVE/'summary.json')['results']
    seed=str(summary['series']['seed'])
    series=dict(title='Three returns to D',subtitle='Original study · D minor · 3/4 · 13 bars',id='series',
                cues=[dict(label=q) for q in ['In passing','Middle close','Final phrase']])
    first=track('series','section'+seed,series,True)
    first['other']=track('series','context'+seed,series)
    items=[first]
    previous={q['id']:q for q in read(OLD/'playlist.json')}
    for uid in ['51c','44','38','312','36','45']:
        base=previous[uid]
        assert summary[uid]['accepted']
        item=track(uid,'auto',base)
        if summary[uid]['changed']:
            alt={k:v for k,v in base.items() if k!='other'}
            path=LIVE/uid/'off/listen.mp3'
            shutil.copyfile(OLD/base['mp3'],path)
            alt.update(mp3=str(path.relative_to(LIVE)),gestures=counterpart(uid))
            item['other']=alt
        items.append(item)
    save(LIVE/'playlist.json',items)
    page()


if __name__=='__main__':main()
