"""Check accepted touches, not just the menu. All prior failures are carried forward."""
from hashlib import sha256
import json,sys,os,traceback,zipfile,subprocess,tempfile
from pathlib import Path

HERE=Path(__file__).resolve().parent
OUT=HERE.parents[1]/'local/rhythm/micro-04'
PLAYER=OUT/'player'
TRIAL=OUT/'hands'


def save(name,value):
    name.write_text(json.dumps(value,indent=1,ensure_ascii=False,default=lambda x:x.tolist())+'\n')


def cases():
    for branch in ('','sweep','short'):
        path=OUT/'live'/branch/'gestures/results.json'
        for k,r in json.loads(path.read_text()).items():
            yield k,r['config'],r
    for seed in [19,122201,122202,122203,122204,122205]:
        yield 'sevenths-'+str(seed),dict(text='E3:53*3 A2:53*3 D3:53*3 G2:753*3 C3:53*3 F3:53*3 G2:753*3 C3:53*3',
                  meter=3,key='C',bpm=85,seed=seed),None


def run():
    TRIAL.mkdir(exist_ok=False)
    os.chdir(PLAYER)
    sys.path.insert(0,str(PLAYER))
    import grips04,grace_runtime,adapter,play,assess10,keyaudit,substitution15,sonority9,sound19
    from grace_player import check_contacts
    result={}
    for label,config,orig in cases():
        record=result[label]=dict(config=config,passed=False)
        try:
            if orig is None:
                adapter.ARM,grace_runtime.enabled='ornaments',True
                m=assess10.encode(play.perform(**config))
                (TRIAL/(label+'-reference.mid')).write_bytes(m)
                orig=dict(passed=True,digest=sha256(m).hexdigest())
            record['previous_passed']=orig['passed']
            p=grips04.perform(**config)
            midi=assess10.encode(p)
            (TRIAL/(label+'.mid')).write_bytes(midi)
            save(TRIAL/(label+'.json'),p)
            digest=sha256(midi).hexdigest()
            record.update(digest=digest,changed=digest!=orig['digest'])
            decoded=keyaudit.decode(midi)
            record['lines']=check_contacts(p,decoded)
            record['checks']=dict(assess10.validate(midi,p))
            assert not any(record['checks'].get(k) for k in ('missing','hard','cadential_gaps'))
            assert substitution15.verify(*decoded,p['fingering']['assignments'])
            assert not p['counterpoint']['unprepared']
            notes={(a,m):b for a,b,m,h in decoded[0] if h==2}
            tx=record['touches']=[]
            for v in p['voicelines']:
                if 'grip04' not in v:continue
                g=v['grip04']
                actual=[(m,a,notes[a,m]) for a,b,m,h,*_ in g['proposal'] if h=='R']
                if g['id'] in ['fr-a-207','fr-a-208','it-gas-3','it-gas-4']:
                    assert max(a for m,a,b in actual)<min(b for m,a,b in actual if (m,a) in
                                  {(m1,a1) for a1,b1,m1,h,*_ in g['proposal'] if h=='R' and _[0]!='grip04'})
                tx.append(dict(slot=v['slot'],id=g['id'],actual=actual))
            if label in ['named','single','suspension']:assert not record['changed']
            if label.startswith('sixths') or label=='named':
                record['sixths']=sound19.inspect(decoded[0],decoded[2])['alerts']
                assert not record['sixths']
            record['passed']=True
        except Exception:
            record['failure']=traceback.format_exc()
        if not record['passed'] or record.get('touches') or label.startswith('sevenths'):
            print(label,record['passed'],[v['id'] for v in record.get('touches',[])],
                  record.get('failure','')[-310:],flush=True)
        save(TRIAL/'results.json',result)


def package():
    rows=json.loads((TRIAL/'results.json').read_text())
    assert not [k for k,v in rows.items() if v['previous_passed'] and not v['passed']]
    dest=OUT/'Continuo-MR04-Hands.zip'
    with zipfile.ZipFile(dest,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for f in sorted(PLAYER.rglob('*')):
            if f.is_file() and '__pycache__' not in f.parts:
                assert not f.is_symlink()
                z.write(f,str(f.relative_to(PLAYER)))
        z.write(HERE/'grips04.py','grips04.py')
        z.write(TRIAL/'HOWTO.md','HOWTO.md')
    with tempfile.TemporaryDirectory(dir=TRIAL) as d:
        with zipfile.ZipFile(dest) as z:z.extractall(d)
        p=subprocess.run([sys.executable,'-EsB','-c',"""
from hashlib import sha256
import json,grips04,assess10,sys
for label,x in json.load(open(sys.argv[1])).items():
    assert sha256(assess10.encode(grips04.perform(**x['config']))).hexdigest()==x['digest'],label
    print(label)
""",str(TRIAL/'results.json')],cwd=d,capture_output=True,text=True,check=True)
        assert p.stdout.splitlines()==list(rows)
    save(TRIAL/'replay.json',dict(archive=dest.name,sha256=sha256(dest.read_bytes()).hexdigest(),exact=len(rows)))


if __name__=='__main__':
    package() if '--package' in sys.argv else run()
