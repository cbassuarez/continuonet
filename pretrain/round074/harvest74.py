"""Recheck the original partitions and the time-scaled 17-attack fingerprint."""
from pathlib import Path
from collections import Counter,defaultdict
from types import SimpleNamespace
from hashlib import sha256
import sys,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from ledger74 import load,lists,prepare,PRE,save,OUT,digest
from score74 import score,Part
from catalog74 import compact,fetch
from cache74 import read
B=PRE/'round026/banks'
sys.path.insert(0,str(B))
import scores as old,extract
assert Path(old.__file__).resolve()==B/'scores.py'
assert Path(extract.__file__).resolve()==B/'extract.py'
def archive(k):return OUT/'tables'/(k+'.gz')
def unpack(k,rec):
    assert digest(archive(k))==rec['table']
    raw=fetch(archive(k))
    return raw[0],[Part.unpack(z)for z in raw[1]]
def reference(ed):
    docs=load(B/'editions.json')
    by_id={(d['source'],d['file']):d for d in docs}
    assert len(by_id)==len(docs)
    def earlier():
        for a,loader in old.dcml({}):yield by_id[a['source'],a['file']],loader
        for a in docs:
            k=a['file']
            if k.isdigit()and not a.get('reject'):
                assert a['sha256']==ed[k]['sha256']
                yield a,lambda:old.read_xml(read(k,ed[k]))
    total=Counter()
    for a,load_notes in earlier():
        if a.get('reject'):continue
        v=load_notes()
        h,grams=extract.fingerprint(v)
        assert len(grams)==a['profile']['grams']
        total[a['split']]+=1
        yield a['group'],a['file'],a['split'],h,grams
    assert sum(total.values())==sum('reject'not in a for a in docs)
    print('reference',total,flush=True)
def tops(notes,lower):
    return extract.fingerprint([SimpleNamespace(t=z.on,m=-z.m if lower else z.m)for z in notes])
def summary(k,r,doc):
    if r['pool']=='continuo':
        Q,tracks=score(k,doc,True)
        up=tracks[0].keys;down=tracks[1].keys
    else:
        Q,tracks=score(k,doc)
        up=[u for u in tracks[0].keys if u.staff==1]
        down=[u for u in tracks[0].keys if u.staff==(2 if r['pool']=='keyboard'else 3)]
    if not up or not down:raise ValueError('staff')
    out=archive(k)
    compact(out,[Q,[t.compact()for t in tracks]])
    assert unpack(k,{'table':digest(out)})==(Q,tracks)
    a=tracks[0].bars
    stats=dict(table=digest(out),ppq=Q,bars=len(a),short=sum(v.short<0 for v in a),long=sum(v.short>0 for v in a),
        meter=Counter(f'{v.n}/{v.d}'for v in a),repeats=sum(bool(v.repeat) for v in a),
        graces=sum(len(t.grace)for t in tracks),ties=sum(n.tied for t in tracks for n in t.keys),
        changes=sum('voice-change'in n.flags for t in tracks for n in t.keys),
        upper=len(up),lower=len(down),signs=Counter(x[3]for x in tracks[-1].signs))
    for label,notes in [('above',up),('below',down)]:
        stats[label]=Counter(mark for v in notes for mark in v.flags)
    return stats,(tops(up,False),tops(down,True))
def main():
    assert load(D/'credits.json')==prepare()
    credit=load(D/'credits.json');table,ed,links=lists()
    (OUT/'tables').mkdir(exist_ok=True)
    data={};shapes={}
    for k,r in credit.items():
        meta={i:r[i]for i in ('pool','author','group','previous')}
        try:
            obs,shapes[k]=summary(k,r,ed[k])
            data[k]=dict(**meta,**obs)
        except ValueError as ex:
            data[k]=dict(**meta,drop=str(ex))
    print('dropped',[(k,r['drop'])for k,r in data.items() if 'drop'in r],flush=True)
    seen=defaultdict(set)
    for k,r in data.items():
        seen[r['group']].update(r['previous'])
    prior=defaultdict(list);neighbors=defaultdict(list)
    # Save only aggregate overlap counts and file identifiers.
    for group,file,split,f,grams in reference(ed):
        for k,((a,b),_) in shapes.items():
            if data[k]['pool']!='keyboard':continue
            common=len(b&grams)
            if common or f and f==a:
                prior[k].append([group,file,split,common,len(b),len(grams),f==a])
                seen[data[k]['group']].add('match26-'+split)
    pairs=defaultdict(list)
    for k,(hi,lo)in shapes.items():
        r=data[k]
        for field in ('best_unique_arrangement','best_path'):
            ref=table[k][field]
            if ref and ref!='NA':pairs[field,ref].append(k)
        for j,(h,l)in shapes.items():
            if k>=j:continue
            overlap=[]
            for x,y in ((hi,h),(lo,l)):
                overlap.append([len(x[1]&y[1]),len(x[1]),len(y[1]),bool(x[0]and x[0]==y[0])])
            if any(cell[0]or cell[-1]for cell in overlap):
                neighbors[k].append([j,*overlap])
                if data[j]['group']!=r['group']:
                    for name in (j,k):seen[data[name]['group']].add('related')
    ties=[v for v in pairs.values()if len(v)>1]
    for names in ties:
        if len({data[k]['group']for k in names})>1:
            for k in names:seen[data[k]['group']].add('catalogue alias')
    for k,r in data.items():
        combined=seen[r['group']]
        r['exposures']=sorted(combined)
        if 'drop'in r:continue
        scope=('reserved'if combined-{'bar-train'} else 'earlier bars' if combined else 'new')
        r['scope']=scope
    measures={}
    for role in ('keyboard','pedal','continuo'):
        for scope in ('new','earlier bars','reserved'):
            group=[r for r in data.values()if r['pool']==role and r.get('scope')==scope]
            if not group:continue
            part=measures[role+' '+scope]=dict(editions=len(group),families=len({r['group']for r in group}),
               composers=len({r['author']for r in group}),**{x:sum(r[x]for r in group) for x in
                    ('bars','short','long','upper','lower','ties','changes','graces')})
            print(role,scope,part,flush=True)
    result=dict(pins={p.name:digest(p) for p in (D/'SPLIT.md',D/'credits.json',D/'score74.py',D/'ledger74.py',
                 D/'cache74.py',Path(__file__),B/'editions.json',B/'scores.py',B/'extract.py')},
                 checks=data,against26=prior,siblings=neighbors,aliases=ties,total=measures)
    save(D/'harvest.json',result)
if __name__=='__main__':main()
