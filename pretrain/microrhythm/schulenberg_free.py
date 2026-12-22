"""Longer score readings with the unmodified private MR05 player. No prescribed gestures."""
from collections import Counter
from pathlib import Path
import hashlib,json,os,sys,traceback

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OUT=ROOT/'local/rhythm/micro-06'
MR05=OUT.parent/'micro-05'
ENGINE=MR05/'player'
SOURCES=ROOT/'local/work/schulenberg19'
sys.path.insert(0,str(ENGINE))
os.chdir(ENGINE)
import priority_runtime,grips04,assess10,keyaudit,substitution15,sonority9,sound19,figcheck,record
from priority_live import contacts


def read(path):return json.loads(path.read_text())
def save(path,obj):
    path.write_text(json.dumps(obj,indent=1,ensure_ascii=False,allow_nan=False,default=lambda v:v.tolist())+'\n')
def digest(raw):return hashlib.sha256(raw).hexdigest()
def join(*parts):return ' | '.join(parts)


def scores():
    bars='Bb3:53*2 A3:6-b5*2 | Bb3:53*4 | G3:53*2 F#3:6-5*2 | G3:53*4 | Eb3:53*2 D3:6-b5*2 | Eb3:53*2 B2:6-5*2 | C3:53*2 A2:6-b5*2 | Bb2:53*2 F2:53*2 | Bb2:53*4'
    yield '45',dict(text=join(bars,bars),key='Bb',meter='2/2',bpm=96)
    prior=read(MR05/'live/priority/results.json')['sixths-19']['config']
    yield '38',{k:prior[k] for k in ('text','key','meter','bpm')}
    a='D4 C#4:6 B3 F#3:6 | E3:5-6 D3 A3 D3 | D4*2 C#4:6*2 | B3:5-#6 A3 E3:#3 A3'
    b='A2*2 D3:5-6*2 | E3:n3 B2 F#3:#3 B2 | F#3:6*2 G3 F#3:6 | E3:5-6 D3 A3 D3'
    yield '44',dict(text=join(a,a,b,b),key='D',meter='4/4',bpm=108)
    ex=next(x for x in read(SOURCES/'teacherA.json') if x['id']=='3.6')
    bars=[];bar=[];d=0
    for m,f,q,_ in ex['events']:
        bar.append(f'{m}:{f}*{q}');d+=q
        if d==4:bars.append(' '.join(bar));bar=[];d=0
    assert len(bars)==18 and not d
    yield '36',dict(text=join(*bars),key='C',meter='2/2',bpm=96)
    a='C3:53*2 D3:4-#3*4 | G2:53*4 C3:53*2 | D3:53*2 E3:4-#3*4 | A2:53*4 B2:6*2 | C3:53*2 D3:4-#3*4'
    b='A3:4-3*4 E3:53*2 | F3:4-3*4 C3:53*2 | D3:4-3*4 E3:6*2 | F3:53*2 G3:4-3*4'
    yield '51c',dict(text=join(a,'G2:53*6',a,'G2:53*4 G3:53*2',b,'C3:53*4 G3:53*2',b,'C3:53*6'),
                     key='C',meter='3/2',bpm=120)
    # The tied F sharp traverses the bar line in the hemiola.
    a='B3:53*2 B2:53 | A2:6*2 A3:6 | G3:5*2 G2:6 | F#2:#3*3 | D3:5*2 D#3:6 | E3:53*2 F#3:#3*2 G3:6*2 | F#3:#3*3'
    yield '312',dict(text=join(a,a),key='Bm',meter='3/4',bpm=68)


def validate(uid,p,data,log):
    ns,tm,q=decoded=keyaudit.decode(data)
    assert q==960 and data==assess10.encode(p)
    assert len(ns)==len(set(map(tuple,ns)))
    assert [(a,m) for a,b,m,h in ns if h==0]==[(round(t*q),k) for k,t,d,_ in p['bass']]
    assert substitution15.verify(*decoded,p['fingering']['assignments'])
    log['contacts']=contacts(p,decoded)
    log['fingers']=True
    report=figcheck.check(p['expanded'],p['sig'],p['events'],.01)
    log['literal']=dict(hits=report['hits'],misses=report['misses'],bass=report['bass']['pitches_and_onsets_match'])
    assert not report['misses'] and report['bass']['pitches_and_onsets_match']
    son=sonority9.analyze(data,p)
    log['summary']=son['summary'];log['alerts']=son['alerts']
    log['opportunities']=sum(bool(v.get('priority05')) for v in p['voicelines'])
    log['routes']=Counter(v.get('entry14','other') for v in p['voicelines'])
    log['motions']=dict(assess10.validate(data,p))
    assert not any(log['motions'].get(k) for k in ('hard','missing','cadential_gaps','under_145ms','reset_under_48ms'))
    assert not p['counterpoint']['unprepared']
    if uid=='38':
        log['sixths']=sound19.inspect(ns,q)['alerts']
        assert not log['sixths']
    if uid=='51c':
        assert son['summary']['prepared']==son['summary']['resolutions']==14
    if uid=='312':
        for t in [19,43]:
            assert not any(h==2 and a<q*(t+2) and b>q*t and m%12==7
                           for a,b,m,h in ns),'doubled G at the Phrygian close'
    assert not son['summary']['weak'],'weak coverage'
    return log


def perform(uid,score):
    folder=OUT/uid
    folder.mkdir(parents=True,exist_ok=False)
    priority_runtime.enabled=True
    priority_runtime.style={'44':'gavotte','312':'sarabande'}.get(uid,'unspecified')
    for seed in range(122206,122218):
        path=folder/str(seed)
        path.mkdir()
        title={'51c':'5.1c','312':'3.12'}.get(uid,'.'.join(uid))
        config=dict(score,seed=seed,title='Schulenberg '+title)
        log=dict(config=config,style=priority_runtime.style,passed=False)
        priority_runtime.trace=[]
        try:
            p=grips04.perform(**config)
            save(path/'performance.json',p)
            data=assess10.encode(p)
            (path/'piece.mid').write_bytes(data)
            log['midi']=digest(data)
            log['seconds']=record.clock(p)[1](p['length'])+1.8
            validate(uid,p,(path/'piece.mid').read_bytes(),log)
            log['passed']=True
        except Exception:
            log['error']=traceback.format_exc()
        log['attempted_decisions']=len(priority_runtime.trace)
        save(path/'audit.json',log)
        print(uid,seed,log['passed'],round(log.get('seconds',0),1),log.get('routes'),
              str(log.get('error',''))[-220:],flush=True)
        if log['passed']:
            save(folder/'selected.json',dict(seed=seed,sha256=log['midi']))
            break


if __name__=='__main__':
    for uid,config in scores():
        if len(sys.argv)==1 or uid in sys.argv[1:]:perform(uid,config)
