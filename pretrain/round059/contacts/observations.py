"""Read-only ACoRD extraction. All event-level records stay in memory."""
from pathlib import Path
from bisect import bisect_left,bisect_right
from collections import Counter,defaultdict,deque
from hashlib import sha256
from math import log2
import os,sys,json
for key in ('OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'

D=Path(__file__).resolve().parent
ROOT=D.parents[2]
PINS={
    'pretrain/round059/contacts/PLAN.md':'8e83db2803b247e0613f7a5a9d2219a9b5ef26afac4d69aaaa14434a255b5fc7',
    'local/work/aligned.json':'ba605458b160fabceb1692aaa047043f9b1a34dab3abdd76b483834e6a6a3c7f',
    'local/rhythm/micro-05/performance/cells.jsonl':'f1c8b110225027a091f315f7f8b1d6b69f0de8f2bb3b4a79abab0c502368da03',
    'local/work/acord.zip':'4cb6efca4bb28b596aa97934e41084909b1fd7bb43e2caa0c11f1e9e04dbfe8c',
    'player/corpus.py':'5b50d92d4b4f39f34fec3351490c07cb7409eff9e99eb52fceb85a04312799ec',
    'player/legacy/score.py':'31dc359e9392627590831679d3b958e5d1407ba4b353311b52a1d8633fdd2647'}
WRITTEN=('log_old','log_new','motion','distance','leap','old_root','new_root',
         'required','marked_old','marked_new','n_common','register')
PRE=('log_age','log_elapsed','carried','top','grip','cluster','recent_attacks')
RECENT=('previous_renew','previous_hold')
METER=('downbeat','pulse')
CLASSES=('renew','hold','release')
START=-150000

def us(x):return round(x*1e6)
def digest(path):return sha256(path.read_bytes()).hexdigest()
def read():
    assert __debug__ and sys.dont_write_bytecode
    for path,h in PINS.items():assert digest(ROOT/path)==h,path
    sys.path.insert(0,str(ROOT/'player'))
    import corpus
    music={w:corpus.prepare(seq,corpus.SIG[w]) for w,seq in corpus.scores(ROOT/'local/work/acord.zip').items()}
    cells=defaultdict(dict)
    with (ROOT/'local/rhythm/micro-05/performance/cells.jsonl').open() as f:
        for r in map(json.loads,f):
            w=r['work']
            assert r['split']=={1:'train',2:'train',3:'train',4:'dev',5:'test'}[w]
            e=music[w][r['position']]
            assert (e['id'],e['d'],e['b'],e['m'],e['multi'])==(r['score_id'],r['written'],r['bass'],r['bar'],r['multi'])
            assert json.loads(json.dumps(e['figs']))==r['figures']
            tag=w,r['player'],r['take']
            assert r['position'] not in cells[tag]
            cells[tag][r['position']]=r
    intervals=unique=0
    parts=[]
    for take in json.loads((ROOT/'local/work/aligned.json').read_bytes()):
        w=take['piece']
        tag=w,take['player'],take['take']
        seq=music[w]
        group=take['groups']
        assert [g['id'] for g in group]==[x['id']for x in seq]
        raw=sorted({tuple(x)for g in group for x in g['notes']},key=lambda x:(x[1],x[0]))
        unique+=len(raw)
        anchors=set()
        for i,r in cells[tag].items():
            intervals+=1
            a,b=r['anchors']
            assert raw[a][:2]==(r['bass'],r['on']) and raw[b][:2]==(r['bass']+r['bass_motion'],r['end'])
            assert group[i]['t']==r['on'] and group[i+1]['t']==r['end']
            assert seq[i]['on']+seq[i]['d']==seq[i+1]['on']
            anchors.update((a,b))
        notes=[(p,us(t),us(t+d)) for j,(p,t,d) in enumerate(raw) if j not in anchors]
        parts.append((tag,seq,cells[tag],notes))
    assert len(parts)==len(cells)==175 and unique==66967 and intervals==16122
    return parts

def phase(r):
    n,d=map(int,r['meter'].split('/'))
    z=r['quarter_offset']*d/4
    assert (z==0)==r['downbeat'] and (z%1==0)==r['pulse']
    return (int(z==0),int(z%1==0)),(int((z+1)%n==0),int(z%1==0))

def visible(notes,threshold,limit):
    """Erase everything following the decision time before computing predictors."""
    kept=[(p,t-limit,e>limit) for p,t,e in notes if t<=limit and p>=threshold]
    live=defaultdict(list)
    for p,t,active in kept:
        if active:live[p].append(t)
    return kept,live

def state(key,age,elapsed,live,kept):
    return [log2(age/1e6),log2(elapsed/1e6),int(age>elapsed),int(key==max(live)),
            len(live),int(any(k!=key and abs(t+age)<=32000 for k,t,_ in kept)),
            sum(-350000<t<=0 for _,t,_ in kept)]

def recent(history):
    n=len(history)
    return [(sum(r[j] for r in history)+2/3)/(n+2) for j in (0,1)]

def outcome(attacks,end):
    if attacks:return 0
    return 1 if end>=90000 else 2

def extract(parts,horizon):
    rows=[]
    totals=Counter()
    for tag,seq,cells,notes in parts:
        times=[n[1] for n in notes]
        history=deque(maxlen=8)
        pending=deque()
        w,player,take=tag
        for i,r in sorted(cells.items()):
            h=cells.get(i+1)
            old,new=seq[i],seq[i+1]
            if not h:
                totals['terminal' if i+2==len(seq) else 'missing_interval']+=1
                continue
            assert r['anchors'][1]==h['anchors'][0] and r['end']==h['on']
            if not r['bass_motion']:
                totals['repeated_bass']+=1
                continue
            if r['multi'] or h['multi']:
                totals['split']+=1
                continue
            t=us(h['on'])
            landmark=t+START
            elapsed=landmark-us(r['on'])
            if elapsed<50000:
                totals['short_pre']+=1
                continue
            while pending and pending[0][0]<=landmark:
                history.append(pending.popleft()[1])
            a,b=old['parts'][0],new['parts'][0]
            common=({old['b']%12}|set(a['tones']))&({new['b']%12}|set(b['tones']))
            if not common:
                totals['no_common']+=1
                continue
            high=max(48,old['b']+3,new['b']+3)
            index=bisect_right(times,landmark)
            # Earlier notes are kept for cluster timing and holds born before the old bass.
            kept,live=visible(notes[:index],high,landmark)
            candidates=[]
            for key,ticks in sorted(live.items()):
                if key%12 not in common:continue
                if len(ticks)!=1 or ticks[0]>-20000:
                    totals['ambiguous_or_new_key']+=1
                    continue
                age=-ticks[0]
                x=[log2(old['d']),log2(new['d']),r['bass_motion'],abs(r['bass_motion']),
                   int(abs(r['bass_motion'])>2),int(key%12==old['b']%12),int(key%12==new['b']%12),
                   int(key%12 in b['required']),int(r['marked']),int(h['marked']),len(common),key]
                x+=state(key,age,elapsed,live,kept)+recent(history)
                real,wrong=phase(h)
                assert len(x)==len(WRITTEN+PRE+RECENT)
                end,=[e-t for k,z,e in notes[:index] if k==key and z==landmark-age and e>landmark]
                attacks=[z-t for k,z,e in notes[index:bisect_right(times,t+horizon)] if k==key]
                y=outcome(attacks,end)
                candidates.append(dict(tag=tag,site=i+1,x=x,real=real,wrong=wrong,y=y,manual=r['source']!='auto',
                    phases=(r['written'],h['written']),history=len(history),
                    early=bool(attacks and attacks[0]<0),tight=bool(attacks and attacks[0]-end<8000),
                    multiple=len(attacks)>1,offset=attacks[0]/1000 if attacks else None))
            if not candidates:
                totals['no_sounded_common']+=1
                continue
            # Recent empirical profiles use the completed window, irrespective of later censoring.
            # Every value contributing to them is in the past by the time it is admitted.
            pending.append((t+horizon,[sum(s['y']==j for s in candidates)/len(candidates) for j in (0,1)]))
            if us(h['end'])-t<horizon+40000:
                totals['censored']+=1
                totals['censored_keys']+=len(candidates)
                continue
            totals['eligible']+=1
            rows+=candidates
    exclude=('ambiguous_or_new_key','censored_keys')
    assert sum(v for k,v in totals.items() if k not in exclude)==16122
    return rows,dict(totals)

if __name__=='__main__':
    parts=read()
    rows,total=extract(parts,160000)
    print(total)
    print(Counter((r['tag'][0],r['y'])for r in rows))
