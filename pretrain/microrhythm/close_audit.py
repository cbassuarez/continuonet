"""Read-only audit of the two MR07 players. Does not access the review order."""
from base64 import b64decode
from hashlib import sha256
import json,re,wave
import numpy as np
from close_trial import OUT,PREV,keyaudit,read,test_policy


def pcm(name):
    with wave.open(str(OUT/(name+'.wav'))) as f:
        assert (f.getsampwidth(),f.getframerate(),f.getnchannels())==(3,44100,2)
        a=np.frombuffer(f.readframes(f.getnframes()),np.uint8).reshape(-1,2,3).astype(int)@[1,256,65536]
        return ((a+2**23)%2**24-2**23)


def embedded(page,paths):
    html=(OUT/page).read_bytes()
    clips=dict(re.findall(rb'id="clip([0-9]+(?:alt)?)">([A-Za-z0-9+/=]+)</script>',html))
    assert set(clips)=={k.encode() for k in paths}
    for key,path in paths.items():
        assert b64decode(clips[key.encode()],validate=True)==path.read_bytes()
    return len(paths)


def study():
    source=read(OUT/'close.json')
    paths={str(i):OUT/t['mp3'] for i,t in enumerate(source['takes'])}
    ns={};clocks=[]
    for path in paths.values():
        seq,tm,q=keyaudit.decode(path.with_suffix('.mid').read_bytes())
        assert q==960 and len(seq)==94
        ns[path.stem]=set(map(tuple,seq))
        clocks.append(tm)
    assert all(tm==clocks[0] for tm in clocks)
    diffs={}
    for side in ('dominant','arrival'):
        a,b=[t+'-'+side for t in ['minor','raised']]
        assert ns[a]-ns[b]=={(21*q,round(23.9*q),65,2)}
        assert ns[b]-ns[a]=={(21*q,round(23.9*q),66,2)}
        residual=np.abs(pcm(a)-pcm(b)).max(axis=1)
        start=np.flatnonzero(residual>1)[0]/44100
        assert abs(start-source['arrival'][0])<.001
        diffs[side]=round(float(start),5)
    for third in ('minor','raised'):
        a,b=[ns[third+'-'+s] for s in ('dominant','arrival')]
        assert len(a-b)==len(b-a)==8
        assert all(18*q<=x<24*q and h==2 and m in (73,74,76) for x,y,m,h in a^b)
    return dict(files=embedded('listen.html',paths),notes=94,third_replacements=1,
                first_difference_above_one_24bit_unit_seconds=diffs,side_replacements=8)


def album():
    live=OUT/'live'
    paths={};sounds={}
    old={t['id']:t for t in read(PREV/'playlist.json')}
    for i,t in enumerate(read(live/'playlist.json')):
        path=live/t['mp3'];uid=t['id'];paths[str(i)]=path
        assert read(path.parent/'checks.json')['passed']
        if uid in old:
            mp3=PREV/old[uid]['mp3']
            assert mp3.with_name('piece.mid').read_bytes()==(live/uid/'off/piece.mid').read_bytes()
            heard=read(path.parent/'checks.json')['heard']
            sounds[uid]=[h['role'] for h in heard]
            if not heard:assert path.read_bytes()==mp3.read_bytes()
        if 'other' in t:
            other=t['other'];alt=live/other['mp3'];paths[str(i)+'alt']=alt
            if uid in old:assert alt.read_bytes()==mp3.read_bytes()
            else:assert read(alt.parent/'checks.json')['passed']
            assert [g['bar'] for g in t['gestures']]==[g['bar'] for g in other['gestures']]
            assert [q['label'] for q in t['cues']]==[q['label'] for q in other['cues']]
    assert len(paths)==13 and len(old)==len(sounds)==6
    return dict(files=embedded('readings.html',paths),earlier_midi_matches=len(old),added=sounds)


if __name__=='__main__':
    assert sha256((OUT/'marks/pairs.jsonl').read_bytes()).hexdigest()==read(OUT/'balance.json')['digest']
    print(json.dumps(dict(controls=test_policy(),study=study(),album=album()),indent=2))
