"""One longer statement without the repeat marker over the same written notes."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import probe as p

if __name__=='__main__':
    p.begin()
    for k,cfg in p.requests():
        if not k.startswith('42-') or len(cfg['text'].replace('|','').split())!=8:continue
        q=dict(cfg,passes=1,text=' | '.join((cfg['text'],cfg['text'])))
        try:record,_=p.observe(q)
        except p.reader.NoReading as e:record=dict(error=str(e)[:480])
        (p.OUT/f'fold-{k}.json').write_text(p.dump(dict(record,id='fold-'+k,cfg=q))+'\n')
