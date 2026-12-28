"""Native R115 test of admitted and declined proposals. No browser required."""
from contextlib import nullcontext
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LOCAL=ROOT/'local/instrument_practice'
sys.path.insert(0,str(HERE))
from leonarda_hand_audit import audit,bridge,request
from checkpoint import ROUND

SEEDS=(71111,71102,71103,71107,71128,71136,1377,42017)


def summary(take):
    attacks={}
    for x in take['contacts']:
        if x['hand']=='R':
            attacks.setdefault(x['on'],[]).append(x['midi'])
    return dict(seed=take['played'],sha=take['sha256'],right=take['rightAttacks'],
                groups=len(attacks),singles=sum(len(v)==1 for v in attacks.values()),
                full=sum(len(v)>=3 for v in attacks.values()),gap=take['longestRightAttackGap'],
                carried=take['carriedRightKeys'],classes=sorted({m%12 for v in attacks.values() for m in v}))


def main():
    assert ROUND=='115','Set CONTINUONET_ROUND=115'
    old=request()
    api=bridge()
    import assess10,figcheck,figures,substitution15,keyaudit
    model=api['pedal_improv']
    reader=api['reader']
    w=model.weights()
    flat={a:{b:1/len(row) for b in row} for a,row in w.items()}
    pin=json.loads((ROOT/'pretrain/instrument_practice/pedal_report.json').read_text())
    assert pin['sha256']==sha256((ROOT/'pretrain/instrument_practice/pedal_prior.json').read_bytes()).hexdigest()
    data=dict(prior=pin['sha256'],panel=[],cases={})
    def run(c,which):
        alteration={'reference':patch.object(model,'propose',return_value=None),
                    'flat':patch.object(model,'weights',return_value=flat),
                    'prior':nullcontext()}[which]
        with alteration:
            proposal=model.propose(c)
            result=summary(audit(api,c))
        return dict(result,plan=proposal[0].split('C3')[0].strip() if proposal else None)
    for inst in ('harpsichord','organ'):
        for seed in SEEDS:
            c=dict(old,instrument=inst,seed=seed)
            row={k:run(c,k) for k in ('reference','flat','prior')}
            data['panel'].append(dict(instrument=inst,requested=seed,**row))
            r=row['prior']
            assert r['seed']==seed and len(r['classes'])>3
            print(inst,seed,[(k,b['groups'],b['singles'],b['full']) for k,b in row.items()],flush=True)
    assert data['panel'][0]['reference']['sha'].startswith('5a15a039194a')
    assert any(r['prior']['sha']!=r['flat']['sha'] for r in data['panel'])

    orig=reader.chains
    def perform(c, *, want=True):
        plans=[]
        def capture(**kw):
            p=orig(**kw)
            plans.append((kw,p))
            return p
        with patch.object(reader,'chains',capture):
            result=json.loads(api['realize'](json.dumps(c)))
        assert 'error' not in result,result.get('error')
        kw,p=plans[-1]
        assert bool(kw['text']!=c['text'])==want,(kw['text'],c['text'])
        midi=assess10.encode(p)
        assert sha256(midi).hexdigest()==result['sha256']
        if 'continuation' not in c:
            assert substitution15.verify(*keyaudit.decode(midi),p['fingering']['assignments'])
        source=' | '.join([c['text']]*c['passes']+([c['finish']] if c.get('finish') else []))
        report=figcheck.check(source,p['sig'],p['events'],.01)
        assert report['bass']['pitches_and_onsets_match'] and not report['misses']
        return result,kw,p,report['hits']

    base=dict(old,seed=71111,closing='key')
    examples=dict(
        continuous=('Dm',old['text'].replace('D3*4 | '*5,'D3*20 | ')),
        interior=('F','C3*4 | A2:6*4 | '+'F3*4 | '*4+'C3*4 | F3*4'),
        dominant=('C','C3*4 | D3:6*4 | '+'G2*4 | '*4+'C3*4'),
        two=('C','C3*4 | C3*4 | D3:6*4 | '+'G2*4 | '*4+'C3*4'),
        triple=('C','C3*3 | '*5+'G2*3 | C3*3'),
        halves=('C','C3:53*2 C3:53*2 | '*4+'G2*4 | C3*4'))
    for f in ('53','6','63'):
        examples[f]=('Dm',old['text'].replace('D3*4 |','D3:'+f+'*4 |'))
    for name,(key,text) in examples.items():
        c=dict(base,key=key,text=text,meter=3 if name=='triple' else 4)
        r,kw,p,hits=perform(c)
        data['cases'][name]=dict(text=text,proposal=kw['text'],seed=r['seed'],sha=r['sha256'],
                                hits=hits,bass=len(r['bass']),notes=len(r['notes']))
        print(name,r['seed'],hits,'literal targets',len(r['bass']),'bass',flush=True)
    for tag,spec in dict(short=dict(text='D3*4 | G2*4 | A2:#3*4 | D3*4'),
                         italian=dict(text='D3*4 | G2*4 | A2:#3*4 | D3*8',closing='italian'),
                         open=dict(text='D3*4 | G2*4 | A2:#3*4 | D3*8',closing='open'),
                         explicit=dict(text=old['text'].replace('D3*4 |','D3:4-3*4 |',1)),
                         hands=dict(hands=[[1,0,1,'bare']]),silent=dict(silent=[1]),
                         light=dict(light=[1]),zero=dict(florid=0)).items():
        c=dict(base,**spec)
        r,_,played,_=perform(c,want=False)
        if tag in ('italian','open'):
            final={m%12 for m in played['structure'][-1]['voicing']}
            assert 5 not in final and (6 in final)==(tag=='italian'),(tag,final)
        with patch.object(model,'propose',return_value=None):
            control=json.loads(api['realize'](json.dumps(c)))
        assert r==control,tag
        data['cases'][tag]=dict(unchanged=r['sha256'])
    n=len(figures.read(old['text'],'Dm',4)['events'])
    after=None
    seen=[]
    for j in range(4):
        c=dict(base,seed=71111+j,continuation=dict(keep=n if j<3 else None,after=after))
        if j<3:
            c['finish']='D3*4 | D3*4'
        r,kw,p,_=perform(c)
        previous=p['round024']['variation106'][0]['previous']
        assert previous==j
        after=r['join29']['after']
        assert after['body']['closed']==(j==3)
        seen.append(dict(previous=j,text=kw['text'],sha=r['sha256']))
    assert len({v['text'] for v in seen})>1
    data['stream']=seen
    dest=ROOT/'pretrain/instrument_practice/pedal_played.json'
    dest.write_text(json.dumps(data,indent=2)+'\n')
    print('Verified',dest)


if __name__=='__main__':
    main()
