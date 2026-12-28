"""Recheck the original bridge, outer round and named strain memory."""
import copy
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import portable_check as port


def read(api,c):
    r=json.loads(api['realize'](json.dumps(c)))
    assert 'error' not in r,r.get('error')
    return r


def reprise(api,c):
    calls=[]
    original=api['_read']
    def trace(part,section=False):
        calls.append(copy.deepcopy(part))
        return original(part,section)
    with patch.dict(api,_read=trace):
        issued=read(api,c)
    parts=issued['trace']['sections']
    assert len(calls)==len(parts)
    rows=[]
    for request,s in zip(calls,parts,strict=True):
        if not s['previous']:
            continue
        after=request['continuation']['after']
        body=after['body']
        assert after['digest']==api['fingerprint'](body)
        previous=body['form106']
        archived=body['strains']['heard'][s['label']]
        # A final Italian inflection has its own effective score identity.
        # The hearing itself must be exactly the completed strain.
        if s is parts[-1]:
            assert previous==dict(archived,score=previous['score'])
        else:
            assert previous==archived
        assert len(previous['past'])==s['previous']
        if 'recall' in body['strains']:
            # R167 binds all observations together. Withdraw only the contact
            # lookup, keeping the validated packet and summary reader intact.
            from r167 import named167
            assert body['strains']['focus']==s['label']
            with patch.object(named167,'contacts',lambda *a:[]):
                out=json.loads(original(request,section=True))
            intervention='contacts'
        else:
            # Legacy reader used just the summary to identify a repeat.
            del body['form106']
            after['digest']=api['fingerprint'](body)
            out=json.loads(original(request,section=True))
            intervention='summary'
        change=(out.get('sha256')!=s['midiSHA256'] if 'error' not in out and out['seed']==s['seed'] else None)
        rows.append(dict(label=s['label'],prior=s['previous'],seed=s['seed'],changed=change,
                         withdrawal=intervention))
    return rows


def outer(api,c):
    words=c['text'].replace('|',' ').split()
    keep=len(words)
    signals=c['form']['order']
    first=read(api,dict(c,finish=' '.join(words[:2]),continuation=dict(after=None,keep=keep)))
    assert len(first['bass'])==keep+1 and first['length']==first['bass'][-1]
    after=first['join29']['after']
    second=read(api,dict(c,continuation=dict(after=after,keep=None)))
    assert after['digest']==second['join29']['before'] and second['join29']['after']['body']['closed']
    combined=first['trace']['sections']+second['trace']['sections']
    full=signals*2
    assert [s['previous'] for s in combined]==[full[:i].count(s) for i,s in enumerate(full)]
    assert len(second['bass'])==keep
    assert max(n[2] for n in first['notes'])<=first['length']
    assert all(n[1]>=0 for n in second['notes'])
    changed=copy.deepcopy(after)
    changed['body']['strains']['heard']['A']['past'][0][0]+=1
    assert 'error' in json.loads(api['realize'](json.dumps(dict(c,continuation=dict(after=changed,keep=None)))))
    return dict(segments=len(combined),pause=second['join29']['pause_ms'],contacts=len(first['notes'])+len(second['notes']))


def main(number):
    player,_,raw,meta=port.build(number)
    modules={k:raw[k].decode() for k in raw if k.endswith('.js')}
    inputs=port.node('portable_check.mjs',dict(instrument='harpsichord',seed=71102,modules=modules))
    api,plain={},{}
    sys.path.insert(0,str(player))
    os.chdir(player)
    exec(compile(raw['bridge.py'],'bridge.py','exec'),api)
    exec(port.sequence.bridge((port.SITE/'public/labs/continuonet/bridge.py').read_bytes()),plain)
    checks=dict(meta=meta,plain=[],memory={},outer={})
    for name,c in inputs.items():
        if c.get('form'):
            checks['memory'][name]=reprise(api,c)
            if name in ('Rondeau','Menuet','Courante','Gavotta'):
                checks['outer'][name]=outer(api,c)
        else:
            text=json.dumps(c)
            assert api['realize'](text)==plain['realize'](text),name
            checks['plain'].append(name)
        print(name,flush=True)
    assert len(checks['plain'])==22 and len(checks['memory'])==17
    changes=[s['changed'] for r in checks['memory'].values() for s in r]
    print('changed',changes.count(True),'in',len(changes),'inconclusive',changes.count(None),flush=True)
    dest=port.OUT/meta['checkpoint'][:12]
    dest.mkdir(exist_ok=True,parents=True)
    (dest/'returns.json').write_text(json.dumps(checks,indent=1)+'\n')


if __name__=='__main__':
    main(sys.argv[1] if len(sys.argv)>1 else '161')
