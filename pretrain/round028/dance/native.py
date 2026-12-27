"""Run ordinary, verified R027 responses. Never patch the player or render a source."""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from zipfile import ZipFile
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):
    os.environ[k]='1'
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OUT=ROOT/'local/round028/dance'
PLAYER=ROOT/'local/round027/player-649a11f52f6e'
PIN='9f2c581ae0e68ecce663f3526b4de8fd3a4e3f7923a58c6024c1c43ef0856516'
ARMS={'C':('chaconne',None),'P':('passacaille',None),'U':('unspecified',None),
      'S':('sicilienne',None),'G':('gigue',None),'LC':('chaconne','lully-scaramouches'),
      'LP':('passacaille','lully-lwv73'),'KC':('chaconne','pachelbel-p43'),
      'KP':('passacaille','bach-bwv582'),'BS':('sicilienne','bach-bwv1031'),
      'MS':('sicilienne','meter')}
GROUPS={'3/4':('C','P','U','LC','LP','KC','KP'),'6/8':('S','G','U','BS','MS')}
TESTS={'3/4':('C:P','P:U','C:U','LC:LP','KC:KP','LC:C','LP:P','KC:C','KP:P'),
       '6/8':('S:G','S:U','G:U','BS:MS','BS:S','MS:S')}
INSTRUMENTS=('harpsichord','organ')
SEEDS=range(28031,28039)
TEXT='C3*3 | E3:6*2 F3 | A2*3 | D3*2 G2'
SHORT='C3:54-53*3 | G2:4-3*3'


def config(code,instrument,seed,short=False):
    style,upper=ARMS[code]
    assert code!='U'
    return dict(text=SHORT if short else TEXT,finish='C3*3',key='C',bpm=78,
            passes=1 if short else 2,meter='3/4' if code in GROUPS['3/4'] else '6/8',
            seed=seed,instrument=instrument,style=style,school='continuo',timing='micro',
            **({'upper':upper} if upper else {}))


def init():
    assert __debug__
    assert sha256(PLAYER.with_suffix('.zip').read_bytes()).hexdigest()==PIN
    with ZipFile(PLAYER.with_suffix('.zip')) as z:
        manifest=z.read('r027/manifest.json')
    assert (PLAYER/'r027/manifest.json').read_bytes()==manifest
    for k,v in json.loads(manifest)['files'].items():
        assert sha256((PLAYER/k).read_bytes()).hexdigest()==v
    os.chdir(PLAYER)
    sys.path.insert(0,str(PLAYER))
    import reader
    assert Path(reader.__file__).parent==PLAYER


def digest(x):
    return sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def read(cfg):
    import reader,keyaudit,record
    try:
        p=reader.chains(**cfg)
    except reader.NoReading as err:
        return dict(decline=[a.get('stage') for a in err.args[1]])
    midi=reader.verified27(p)
    notes,tempo,ppq=keyaudit.decode(midi)
    assert ppq==960 and keyaudit.scan(notes,tempo,ppq)['passed']
    right=sorted((a,b,k) for a,b,k,h in notes if h==2)
    left=sorted((a,b,k,h) for a,b,k,h in notes if h!=2)
    sec=record.clock(p)[1]
    sweeps=[]
    for voice in p['voicelines']:
        schedule=voice.get('bar25',{}).get('sweep')
        if not schedule:continue
        i=voice['slot']
        article=p['structure'][i]
        start=round(article['t']*ppq)
        end=round((article['t']+article['d'])*ppq)
        observed=sorted([a,k] for a,b,k in right if start<=a<end)
        assert observed==schedule['attacks']
        sweeps.append(dict(i=i,cycle=article['cycle'],at=start,dotted=schedule['dotted'],
                offsets=[a-start for a,k in observed],seconds=[round(sec(a/ppq),5) for a,k in observed]))
    assert [s['i'] for s in sweeps]==p['round024'].get('bar25',{}).get('sweeps',[])
    return dict(midi=sha256(midi).hexdigest(),left=digest(left),tempo=digest(tempo),
                upper=digest(right),pitch_release=digest(sorted((k,b) for a,b,k in right)),
                prefix=digest([r for r in right if r[0]<12*ppq]),
                suffix=digest([r for r in right if 12*ppq<=r[0]<24*ppq]),
                ending=digest([r for r in right if 24*ppq<=r[0]]),
                applied=p['round024'].get('bar25',{}).get('applied',[]),
                sweeps=sweeps,onsets=[[t,round(sec(t/ppq),5)] for t,b,k in right])


def compare(a,b,short):
    row=Counter(requests=1)
    if 'decline' in a or 'decline' in b:return row
    row['paired']=1
    for tag in ('midi','left','tempo','upper','pitch_release','prefix','ending'):
        row[tag+'_changed']+=a[tag]!=b[tag]
    if not short:
        row['return_changed']+=a['suffix']!=b['suffix']
        row['isolated_return']+=a['suffix']!=b['suffix'] and a['prefix']==b['prefix']
    same=all(a[k]==b[k] for k in ('left','pitch_release','tempo'))
    row['isolated']=same and a['upper']!=b['upper']
    row['isolated_sweep']=row['isolated'] and a['sweeps']!=b['sweeps']
    row['sweep_difference']=a['sweeps']!=b['sweeps']
    return row


def summarize(samples):
    report={}
    for sig,tests in TESTS.items():
        for test in tests:
            x,y=test.split(':')
            for short in (False,True):
                label=sig+' '+test+(' control' if short else '')
                cases={}
                exemplars=[]
                for ins in INSTRUMENTS:
                    total=Counter()
                    for name,rows in samples.items():
                        if not name.startswith(ins+' '+sig+' ') or name.endswith('control')!=short:continue
                        d=compare(rows[x],rows[y],short)
                        total.update(d)
                        if d['isolated_sweep']:
                            exemplars.append((not d['isolated_return'],name))
                    cases[ins]=dict(total)
                if exemplars:
                    _,name=min(exemplars)
                    pair=samples[name]
                    cases['example']=dict(key=name,**{t:dict(sweeps=pair[t]['sweeps'],midi=pair[t]['midi']) for t in (x,y)})
                report[label]=cases
    return report


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    init()
    import priority
    samples={}
    errors={}
    for short in (False,True):
        for instrument in INSTRUMENTS:
            for seed in ((28031,) if short else SEEDS):
                for sig,arms in GROUPS.items():
                    case=f'{instrument} {sig} {seed}'+(' control' if short else '')
                    rows={}
                    for k in arms:
                        cfg=config(k if k!='U' else arms[0],instrument,seed,short)
                        if k=='U':cfg['style']='unspecified'
                        rows[k]=read(cfg)
                        if 'decline' in rows[k]:
                            errors[case+' '+k]=rows[k]['decline']
                    samples[case]=rows
                    print(case,len(errors),'declines',flush=True)
                    (OUT/'runs.json').write_text(json.dumps(samples,sort_keys=True))
    result=dict(checkpoint=PIN,plan=sha256((HERE/'PLAY.md').read_bytes()).hexdigest(),
                failures=errors,attempts=sum(map(len,samples.values())),digest=digest(samples),
                normalization={s:priority.dance(s) for s,_ in ARMS.values()},
                arms=ARMS,comparisons=summarize(samples))
    (HERE/'native.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')


if __name__=='__main__':
    main()
