"""Equivalent titles must select identical physical readings in the same reader."""
from pathlib import Path
import json,sys,os
D=Path(__file__).resolve().parent
def read(path):return json.loads(path.read_bytes())

def run(player):
    os.chdir(player)
    sys.path.insert(0,str(player))
    import reader
    from r050 import style50
    from r024 import ledger24
    from r033 import pulse33
    from r029 import join29
    out=dict(checkpoint=read(player/'r050/manifest.json')['sha256'],cases=[],names=style50.NAMES)
    for key,canonical in style50.TITLES.items():
        cfg=dict(text='C3*3 | A2*3 | F2*3 | G2*3',finish='C3*3',passes=1,seed=501019,
                 instrument='harpsichord',meter=3 if key in 'CP' else '6/8',
                 key='C',bpm=80,timing='micro',school='continuo')
        for mode in ('ordinary','pulse','roll','handoff'):
            opts={'ordinary':{},'pulse':dict(upper='dance'),'roll':dict(stroke=dict(mode='rise')),
                  'handoff':dict(continuation=dict(keep=3))}[mode]
            baseline=None
            names=pulse33.ALIASES[key].split()+[' '+canonical.upper()+' ']
            for name in names:
                p=reader.chains(**cfg,**opts,style=name)
                t=p['round024']
                assert t['style']==canonical
                assert p['mr06']['style']==('unspecified' if mode=='pulse' else canonical)
                if mode=='pulse':assert 'pulse33' in t
                if mode=='roll':assert p['strokes24']['reference']==out['cases'][-2]['midi']
                reader.verified50(p)
                assert join29.judge(p,opts.get('continuation',{}),None,None)['pause_ms']==0
                witness=(t['sha256'],t['evidence'],ledger24.fingerprint(p['fingering']))
                if baseline is None:baseline=witness
                assert witness==baseline
            out['cases'].append(dict(names=names,style=canonical,mode=mode,midi=baseline[0],evidence=baseline[1]))
            print(canonical,mode,len(names),baseline[0][:9],flush=True)
    (D/'aliases.json').write_text(json.dumps(out,indent=1)+'\n')
if __name__=='__main__':run(Path(sys.argv[1]).resolve())
