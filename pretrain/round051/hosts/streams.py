"""Exposed R042 ordinary streams and one altered last event as a false-match control."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import probe as p

def altered(cfg):
    parts=cfg['text'].split()
    last=parts[-1]
    assert last[1] in '23'
    parts[-1]=last[0]+('2' if last[1]=='3' else '3')+last[2:]
    return dict(cfg,text=' '.join(parts))

def step(cfg,after):
    cfg=dict(cfg,continuation=dict(cfg['continuation'],after=after))
    r,delivery=p.observe(cfg)
    join=delivery['round024']['join29']
    after=join['after']
    committed=p.measured.checked(after['body'])
    actual=p.measured.remember(delivery)
    assert committed==(r['prior']+actual)[-16:]
    if delivery.get('strokes24'):
        r['stroke']=delivery['strokes24']['status']
    r['actual']=actual
    return r,after

def run():
    source=p.PRE/'round042/cues.json'
    assert p.sha(source)=='5886ab483e4052bdb8acc21a7822996e0de72b4854d297772ba8a88fba3b88bc'
    rows={}
    for label,cfgs in p.read(source).items():
        after=None
        jobs=[]
        for cfg in cfgs[:-1]:
            r,after=step(cfg,after)
            jobs.append(r)
        result=rows[label]=dict(jobs=jobs)
        for name,cfg in [('same',cfgs[-1]),('changed',altered(cfgs[-1]))]:
            try:r,_=step(cfg,after)
            except p.reader.NoReading as err:
                result[name]=dict(error=str(err)[:240])
                continue
            assert r['written'][:3]==jobs[-1]['written'][:3] and (r['written'][:4]==jobs[-1]['written'])==(name=='same')
            result[name]=dict(r,text=cfg['text'])
            print(label,name,[g['j'] for g in r['gates']],[(o['event'],o['lag']) for o in r['offers']],r['native'])
    (p.OUT/'streams.json').write_text(p.dump(rows)+'\n')

if __name__=='__main__':
    p.begin()
    run()
