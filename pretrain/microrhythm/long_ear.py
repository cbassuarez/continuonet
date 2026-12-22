"""Examples and physical regression checks for long_clausula. Run with --audio."""
import json
from pathlib import Path
import sys
from long_clausula import Stage,play
from schulenberg import save,rendered,store,gain,r,record

OUT=Path(__file__).resolve().parents[2]/'local/rhythm/micro-10'
DEST=OUT/'long'


def normalize(text):
    return text.replace('unfigured','').replace('♯','#').replace('+','#').replace('♭','b').replace('♮','n').replace('/','')


def corrette(written):
    data=json.loads((OUT/'long-print/corrette.json').read_text())
    # Completed intervals in order. Both arms use exactly the same figures.
    # In the free reading, keep the two successive upward changes of position
    # without giving the solver the source pitches or voice assignments.
    stacks=('853 854 853 #7542 853 864 853 853 853 85b3 #7542 #7b642 n7532 '
            '8b64 7b64 754 b65b3 b642 542 85b3 #7542 '
            '853 864 764 754 753 643 642 542 853 843 #7542 853 864 8753 '
            '864 854 8753 853').split()
    rows=[]
    for x,stack in zip(data['rows'],stacks,strict=True):
        j=x['stage']
        moves={2:((0,-1),),4:((6,1),),12:((6,-1),),15:((3,-1),),
               18:((3,-1),),21:((6,1),),24:((4,-2),),25:((0,-1),),
               28:((4,-2),),32:((6,1),),35:((5,-1),),36:((4,-2),),
               37:((0,-1),),38:((11,1),(5,-1))}.get(j,())
        rows.append(Stage(x['bass'],normalize(x['figure']),stack,x['quarters'],x['bass_attack'],
                          tuple(x['upper']) if written else (),bool(x['bass_extra']),j in (8,9),moves))
    return rows,'C',data['arrival_stage'],116


def heinichen(written):
    data=json.loads((OUT/'long-print/heinichen.json').read_text())
    # Editorial completions follow the print's use of the octave, also over 6/5.
    add={'4':'854','3':'853','65':'865','64':'864','53':'853','54':'854','':'853'}
    rows=[]
    for r in data['rows']:
        sign=normalize(r['figure'])
        rows.append(Stage(r['bass'],sign,add.get(sign,sign),r['eighths']/2,
                          upper=tuple(r['upper']) if written else ()))
    return rows,'G',data['arrival_stage'],48


def durante():
    # C major, third example in the top system of the double cadences.
    return [Stage(48,'','853',1), Stage(52,'6','863',1,moves=((7,0),)),
            Stage(53,'9','953',1,moves=((7,-2),)), Stage(53,'8','853',1,False,moves=((5,0),)),
            Stage(55,'73','873',1,moves=((5,-1),)), Stage(55,'64','864',1,False,moves=((4,-2),(0,0))),
            Stage(55,'54','854',1,False,moves=((0,-1),)), Stage(55,'3','853',1,False),
            Stage(48,'','853',4)],'C',9,70


def gasparini(short):
    # 1764 impression pp. 26 and 25. The print leaves upper parts open.
    if short:
        return [Stage(55,'65','653',1,moves=((4,0),)),Stage(53,'75','753',1,moves=((4,-2),)),
                Stage(55,'54','854',1,moves=((0,-1),)),Stage(43,'3','853',.5,moves=((11,0),)),
                Stage(43,'7','753',.5,False,moves=((5,-1),)),Stage(48,'','853',8)],'C',6,84
    return [Stage(48,'5','853',2,moves=((7,2),)),Stage(48,'6','863',2,False,moves=((0,0),)),
            Stage(50,'7#3','87#3',2,moves=((0,-1),)),Stage(50,'64','864',2,False,moves=((11,-2),(7,0))),
            Stage(50,'54','854',2,False,moves=((7,-1),)),Stage(50,'73','753',2,False,moves=((0,-1),)),
            Stage(43,'','853',8)],'G',7,106


def fantasie():
    # CPE II XLI §7 (e2). Rhetorical spacing inside one breve is editorial.
    # The cancellation sign on 7 restores F natural in this key.
    return [Stage(43,'8','853',1.5),Stage(43,'#742','#742',1,False),
            Stage(43,'n73','8n73',1,False),Stage(43,'64','864',1.5,False),
            Stage(43,'#7b642','#7b642',1,False),Stage(43,'#7542','#7542',.75,False),
            Stage(43,'n75','8n753',1.25,False),Stage(36,'','853',1)],'C',8,56


def exercise():
    # Stress the length of the sustained line without claiming an historical piece.
    rows,key,_,bpm=fantasie()
    for n in (6,7,8,12,25,65):
        body=[rows[0]]+[rows[1+j%5] for j in range(n-3)]+rows[-2:]
        p,data,proof=play(body,key,n,bpm)
        assert proof['bass_attacks']==2 and len(proof['points'])==n
        yield dict(length=n,attacks=proof['attacks'],arrival=proof['leading_notes'])


def check(uid,source,*,audio,decorate=False,repeat=False,organ=False):
    p,data,proof=play(*source,decorate=decorate,repeat=repeat)
    if decorate:assert proof['route'],proof['refused']
    print(uid,len(proof['points']),proof['bass_attacks'],proof['attacks'],proof['leading_notes'],
          proof['route'] and proof['route']['id'],proof['lift'],flush=True)
    dst=DEST/uid
    dst.with_suffix('.mid').write_bytes(data)
    save(dst.with_suffix('.json'),proof)
    if audio:
        x=rendered(p,data)
        save(DEST/(uid+'-levels.json'),store(dst,x*gain([x]),True))
        if organ:
            sec=record.clock(p)[1]
            events=[(a['m'],.13+sec(a['on']),sec(a['end'])-sec(a['on']),a['hand']=='L')
                    for a in p['actions']]
            x=r.mix(events,['organ8'],60)
            save(DEST/(uid+'-organ-levels.json'),store(DEST/(uid+'-organ'),x*gain([x]),True))
    return proof


def main():
    audio='--audio' in sys.argv
    aa=check('corrette-print',corrette(True),audio=audio,repeat=True)
    bb=check('corrette',corrette(False),audio=audio,decorate=True,organ=True)
    source=json.loads((OUT/'long-print/corrette.json').read_text())['rows']
    sets=[]
    for x,y,z in zip(aa['points'],bb['points'],source,strict=True):
        assert x['upper']==z['upper'] and x['start']==y['start']
        assert x['bass']==y['bass']==z['bass'] and x['attack']==y['attack']==z['bass_attack']
        assert x['duration']==y['duration']==z['quarters']
        assert {m%12 for m in [y['bass'],*y['upper']]}==set(z['pitch_classes'])
        if not sets or sets[-1]!=z['pitch_classes']:sets.append(z['pitch_classes'])
    assert len(sets)==37 and len(sets[1:-1])==35
    assert sum(z['quarters'] for z in source[9:-1])==116
    assert all(not z['bass_attack'] for z in source[10:-1])
    assert bb['points'][-2]['upper']!=bb['points'][-1]['upper']
    a=check('heinichen-print',heinichen(True),audio=audio,repeat=True)
    b=check('heinichen',heinichen(False),audio=audio,decorate=True)
    for x,y in zip(a['points'],b['points'],strict=True):
        assert {m%12 for m in x['upper']}=={m%12 for m in y['upper']}
        assert x['start']==y['start'] and x['bass']==y['bass']
    c=check('durante',durante(),audio=audio,decorate=True)
    d=check('cpe',fantasie(),audio=audio)
    e=check('gasparini6',gasparini(True),audio=audio)
    f=check('gasparini7',gasparini(False),audio=audio)
    assert 59 in e['points'][4]['held'] and 60 in f['points'][2]['held']
    assert len(set(d['points'][4]['held'])|set(d['points'][5]['held']))>=3
    assert len(d['points'][5]['held'])==3
    save(DEST/'stress.json',list(exercise()))


if __name__=='__main__':main()
