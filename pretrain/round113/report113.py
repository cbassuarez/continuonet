"""Recount physical opportunities. Keep preselected requests apart from ordinary prevalence."""
from pathlib import Path
import sys
from collections import defaultdict
sys.path.insert(0,str(Path(__file__).resolve().parent))
from capture113 import *
from panel104 import save
def counts(c,r):
    def roots(text):
        return [q.split('*')[0].split(':')[0]for q in text.split()if q!='|']
    low=roots(c['text'])*c['passes']+roots(c.get('finish',''))
    pairs=[q for q in r['pairs']if q['heard']]
    lines=r['lines']
    # Extra checks after the first listening pass. A note can be held
    # through a pause in motion. The long interval need not mean silence.
    slow={z['j']for z in lines if any(y[0]-x[0]>750 for x,y in zip(z['notes'],z['notes'][1:]))}
    same=[q['j']for q in pairs if q['same']and low[q['j']]!=low[q['j']+1]]
    marked={int(i)for i in r['marks']}
    assert not marked & {k for h in r['cadences']for k in (h['i']-1,h['i'])}
    assert all(a['first']<=a['event']<a['stop'] and 0<=a['p']<=1 and len(a['input'])<=4 for a in r['marks'].values())
    return Counter(dict(readings=1,marked=bool(marked),markedSlots=len(marked),
       divisions=len(lines),issued=sum(x['issued'] for x in lines),stepIn=sum(x['stepIn']for x in lines),
       pair=bool(pairs),joined=len(pairs),triple=r['span']>=3,rankKept=sum(x['same']for x in pairs),
       changedBassAndSameRank=len(same),cross=bool(same),threeInRank=run_length(same)>=2,
       noLongWait=any(not {j,j+1}&slow for j in same),pauseInside=any({j,j+1}&slow for j in same),
       bassTurns=len(r['bass']),cadences=len(r['cadences'])))
def compare(a,b):
    def identity(row):
        return [(x['kind'],x['i'],x['level'],x['bass'],x['pcs'])for x in row['cadences']]
    assert a['tones']==b['tones'] and identity(a)==identity(b)
    return Counter(dict(changed=a['sha']!=b['sha'],changedGrips=a['grips']!=b['grips'],
        alteredClock=a['tempo']!=b['tempo'],alteredBassCount=len(a['bass'])!=len(b['bass']),
        lost=a['span']>1 and b['span']<=1,gained=a['span']<=1 and b['span']>1,
        arrivalsChanged=sum(x['attacks']!=y['attacks']for x,y in zip(a['cadences'],b['cadences'],strict=True))))
def report(tag,v='113'):
    jobs=list(cases(tag))
    panels=dict(base=load('111',tag),full=load(v,tag))
    if tag!='levels':panels['cold']=load('113',tag,'cold')
    bins=defaultdict(lambda:defaultdict(Counter))
    def groups(k,c):
        yield 'all'
        yield 'form/'+k[0]
        yield 'instrument/'+c['instrument']
        yield 'mode/'+k[2]
        yield 'amount/'+str(c['florid'])
    for i,(k,c)in enumerate(jobs):
        a=panels['base'][i];b=panels['full'][i]
        results={method:counts(c,rows[i])for method,rows in panels.items()}
        if not offered(c)or c['florid']<.5:assert a==b
        results['change']=compare(a,b)
        if 'cold'in panels:results['effect']=compare(panels['cold'][i],b)
        for key in groups(k,c):
            for name,score in results.items():bins[key][name].update(score)
    if tag in ('new','conditioned'):assert bins['all']['full']['pair']>bins['all']['base']['pair']
    return dict(requests=pan.fp(jobs),responses={k:pan.fp(rows)for k,rows in panels.items()},bins=bins)
def all_reports(v='113'):
    result=dict(archive=json.loads((D.parent/('round'+v)/'candidate.json').read_bytes())['after_sha256'])
    for tag in ('selected','new','conditioned','levels'):
        result[tag]=report(tag,v)
        print(v,tag,[(k,q['pair'],q['cross'],q['triple'],q['threeInRank'],q['noLongWait'])
            for k,q in result[tag]['bins']['all'].items()if 'pair'in q],flush=True)
    return result
if __name__=='__main__':save(D/'report.json',all_reports())
