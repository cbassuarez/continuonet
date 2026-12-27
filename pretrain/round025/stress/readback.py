"""Independent checks against the scheduled requests and generated MIDI. No new solves."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from designs import HERE,OUT,R24,PLAYER,bindings,digest,save
sys.path.insert(0,str(PLAYER))
import figures,keyaudit


def fragment(text,key):
    score=figures.read(text,key,2)
    slots=score['slots']
    goal=slots[-1].b
    residue=tuple((s.b-goal,s.d,s.role,tuple(sorted((x-goal)%12 for x in s.pcs)))
                  for s in slots[-4:-1])
    return goal,residue


def original():
    import ast
    for node in ast.parse((R24/'check_compound.py').read_text()).body:
        if isinstance(node,ast.Assign) and getattr(node.targets[0],'id',None)=='SHORT':
            samples=ast.literal_eval(node.value)
            return {fragment(samples[key]+'853*2',key)[1] for key in ('Cm','Bm')}
    raise ValueError('Missing historical score')


def paired(record,root):
    pair=[]
    for field in ('original','result'):
        h=record[field]
        raw=(OUT/(h+'.mid')).read_bytes()
        assert sha256(raw).hexdigest()==h
        pair.append(keyaudit.decode(raw))
    (before,tempo,ppq),(after,tempo2,res)=pair
    assert before!=after and (tempo,ppq)==(tempo2,res)
    cut=record['cut']
    def fixed(rows):
        return [n for n in rows if n[0]<cut or n[3]!=2]
    assert fixed(before)==fixed(after) and len(fixed(after))==record['pinned']
    join=next(a for a,b,m,h in after if h==0 and m==root and a>cut)
    time=keyaudit.clock(tempo)
    assert round(time(join)/(1.e6*ppq),6)==record['join_s']
    def held(notes):
        return any(m%12==root%12 and h==2 and a<join<b for a,b,m,h in notes)
    assert not held(before) and held(after)
    assert record['removed']==len(set(before)-set(after))
    assert record['added']==len(set(after)-set(before))


def main():
    source=json.loads((HERE/'frozen.json').read_text())
    records=json.loads((HERE/'results.json').read_text())
    assert source==bindings()
    assert digest(HERE/'frozen.json')==records['lock']
    assert digest(HERE/'evaluate.py')==records['runner']
    history=original()
    rows=records['results']
    modified=set()
    distinct=set()
    prepared=set()
    counts=Counter()
    by_key=Counter()
    for spec,row in zip(source['requests'],rows,strict=True):
        cfg=spec['cfg']
        assert all(spec[k]==row[k] for k in ('name','mode','degree','group'))
        assert all(cfg[k]==row[k] for k in ('seed','instrument'))
        root,suffix=fragment(cfg['text'],cfg['key'])
        distinct.add(suffix)
        if 'result' not in row:
            counts['not_played']+=1
            continue
        if row['changed']:
            assert row['candidate'] and 'held seventh' in row['source_faults'] and row['faults']==[]
            modified.add(suffix)
            by_key[cfg['key']]+=1
            if suffix not in history:
                prepared.add(row['name'])
                counts['different_preparation']+=1
            counts['midi_pairs']+=1
            counts['pinned']+=row['pinned']
            counts['transfer_contacts']+=row['transfers']
            counts['restore_only' if not row['new_support'] else
                   'new_only' if not row['restored'] else 'both']+=1
            paired(row,root)
        else:
            assert row['original']==row['result'] and row['source_faults']==row['faults']
            counts['unchanged']+=1
    totals=dict(counts,changed_by_key=by_key,preparations=len(distinct),
        changed_preparations=len(modified),distinct_from_development=sorted(prepared))
    print(totals)
    save(HERE/'readback.json',dict(results=digest(HERE/'results.json'),summary=totals))


if __name__=='__main__':
    main()
