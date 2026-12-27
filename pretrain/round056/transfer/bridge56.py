"""Supplement: match only returns where source and current incoming hands differ."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import capture56 as c,measure56 as m
D=c.D
role=sys.argv[1]
old=m.load(c.OLD)
path=c.ROOT/'local/round055'/c.OLD
pin=old['archive']
name=c.OLD
if role!='old':
    meta=c.read(D.parent/(role+'.json'))
    name=meta['source']
    path=c.ROOT/'local/round056'/name
    pin=meta['after_sha256']
bank=c.locked()
c.initialize(path,pin)
token=c.OUT/'inherited-hands.json'
def get(data,j,mode):
    return next(r for r in data['rows'] if r['index']==j and r['mode']==mode)
if role=='old':
    changed=set()
    for tag in ('grid','candidate'):
        study=m.load(c.read(D.parent/(tag+'.json'))['source'])
        for r in study['rows']:
            if r['mode']=='return_' and r['state']=='ok' and get(old,r['index'],'return_')['input']!=r['input']:
                changed.add(r['index'])
    held={}
    for j in sorted(changed):
        req=dict(bank[j]['jobs']['lead'],continuation=dict(keep=bank[j]['width']))
        x,t=c.play(req,(j,'lead'),None)
        assert x['hand']==get(old,j,'lead')['hand'] and x['midi']==get(old,j,'lead')['midi']
        held[j]=t
    token.write_bytes(c.encode(held))
else:
    result=[]
    for index,t in c.read(token).items():
        j=int(index)
        req=dict(bank[j]['jobs']['return_'],continuation=dict(after=t))
        source=get(old,j,'return_')
        assert c.fp(req)==source['input']
        try:reading,_=c.play(req,(j,'return_'),t)
        except Exception as e:reading=dict(state='invalid',why=str(e)[:200])
        row=json.loads(c.encode(dict(index=j,mode='return_',input=c.fp(req),**reading)))
        if row.get('hand'):assert row['hand']['before']==t['digest']
        new=get(m.load(name),j,'return_')
        result.append(dict(index=j,hand=t['digest'],state=row['state'],why=row.get('why'),midi=row.get('midi'),
                           against_original=m.difference(source,row),against_own=m.difference(new,row)))
    print(result)
    (D/(name+'-matched.json')).write_text(json.dumps(dict(archive=pin,script=c.digest(D/'bridge56.py'),rows=result),indent=1)+'\n')
