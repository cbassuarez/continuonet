"""Fixed 4.5 ornament sites. Changes to gesture and rest, never to the underlying line."""
from copy import deepcopy
import json
import numpy as np
from plates import OUT, FORMS, MODEL, gc, seed, shifted
from schulenberg import (Q, adapter, item, organize, notes, falling, record, assess10, validate,
                         r, rendered, save, store)

DEST=OUT/'45'
HIST=OUT.parent/'micro-02/45'
# A listening diagnostic chosen in advance. This does not measure the predictive model.
# Entry and settling pitches are given by the original counterpoint.
SETTINGS={
 4:('de-ma-v05a',[74,75,74],dict(speed=.49)),
 12:('plain',[70],{}),
 20:('fr-a-202',[67,65,67,65,67],dict(speed=.72)),
 32:('fr-c-asp',[62],{}),
 40:('de-ma-v12',[74],dict(extra=72)),
 48:('sustained shake',[70,72]*5+[70],dict(unit=.117)),
 56:('de-ma-vi07',[67,68,67,65,67],dict(unit=.091)),
 68:('fr-a-201',[62,60,62],dict(speed=.56))}


def change(prior,marks):
    p=deepcopy(prior)
    seconds=p['trajectory'][0]['mpb']/1e6
    assert len(set(n['mpb'] for n in p['trajectory']))==1
    old={(round(n['on']*Q),n['m']):n for n in p['actions'] if n['hand']=='R'}
    trace=[]
    fixed=set(notes(prior))
    for v in marks:
        t=v['slot']
        uid,keys,opts=SETTINGS[t]
        rng=seed('reprise-'+str(t))
        assert keys[0]==keys[-1]==v['keys'][0]
        removed=[old[a,m] for a,m in zip(v['new'],v['keys'])]
        for n in removed:
            p['actions'].remove(n)
            fixed.remove((round(n['on']*Q),round(n['end']*Q),n['m'],2))
        span=(removed[-1]['end']-t)*seconds
        if uid=='fr-c-asp':
            span-=.36
        if uid in FORMS:
            assert [int(np.sign(k-keys[0])) for k in keys]==FORMS[uid]['steps']
        row={**FORMS.get(uid,{}),**opts}
        events=gc.contacts(row,keys,span,rng,MODEL,adapter.model())
        assert events
        if 'extra' in opts:
            # The supporting C ends just 44 ms before this D. A literal
            # simultaneous grip failed the reset screen. Let C follow by 10 ms.
            events.extend(shifted([gc.crushed(opts['extra'],span,rng,MODEL,exact=True)],.010))
        for m,a,b in events:
            item(p,m,t+a/seconds,t+b/seconds)
        trace.append(dict(t=t,setting=uid,old=len(removed),actual=events))
    organize(p)
    assert fixed<=set(notes(p)) and len(notes(p))==len(fixed)+sum(len(v['actual']) for v in trace)
    assert record.clock(prior)[0]==record.clock(p)[0]
    return p,dict(settings=trace,fixed=len(fixed),identical_tempo=True)


def main():
    assert not (DEST/'review').exists()
    (_,original),marks=falling()
    assert assess10.encode(original)==(HIST/'study/piece.mid').read_bytes()
    alt,log=change(original,marks)
    old_audio=json.loads((HIST/'evidence.json').read_text())['audio']
    levels=[]
    offsets=[]
    xs=[]
    for name,p in [('reference',original),('alternative',alt)]:
        dest=DEST/name
        dest.mkdir(exist_ok=True,parents=True)
        data=assess10.encode(p)
        info=log[name]=validate('45',p,data,dest)
        print(name,info['contacts'],info['literal'],info['steps'],flush=True)
        (dest/'piece.mid').write_bytes(data)
        x=rendered(p,data)*old_audio['gain']
        xs.append(x)
        assert len(x)==old_audio['frames']
        offset=-19.8-r.meter(x)[0]
        offsets.append(offset)
        meta=store(dest/'piece',x*10**(offset/20))
        if name=='reference':
            assert (dest/'piece.wav').read_bytes()==(HIST/'review/listen/A.wav').read_bytes()
        levels.append(meta['integrated_lufs_and_peak_dbtp'])
    prefix=r.frames(.13+4*.625)
    assert np.max(abs(xs[0][:prefix]-xs[1][:prefix]))<2e-5
    assert not np.array_equal(*xs)
    print(levels)
    assert abs(levels[0][0]-levels[1][0])<=.3 and max(x[1] for x in levels)<-2.
    save(DEST/'evidence.json',dict(log,levels=levels,prefix_before_level_match=prefix,lufs_offset_db=offsets,gain=old_audio['gain']))
    save(OUT/'playlist.json',[dict(id='45',title='4.5 · The two statements',
        subtitle='Schulenberg · B-flat major · 46.8 seconds',
        focus='Which reading makes the whole line sing? Listen through the repeat, then try switching at the same point in each phrase.',
        cues=[dict(label=label,start=a,end=b) for label,a,b in [
            ('Opening',0,5.1),('Second descent',5.05,10.05),('First close',17.55,22.55),
            ('Return',22.55,27.55),('Middle of the repeat',27.55,37.55),('Final close',40.05,46.8)]])])


if __name__=='__main__':
    main()
