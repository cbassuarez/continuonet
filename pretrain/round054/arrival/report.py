from pathlib import Path
import sys,json
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from measure import timer,D,LOCAL,digest,read

def stats(rows):
    result=dict(positions=len(rows),checks=Counter(issue for row in rows for issue in row['checks']))
    for k in ('approach','landing'):
        qs=[r[k] for r in rows]
        issues=[r for r in qs if not r['full20']]
        displaced=[v for r in issues for v in r['ranks'] if 'kind' in v]
        result[k]=dict(early=sum(r['full20'] for r in qs),
            early_upper=sum(r['early_upper'] for r in qs),
            complete80=sum(r['exact_ms']>=80 for r in qs),
            contiguous80=sum(r['long_ms']>=80 for r in qs),
            complete150=sum(r['exact_ms']>=150 for r in qs),
            contiguous150=sum(r['long_ms']>=150 for r in qs),
            complete20pct=sum(5*r['exact_ms']>=r['duration'] for r in qs),
            missing=sum(r['exact_ms']==0 for r in qs),
            missed_80_despite_pass=sum(r['full20'] and r['exact_ms']<80 for r in qs),
            missed_early_but80=sum(r['exact_ms']>=80 for r in issues),
            missed_early_but150=sum(r['exact_ms']>=150 for r in issues),
            missed_early_but20pct=sum(5*r['exact_ms']>=r['duration'] for r in issues),
            missing_principals=sum(not v['observed'] for r in qs for v in r['ranks']),
            missing_pc_any_octave=sum(r['octave_ms']==0 for r in qs),
            bass_ended=sum(not r['bass20'] for r in qs),
            ambiguous_contacts=sum(r['ambiguous'] for r in qs),unmatched=sum(r['conflicts'] for r in qs),
            kind=Counter(v['kind'] for v in displaced), degree=Counter(v['degree'] for v in displaced),
            missed_early_missing_keys=len(displaced),
            stable_neighbor=sum(v['kind']=='neighbor' and v['stable'] and v['before']>0 and v['after']>0 for v in displaced),
            bounded_return=sum(v['kind'] in ('neighbor','other-return') and v['stable'] and v['before']>0 and v['after']>0 for v in displaced),
            prolonged_delay=sum(v['first'] is not None and v['first']>=.49*r['duration'] for r in qs for v in r['ranks']))
    return result

def events(r):
    out={}
    for k in ('approach','landing'):
        v=r[k]
        if k=='approach' and v['exact_ms']>=80:continue
        if k=='landing' and v['full20'] and v['exact_ms']>=80:continue
        out[k]={key:v[key] for key in ('duration','probe','bass_last','upper','windows','exact_ms',
            'octave_ms','full20','extra20','ambiguous','fresh','ranks')}
    if not out:return
    return dict(source=r['source'],index=r['index'],slot=r['slot'],family=r['family'],role=r['role'],**out)

def positive(job,r):
    c=job['positions'][0]['landing']
    rows=c['contacts']
    host,aux,last=[x for x in rows if x[5].startswith('diminution-') and x[0]>=c['start']]
    assert host[2]==last[2] and abs(aux[2]-host[2]) in (1,2) and host[1]<=aux[0]<aux[1]<=last[0]
    for m,h in [(k,2) for k in c['grip'] if k!=host[2]]+[(c['b'],0)]:
        assert any(k==m and q==h and a<=host[1] and b>=last[0] for a,b,k,q,*_ in rows)
    clock=timer(job['tempo'])
    ms=lambda x,y:round((clock(y)-clock(x))/960000,3)
    ww=r['landing']['windows']
    assert len(ww)==2
    return dict(index=job['index'],slot=r['slot'],windows=ww,excursion_ms=ms(host[1],last[0]),
                neighbor_ms=ms(aux[0],aux[1]),principals_supported=True)

def main():
    raw=[json.loads(l) for l in (LOCAL/'evidence.jsonl').read_text().splitlines()]
    rows=read(LOCAL/'measures.json')
    ordinary=[r for r in rows if not r['answer']]
    tested=[r for r in raw if r['answer']]
    doc=dict(capture=digest(D/'capture.json'),measure=digest(D/'measure.py'),script=digest(Path(__file__)),
             requests=len(raw),refused=[r for r in raw if 'refusal' in r],
             missing_finger=sum(r.get('missing',0) for r in raw),unresolved=sum(r.get('unresolved',0) for r in raw),
             groups={},controls=[])
    for src in ('fresh','prior'):
        group=[r for r in ordinary if r['source']==src]
        doc['groups'][src]=stats(group)
        if src=='fresh':
            for family in ('763','sixth','rising'):
                doc['groups'][family]=stats([r for r in group if r['family']==family])
    for job in tested:
        x=next(r for r in rows if r['answer'] and r['index']==job['index'])
        doc['controls'].append(positive(job,x))
    (D/'metrics.json').write_text(json.dumps(doc,indent=1)+'\n')
    (D/'diagnostics.json').write_text(json.dumps([x for r in ordinary if (x:=events(r))],indent=1)+'\n')
if __name__=='__main__':main()
