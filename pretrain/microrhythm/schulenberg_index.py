"""Prepare a listener's guide by reading back committed gestures against the rendered MIDI."""
from schulenberg_render import OUT,read,takes,ORDER,save,sha256
import keyaudit,record,substitution15
import json
from pathlib import Path

RECORDS={
 '45':('4.5 · Two descents','B-flat major · Cut time · 18 bars',
       'Follow the lower right-hand part on the first descent. On the return, listen for the gesture moving up through the chord.',
       [(0,'Opening'),(16,'Third descent'),(28,'First close'),(36,'Return'),(52,'Third descent again'),(60,'Final approach')]),
 '51c':('5.1c · Suspended fourths','C major · 3/2 · 22 bars',
        'Fourteen times, one finger holds its note as the bass changes under it. Listen for what the other fingers do between those resolutions.',
        [(0,'First strain'),(36,'First return'),(72,'New strain'),(102,'Last return')]),
 '44':('4.4 · Gavotta','Corelli · D major · 4/4 · 16 bars',
       'Hear the same four bars twice. Follow the small notes around the chord change near the end of each strain.',
       [(0,'First strain'),(16,'Its return'),(32,'Second strain'),(48,'Its return')]),
 '38':('3.8 · Chains of sixths','C minor · 3/2 · 20 bars',
       'Follow the line inside the right hand as the sixths descend. The two settings produced the same performance here.',
       [(0,'First strain'),(24,'First return'),(48,'Second strain'),(84,'Final return')]),
 '312':('3.12 · Sarabanda','Corelli · B minor · 3/4 · 16 bars',
        'A brief extra C-sharp brushes the first chord. Listen for the bass grouping two bars into three longer beats before the close. Both settings agree here.',
        [(0,'Opening'),(12,'Hemiola ahead'),(24,'Return'),(36,'Last close')]),
 '36':('3.6 · The returning bass','C major · Cut time · 18 bars',
       'Listen for a different answer to the same bass. This is the earlier free take. The revised player left a figured note sounding too briefly.',
       [(0,'First strain'),(16,'First return'),(32,'Second strain'),(52,'Last return')])}
NAMES=('C','C♯','D','E♭','E','F','F♯','G','A♭','A','B♭','B')
KINDS={'practice','print','trill','turn','upper','lower'}


def pitch(uid,m,octave=False):
    names=list(NAMES)
    if uid in ('44','312'):
        names[3],names[8],names[10]='D♯','G♯','A♯'
    if uid=='45' and m%12==8:names[8]='A♭'
    return names[m%12]+(str(m//12-1) if octave else '')


def label(line):
    seq=line['keys']
    if len(seq)==2:return ('Upper' if seq[0]>seq[1] else 'Lower')+' approach'
    if line['family']=='slide':return 'Descending slide' if seq[0]>seq[-1] else 'Ascending slide'
    if len(seq)==3:return ('Upper' if seq[1]>seq[0] else 'Lower')+' return'
    if len(set(seq))>2:return 'Shake with a turn'
    if line['action']=='bind':return 'Alternation into the next chord'
    return 'Upper shake' if seq[1]>seq[0] else 'Lower shake'


def melodic(uid,p,v,ns,sec):
    keys=v['keys'];ticks=v['onsets']
    held=False
    for j,(m,t) in enumerate(zip(keys,ticks,strict=True)):
        if (t,m) in ns:continue
        assert j==0 and any(a<t<b and k==m for (a,k),b in ns.items())
        held=True
    part=['Lower','Middle','Upper'][v['rank']]
    desc=part+' part · '+'–'.join(pitch(uid,k) for k in keys)
    if held:desc+=' · first note held'
    host=v['grip'][v['rank']]
    return dict(label=label(v),start=sec(ticks[0]),end=sec(ns[ticks[-1],keys[-1]]),
                note=pitch(uid,host,True),detail=desc)


def touch(uid,v,ns,sec):
    g=v['grip04']
    actual=[(t,ns[t,k],k) for t,u,k,h,*_ in g['proposal'] if h=='R']
    prior={k:(t,u) for t,u,k,h,*_ in g['original'] if h=='R'}
    a=min(n[0] for n in actual)
    b=max(n[1] for n in actual)
    if g['id']=='it-gas-3':
        t,u,k=next(n for n in actual if n[2] not in prior)
        name='Extra finger · mordente'
        detail=f'{pitch(uid,k)} lifts after {round((sec(u)-sec(t))*1000)} ms while D stays down.'
        a,b=t,u
    elif g['id']=='fr-a-305':
        keys=[k for t,u,k in sorted(actual)]
        name='Rising spread';k=keys[0]
        detail='–'.join(pitch(uid,m) for m in keys)+' · one chord, three attacks'
    elif g['id']=='fr-c-sus':
        t,u,k=max(actual,key=lambda n:n[2])
        assert t>prior[k][0]
        name='Delayed entry';detail=f'The upper note waits {round((sec(t)-sec(a))*1000)} ms after the first finger.'
    else:
        assert g['id']=='fr-c-asp'
        t,u,k=max(actual,key=lambda n:n[2])
        assert u<prior[k][1]
        name='Early release';detail=f'The high note lets go {round((sec(b)-sec(u))*1000)} ms before the lower one.'
    return dict(label=name,start=sec(a),end=sec(b),note=pitch(uid,k,True),detail=detail)


def item(uid,mode,folder):
    audio=read(folder/'audio.json')
    assert audio['midi']==sha256((folder/'piece.mid').read_bytes()).hexdigest()
    assert audio['mp3']==sha256((folder/'listen.mp3').read_bytes()).hexdigest()
    title,subtitle,detail,points=RECORDS[uid]
    p=read(folder/'performance.json')
    ns,tm,q=raw=keyaudit.decode((folder/'piece.mid').read_bytes())
    assert substitution15.verify(*raw,p['fingering']['assignments'])
    by={(a,m):b for a,b,m,h in ns if h==2}
    clock=keyaudit.clock(tm)
    def sec(t):return .13+clock(t)/q/1e6
    cues=[]
    for j,(a,lbl) in enumerate(points):
        end=sec(points[j+1][0]*q)-.10 if j+1<len(points) else audio['seconds']
        cues.append(dict(start=round(max(0,sec(a*q)-.10),5),end=round(end,5),label=lbl))
    gs=[]
    for v in p['voicelines']:
        if v.get('type') in KINDS and v.get('family')!='plain':
            g=melodic(uid,p,v,by,sec)
        elif 'grip04' in v:
            g=touch(uid,v,by,sec)
        else:continue
        g.update(bar=1+int(p['structure'][v['slot']]['t']//p['meter']),slot=v['slot'])
        gs.append(g)
    evidence=read(OUT/'strand-check.json')['exercises'][uid]['free' if mode=='free' else 'selected']
    assert audio['midi']==evidence['sha256']
    for slot in evidence['slots']:
        runs=[x for x in evidence['runs'] if x['slot']==slot]
        pair=runs[0]['keys'][:2]
        summary=' and '.join(str(x['count']) for x in runs)+' notes'
        gs.append(dict(slot=slot,start=runs[0]['start'],end=runs[-1]['end'],
                       label='Alternation in the accompaniment',
                       bar=1+int(runs[0]['onsets'][0]//(q*p['meter'])),
                       note=pitch(uid,pair[0],True),detail=summary+' · begins '+pitch(uid,pair[0])+'–'+pitch(uid,pair[1])))
    gs.sort(key=lambda g:g['start'])
    if mode=='earlier' and uid!='36':
        detail='The same written bass and random seed, with the previous placement rule. The player chooses its own gestures in both readings.'
    return dict(id=uid,title=title,subtitle=subtitle,detail=detail,seconds=audio['seconds'],
                mp3=str((folder/'listen.mp3').relative_to(OUT)),cues=cues,gestures=gs)


def main():
    items=[]
    for uid in ORDER:
        first,*other=[item(uid,*args) for args in takes(uid)]
        if other:first['other']=other[0]
        print(uid,[(x['bar'],round(x['start'],2),x['label']) for x in first['gestures']])
        items.append(first)
    save(OUT/'playlist.json',items)


if __name__=='__main__':main()
