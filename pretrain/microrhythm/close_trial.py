"""End-to-end MR07 performances, literal source checks, and unchanged controls."""
from schulenberg_free import (OUT as PREV,read,save,assess10,keyaudit,validate,record,figcheck,digest)
import close_policy as c
import json,traceback,sys
import schulenberg_space as space

OUT=PREV.parent/'micro-07'
SERIES=('D3:53*3 | C3:6*3 | A2:5#3*3 | D3 E3:6 F3:53 | Bb2:53*3 | G2:53*3 | '
        'A2:4-#3*3 | D3*3 | Bb2:53*3 | F3:53*3 | G2:53*3 | A2:5#3*3 | D3:53*3')


def test_policy():
    def test(text=SERIES,key='Dm',**kw):
        cfg=dict(text=text,key=key,meter='3/4')
        return c.resolve(cfg,kw.pop('practice','section'),**kw)[0]
    verdict=lambda **kw:[r['beat'] for r in test(**kw) if r['raised']]
    assert verdict()==[21.]
    assert verdict(practice='context')==[]
    assert verdict(melody={21:[65]})==[]
    assert verdict(practice='context',melody={21:[66]})==[21.]
    assert verdict(text=SERIES.replace('D3*3','D3:53*3'))==[]
    assert verdict(text=SERIES.replace('D3*3','D3:5#3*3'))==[]
    assert verdict(text=SERIES.replace('D3*3 | Bb2:53','D3*3 | G2:53'))==[]
    assert verdict(text=SERIES.replace('A2:4-#3','A2:5#3'))==[]
    assert verdict(text=SERIES.replace('A2:4-#3','A2:5#3'),sections=[21])==[21.]
    assert verdict(text=SERIES.replace('D3:53*3','D3*3'))==[21.]
    assert verdict(text='G2:53*3 | A2:5#3*3 | Bb2*3 | C3:53*3')==[]
    assert verdict(text='G2:53*3 | A2:4-#3*3 | D3*3 | Bb2:53*3',key='F',local={6:2})==[6.]
    assert verdict(text='G2:53*3 | A2:4-#3*3 | D3*3 | Bb2:53*3',key='F')==[]
    assert verdict(text='G2:53*3 | A2:4-#3*3 | D3*3')==[]
    assert verdict(text='G2:53*3 | A2:4-#3*3 | D3:5-3*3 | Bb2:53*3')==[]
    compact=SERIES.replace(' | ','|')
    assert c.effective(compact,test(text=compact))==SERIES.replace('D3*3','D3:5#3*3')
    return 16


def run(uid,profile,config,**settings):
    dest=OUT/'live'/uid/profile
    dest.mkdir(exist_ok=True,parents=True)
    row=dict(passed=False,settings=settings,config=config)
    try:
        p=c.perform(config,**settings)
        data=assess10.encode(p)
        save(dest/'performance.json',p)
        (dest/'piece.mid').write_bytes(data)
        row.update(midi=digest(data),seconds=record.clock(p)[1](p['length'])+1.8,
                   third=p['third07'],sites=[dict(v['close07'],slot=v['slot']) for v in p['voicelines'] if 'close07' in v])
        validate(uid,p,data,row)
        check=figcheck.check(p['written'],p['sig'],p['events'],.01)
        assert not check['misses'] and check['bass']['pitches_and_onsets_match']
        ns,tm,q=keyaudit.decode(data)
        by={(a,m):b for a,b,m,h in ns if h==2}
        row['heard']=[]
        for hit in row['sites']:
            if hit['result']!='played':continue
            last=None
            for t,m in zip(hit['onsets'],hit['keys'],strict=True):
                last=by[t,m]
            s=p['structure'][hit['slot']]
            hit['seconds']=.13+keyaudit.clock(tm)(hit['onsets'][0])/1e6/q
            hit['bar']=int(s['t']/p['meter'])+1
            # A later chord may prolong the final principal as a common tone.
            # The original lift still applies if the note ended inside the slot.
            boundary=round((s['t']+s['d'])*q)
            assert min(last,boundary)==hit['end'] and hit['keys'][0]==hit['keys'][-1]
            hit['committed_end']=last
            if last>boundary:
                assert hit['principal']%12 in p['structure'][hit['slot']+1]['pcs']
                assert not any(a==boundary and m==hit['principal'] for a,b,m,h in ns)
            row['heard'].append(hit)
        if uid=='51c':
            pairs=[]
            for i,s in enumerate(p['structure']):
                if s['text']!='4':continue
                t=round(q*s['t']);e=round(q*(s['t']+s['d']))
                pair=[(m,n) for a,b,m,h in ns if h==2 and a<t and b==e and m%12==s['degrees'][4]
                      for x,y,n,z in ns if z==2 and x==e and m-n in (1,2) and n%12==p['structure'][i+1]['degrees'][3]]
                assert pair
                pairs.append(pair[0])
            assert len(pairs)==14
            row['held']=pairs
        if uid=='series':
            for t,expected in [(9,5),(21,6 if settings['practice']=='section' else 5),(36,5)]:
                assert any(m%12==expected and a<(t+1)*q and b>t*q and h==2 for a,b,m,h in ns)
        row['passed']=True
    except Exception:
        row['error']=traceback.format_exc()
    print(uid,profile,row['passed'],[(x['slot'],x['role']) for x in row.get('heard',[])],
          row.get('error','')[-105:],flush=True)
    save(dest/'checks.json',row)
    return row


def main():
    check=test_policy()
    album=read(PREV/'playlist.json')
    rows={}
    for item in album:
        uid=item['id']
        folder=(PREV/item['mp3']).parent
        src=read(folder/'audit.json')
        mode='earlier' if uid=='36' else 'free'
        opts=dict(mode=mode,genre=src['style'])
        old=run(uid,'off',src['config'],**opts,side='off')
        assert old['passed'] and old['midi']==src['midi']
        current=run(uid,'auto',src['config'],**opts)
        rows[uid]=dict(accepted=current['passed'],changed=current.get('midi')!=old['midi'])
    for seed in range(122207,122213):
        cfg=dict(text=SERIES,key='Dm',meter='3/4',bpm=86,seed=seed)
        checks=[run('series',name+str(seed),cfg,practice=name) for name in ('context','section')]
        if all(x['passed'] for x in checks):
            rows['series']=dict(seed=seed);break
    assert 'series' in rows
    save(OUT/'live/summary.json',dict(controls=check,results=rows))


if __name__=='__main__':main()
