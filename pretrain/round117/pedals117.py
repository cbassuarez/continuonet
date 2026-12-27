"""Static unfigured grips and controls under the existing physical verifier."""
from pathlib import Path
import sys,json
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent/'round104'))
from panel104 import run,verify,continued,adapter,reading,save

# The 1693 report is the old figured reduction, not an attribution of this bass to the original print.
report=dict(text="D3*4 | D3*4 | D3*4 | D3*4 | D3*4 | C3*2 Bb2:5-6*2 | A2:#*2 B2:6*2 | C3*2 G2*1 A2:#*1 | Bb2*4 | Bb2*2 A2:#*2 | G2*2 A2:4-#*2 | D3*4",key="Dm",meter="4/4",passes=1,instrument="harpsichord",bpm=58,timing="micro",closing="italian",style="air",school="diruta",florid=.5,seed=71111)
def jobs():
    yield 'reported',5,report
    yield 'pipe',5,dict(report,instrument='organ')
    # Separate exercises with a literal common grip available at the outset.
    for i,(key,root,tail)in enumerate([
        ('C','C3','F3 D3 G2 C3'),('Dm','D3','G2 Bb2 A2:# D3'),
        ('G','G2','C3 A2 D3 G2'),('Am','A2','D3 F3 E3:# A2'),
        ('F','F2','Bb2 G2 C3 F2'),('Em','E3','A2 C3 B2:# E3')]):
        def score(d,t,n,style):
            unit=' '.join([root+'*'+str(d)]*(4//d))
            opening=' | '.join([unit]*(n*d//4))
            return dict(text=opening+' | '+' '.join(tail.split()),key=key,meter='4/4',passes=1,
                bpm=t,seed=872044+i*19,style=style,school='continuo',florid=.5,timing='auto',
                instrument='harpsichord',closing='key')
        slow=score(4,61+i*3,5,'air')
        for j,amount in enumerate((0,.5,1.)):
            yield f'long-{i}-{j}',5,dict(slow,florid=amount)
        yield f'open-{i}',5,continued(dict(slow,seed=slow['seed']+7))
        yield f'medium-{i}',6,score(2,88,6,'air')
        yield f'quick-{i}',4,score(1,144,4,'marche')
        yield f'organ-{i}',5,dict(slow,instrument='organ')
        yield f'active-{i}',5,dict(slow,florid=1.,seed=slow['seed']+4,school='couperin')
    for j in range(5):
        for tag,text in [('figures','D3:5*4 | D3:6*4 | D3:5*4 | D3:6*4 | D3:5*4 | G2*2 A2:#*2 | D3*4'),
                         ('tie','D3*4 | G2:4-3*4 | C3*4 | A2:4-#*4 | D3*4')]:
            yield tag+'-'+str(j),5,dict(report,seed=73214+j,text=text)

limits={int(k):v for k,v in json.loads((D.parent/'round116/decay.json').read_bytes())['keys'].items()}
def coverage(spans,end):
    t=0.;empty=gap=0.
    for a,b in sorted([*spans,(end,end)]):
        if a>t:
            empty+=a-t;gap=max(gap,a-t)
        t=max(t,b)
    return round(empty,5),round(gap,5)

def audit(p,c,count):
    import reader,keyaudit
    proof=verify(p,c)
    ns,tempo,_=keyaudit.decode(reader.verified24(p))
    clock=keyaudit.clock(tempo)
    sec=lambda t:clock(t)/960000000
    tick=lambda t:round(960*t)
    end=tick(p['bass'][count][1]if len(p['bass'])>count else p['length'])
    stop=sec(end)
    upper={(a,m):b for a,b,m,h in ns if h==2}
    audible=sorted((sec(a),sec(min(end,u)),m)for (a,m),u in upper.items()if a<end)
    times=[0.,*(a for a,b,m in audible),stop]
    gaps=max(v-u for u,v in zip(times,times[1:]))
    levels={}
    if c['instrument']!='organ':
        for tag in ('ms','last30','last40'):
            levels[tag]=coverage([(a,min(b,a+limits[m][tag]/1000))for a,b,m in audible],stop)
    marks=[]
    for i,(s,v)in enumerate(zip(p['structure'],p['voicelines'],strict=True)):
        q=v.get('renew117')
        if not q:continue
        assert c['instrument']=='harpsichord' and q['pivots'] and 1<=len(q['keys'])<=2
        cut=tick(s['t'])
        prior=p['structure'][i-1]
        assert s['b']==prior['b']and s['voicing']==prior['voicing']and not s['part']
        assert s['role']==prior['role']and s['role']in ('_','53')
        heard=[(a,m)for (a,m) in upper if cut<=a<tick(s['t']+s['d'])]
        assert sorted(heard)==sorted((new,m) for m,old,off,new in q['keys'])
        for m,old,off,new in q['keys']:
            assert old<cut<=off<new and upper[old,m]==off and upper[new,m]>new
            assert .065<=sec(new)-sec(off)<.135
            assert sec(cut)-sec(old)>=max(2.55,limits[m]['last30']/1000)
            assert all(any(a<cut and k==hold and u>new for (a,k),u in upper.items())for hold in q['pivots'])
        marks.append(dict(i=i,held=len(q['pivots']),renewed=len(q['keys'])))
    ticks=[tick(t)for m,t,d,f in p['bass'][:count]]+[end]
    groups=[sum(a<=x<b for x,m in upper)for a,b in zip(ticks,ticks[1:])]
    return dict(midi=proof['midi'],contacts=proof['contacts'],renewals=marks,
        quiet=levels,gap=round(gaps,5),start=round(stop,5),groups=groups,
        floor=proof['signature'],cadences=[(s['arrival'],s['kind'])for s in p['cadential']['cadences']])

def run_panel(version):
    spec=run.init(version)
    import reader
    rows={}
    for label,n,c in jobs():
        try:p=reader.chains(**c)
        except (ValueError,reader.NoReading)as error:
            rows[label]=dict(failed=type(error).__name__,reason=str(error)[:120])
            print(label,rows[label],flush=True)
            continue
        rows[label]=v=audit(p,c,n)
        if label=='reported' or v['renewals']:print(label,v['gap'],v['groups'],v['quiet']['ms'],flush=True)
    save(D/('panel'+version+'.json'),dict(checkpoint=spec['checkpoint'],cases=rows))
if __name__=='__main__':run_panel(sys.argv[1])
