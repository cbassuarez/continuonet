"""Produce a small authenticated archive comparison, keeping raw hands in ignored local storage."""
from pathlib import Path
import sys,json,importlib.util,os
from copy import deepcopy
D=Path(__file__).resolve().parent
PRE=D.parents[1]
ROOT=PRE.parent
LOCAL=ROOT/'local/round052/guard'
R51=ROOT/'local/round051/player-1a7ca55fea43'
spec=importlib.util.spec_from_file_location('guard51',PRE/'round051/guard/check.py')
g=importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)
assert g.sha(Path(g.__file__))=='cbab7eb0e00541fb340d8513922357b9250511d78135b7c54d29195a2a7e889a'
assert g.sha(Path(g.proof.__file__))=='42308bba654b0831876cc0c7234fb7c2bc22431b9b3049976b81e8eb3cbd8226'
arc=json.loads((PRE/'round030/cues/frozen.json').read_bytes())['cases'][0]['cfg']
compact=dict(arc,seed=30102)
six=g.six
organ=dict(six,instrument='organ')
hold=g.cfgs[24]['cfg']
parts=hold['text'].split(' | ')
hold=dict(hold,text=' | '.join(parts[:6]),finish=' | '.join(parts[6:]),passes=1)
split=dict(six,text=six['text'].replace('G2*2','G2:54-53*2'))

def sources():
    yield 'six',six,6,6,{}
    yield 'four',arc,2,None,{}
    yield 'compact',compact,2,None,{}
    yield 'split',split,6,None,{}
    yield 'rest',six,6,None,dict(projection=g.proof.projection(4))
    yield 'held',hold,6,6,dict(stroke={'mode':'held_up','event':5})
    yield 'organ',organ,6,6,{}

def tests():
    yield 'six','regular',six,3,{}
    yield 'six','tiny',six,1,{}
    yield 'six','bypass',six,3,dict(anticipate=False)
    yield 'six','edit',six,3,dict(projection=g.proof.projection(4))
    yield 'six','study',six,3,dict(study={'mode':'reference'})
    yield 'six','stroke_off',six,3,dict(stroke={'mode':'off'})
    yield 'six','opening',six,3,dict(opening={'mode':'trace'})
    yield 'four','continued',arc,None,{}
    yield 'four','study',arc,None,dict(study={'mode':'reference'})
    yield 'four','timed',arc,None,dict(stroke={'mode':'rise','event':1})
    yield 'compact','continued',compact,None,{}
    yield 'compact','rise',compact,None,dict(stroke={'mode':'rise','event':1})
    yield 'split','continued',six,3,{}
    yield 'rest','continued',six,3,{}
    yield 'held','continued',hold,6,{}
    yield 'held','stroke',hold,6,dict(stroke={'mode':'held_up','event':5})
    yield 'organ','continued',organ,6,{}

def snapshot(p):
    trace=p['round024']
    fp=g.ledger24.fingerprint
    return dict(midi=trace['sha256'],join=fp(trace['join29']),hand=fp(p['fingering']),
        actions=fp(p['actions']),clock=fp(p['trajectory']),memory=trace.get('memory42',{}).get('status'),
        gesture=trace.get('strokes24',{}).get('status'),token=g.after(p)['digest'])

def play(cfg,keep,prior=None,**opts):
    req=dict(cfg,continuation=dict(keep=keep,after=deepcopy(prior)),**opts)
    copied=deepcopy(req)
    g.fresh()
    try:p=g.reader.chains(**req)
    finally:
        g.fresh()
        assert req==copied
    if g.after(p)['body']['starts']==[0]:
        g.validate(p,prior,keep,opts.get('projection'))
    else:
        # A short commit keeps two stages together under the 1.1 s pruning rule.
        state=g.proof.verify(p,prior,projected=True)
        b=g.after(p)['body']
        past=prior['body']['physical']
        new=b['physical']
        start=past['cut']+state['trace']['pause_ms']
        assert b['starts']==[0,start] and state['trace']['keep']==keep
        assert [r for r in new['rows'] if r['tick']<start]==past['rows']
        times=past['tempo']+([[past['cut'],960000]] if start>past['cut'] else [])
        times.extend([start+a,us] for a,us in state['tempo'] if a<new['cut']-start)
        assert times==new['tempo']
        if 'projection' not in opts:
            actual=sorted(g.proof.note(n) for n in new['rows'] if n['tick']>=start)
            wanted=sorted((a+start,min(z+start,new['cut']),m,h) for a,z,m,h in state['notes']
              if g.proof.clock(state['tempo'],new['cut']-start)-g.proof.clock(state['tempo'],a)>9600000)
            assert actual==wanted
    return p

def archive():
    meta=g.init(R51)
    tokens={}
    digests={}
    for label,cfg,keep,width,extra in sources():
        p=play(cfg,keep,**extra)
        t=g.after(p)
        assert t['body'].get('ground51')==width
        if label=='held':assert p['strokes24']['status']=='explicit'
        tokens[label]=t
        digests[label]=snapshot(p)
        print('source',label,t['digest'][:10],flush=True)
    # Force a transport through the exported JSON representation.
    tokens=json.loads(json.dumps(tokens,allow_nan=False))
    results={}
    for source,label,cfg,keep,opts in tests():
        key=source+'-'+label
        p=play(cfg,keep,tokens[source],**opts)
        results[key]=snapshot(p)
        print(key,results[key]['gesture'],flush=True)
    return dict(player=meta['sha256'],archive=meta['zip'],script=g.sha(Path(__file__)),sources=digests,tests=results,tokens=tokens)

def main():
    LOCAL.mkdir(parents=True,exist_ok=True)
    result=archive()
    tokens=result.pop('tokens')
    (LOCAL/'tokens.json').write_text(json.dumps(tokens,allow_nan=False,sort_keys=True)+'\n')
    result['hand_file']=g.sha(LOCAL/'tokens.json')
    (D/'legacy.json').write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':main()
