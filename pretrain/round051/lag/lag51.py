"""Counterfactual R027 recurrent terms. No fit or model edits, no raw performance output."""
from collections import Counter,defaultdict
from hashlib import sha256
from math import exp,fsum,log,log1p
from pathlib import Path
from statistics import fmean
import sys,json
D=Path(__file__).resolve().parent
ROOT=D.parents[2]
P=ROOT/'pretrain/round042/power'
assert sha256((P/'rows.py').read_bytes()).hexdigest()=='6f330db969efad6199d26f6f3cae7859e7590dcb002041c3f3fa3a083b893a6b'
sys.path.insert(0,str(P))
import rows as prev
LAGS=range(4,17)
CURRENT=ROOT/'local/round050/player-6e58f7de94af'
MODELS=['full','muted','recent4','older_muted','all_muted','summary']
def grouped(data,key):
    groups=defaultdict(list)
    for r in data:groups[key(r)].append(r)
    return groups

def observations():
    """Cross-check all measured endpoints against the source's complete written clock."""
    import pair_scan as scan
    from placement_performance import signatures
    archive=ROOT/'local/work/acord.zip'
    dr=scan.scores(archive)
    bars=scan.bar_map(archive)
    times,_=signatures()
    docs={}
    for w,source in dr.items():
        local=docs[w]={}
        for i,e in enumerate(source[:-1]):
            bar,beat,t=scan.metric(bars[w],e['on'])
            n,d=times[w,bar]
            # At most one single-figure observation until the next bass attack.
            if e['multi'] or e['on']+e['d']!=source[i+1]['on']:continue
            local[i]=[e['b'],e['d'],f'{n}/{d}',beat,json.loads(json.dumps(e['figs']))]
    cells=defaultdict(dict)
    with (ROOT/'local/rhythm/micro-05/performance/cells.jsonl').open() as f:
        for r in map(json.loads,f):
            if r['multi']:continue
            w,i=r['work'],r['position']
            assert docs[w][i]==[r[k] for k in ('bass','written','meter','quarter_offset','figures')]
            cells[w,r['player'],r['take']][i]=(r['anchors'],r['source']!='auto')
    return docs,cells

def matching(seq,i,d):
    """Length of matching trailing score ending at two endpoints exactly d apart."""
    n=0
    while n<d and i-n-d in seq and i-n in seq and seq[i-n]==seq[i-n-d]:n+=1
    return n

def count_scores(seq,d):
    rows=[i for i in seq if all(j in seq for j in range(i-d,i+1)) and seq[i][1] in (.5,1,2)]
    matches=[matching(seq,i,d) for i in rows]
    return dict(single=len(rows),endpoint=sum(m>0 for m in matches),prefix=sum(m>=2 for m in matches),
                two_blocks=sum(m==d for m in matches))

def extract():
    net,stream=prev.install()
    for name in ('state.bin','track26.py','memory27.py'):
        assert (CURRENT/'r027'/name).read_bytes()==(prev.PLAYER/'r027'/name).read_bytes()
    history,targets=stream.streams()
    assert len(history)==175 and Counter(t['split'] for t in targets)=={'train':5712,'dev':957,'test':1917}
    docs,cells=observations()
    target=prev.read('pretrain/round026/sequence/results.json')['summary']['summary']
    pinned=prev.read('pretrain/round042/power/results.json')
    assert prev.sha((P/'results.json').read_bytes())=='02c2c0f80c03abe9500135863468dba7b4cce27e2f581a88279bbf0a3ef52bd0'
    prior=(ROOT/'local/round042/power/rows.json').read_bytes()
    assert prev.sha(prior)==pinned['rows_sha256'] and pinned['extractor']==prev.sha((P/'rows.py').read_bytes())
    ref={(r['work'],r['player'],r['take'],r['i']):r for r in json.loads(prior)['rows']}
    staged=defaultdict(list)
    for row in targets:
        tag,i,w=row['tag'],row['i'],row['work']
        seq=docs[w]
        local=cells[tag]
        h=history[tag]
        assert h.keys()==local.keys()
        assert row['y']==h[i][0]+.5 and row['work']==tag[0]
        length=0
        while length<16 and i-length-1 in h:length+=1
        assert length>=4
        xs=[h[j] for j in range(i-length,i)]
        assert row['recent']==[x[0]+.5 for x in xs[-4:]]
        common=None
        if w>=4:
            r=ref.pop((*tag,i))
            assert r['y']==row['y']
            intercept=fsum(a*b for a,b in zip(row['x'],target,strict=True))
            def predict(mode,lag=8):
                return 1/(1+exp(-(intercept+net.score(xs,lag,mode))))
            common=dict(full=predict('full'),recent4=predict('recent'),older_muted=predict('prior-muted'),
                        all_muted=predict('timing'),summary=1/(1+exp(-intercept)))
            assert common['full']==r['prob']['cap16'] and common['summary']==r['prob']['summary']
            assert common['recent4']==r['prob']['recent4']
            assert common['full']==predict('full',4)==predict('full',7)==predict('full',16)
        manual=local[i][1]
        for d in range(1,length+1):
            if local[i-d][0][1]!=local[i-d+1][0][0]:break
            manual=manual and local[i-d][1]
            if d<4:continue
            span=matching(seq,i,d)
            supported=seq[i][1] in (.5,1.,2.)
            # Extra matched prefix observations can precede the selected 16-item history.
            # Require a shared anchor chain across the additional prefix as well.
            paired=0
            if span:
                paired=1
                while paired<span and i-d-paired in h and local[i-d-paired][0][1]==local[i-d-paired+1][0][0]:
                    paired+=1
            record=dict(player=tag[1],take=tag[2],i=i,depth=length,y=row['y'],flag=xs[-d][0]+.5,manual=manual,
                        supported=supported,equal=bool(span),prefix=paired>=2,two_blocks=paired==d)
            if w>=4:
                prob=record['p']=dict(common,muted=predict('cue-muted',d))
                if d in (8,16):assert prob['muted']==r['lags'][str(d)]['cap16_muted']
            staged[w,d].append(record)
    assert not ref
    return docs,staged

def support(group):
    blocks=grouped(group,lambda r:(r['player'],r['i']))
    return dict(n=len(group),sites=len({r['i'] for r in group}),players=len({r['player'] for r in group}),
          takes=len({(r['player'],r['take']) for r in group}),player_sites=len(blocks),
          varied=sum(len({r['flag'] for r in g})>1 for g in blocks.values()),
          active=sum(int(r['flag']) for r in group))

def scores(group):
    result=support(group)
    if not group:return result
    by=grouped(group,lambda r:r['player'])
    weighted=[(r,1/(len(sub)*len(by))) for sub in by.values() for r in sub]
    result['observed']=fsum(r['y']*a for r,a in weighted)
    def loss(r,mode):
        p=r['p'][mode]
        assert 0<p<1
        return -log(p) if r['y'] else -log1p(-p)
    for m in MODELS:
        stats=result[m]=dict(loss=fsum(a*loss(r,m) for r,a in weighted),
            brier=fsum(a*(r['y']-r['p'][m])**2 for r,a in weighted),
            predicted=fsum(a*r['p'][m] for r,a in weighted),
            ece=fsum(abs(fsum(a*(r['p'][m]-r['y']) for r,a in weighted if int(5*r['p'][m])==b)) for b in range(5)))
        if m!='full':
            diffs=[fmean(loss(r,m)-loss(r,'full') for r in g) for g in by.values()]
            stats.update(wins_full=sum(v>1e-12 for v in diffs),ties=sum(abs(v)<=1e-12 for v in diffs),
                         gain_full=fmean(diffs))
            assert abs(stats['gain_full']-stats['loss']+result['full']['loss'])<1e-12
    return result

def main():
    assert __debug__ and sys.dont_write_bytecode
    docs,staged=extract()
    prior=prev.read('pretrain/round042/power/results.json')
    r30=prev.read('pretrain/round030/power/acord.json')['groups']
    results=dict(shas={f.name:prev.sha(f.read_bytes()) for f in
        (P/'rows.py',P/'results.json',D/'PLAN.md',Path(__file__),CURRENT/'r027/state.bin',
         CURRENT/'r027/memory27.py',CURRENT/'r027/track26.py')},works={})
    for w in range(1,6):
        data=results['works'][w]={}
        for d in LAGS:
            group=staged[w,d]
            ok=[r for r in group if r['supported']]
            eq=[r for r in ok if r['equal']]
            summary=scores if w>=4 else support
            row=data[d]=dict(written=count_scores(docs[w],d),all=summary(group),duration=summary(ok),
                        endpoint=summary(eq),prefix=support([r for r in eq if r['prefix']]),
                        two_blocks=support([r for r in eq if r['two_blocks']]))
            if d in (8,16):
                old=r30[str(w)][str(d)]
                for f in ('n','players','sites','takes','player_sites','variable_player_sites'):
                    if f in old['all']:assert row['all']['varied' if f=='variable_player_sites' else f]==old['all'][f]
                assert sum(r['equal'] for r in group)==old['same']['n']
                if w>=4 and group:
                    last=prior[str(w)]['lag'+str(d)]['all']
                    for a,b in [('full','cap16'),('muted','cap16_muted')]:
                        assert abs(row['all'][a]['loss']-last[b])<1e-8
            if d in (4,6,7,10):
                row.update(manual=summary([r for r in group if r['manual']]),
                           first8=summary([r for r in ok if r['i']>=8]),
                           depth8=summary([r for r in ok if r['depth']>=8]))
        print('checked work',w,flush=True)
    def rounded(x):
        if isinstance(x,float):return round(x,8)
        if isinstance(x,dict):return {k:rounded(v) for k,v in x.items()}
        return x
    (D/'results.json').write_text(json.dumps(rounded(results),sort_keys=True,separators=(',',':'),allow_nan=False)+'\n')
if __name__=='__main__':main()
