"""Use only performed strokes and the two subsequent ordinary continuations."""
import json,sys,os
from pathlib import Path
D=Path(__file__).resolve().parent
L=D.parents[2]/'local/round053/voices'
sys.path.insert(0,str(D.parents[1]/'round042'))
from auditions import stream,read,save
def run(player):
    sys.path.insert(0,str(player))
    sys.argv[1]=str(player)
    os.chdir(player)
    checkpoint=read(player/'r053/manifest.json')['sha256']
    folder=L/('takes-'+player.name)
    folder.mkdir(exist_ok=True,parents=True)
    bank=dict(checkpoint=checkpoint,takes={})
    report=dict(checkpoint=checkpoint,cases={},memoryPairs=[])
    first,second=read(D.parents[1]/'round051/transfer/panel.json')[53]['jobs']
    for seed,cue in [(517916,7),(517949,6)]:
        ids=[]
        for arm in ['plain','rise']:
            name='return-'+str(seed)+'-'+arm
            ids.append(name)
            a=dict(first,seed=seed,continuation=dict(keep=12))
            if arm=='rise':a.update(stroke=dict(mode='rise',event=cue))
            seq=[a,dict(second,continuation={})]
            row,parts=stream(seq,name,folder)
            save(folder/(name+'-hands.json'),[part['round024']['join29']['after'] for part in parts])
            memory=row['memory']
            if arm=='rise':
                assert parts[0]['strokes24']['applied'] and memory['event']==4 and memory['status']=='accepted'
                assert memory['reference']==prior['reference']
            else:prior=memory
            bank['takes'][name]={k:row.pop(k) for k in ('config','take','requests','parts')}
            row.pop('upper')
            report['cases'][name]=row
        report['memoryPairs'].append(dict(ids=ids,cue=cue,event=16,lag=12,instrument='harpsichord',name='answer-'+str(seed)))
    save(folder/'source.json',bank)
    save(D/'takes.json',report)
if __name__=='__main__':run(Path(sys.argv[1]).resolve())
