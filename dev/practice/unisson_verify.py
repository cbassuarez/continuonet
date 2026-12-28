"""Exercise closed, ongoing and protected requests through the mounted reader.

Run .venv/bin/python -IB dev/practice/unisson_verify.py from the checkout.
"""
from copy import deepcopy
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from unisson_panel import mount,OUT
LOCAL=OUT.parents[1]

def read(api,spec):
    r=json.loads(api['realize'](json.dumps(spec)))
    assert 'error' not in r,(spec,r)
    assert r['seed']==spec['seed']
    return r

def run():
    api,meta,_=mount(True)
    receipts=[]
    keyboard={}
    sp=api['string_player']
    bank=sp.POSITIONS['unisson']
    assert set(bank)=={(43,0),(43,1),(52,1),(57,0),(57,1),(62,1)}
    for (key,layer),row in bank.items():
        assert row['hashes']==api['unisson'].levels()[f'{key}/{layer}']['hashes']
        assert row['explicit']==(key==62)
    base=dict(key='D',meter=4,text='D3*2 G3*2 | A3:4-3*4 | D4*4',
              florid=.75,instrument='viol',style='air',school='couperin',
              closing='key',silent=[],passes=1,bpm=72,tries=4,timing='micro',seed=72241)
    def check(label,*,positive=False,**kw):
        cfg=dict(base,**kw)
        with patch.object(api['unisson'],'offer',return_value=None):
            before=read(api,cfg)
        now=read(api,cfg)
        for field in ('bass','length','seed','join29'):
            assert before.get(field)==now.get(field), (label,field)
        left,right=[r['trace']['grips'] for r in (before,now)]
        assert before['trace']['proposalSHA256']==now['trace']['proposalSHA256']
        assert left[:-1]==right[:-1] and not any('unisson' in g for g in right[:-1])
        assert positive==('unisson' in right[-1]), label
        if positive:
            assert before['sha256']!=now['sha256']
            g=right[-1]
            assert g['pitches']==left[-1]['pitches']*2==[g['written']]*2
            assert now['bass'][-1]==g['at']
            assert [n for n in now['notes'] if n[1]<g['at']]==[
                    n for n in before['notes'] if n[1]<g['at']]
            assert g['delay_s']<=min(.040,left[-1]['delay_s']+.012)+1e-9
        else:
            assert before==now,label
        receipts.append(dict(name=label,paired=positive,control=before['sha256'],
                          issued=now['sha256'],proposal=now['trace']['proposalSHA256'],
                          final=right[-1]['shape'],pitches=right[-1]['pitches'],
                          closed=now.get('join29',{}).get('after',{}).get('body',{}).get('closed')))
        return now

    for amount in (0,.25,.5,.75,1):
        check(f'D {amount}',florid=amount,positive=bool(amount))
    for key,text in [('G','G2*2 C3*2 | D3:4-3*4 | G2*4'),
                     ('A','A2*2 D3*2 | E3:4-3*4 | A3*4'),
                     ('E','E2*2 A2*2 | B2:4-3*4 | E3*4')]:
        check(key,key=key,text=text,positive=True)
    check('solo',hands=[[3,0,1,'solo']])
    check('octave instruction',hands=[[3,0,1,'unison']])
    check('light final slot',light=[4])
    check('silent dominant',silent=[2])
    check('silent tonic',silent=[3])
    check('Italian',school='diruta')
    check('one written quarter',text=base['text'][:-1]+'1')
    check('explicit 53',text=base['text'].replace('D4*4','D4:53*4'))
    check('unavailable soft D4',text='D3*2 G3*2 | A3:7*2 D4*2')
    check('two quarters',text=base['text'][:-1]+'2',positive=True)
    check('appended close',text='D3*2 G3*2 | A3:4-3*4',finish='D4*4',positive=True)
    check('two passes',passes=2,positive=True)
    part=check('first visit',continuation=dict(keep=4,after=None),finish='D3*2 G3*2')
    after=part['join29']['after']
    assert not after['body']['closed'] and after['body']['stringHand']['shape']==[[1,0]]
    close=check('closed return',continuation=dict(keep=None,after=after),positive=True)
    assert close['join29']['before']==after['digest'] and close['join29']['after']['body']['closed']
    damaged=deepcopy(bank)
    damaged[62,1]['hashes'].reverse()
    with patch.dict(sp.POSITIONS,unisson=damaged):
        check('wrong course hashes')
    with patch.dict(sp.POSITIONS,unisson={}):
        check('no verified pair')

    for amount in (0,25,50,75,100):
        a=json.loads((LOCAL/f'figure/8854/pedal-{amount}.json').read_text())
        r=read(api,a['config'])
        for field in ('notes','bass','length','sha256'):
            assert r[field]==a['bridge'][field]
        keyboard[amount]=r['sha256']
    report=dict(session=meta['session'],cases=receipts,keyboard=keyboard)
    dest=OUT.parent/('reader-'+meta['session'][:12]+'.json')
    dest.write_text(json.dumps(report,indent=2)+'\n')
    print(dest,len(receipts),'viol readings of which',sum(r['paired'] for r in receipts),
          'doubled and',len(keyboard),'unchanged harpsichord readings')


if __name__=='__main__':
    run()
