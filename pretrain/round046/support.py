"""Recheck both versions of every changed panel reading against actual keyboard intervals."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import sys,json
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D.parent),str(D/'transfer')]
from round046.panel import init,load,jobs,L,sha
from report46 import prior_and_marks,audit
import read46

def capture(item):
    group,i,cfg,expected=item
    # All affected inputs have one structural position per written bass attack.
    # Count durations in the text separately from the optional tonic.
    n=len([t for t in cfg['text'].split() if t!='|'])*cfg['passes']+int(bool(cfg.get('finish')))
    row=json.loads(read46.encode(read46.read(cfg,dict(positions=n))))
    assert row['midi']==expected['midi']
    bounds=[(round(960*t['t']),round(960*(t['t']+t['d'])),t['b']) for t in row['structure']]
    slots=row['recognized']
    assert len(slots)==cfg['passes']
    claims=prior_and_marks(row,dict(bounds=bounds,approaches=slots))
    assert len(claims['marks'])==len(expected['marks'])
    design=dict(root=bounds[slots[0]+1][2]%12,approaches=slots)
    job=dict(degree='V' if ('85#3' in cfg['text'] or '85n3' in cfg['text']) else 'v')
    tests=[audit.join(job,design,row,j) for j in slots]
    def active(t):return sorted(r['pitch'] for r in row['rows'] if r['track']==2 and r['tick']<=t<r['end'])
    for r in tests:
        tick=r['join']
        r['before']=active(tick-1)
        r['downbeat']=active(tick)
        r['probe']=active(tick+(r['stop']-tick)//5)
    return dict(group=group,index=i,sha=row['midi'],joins=tests,kept=len(claims['binds']),
        wrong=claims['unkept'],orphan=claims['bind_link_errors'],marked=claims['marks'],
        lower=[r for r in row['rows'] if r['track']!=2],tempo=row['tempo'])

def read(player,changes,which):
    configs={(g,i):c for g,i,c in jobs()}
    todo=[]
    for r in changes:
        g,i=r['group'],r['index']
        todo.append((g,i,configs[g,i],r[which]))
    folder=L/'contacts'
    folder.mkdir(exist_ok=True)
    def name(row):return folder/(row[3]['midi']+'.json')
    with ProcessPoolExecutor(max_workers=2,initializer=init,initargs=(player,)) as pool:
        rows=list(pool.map(capture,todo))
    # The independent witness represents rank marks as tuples. Compare in the stored JSON format.
    rows=json.loads(json.dumps(rows))
    for job,r in zip(todo,rows,strict=True):
        if name(job).is_file():assert load(name(job))==r
        else:name(job).write_text(json.dumps(r)+'\n')
    assert all((r['group'],r['index'],r['sha'])==(g,i,p['midi']) for (g,i,c,p),r in zip(todo,rows,strict=True))
    return rows

def summary(rows):
    checks=[j for r in rows for j in r['joins']]
    return dict(n=len(rows),due=len(checks),complete=sum(j['ok'] for j in checks),held=sum(bool(j['held']) for j in checks),
                ms80=sum(j['ms80'] for j in checks),zero=sum(min(j['overlap'])==0 for j in checks),
                wrong=sum(len(r['wrong']) for r in rows),kept=sum(r['kept'] for r in rows),
                marked=sum(len(r['marked']) for r in rows),orphan=sum(len(r['orphan']) for r in rows))
def main(player):
    old=L.parent/'round045/player-6dd3c984d187'
    results=D/'results.json'
    changes=load(results)['changed']
    a,b=read(old,changes,'prior'),read(player,changes,'after')
    print(summary(a),summary(b),flush=True)
    report=dict(source=sha(results.read_bytes()),before=summary(a),after=summary(b),details=[])
    for x,y in zip(a,b,strict=True):
        assert x['group']==y['group'] and x['index']==y['index']
        assert all(j in y['marked'] for j in x['marked'])
        def delta(k):
            u,v=x.pop(k),y.pop(k)
            return [r for r in u if r not in v],[r for r in v if r not in u]
        report['details'].append(dict(lower=delta('lower'),tempo=delta('tempo'),before=x,after=y))
    (D/'support.json').write_text(json.dumps(report,indent=1)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]).resolve())
