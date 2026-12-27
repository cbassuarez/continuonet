"""Replay existing terminal cases and new written contrasts. No automatic promotions or seed retries."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from phrases23 import predict, audit, GATE

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PLAYER = ROOT/'local/round022/player-a950d858826f'
sys.path.insert(0,str(PLAYER))
import reader
from r022.cadence.policy import opportunities

MAJOR='C3*2 F2:6*2 | Ab2:763*2 G2:85n3*2'
MINOR=MAJOR.replace('85n3','853')
LONG=MAJOR.replace('763','6').replace('85n3*2','85n3*4')
SIXTH='E3:53*2 F#3:#3*2 G3:6*2 | F#3:#3*3'


def bank():
    for name,text in (('major-71102',MAJOR),('minor-71102',MINOR),('sixth312',SIXTH),('repeated',MAJOR)):
        yield name,text,dict(passes=2) if name=='repeated' else dict(meter=3,key='Bm') if name=='sixth312' else {},None
    suffix=' Eb3*2 | F2:6*2 C3*2'
    yield 'sixth-major',LONG+suffix,{},'V'
    yield 'sixth-minor',LONG.replace('85n3','853')+suffix,{},'v'
    yield 'seventh-major',LONG.replace(':6*2 G2',':763*2 G2')+suffix,{},'V'
    yield 'seventh-minor',LONG.replace(':6*2 G2',':763*2 G2').replace('85n3','853')+suffix,{},'v'
    yield 'return','Eb3*2 F2:6*2 | Ab2:6*2 G2:85n3*2',dict(passes=2),'V'
    yield 'pre-ending',MAJOR,dict(finish='C3*4'),'V'
    yield 'tonic',MINOR+' | C3*4',{},'v'
    yield 'passing',MAJOR.replace('85n3*2','85n3*.5')+' F2*1.5 | C3*4',{},'V'
    yield 'evaded',MAJOR+' | Ab2:6*2 C3*2',{},'V'
    yield 'ascending','C3*2 F2:6*2 | F#2:6*2 G2:853*2 | C3*4',{},None
    yield 'ordinary-tonic','C3*2 F2:6*2 | G2:5n3*2 C3:53*2',{},None


def run():
    assert not GATE['enabled']
    expected = {'major-71102':['terminal'],'minor-71102':['terminal'],'sixth312':['terminal'],
                'repeated':['direct-tonic','terminal'],'return':['held','terminal'],
                'sixth-major':['held'],'sixth-minor':['held'],
                'seventh-major':['below-half'],'seventh-minor':['below-half'],
                'pre-ending':['direct-tonic'],'tonic':['direct-tonic'],'passing':['short'],
                'evaded':['evaded-or-neighbor'],'ascending':[],'ordinary-tonic':[]}
    report = {}
    for name,text,extra,degree in bank():
        config = dict(key='Cm',meter=4,passes=1,seed=71102,bpm=76,timing='micro',
                      closing='key',instrument='harpsichord',text=text)
        config.update(extra)
        try:
            p = reader.round022(**config,study=dict(mode='cadence'))
        except reader.NoReading as exc:
            report[name] = dict(failed=str(exc).splitlines()[-1][:180])
            print(name,report[name],flush=True)
            continue
        result = audit(p)
        assert [r['reason'] for r in result['rows']]==expected[name]
        assert result == audit(json.loads(json.dumps(p)))
        stripped = dict(key=p['key'],meter=p['meter'],
                        structure=[{k:v for k,v in s.items() if k!='voicing'} for s in p['structure']])
        assert audit(stripped)==result
        assert result['landings']==predict(p)=={}
        digest = sha256(reader.verified22(p)).hexdigest()
        control = reader.round022(**config,study=dict(mode='cadence',landings=predict(p)))
        assert reader.verified22(control)==reader.verified22(p)
        original = ROOT/('local/round022/cadence/'+name+'-learned.mid')
        if original.exists():
            assert sha256(original.read_bytes()).hexdigest()==digest
        marks = opportunities(p)
        assert [r['event'] for r in marks.values()]==[r['event'] for r in result['rows']
                                                    if r['reason']=='terminal']
        if degree:
            # Explicitly supplied for a compatibility check only. No second inference path.
            manual = opportunities(p, {3:degree})
            assert any(row['event']==3 and row['degree']==degree for row in manual.values())
        report[name] = dict(rows=result['rows'],terminal=[r['event'] for r in marks.values()],
                            midi=digest,matches_r022=True,saved_midi_checked=original.exists(),
                            explicit_compatible=degree)
        print(name, [(r['reason'],r['probability']) for r in result['rows']],flush=True)
    (HERE/'native.json').write_text(json.dumps(report,indent=2)+'\n')
    assert report.keys()==expected.keys() and all(r.get('matches_r022') for r in report.values())
    assert sum(r['saved_midi_checked'] for r in report.values())==4


if __name__=='__main__':
    run()
