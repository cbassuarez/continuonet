"""Measure the original R028 cases and both prior browser controls."""
from pathlib import Path
from collections import Counter
import json,sys,os
HERE=Path(__file__).resolve().parent
old=HERE.parent/'round028'
player=Path(sys.argv[1]).resolve()
os.chdir(player)
sys.path.insert(0,str(player))
import reader
from r029 import join29 as j
from r029.contact import contact29 as c
from hashlib import sha256
def load(file):
    return json.loads((old/(file+'.json')).read_bytes())
samples=load('stream/frozen')['items']
for k,s in load('live')['scores'].items():
    a,b=[dict(w['config']) for w in s['winners']]
    for row in (a,b):
        assert not row.pop('silent')
        row.pop('tries')
    samples.append(dict(name='page-'+k,first=a,second=b))
labels=Counter()
allrows=[]
for i,s in enumerate(samples):
    record=dict(name=s['name'],i=i)
    after=None
    for part in ('first','second'):
        cfg=s[part]
        keep=cfg['passes']*len(cfg['text'].replace('|',' ').split()) if part=='first' else None
        try:
            p=reader.chains(**cfg,continuation=dict(after=after,keep=keep))
        except reader.NoReading as error:
            record['failure']=error.args[1]
            labels[part+' refusal']+=1
            break
        hand=p['round024']['join29']
        after=hand['after']
        assert sha256(reader.verified29(p)).hexdigest()==hand['source']
        if part=='second':
            labels[hand['mode']]+=1
        record[part]=dict(sha=hand['source'],grip=p['structure'][0]['voicing'],
                          owed=after['body']['owed'],mode=hand['mode'],pause=hand['pause_ms'],
                          edits=hand['edits'],failure=hand['refusals'])
    allrows.append(record)
    print(i,s['name'],record.get('first',{}).get('owed'),(record['second']['mode'],record['second']['pause']) if 'second' in record else str(record['failure'])[:290],flush=True)
print(labels)
dest=HERE.parents[1]/'local/round029'/(player.name+'-pilot.json')
dest.write_text(json.dumps(dict(rows=allrows,counts=labels),indent=1,default=lambda x:x.item())+'\n')
