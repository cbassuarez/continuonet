"""Transpositions of selected printed gestures. Durations are proportions inside a regola."""
from pathlib import Path
import json
DST=Path(__file__).resolve().parents[2]/'local/rhythm/micro-09/books/ganassi'
URL='https://vmirror.imslp.org/files/imglnks/usimg/5/57/IMSLP515071-PMLP46423-Ganassi-Fontegara-Numbered-GFD-1-to-2854-VP.pdf'
# Diatonic staff steps from the open arrival diamond. Black note values have
# been scaled to an integral unit. The arrival gets a comparison weight only.
def rows():
    cases=[
        (18,143,[-1,0,1,-1,0],None),
        (18,144,[-1,0,-1,0],[1,2,1]),
        (18,145,[-1,0,1,2,1,-1,0],[1,1,1,1,2,2]),
        (18,155,[-1,3,2,1,0],None),
        (18,157,[-1,3,2,1,0,1,0],[2,1,1,1,1,2]),
        (18,165,[-1,0,-2,-1,0],None),
        (18,166,[-1,0,-2,-1,0],[1,3,1,3]),
        (18,167,[-1,0,-1,0,-1,-2,-1,0],[2,1,1,1,1,1,1]),
        (18,168,[-1,0,1,-1,0,-1,-2,-1,0],None),
        (52,971,[1,2,0,-1,-1,-2,0,-1,0],None),
        (52,972,[1,-1,0,1,0,-1,-3,-2,-1,0,1,0,-1,-2,0,-1,0],None),
        (52,977,[-1,0,0,0,-1,-2,0,-1,0],None),
        (54,983,[1,0,1,0,0,-3,-2,-1,0],None),
        (54,989,[-3,-2,0,-1,-1,-2,0,-1,0],None),
        (54,990,[-3,-2,-1,-3,0,-2,2,0,3,2,1,0,-1,-2,0,-1,0],None),
        (54,1002,[1,0,1,-1,-2,-3,0,-1,0],None),
        (58,1032,[-1,2,1,0,-1,0],None),
        (58,1033,[-1,1,0,-1,0],[2,1,1,1]),
        (58,1043,[-1,0,1,0,1,0],None),
        (58,1044,[-1,1,0,1,0],[3,3,2,2]),
        (98,1861,[-1,3,2,1,0,-1,0],None),
        (98,1862,[-1,2,1,0,-1,0],[3,3,2,2,2]),
        (98,1870,[-1,0,-1,1,0,1,0],None),
        (98,1871,[-1,-1,1,1,0],[1,2,2,1]),
        (98,1878,[-1,0,1,0,1,-1,0],None),
        (138,2673,[-1,0,1,2,1,0,-1,0],None),
        (138,2680,[-1,0,-1,1,0,1,0],[2,3,2,3,2,2])]
    for page,g,steps,w in cases:
        w=w or [1]*(len(steps)-1)
        assert len(w)+1==len(steps)
        n={18:4,52:8,54:8,58:5,98:6,138:7}[page]
        assert sum(w) in (n,2*n)
        note=('Printed cadence' if page in (52,54) else 'Rising second')+'. Staff steps transposed to end on D5. No added ficta in the reference pitches. Arrival weight editorial and excluded from timing training.'
        yield dict(id=f'gfn-{g}',book='ganassi',file='Fontegara-1535.pdf',page=page,source=URL,example=f'GFN {g}',
                   pitches=[74+[-5,-3,-2,0,2,3,5][v+3] for v in steps],steps=steps,
                   weights=w+[sum(w)],arrival=len(steps)-1,note=note)


if __name__=='__main__':
    out=list(rows())
    (DST/'rules.json').write_text(json.dumps(out,indent=1,ensure_ascii=False)+'\n')
    print(len(out))
