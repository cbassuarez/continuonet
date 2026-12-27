"""Post-hoc necessary screens on a played compact grip. Keep the current assignments."""
from pathlib import Path
import sys,json
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from entry import read
from read54 import HERE,OUT,PLAYER,panel,fixed33,check42


def rows(job,p,route,prior):
    from r033 import music33
    from r033.pulse33 import canonical
    import keyaudit,substitution15
    from r025.returns.returns25 import activity
    keys=p['rows']
    sig=job[route]['meter']
    compound=sig=='6/8'
    width=1440 if compound else 960
    clock=keyaudit.clock(p['tempo'])
    for k,s in enumerate(p['structure']):
        a,b=round(960*s['t']),round(960*(s['t']+s['d']))
        if (k in p['protected'] or k in p['omit'] or k+2>=len(p['lines']) or p['lines'][k].get('prior')
                or p['lines'][k]['action']!='base' or b-a<width or a%width or s['role'] not in ('_','53','6')):continue
        chord=sorted((v for v in keys if v['track']==2 and a<v['end'] and v['tick']<b),key=lambda r:(r['tick'],r['pitch']))
        if len(chord) not in (2,3) or len({r['pitch'] for r in chord})!=len(chord):continue
        if chord[0]['tick']<a or max(v['end'] for v in chord)>b:continue
        actual=music33.prior(a,width,(v['tick'] for v in keys if v['track']==2),clock)
        def timing(title):
            selection=(sig,canonical(title,sig),'full')
            q=music33.forecast(selection,job[route]['seed'],k,round(960*s['beat']/width),actual)
            second=((0,1/3,.5,2/3) if compound else (0,.25,.5,.75))[q['phase']]
            third=((0,2/3,2/3,5/6) if compound else (0,.5,.75,0))[q['phase']]
            grid=([0,second,third] if q['third'] and third and len(chord)==3 else [0]*(len(chord)-1)+[second])
            return [chord[0]['tick']+round(width*t) if t else r['tick'] for t,r in zip(grid,chord)]
        def valid(shift):
            if shift==[v['tick'] for v in chord]:return 'accepted'
            for v,t in zip(chord,shift):
                if t==v['tick']:continue
                if (t<v['tick'] or t>=a+width or clock(v['end'])-clock(t)<96000000 or v['end']-t<.21*(b-a)):return 'late'
            if clock(min(v['end'] for v in keys if (v in chord or v['track']==0 and v['tick']==a)))-clock(max(shift))<55000*960:return 'overlap'
            proposal=[dict(r,tick=shift[chord.index(r)]) if r in chord else r for r in keys]
            proposal.sort(key=lambda v:v['tick'])
            try:check42.full(prior,dict(rows=proposal,tempo=p['tempo'],cut=p['cut']),p['info'].get('pause_ms',0))
            except (AssertionError,ValueError):return 'physical'
            flag=activity(s['b'],(clock(b)-clock(a))/960000,[(r['pitch'],(clock(t)-clock(a))/960000) for r,t in zip(chord,shift)])
            return 'accepted' if flag==p['observed'][k]['x'][0]+.5 else 'activity'
        x,y=map(timing,job['styles'])
        yield dict(event=k,compact=clock(chord[-1]['tick'])-clock(a)<=60000*960,flip=x!=y,
                   decisions=[valid(x),valid(y)])


def main():
    data=read()
    qs=panel()
    fixed33.init(PLAYER)
    results={}
    for route in ('whole','returning'):
        for meter in ('3/4','6/8'):
            subset=[]
            for i,(job,g) in enumerate(zip(qs,data)):
                if job[route]['meter']!=meter:continue
                p,q=[g[route]['ordinary'][n] for n in job['styles']]
                assert p['rows']==q['rows'] and p['tempo']==q['tempo']
                prior=None if route=='whole' else g['lead']
                subset.extend(dict(r,index=i) for r in rows(job,p,route,prior))
            results[route+' '+meter]=dict(geometry=len(subset),compact=sum(r['compact'] for r in subset),
              flips=sum(r['flip'] for r in subset),compact_flips=sum(r['flip'] and r['compact'] for r in subset),
              passed=sum(r['flip'] and r['decisions']==['accepted']*2 for r in subset),
              compact_passed=sum(r['flip'] and r['compact'] and r['decisions']==['accepted']*2 for r in subset),
              per_arm=Counter(k for r in subset if r['flip'] for k in r['decisions']))
    print(results)
    (HERE/'compact.json').write_text(json.dumps(results,indent=1)+'\n')


if __name__=='__main__':main()
