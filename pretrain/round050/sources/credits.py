"""Select independently labelled upper keyboard parts. No behavioral outcomes used."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from catalog import D,L,PRE,write,json,strip,EXTRA,survey
PICKS={
 '5368380':('C','buxtehude','buxwv159','organ',1),
 '5377550':('C','pachelbel','p43','keyboard',1),
 '5601664':('C','lully','scaramouches','reduction',1),
 '5637839':('C','marais','chacone','accompaniment',2),
 '5078068':('C','handel','terpsichore','accompaniment',7),
 '4820047':('P','bach','bwv582','organ',1),
 '6283456':('P','lully','lwv73','reduction',5),
 '4555661':('S','bach','bwv1031','accompaniment',2),
 '897801':('S','bach','bwv1035','proxy',1),
 **{k:('G','bach','bwv'+n,'proxy',1) for k,n in [('130215','817'),('130367','806'),('130380','807'),('130627','829'),('762891','815')]},
 '160431':('G','arnold','giga','sensitivity',1)}
def run():
    found=json.loads((L/'found.json').read_bytes())
    meta=json.loads((L/'index50.json').read_bytes())['source']
    prior=json.loads((PRE/'round025/dances/sources.json').read_bytes())['credits']
    prior.update(json.loads((PRE/'round033/bass/sources.json').read_bytes())['candidates'])
    works={}
    for k,(label,composer,work,role,part) in PICKS.items():
        d=found['candidates'][k]
        if k in prior:assert d['sha256']==prior[k]['sha256']
        lo,hi={'897801':(213,270),'762891':(287,407),'4820047':(0,169)}.get(k,(0,d['count']))
        if k=='160431':assert 'arnold' in strip(meta[k]['composer_name'])
        works[k]=dict(label=label,composer=composer,work=work,role=role,part=part,
            instrument=d['parts'][part-1],meter='3/4' if label in 'CP' else '6/8',
            bounds=[lo,hi],**{f:d[f] for f in ('sha256','mxl','url','license')})
    write(D/'sources.json',dict(survey=found['counts'],works=works))
if __name__=='__main__':run()
