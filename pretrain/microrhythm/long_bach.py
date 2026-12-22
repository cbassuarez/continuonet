"""BWV 846, WTC I Prelude 1, bars 24–32. Check the named Mutopia print and MIDI.

Read only the 35-bar version. The note rows are musical data. Figures and
voice paths are explicitly analytical. Run with Python 3.10+ and assertions.
"""
import hashlib
import json
from pathlib import Path
import re
import struct

D=Path(__file__).resolve().parents[2]/'local/rhythm/micro-10/long/bwv846'
BASE='https://www.mutopiaproject.org/ftp/BachJS/BWV846/wtk1-prelude1/'
NAME='wtk1-prelude1'
HASH={'ly':'afa237b10637ca7839b4c9e98b64ba89c781e2cfc1b980679b2632a31951aacd',
      'mid':'874e07d0479542971bfceaf420d6117da8d602d89d26eea4610e7dd1ef58bf26'}
KERN='https://raw.githubusercontent.com/humdrum-tools/bach-wtc/master/kern/wtc1p01.krn'
LESTER='https://symposium.music.org/38/articles/js-bach-teaches-us-how-to-compose-four-pattern-preludes-of-the-well-tempered-clavier'
PATTERN=[0,1,2,3,4,2,3,4]*2
LENGTHS=[8,7,1,1,1,1,1,1]*2

# Independent reading of the pitch cells, compared with WTC I **kern bars
# 24-32. The two bass-hand contacts occur first. Ranks track the same notes
# within the pattern, without assuming the composer specified five voices.
READING=[
    ('G2 F3 G3 B3 D4', 'G7',     '7 5 3'),
    ('G2 E3 G3 C4 E4', 'C/G',    '6 4'),
    ('G2 D3 G3 C4 F4', 'G7sus4', '7 5 4'),
    ('G2 D3 G3 B3 F4', 'G7',     '7 5 3'),
    ('G2 Eb3 A3 C4 F#4','F#°7/G','9 #7 b6 4'),
    ('G2 E3 G3 C4 G4', 'C/G',    '6 4'),
    ('G2 D3 G3 C4 F4', 'G7sus4', '7 5 4'),
    ('G2 D3 G3 B3 F4', 'G7',     '7 5 3'),
    ('C2 C3 G3 Bb3 E4','C7',     'b7 5 3')]


def source(ext):
    raw=(D/(NAME+'.'+ext)).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==HASH[ext]
    return raw


def decode(raw):
    """Read note-on and release events from this Mutopia MIDI fixture."""
    assert raw[:4]==b'MThd'
    size,fmt,tracks,ppq=struct.unpack_from('>IHHH',raw,4)
    assert (size,fmt,tracks,ppq)==(6,1,3,384)
    cursor=14
    def variable():
        nonlocal cursor
        value=0
        for _ in range(4):
            b=raw[cursor]
            cursor+=1
            value=128*value+(b&127)
            if b<128:return value
        raise ValueError('Bad variable-length value')
    notes=[]
    for track in range(tracks):
        assert raw[cursor:cursor+4]==b'MTrk'
        end=cursor+8+int.from_bytes(raw[cursor+4:cursor+8],'big')
        cursor+=8
        tick=0
        live={}
        status=None
        while cursor<end:
            tick+=variable()
            if raw[cursor]>=128:
                status=raw[cursor]
                cursor+=1
            if status==255:
                cursor+=1
                length=variable()
                cursor+=length
                status=None
                continue
            assert status>>4 in (8,9)
            key,vel=raw[cursor:cursor+2]
            cursor+=2
            if status>>4==9 and vel:
                assert key not in live
                live[key]=tick
            else:
                notes.append((live.pop(key),tick,key,track))
        assert cursor==end and not live
    assert cursor==len(raw)
    return sorted(notes),ppq


def pitches(line,shift=0):
    # LilyPond absolute c is C3. Mutopia transposes the right hand by
    # one octave, after specifying both staves in absolute pitch.
    def midi(n,acc,marks):
        octave=shift+3+marks.count("'")-marks.count(',')
        return 12*(octave+1)+dict(c=0,d=2,e=4,f=5,g=7,a=9,b=11)[n]+{'is':1,'es':-1,'':0}[acc]
    return [midi(*x) for x in re.findall(r"\b([a-g])(is|es)?([,']*)",line.split('|')[0])]


def main():
    if not __debug__:raise RuntimeError('Enable assertions')
    lines=source('ly').decode().splitlines()
    assert r"\transpose c c'" in lines[50]
    notes,ppq=decode(source('mid'))
    rows=[]
    for m,(spelling,chord,figures) in enumerate(READING,24):
        loc=[m+147,m+106,m+57] if m<30 else [m+148,m+107,m+58]
        b,ten,up=[pitches(lines[i-1],int(j==2)) for j,i in enumerate(loc)]
        assert len(b)==2 and len(ten)==4 and len(up)==12
        ranks=[b[0],ten[0],*up[:3]]
        assert b==ranks[:1]*2 and ten==[ranks[1]]*4 and up==ranks[2:]*4
        names=spelling.split()
        midi_names='C C# D Eb E F F# G G# A Bb B'.split()
        assert names==[midi_names[k%12]+str(k//12-1) for k in ranks]
        origin=(m-1)*4*ppq
        bar=[n for n in notes if origin<=n[0]<origin+4*ppq]
        expected=[(origin+j*ppq//4,origin+(j+LENGTHS[j])*ppq//4,
                   ranks[r],1 if r<2 else 2) for j,r in enumerate(PATTERN)]
        assert bar==expected, (m,bar,expected)
        rows.append(dict(measure=m,bass=ranks[0],upper=ranks[1:],pitches=ranks,names=names,
                         chord=chord,figures=figures,ly_lines=loc))
    ranks=[list(v) for v in zip(*(row['pitches'] for row in rows))]
    assert ranks[0]==[43]*8+[36]
    assert ranks[3][2:4]==ranks[3][6:8]==[60,59]
    assert rows[1]['pitches'][:-1]==rows[5]['pitches'][:-1]
    assert [r['pitches'] for r in rows[2:4]]==[r['pitches'] for r in rows[6:8]]
    out=dict(work='J. S. Bach, WTC I, C major Prelude, BWV 846',key='C',meter='4/4',
        score='https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=5',
        sources=[dict(file=NAME+'.'+ext,url=BASE+NAME+'.'+ext,sha256=sha) for ext,sha in HASH.items()],
        attribution='Mutopia-2011/09/12-5. Public domain. Shay Rojansky, Han-Wen Nienhuys, Tobias Erbsland, Javier Ruiz-Alma.',
        pitch_crosscheck=KERN,analysis_reference=LESTER,rows=rows,
        rank_paths=ranks,rank_indices_by_sixteenth=PATTERN,durations_in_sixteenths=LENGTHS,
        source_voice='Rank indices 0 and 1 are bass and tied inner left-hand pitches. 2–4 alternate in the upper staff. No tie across the half-bar.',
        interpretation='Chords and octave-reduced figures are editorial. Rank paths align positions in the repeated arpeggio. Bar 32 reaches tonic bass with a flattened seventh directed to IV. The final tonic is in bar 35.',
        checked=dict(bars=len(rows),midi_attacks_and_releases=len(PATTERN)*len(rows),ppq=ppq))
    (D/'stages.json').write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n')
    print(out['checked'],ranks)


if __name__=='__main__':main()
