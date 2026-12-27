"""Check the R056 seals, portable pulse head, physical regression, Play and sound receipts."""
import gzip,json,sys,os,zipfile,wave
from pathlib import Path
from hashlib import sha256
from collections import Counter
D=Path(__file__).resolve().parent
L=D.parents[1]/'local/round056'
def read(path):return json.loads((D/path).read_bytes())
def digest(path):return sha256(path.read_bytes()).hexdigest()
def archive(file):
    m=read(file);p=L/m['source']
    assert digest(p.with_suffix('.zip'))==m['after_sha256']
    manifest=json.loads((p/'r056/manifest.json').read_bytes())
    assert manifest['sha256']==m['checkpoint']==sha256(json.dumps(manifest['files'],sort_keys=True).encode()).hexdigest()
    assert manifest['parent_zip']==m['parent']==read('../round055/receipt.json')['checkpoint']['model']
    with zipfile.ZipFile(p.with_suffix('.zip')) as z:
        assert len(z.namelist())==m['files']==len(manifest['files'])+1
        assert set(z.namelist())==set(manifest['files'])|{'r056/manifest.json'}
        for f in z.namelist():
            assert z.read(f)==(p/f).read_bytes()
            if f in manifest['files']:assert digest(p/f)==manifest['files'][f]
    return p,m

def test(p):
    os.chdir(p)
    sys.path.insert(0,str(p))
    import reader,meter12,substitution15,keyaudit
    from r056 import shape56
    assert reader.chains is reader.round056
    assert shape56.weights().shape==(38,10)
    assert shape56.width(dict(meter=3))==960
    for field in ('6/8',[6,8],(6,8)):
        assert shape56.width(dict(meter=3,time_signature=field))==1440
    out=[]
    for sig in ('2/4','3/4','4/4','6/8','9/8','12/8'):
        n,d=map(int,sig.split('/'))
        length=4*n/d
        width=1440 if d==8 else 960
        for instrument in ('harpsichord','organ'):
            cfg=dict(text=' | '.join(m+'*'+str(length) for m in ('C3','F2','A2','G2')),
                     key='C',meter=sig,passes=2,finish='C3*'+str(length),instrument=instrument,
                     school='continuo',timing='micro',seed=560987,bpm=80)
            r=reader.chains(**cfg)
            blob=reader.verified56(r)
            ns,tempo,ppq=dec=keyaudit.decode(blob)
            assert ppq==960 and keyaudit.scan(*dec)['passed'] and substitution15.verify(*dec,r['fingering']['assignments'])
            assert reader.performance(r)['midi']==sha256(blob).hexdigest()
            hits=[t for t,u,m,h in ns if h==2]
            expected=[]
            for t in range(0,round(960*r['length'])-width+1,width):
                pos=meter12.positions(hits,t,width)
                expected.append([t,meter12.NAMES[meter12.classify(pos)],pos])
            actual=[x for row in r['voicelines'] for x in row.get('heard_beats',[])]
            assert expected==actual,(sig,instrument,len(actual),len(expected))
            out.append(dict(config=cfg,pulses=len(actual),sha256=sha256(blob).hexdigest()))
    return out
def main():
    assert __debug__ and sys.dont_write_bytecode
    p,m=archive('candidate.json')
    q,grid=archive('grid.json')
    for name in ('candidate','grid'):archive('initial/'+name+'.json')
    changed=sorted(k for k in json.loads((p/'r056/manifest.json').read_bytes())['files'] if digest(p/k)!=digest(q/k))
    assert changed==['README.md','voice12.py']
    pulse=read('pulse/results.json')
    assert pulse['approved'] and pulse['model']==digest(p/'r056/pulse56.json')==digest(D/'pulse/pulse56.json')
    for k,v in pulse['code'].items():assert digest(D/'pulse'/k)==v
    for arm,seal in [('grid',grid),('candidate',m)]:
        report=read('transfer/'+seal['source']+'.json')
        assert report['archive']==seal['after_sha256']
        for group,n in [('whole',704),('stream',220)]:
            total=report[group]['summary']
            assert total['written_matched']==total['written_n']==n
            assert total['played']==total['requests'] and total['sevenths']==total['exact']
        assert read('accent/reach-'+arm+'.json')['checkpoint']==seal['checkpoint']
    reg=read('regression.json')
    assert reg['archive']==m['after_sha256'] and len(reg['jobs'])==400 and all(not j['bad'] for j in reg['jobs'])
    assert read('initial/regression.json')['summary']['bad']==1
    assert read('trials/results.json')['meta']==m
    assert read('trials/results.json')['new']['issues']==[]
    assert read('accepted/results.json')['player']['archive']==m['after_sha256']
    assert read('accepted/results.json')['failures']==[]
    book=read('takes.json')
    info=read('routes.json')['info']
    assert info['model']==m['after_sha256'] and info['checkpoint']==book['checkpoint']==m['checkpoint']
    assert all(info[k]==read('../round055/routes.json')['info'][k] for k in ('ui','release','entry','transportBridge'))
    for name in ('worker','route','live','replay'):assert read(name+'.json')['session']==info['session']
    assert set(read('route.json')['probes'])==set(book['cases'])
    assert all(r['scheduledExactly'] for r in read('route.json')['probes'].values())
    assert set(read('worker.json')['cases'])==set(read('replay.json')['verified'])
    assert len(read('live.json')['cases'])==6 and not read('live.json')['errors']
    audio=read('audio.json')
    assert audio['checkpoint']==m['checkpoint'] and len(audio['files'])==2
    for name,r in audio['files'].items():
        f=L/(name+'.wav')
        assert digest(f)==r['sha256']
        with wave.open(str(f)) as w:
            assert w.getframerate()==44100 and w.getnchannels()==2 and w.getnframes()==round(44100*r['duration'])
    cases=test(p)
    record=dict(checkpoint=info,grid=grid,smoke=cases,files={str(f.relative_to(D)):digest(f)
        for f in sorted(D.rglob('*')) if f.is_file() and f.suffix in ('.json','.py','.mjs','.md')
        and f!=D/'receipt.json'})
    (D/'receipt.json').write_text(json.dumps(record,indent=1)+'\n')
    print(m['source'],len(cases),'meter checks',sum(r['pulses'] for r in cases),'pulses',len(record['files']),'files')
if __name__=='__main__':main()
