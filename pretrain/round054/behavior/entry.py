"""Post-panel diagnosis of the same return with or without one shared hand."""
from pathlib import Path
from collections import Counter
from unittest.mock import patch
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from read54 import OUT,HERE,PLAYER,ZIP,LOCK,fixed33,trial,digest,fp,panel
SOURCE='f88b28f770fce900533791b54cf59a8c2b0c5401804f53c53d508c00b29314be'


def read():
    b=(OUT/'r053.json').read_bytes()
    assert digest(b)==SOURCE
    doc=json.loads(b)
    assert doc['lock']==LOCK and doc['archive']==ZIP and doc['source']==digest((HERE/'read54.py').read_bytes())
    return doc['rows']


def probe(job,after=None):
    from r033 import music33
    from r025 import bar25
    calls=[]
    original=music33.lead
    def observe(p,i,bass,quiet):
        if i:return original(p,i,bass,quiet)
        e=p.env
        row=p.log[-1]
        state=dict(quiet=bool(quiet),free=bool(bar25.free(p,i)),forced=i in p.forced,omitted=i in p.omit,
            enter=sorted(e.enter[i]),leave=sorted(e.leave[i]),carry=sorted(e.carry[i]),next=sorted(e.carry[i+1]),
            cad_start=i in p.kb.cad.starts,cad_end=i in p.kb.cad.land,
            prior=bool(row.get('prior')),action=row['action'],beats=e.sl[i].d,role=e.sl[i].role)
        result=original(p,i,bass,quiet)
        calls.append(dict(state,offered=result is not None,marked='pulse33' in row))
        return result
    cfg=dict(job['returning'],style=job['styles'][0],upper='dance')
    with patch.object(music33,'lead',observe):
        row,_=trial(cfg,job['width'],'returning' if after else 'empty',after)
    return row,calls


def main():
    prompts=panel()
    saved=read()
    fixed33.init(PLAYER)
    data=[]
    for i,(job,r) in enumerate(zip(prompts,saved,strict=True)):
        a,past=trial(job['lead'],job['width'],'lead')
        assert fp(r['lead'])==fp(a)
        b,actual=probe(job,past)
        assert fp(r['returning']['dance'][job['styles'][0]])==fp(b)
        c,empty=probe(job)
        def summarize(record,attempts):
            return dict(status=record['status'],midi=record.get('midi'),first=record.get('lines',[{}])[0].get('pulse33'),
                  attempts=attempts,judge=record.get('judge'),opened=record.get('check',{}).get('opened'))
        data.append(dict(index=i,owed=a['info']['owed'],incoming=summarize(b,actual),without=summarize(c,empty)))
        if (i+1)%8==0:print(i+1,flush=True)
    doc={}
    for k in ('incoming','without'):
        rs=[r[k] for r in data]
        last=[r['attempts'][-1] for r in rs if r['attempts']]
        doc[k]=dict(calls=len(rs),status=Counter(r['status'] for r in rs),first_pulse=sum(bool(r['first']) for r in rs),
                opened=sum(len(r['opened'] or []) for r in rs),final_observed=len(last),
                final=Counter(key for r in last for key,val in r.items() if val and key not in ('role','beats','action')))
    print(doc)
    (OUT/'entry.json').write_text(json.dumps(data,indent=1)+'\n')
    (HERE/'entry.json').write_text(json.dumps(dict(summary=doc,source=SOURCE,
          rows=[dict(index=d['index'],owed=d['owed'],last={key:(d[key]['attempts'] or [None])[-1]
                     for key in ('incoming','without')}) for d in data]),indent=1)+'\n')


if __name__=='__main__':main()
