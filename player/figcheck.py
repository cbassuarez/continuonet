"""Independent literal-figure audit. Python standard library only.

    report = check(line, sig, events)
    report = check(' | '.join([line] * 3), sig, three_pass_events)

Pass events as [MIDI pitch, onset in quarters, duration in quarters, bass flag].
Only written bass notes have flag 1. A match requires a key higher than the
written bass, of the specified pitch class, actually held in that subdivision.
All octaves count. Unmarked notes and implied chord members add no requirements.
A short attack can satisfy the default presence test. Use min_overlap=.01 for
a stricter test in quarters. Neither test establishes preparation, resolution,
voice identity, musical quality, or the absence of extra tones.

As a script, accept a JSON object on stdin with line, sig, events and optional
min_overlap. Print the report as JSON.
"""
import json
import math
import re
import sys

LETTERS = 'CDEFGAB'
NATURAL = (0, 2, 4, 5, 7, 9, 11)
ALTER = {'bb':-2, 'b':-1, 'n':0, '#':1, '##':2}
TOKEN = re.compile(r'([A-G])(bb|##|b|#|n)?(-?[0-9])(?::([^*]+))?(?:\*((?:\d+(?:\.\d*)?|\.\d+)))?')
INTERVAL = re.compile(r'(bb|##|b|#|n)?(10|[1-9])')
EPS = 1.1e-6   # Ignore residue from independently rounded starts and durations.


def parse(line, sig):
    if not isinstance(sig,int) or not -7<=sig<=7:
        raise ValueError('sig must be an integer between -7 and 7')
    key = {letter:1 if sig>0 else -1
           for letter in ('FCGDAEB' if sig>0 else 'BEADGCF')[:abs(sig)]}
    line=line.translate(str.maketrans({'♭':'b','♯':'#','♮':'n','–':'-','→':'-','|':' '}))
    start=0.
    for index,word in enumerate(line.split()):
        m=TOKEN.fullmatch(word)
        if not m:
            raise ValueError(f'Invalid bass token {word!r}')
        name,acc,octave,figures,duration=m.groups()
        dur=float(duration or 1)
        if not math.isfinite(dur) or dur<=0:
            raise ValueError(f'Invalid duration in {word!r}')
        base=LETTERS.index(name)
        pitch=12*(int(octave)+1)+NATURAL[base]+ALTER.get(acc,0)
        if not 0<=pitch<=127:
            raise ValueError(f'Invalid MIDI bass in {word!r}')
        parts=figures.split('-') if figures is not None else []
        requests=[]
        for j,section in enumerate(parts):
            if section in ('_','0'):continue
            if not section or '//' in section or section.startswith('/') or section.endswith('/'):
                raise ValueError(f'Empty figure in {word!r}')
            left=start+dur*j/len(parts)
            right=start+dur*(j+1)/len(parts)
            for stack in section.split('/'):
                # A stand-alone accidental asks for the third above this bass.
                if stack in ALTER:
                    stack+='3'
                pos=0
                while pos<len(stack):
                    interval=INTERVAL.match(stack,pos)
                    if not interval:
                        raise ValueError(f'Invalid figure in {word!r} at {stack[pos:]!r}')
                    mod,number=interval.groups()
                    digit=int(number)
                    letter=(base+digit-1)%7
                    alt=ALTER[mod] if mod else key.get(LETTERS[letter],0)
                    if not mod and digit in (1,8):
                        alt=ALTER.get(acc,0)
                    pc=(NATURAL[letter]+alt)%12
                    target=LETTERS[letter]+('#'*alt if alt>0 else 'b'*(-alt))
                    requests.append(dict(index=index,segment=j,token=word,bass=pitch,
                                         start=left,end=right,figure=interval.group(),digit=digit,
                                         modifier=mod or '',target=target,pc=pc))
                    pos=interval.end()
        yield index,pitch,start,dur,requests
        start+=dur


def check(line,sig,events,min_overlap=0.):
    """Return total/hits, coverage fraction (None if unfigured), misses and details.

    Each row is one explicit interval in one time segment. Match tuples have
    [event index, MIDI pitch, overlap in quarters]. A carried tone counts once
    for every segment it actually sounds in. Bass onset checks are separate.
    """
    if not math.isfinite(min_overlap) or min_overlap<0:
        raise ValueError('min_overlap must be a nonnegative number of quarters')
    upper=[[] for _ in range(12)]
    bass=[]
    for i,(pitch,onset,duration,flag) in enumerate(events):
        if not (0<=pitch<=127 and int(pitch)==pitch and flag in (0,1)
                and math.isfinite(onset) and math.isfinite(duration) and duration>0):
            raise ValueError(f'Invalid event {i}')
        pitch=int(pitch)
        if flag:
            bass.append((float(onset),pitch))
        else:
            upper[pitch%12].append((i,pitch,float(onset),float(onset+duration)))
    details=[]
    expected=[]
    for index,b,t,d,requests in parse(line,sig):
        expected.append((t,b))
        for r in requests:
            matches=[]
            for i,p,on,off in upper[r['pc']]:
                if p<=b:
                    continue
                overlap=min(r['end'],off)-max(r['start'],on)
                if overlap>EPS and overlap+1e-10>=min_overlap:
                    matches.append([i,p,round(overlap,9)])
            details.append(dict(**r,matches=matches,hit=bool(matches)))
    if not expected:
        raise ValueError('No bass notes in input')
    misses=[r for r in details if not r['hit']]
    total=len(details)
    hits=total-len(misses)
    bass.sort()
    onsets_match=len(bass)==len(expected) and all(
        a==b and abs(u-t)<=EPS for (u,a),(t,b) in zip(bass,expected))
    return dict(total=total,hits=hits,coverage=hits/total if total else None,
                misses=misses,details=details,min_overlap=min_overlap,
                bass=dict(expected=len(expected),found=len(bass),pitches_and_onsets_match=onsets_match))


if __name__=='__main__':
    print(json.dumps(check(**json.load(sys.stdin)),indent=2))
