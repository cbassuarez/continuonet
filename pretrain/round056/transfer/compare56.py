"""Keep grid versus fit separate from 3/4 versus 6/8."""
from pathlib import Path
from collections import Counter
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import measure56 as m
D=m.D
read=lambda p:json.loads(p.read_bytes())
def effects(a,b):
    rows={}
    for u,v in zip(a['rows'],b['rows'],strict=True):
        assert m.labelcase(u)==m.labelcase(v)
        r=m.difference(u,v)
        if r.get('states'):
            rows[m.labelcase(v)]=r
            continue
        if r['lower']:
            def subset(x,*keys):
                return sorted(tuple(n[k] for k in keys) for n in x['hands'] if n['track']!=2)
            r.update(lower_pitches=subset(u,'pitch')!=subset(v,'pitch'),
                    lower_attack=subset(u,'tick','pitch','track')!=subset(v,'tick','pitch','track'),
                    lower_lift=subset(u,'end','pitch','track')!=subset(v,'end','pitch','track'))
        r.update(arm=v['mode'],meter=v['sig'],identical_request=u['input']==v['input'])
        rows[m.labelcase(v)]=r
    return dict(rows=rows,totals={arm:m.deltas([r for r in rows.values() if r.get('arm')==arm])
                for arm in ('whole','lead','return_')})
def overlap(r,slot):
    s=r['slots'][slot]
    a,b=round(s['t']*960),round((s['t']+s['d'])*960)
    wanted={(0,s['b'])}|{(2,m) for m in s['voicing']}
    tick=sorted({a,b}|{h[k] for h in r['hands'] for k in ('tick','end') if a<h[k]<b})
    result=[]
    for x,y in zip(tick,tick[1:]):
        down={(h['track'],h['pitch']) for h in r['hands'] if h['tick']<=x<h['end']}
        if wanted<=down:
            if result and result[-1][1]==x:result[-1][1]=y
            else:result.append([x,y])
    return [[x,y,round(m.ms(r,y)-m.ms(r,x),3)] for x,y in result]
def main():
    m.locked()
    def readrole(role):
        ref=read(D.parent/(role+'.json'))
        result=m.load(ref['source'])
        assert result['archive']==ref['after_sha256']
        return result
    old=m.load(m.OLD)
    grid=readrole('grid')
    new=readrole('candidate')
    out=dict(script=m.digest(D/'compare56.py'),base=old['archive'],grid=grid['archive'],fit=new['archive'],
             base_grid=effects(old,grid),base_fit=effects(old,new),grid_fit=effects(grid,new),weak={})
    for k,r in out['base_fit']['rows'].items():
        for s,which,*_ in r.get('weakened',()):
            out['weak'][k]=dict(slot=s,side=which)
            for tag,p in [('base',old),('grid',grid),('fit',new)]:
                row=next(r for r in p['rows'] if m.labelcase(r)==k)
                out['weak'][k][tag]=dict(with_crossing=next(c['ms'] for c in m.joins(row) if c['slot']==s)[which],
                                          all=overlap(row,s+which))
    print(out['weak'])
    for name in ('base_grid','base_fit','grid_fit'):print(name,out[name]['totals'])
    (D/'effects.json').write_text(json.dumps(out,separators=(',',':'))+'\n')
if __name__=='__main__':main()
