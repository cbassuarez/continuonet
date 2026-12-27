"""Hold all tempo messages at 80. Audit actual attacks, not controller logs alone."""
from collections import Counter
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import os,sys,json
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OUT=ROOT/'local/round025'
MATERIAL={
    'whole':('C3*3 | A2*3 | F2*3 | G2*3','C','C3*3'),
    'minor':('D3*3 | Bb2*3 | G2*3 | A2:#*3','Dm','D3*3'),
    'pulse':('C3*1 E3*1 A2*1 | F2*1 D3*1 G2*1 | A2*1 C3*1 F2*1 | D3*1 F2*1 G2*1','C','C3*3')
}
SOURCES=('buxtehude-buxwv159','bach-bwv582','bach-bwv1031')


def options(case,seed,source=None,meter=None):
    text,key,finish=MATERIAL[case]
    return dict(text=text,key=key,finish=finish,meter=meter or ('6/8' if source==SOURCES[2] else '3/4'),
                passes=2,bpm=80,seed=seed,timing='micro',instrument='harpsichord',school='continuo',
                style='unspecified',upper=source)


@contextmanager
def clock(cfg):
    import play
    initial=play.perform
    n=cfg['text'].count('*')*cfg['passes']+1
    def fixed(*args,**kw):
        return initial(*args,**dict(kw,clock33=[750000]*n))
    with patch.object(play,'perform',fixed):
        yield


def digest(values):
    return sha256(json.dumps(values,sort_keys=True,default=lambda x:x.item()).encode()).hexdigest()


def run(cfg):
    import reader,keyaudit
    with clock(cfg):
        try:
            p=reader.chains(**cfg)
        except reader.NoReading as err:
            return None,dict(refused=[e['stage'] for e in err.args[1]])
    doc=reader.performance(p)
    notes,t,ppq=keyaudit.decode(reader.verified25(p))
    assert t and all(v==750000 for k,v in t) and ppq==960
    assert all(not r['faults'] for r in p['round024']['details']['approaches'])
    assert not doc['summary']['physical']['unresolved_exact']
    assert not p['counterpoint']['unprepared'] and not p['counterpoint']['parallels']
    assert all(v['meter']['meter']==cfg['meter'] for v in doc['events'])
    right=[n for n in notes if n[3]==2]
    left=[n for n in notes if n[3]!=2]
    joints=[r['bar25'] for r in p['voicelines'] if 'bar25' in r]
    held=[n for n in p['fingering']['assignments'] if n['hand']=='L']
    ornament=[n for n in doc['contacts'] if n['hand']=='R' and n['kind'] not in ('place','spread','resolution')]
    return p,dict(midi=doc['midi'],notes=digest(notes),taps=digest([(n[0],n[2]) for n in right]),
        bass=digest(p['bass']),left=digest(left),lf=digest(held),grips=digest([s['voicing'] for s in doc['slots']]),
        upper=len(right),decorations=len(ornament),registration=digest(p['registration']),
        hot=sum(bool(r['applied']) for r in joints),gates=len(joints),
        arms=p['round024'].get('bar25'),sweeps=[v['sweep'] for v in joints if v.get('sweep')])


def exercise(case,seed):
    result={}
    for meter,arms in [('3/4',SOURCES[:2]),('6/8',SOURCES[2:])]:
        r=result[meter]={}
        for label in ['ordinary','trace','meter','context',*arms]:
            p,row=run(options(case,seed,None if label=='ordinary' else label,meter))
            r[label]=row
            if label in ('trace','meter'):
                assert row.get('midi')==r['ordinary'].get('midi')
            if p and 'refused' not in r['ordinary']:
                for attr in ('registration','bass'):
                    assert row[attr]==r['ordinary'][attr]
    return result


def summarize(rows):
    table={}
    for case in MATERIAL:
        panel=[r for r in rows if r['case']==case]
        counts=table[case]=Counter()
        for row in panel:
            counts['trios']+=1
            for sig in ('3/4','6/8'):
                r=row[sig]
                if 'refused' in r['ordinary']:
                    counts['source_failed']+=1
                elif 'refused' in r['context']:
                    counts['context_failed']+=1
                else:
                    counts['context_pairs']+=1
                    counts['context_shifted']+=int(r['context']['taps']!=r['ordinary']['taps'])
                    counts['context_tilt']+=r['context']['hot']
            series=[row['3/4'][SOURCES[0]],row['3/4'][SOURCES[1]],row['6/8'][SOURCES[2]]]
            if any('refused' in r for r in series):
                counts['source_trio_failed']+=1
                continue
            counts['complete']+=1
            for name,arm in zip(SOURCES,series):
                counts[name+'_sweeps']+=len(arm['sweeps'])
                counts[name+'_dotted']+=sum(z['dotted'] for z in arm['sweeps'])
            for key in ['bass','left','lf','registration','grips','taps','notes']:
                row[key]=len(set(r[key] for r in series))
            success=row['taps']==3 and row['registration']==row['bass']==row['left']==1
            row['candidate']=success
            counts['simple_diff']+=int(series[0]['taps']!=series[1]['taps'])
            counts['three_taps']+=int(row['taps']==3)
            counts['candidate']+=int(success)
    return table


def main(player):
    os.chdir(player)
    sys.path.insert(0,str(player))
    import reader
    rows=[]
    for case in MATERIAL:
        for seed in range(25121,25129 if case=='pulse' else 25133):
            r=dict(case=case,seed=seed,**exercise(case,seed))
            rows.append(r)
            print(case,seed,summarize([r])[case]['candidate'],flush=True)
        print(summarize(rows)[case],flush=True)
    table=summarize(rows)
    selected=[(r['case'],r['seed']) for r in rows if r.get('candidate')]
    file=OUT/('ensemble-'+player.name+'.json')
    file.write_text(json.dumps(rows,indent=1)+'\n')
    report=dict(model=player.name,summary=table,inputs=len(rows)*11,candidates=selected,sha256=sha256(file.read_bytes()).hexdigest())
    (HERE/'ensemble.json').write_text(json.dumps(report,indent=1)+'\n')


if __name__=='__main__':
    main(Path(sys.argv[1]).resolve())
