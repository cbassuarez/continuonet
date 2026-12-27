"""Small deterministic coverage set. Edits use bass positions, not harmonic subslots."""
from material import PANEL,OLD


def cases():
    for i in (0,4,8,28,32,36,40,44):
        test=PANEL[i]
        yield 'regular',str(i),test['width'],test['jobs']
    for board in ('harpsichord','organ'):
        for mode in ('control','rest','solo','tacet','unison','fraction'):
            note='C3:53-_' if mode=='fraction' else 'C3'
            text=f'C3 {note} | A2 F2 | D3 G2'
            cfg=dict(key='C',meter=2,bpm=92,instrument=board,timing='micro',closing='key',florid=1,
                     school='continuo',text=text,passes=1)
            if mode=='rest':
                cfg['silent']=[1]
            elif mode=='fraction':
                cfg['hands']=[[1,.5,1,'solo']]
            elif mode!='control':
                cfg['hands']=[[1,0,1,mode]]
            jobs=[dict(cfg,seed=295110+i,finish=f'C3 {note}' if i<2 else 'C3*2') for i in range(3)]
            yield 'projected',board+'-'+mode,6,jobs
    # The only direction is on the final home note at body index 4. It is
    # *outside* both retained 763 approaches and both arrivals. The first
    # worker plays two rounds and omits its whole two-note preview.
    for i in (3,7,10):
        for edit in ('control','solo','tacet','unison'):
            change={} if edit=='control' else dict(hands=[[4,0,1,edit]])
            yield 'finish',str(i)+'-'+edit,4,[dict(OLD[i][key],**change) for key in ('first','second')]
    # Additional controls deliberately remove or replace a pledged arrival.
    for mode in ('solo','unison','rest'):
        change=dict(silent=[0]) if mode=='rest' else dict(hands=[[0,0,1,mode]])
        yield 'collision',mode,4,[OLD[0]['first'],dict(OLD[0]['second'],**change)]
