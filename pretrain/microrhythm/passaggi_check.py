"""Independent replay of the five-source fit plus author holdouts across roles."""
from collections import Counter
import hashlib,json,math,random
from statistics import mean
import subprocess
import passaggi as m
from closing_roles import test as check_roles

def check():
    rows=list(m.unique(m.load_sources()))
    fitted=json.loads((m.OUT/'rules-model.json').read_text())
    metrics=json.loads((m.OUT/'rules-fit.json').read_text())
    assert fitted['corpus']==rows==m.trained()['corpus']
    assert len({x['id'] for x in rows})==65
    assert Counter(r['purpose'] for r in rows)=={'division':23,'cadence':42}
    pages={}
    for folder in ['books','context']:
        for p in (m.OUT/folder).rglob('*.pdf'):
            info=subprocess.check_output(['pdfinfo',p]).decode()
            pages[str(p.relative_to(m.OUT))]=int(next(t.split()[-1] for t in info.splitlines() if t.startswith('Pages:')))
    for r in rows:
        assert 1<=r['page']<=pages['books/'+r['folder']+'/'+r['file']]
        assert r['path'][-1]==0 and len(r['path'])==r['arrival']+1
    check_roles()
    # Refit and compare on the exact same test examples in all columns.
    report={}
    for role,layer in fitted['layers'].items():
        group=[r for r in rows if r['purpose']==role]
        report[role]={}
        for task,head in layer.items():
            mode=head['mode'];table=head['tables']
            assert m.fit(group,task)==table
            assert math.isclose(sum(table[0]['*']),100*len(set(r['book'] for r in group)))
            old=metrics[role][task]['held']
            results={}
            for b in old:
                test=[r for r in group if r['book']==b]
                exclude={tuple(x['path']) for x in test}
                train=[r for r in rows if r['book']!=b and tuple(r['path']) not in exclude]
                restricted=[r for r in train if r['purpose']==role]
                assert not {tuple(r['path']) for r in train}&exclude
                def loss(src):
                    t=m.fit(src,task)
                    return -mean(m.value(t,mode,r,task) for r in test)
                one=loss(restricted)
                assert math.isclose(one,old[b]['loss'][mode])
                # Destructive negative control on *training copies* only.
                # Permute interior notes for pitch, nonterminal values for rhythm.
                def shuffled(seed):
                    src=[]
                    rng=random.Random(seed)
                    for r in restricted:
                        x=r['path'][1:-1];w=r['weights'][:-1]
                        if task=='pitch':rng.shuffle(x)
                        else:rng.shuffle(w)
                        src.append(dict(r,path=[r['path'][0],*x,0],weights=w+r['weights'][-1:]))
                    return loss(src)
                results[b]=dict(separate=one,mixed=loss(train),shuffled=mean(shuffled(i) for i in range(20)))
            avg={k:mean(r[k] for r in results.values()) for k in next(iter(results.values()))}
            report[role][task]=dict(context=mode,by_book=results,macro=avg)
            print(role,task,avg)
    m.save(m.OUT/'replay.json',dict(pages=pages,report=report))
    print('Pages',sum(pages.values()),'in',len(pages),'files')
    for p in [m.OUT/'books',m.OUT/'context']:
        (p/'SHA256SUMS').write_text(''.join(hashlib.sha256(f.read_bytes()).hexdigest()+'  '+str(f.relative_to(p))+'\n'
            for f in sorted(p.rglob('*')) if f.suffix in ('.pdf','.json') and f.name!='hiller.json'))


if __name__=='__main__':check()
