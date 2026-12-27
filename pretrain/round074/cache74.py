"""Local, disposable index of the screened two-staff, organ and continuo candidates."""
from pathlib import Path
import sys,hashlib,re,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from survey74 import roster,OUT,src,fetch,digest
KEY=set('0 1 2 3 4 5 6 7 16 19 20'.split())
def lists():
    report=json.loads((D/'survey.json').read_bytes())
    for f,slot in [('provenance','provenance'),('edition','records')]:
        assert digest(OUT/(f+'.json.gz'))==report[slot]
    return roster(),fetch(OUT/'edition.json.gz'),fetch(OUT/'provenance.json.gz')
def eligible(r,doc):
    if 'drop'in doc:return False
    tracks=r['tracks'].split('-')
    keys=set(tracks)<=KEY
    if doc['layout'] in ('pair','manuals and pedal'):
        return keys or (tracks==['46']and bool(r['nos']or r['earlier']or r['dance']))
    if doc['layout']=='two parts':
        return keys or any(re.search(r'(?i)\b(bc|continuo|basso continuo|basse continue|b[. ]+c)\b',p['name']or'')for p in doc['parts'])
    return False
def file(k):
    assert k.isdigit()
    return OUT/'cache'/k
def read(k,doc):
    raw=file(k).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==doc['sha256'],k
    return src.xml_bytes(raw)
def main():
    rows,edition,terms=lists()
    targets={r['mxl'].lstrip('./'):k for k,r in rows.items() if eligible(r,edition[k])and
             r['license']in ('publicdomain','cc-zero') and terms[k]['license']==r['license']}
    (OUT/'cache').mkdir(exist_ok=True)
    print('index',len(targets),flush=True)
    for i,(key,raw)in enumerate(src.members(src.MXL,targets),1):
        assert hashlib.sha256(raw).hexdigest()==edition[key]['sha256']
        f=file(key)
        if not f.exists():f.write_bytes(raw)
        assert f.read_bytes()==raw
        if i%200==0:print('checked',i,flush=True)
    print('complete',i,flush=True)
if __name__=='__main__':main()
