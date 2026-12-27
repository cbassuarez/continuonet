"""R054 exact delivered seeds. Verify contacts, changes and the checkout adapter."""
from pathlib import Path
from collections import Counter
import sys,json,gzip
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from reference import audit,baseline,OUT,ROOT,PRIOR
CANDIDATE=ROOT/'local/round054/player-0be3c97ec64a'
SHA='30d56747d529dde914e8a90ba550fec72773cc39eaee5a1e542b2aeefaffe119'

def write(p,v):
    p.write_text(json.dumps(v,sort_keys=True,indent=1,allow_nan=False)+'\n')

def fingerprint(value):
    return audit.hash_bytes(audit.stable(value))

def group(doc,side):
    return sorted((c['start'],c['stop'],c['pitch'],c['physical']['finger'],fingerprint(c['physical']['transfer']))
                  for c in doc['contacts'] if c['hand']==side)

def source_document(expected):
    raw=gzip.decompress((audit.INDEX/(expected['ledger']+'.json.gz')).read_bytes())
    assert audit.hash_bytes(raw)==expected['ledger']
    doc=json.loads(raw)
    assert doc['midi']==expected['sha256']
    return doc

def projection(p,script,cfg):
    import acoustics11
    sec=audit.record.clock(p)[1]
    def at(q):return sec(round(q*960)/960)
    bass=[at(r[1]) for r in p['bass']]
    length=at(p['length'])
    count=len(cfg['text'].replace('|',' ').split())
    notes=[[n['m'],at(n['on']),at(n['end']),int(o)] for n,o in zip(p['actions'],acoustics11.registered(p),strict=True)]
    if cfg.get('hands'):
        notes=script['bare'](notes,[n['hand']=='R' for n in p['actions']],bass,bass[1:]+[length],
                             cfg['hands'],count,bool(cfg.get('finish')))
    if cfg.get('silent'):
        notes=script['silence'](notes,bass,length,set(cfg['silent']),count,bool(cfg.get('finish')))
    out=dict(seed=p['seed'],bass=bass,length=length,notes=notes,plucks=sum(n['hand']=='R' for n in p['actions']),
             sha256=p['round024']['sha256'])
    return audit.digest(out)

def native(cases,script):
    import substitution15
    results=[]
    for i,(case,expect) in enumerate(cases):
        audit.trim()
        cfg=case['config']
        info=dict(i=i,label=case['label'],panel=case['panel'],seed=expect['seed'],prior=expect['sha256'],issues=[])
        results.append(info)
        def check(ok,msg):
            if not ok:info['issues'].append(msg)
        try:
            p=audit.reader.chains(**cfg)
            midi=audit.reader.verified54(p)
            doc=json.loads(audit.stable(audit.reader.performance(p)))
            t=p['round024']
            before=source_document(expect)
            check(p['seed']==cfg['seed']==expect['seed'],'seed')
            sha=audit.hash_bytes(midi)
            ledger=fingerprint(doc)
            info.update(sha256=sha,ledger=ledger,contacts=len(doc['contacts']),mode=t['mode'])
            check(t['model']=='R054' and t['sha256']==sha==doc['midi'],'model or digest')
            check(t['mode']==expect['mode'],'mode')
            notes,tempo,q=raw=audit.keyaudit.decode(midi)
            check(q==960 and list(tempo)==[tuple(v) for v in doc['tempo']],'tempo decode')
            check(sorted((n['start'],n['stop'],n['pitch'],n['track']) for n in doc['contacts'])==notes,'contact decode')
            check(audit.keyaudit.scan(*raw)['passed'],'key scan')
            check(substitution15.verify(*raw,p['fingering']['assignments']),'finger')
            check(len(doc['slots'])==expect['slots'] and len(doc['events'])==expect['events'],'bass slots')
            check(doc['summary']['clauses']==expect['clauses'],'clause')
            check(not t.keys()&{'opening25','bar25','anticipate25','echo25','binds26'},'study leak')
            if expect.get('selected') is not None:check(t['details']['selected']==expect['selected'],'selection')
            for field in ('instrument','registration','primary','seed','school'):
                check(doc[field]==before[field],field)
            check([(n['pitch'],n['tick']) for n in doc['events']]==
                  [(n['pitch'],n['tick']) for n in before['events']],'bass schedule')
            changed=sha!=expect['sha256']
            trace=t.get('performance54',{})
            support=t.get('support54',{})
            causes=[]
            if support:causes.append('support')
            if trace.get('status')=='played':
                causes.extend(k+':'+trace[k].get('mode',k) for k in ('ending','link','roll') if k in trace)
            info.update(changed=changed,ledger_changed=ledger!=expect['ledger'],causes=causes,
                         intent=trace.get('status','none'),delta=len(notes)-expect['contacts'])
            check(changed==bool(causes),'unexplained change or inaudible success')
            check(changed==info['ledger_changed'],'unexplained ledger divergence')
            if changed:
                check(cfg.get('florid',1)>0,'ornament off')
                if trace:check(trace['reference']==expect['sha256'] or bool(support),'base fingerprint')
                if support:check(support['reference']==expect['sha256'] or bool(trace),'support fingerprint')
                info.update(fields=sorted(k for k in doc.keys()|before.keys() if doc.get(k)!=before.get(k)),
                     changed_left=group(doc,'L')!=group(before,'L'),changed_clock=doc['tempo']!=before['tempo'],
                     changed_slots=doc['slots']!=before['slots'])
                check(not info['changed_left'],'lower contacts')
                if trace.get('ending') and not (trace.get('link') or trace.get('roll') or support):
                    start=doc['events'][-1]['tick']
                    check([n for n in group(before,'R') if n[0]<start]==[n for n in group(doc,'R') if n[0]<start],'changed prefix')
                    check(not info['changed_clock'],'changed clock on ending')
                for k in ('missing','unresolved_exact'):
                    check(doc['summary']['physical'][k]==before['summary']['physical'][k],k)
            if i<175:
                info['projection']=projection(p,script,dict(cfg,**case['post_edits']))
        except Exception as ex:
            info['issues'].append(repr(ex)[:320])
        if info.get('changed') or info['issues'] and i<5:
            print('native',i,info.get('causes'),info.get('delta'),info['issues'],flush=True)
        if (i+1)%40==0:print('native',i+1,sum(bool(r['issues']) for r in results),'issues',flush=True)
    return results

def main():
    prior,cases,palette=baseline()
    assert audit.hash_bytes(PRIOR.read_bytes())=='6fab022bfff6959bbb8c9e94755371183f20bd0eaa6bf508c54f7e2fe889e50b'
    assert audit.hash_bytes(CANDIDATE.with_suffix('.zip').read_bytes())==SHA
    package=audit.player(CANDIDATE,54)
    script={}
    exec(compile(audit.source('bridge'),'bridge.py','exec'),script)
    assert script['reader'] is audit.reader
    info=native(cases,script)
    write(OUT/'direct.json',info)
    print('direct issues',Counter(k for r in info for k in r['issues']).most_common(5),flush=True)

if __name__=='__main__':main()
