"""MR08. Render only the changed free readings and mark the same phrases in each."""
import json,shutil
import close_album as album
from schulenberg import ROOT,record,rendered,r,store,save
from close_album import read

OUT=ROOT/'local/rhythm/micro-08'
OLD=OUT.parent/'micro-07/live'
LIVE=OUT/'live'
CUES={'312':[(0,'Opening'),(15,'Into the return'),(30,'Final phrase')],
      '51c':[(0,'First resolution'),(36,'First return'),(72,'New strain'),(87,'Second resolution'),(102,'Last return')]}
DETAIL={'312':'Follow A♯ into B as the first strain returns. F♯ continues underneath the change of bass.',
        '51c':'The first B rises to C high in the right hand, then an octave lower in bar 17. Listen for the fourth held over the bass.'}


def take(uid,base,prior):
    dst=LIVE/uid
    path=OLD/uid/'auto' if prior else dst
    p=read(path/'performance.json')
    check=read(path/'checks.json')
    assert check['passed']
    p['registration']=dict(rank='8',from_event=0)
    if prior:
        shutil.copyfile(path/'listen.mp3',dst/'earlier.mp3')
        info=read(path/'audio.json')
    else:
        x=rendered(p,(path/'piece.mid').read_bytes())
        l,pk=r.meter(x)
        info=store(dst/'listen',x*10**(min(-19.8-l,-2.4-pk)/20),True)
        save(dst/'audio.json',info)
    _,sec=record.clock(p)
    times=[.03+sec(t) for t,name in CUES[uid]]+[info['seconds']]
    cues=[dict(start=t,end=u,label=name) for t,u,(_,name) in zip(times[:-1],times[1:],CUES[uid],strict=True)]
    guides=[]
    for h in read(dst/'checks.json')['joined']:
        slot=h['slot']
        head=p['structure'][slot]
        end=.13+sec(h['boundary']/960)
        m=album.note(h['source'],uid,True)
        n=album.note(h['destination'],uid,True)
        guides.append(dict(label=m+' to '+n,bar=1+int(head['t']/p['meter']),note=n,
                           detail='Approach and resolution',start=.13+sec(head['t']),end=end+.45))
    return dict(id=uid,title=base['title'],subtitle=base['subtitle'],detail=DETAIL[uid],
                mp3=uid+('/earlier.mp3' if prior else '/listen.mp3'),seconds=info['seconds'],
                cues=cues,gestures=guides)


def build():
    index={v['id']:v for v in read(OLD/'playlist.json')}
    items=[]
    for uid in CUES:
        item=take(uid,index[uid],False)
        item['other']=take(uid,index[uid],True)
        items.append(item)
        print(uid,[g['start'] for g in item['gestures']],flush=True)
    save(LIVE/'playlist.json',items)
    album.OUT=OUT
    album.LIVE=LIVE
    album.view.HTML=album.view.HTML.replace('Free ornaments','Across the bar').replace(
        '<span>Offline listening · Embedded audio</span>',
        '<a href="listen.html" style="color:inherit">Back to the D minor study →</a>')
    album.page()


if __name__=='__main__':build()
