"""Positive and negative controls on the exposed R060 calls, outside any archive."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from check import *

def projection(p):
    import reader,keyaudit
    rows=p['fingering']['assignments']
    time=keyaudit.clock(keyaudit.decode(reader.verified24(p))[1])
    for row in rows:
        yield row['pitch'],time(row['tick'])/960000000,time(row['end'])/960000000,0

def main():
    init()
    import arrival61 as a,reader
    from r024.ledger24 import canonical,evidence
    from r043.rehearse43 import classify,fresh
    src={k:p for k,p,e in load('dev')}
    out=dict(pickle.loads(gzip.decompress((OUT/'dev-proposal.gz').read_bytes())))
    cfgs={k:c for k,c,n in configs('dev')}
    ex='trials20';cfg=cfgs[ex];p=src[ex];q=out[ex];i=q['round024']['arrival61']['slot']
    data=dict(archive=SEAL,experiment=sha((D/'arrival61.py').read_bytes()))
    def raw(piece):return a.keyaudit.decode(reader.verified24(piece))
    def mid(piece):return sha(reader.verified24(piece))
    def precommit(piece):
        @classify
        def outer(**opts):
            assert fresh()
            return a.apply(piece)
        assert not fresh()
        try:return outer()
        finally:assert not fresh()
    # A separate instance of these guards holds even on the correct source data.
    assert a.apply(p) is p
    original=canonical(p)
    assert canonical(precommit(p))==canonical(q) and canonical(p)==original
    assert precommit(q) is q
    declined=[]
    for key in ('clauses','answer38','support54','pince','strokes24','join29','memory42','omit','blocked','transferred','extra_left','no_semitone'):
        t=deepcopy(p);tr=t['round024']
        rows=t['fingering']['assignments']
        bass=next(n for n in rows if n['tick']==11520 and n['pitch']==51)
        if key in ('transferred','extra_left','no_semitone'):
            if key=='transferred':bass['transfer']=[]
            elif key=='extra_left':rows.append(dict(bass,track=1,pitch=63))
            elif key=='no_semitone':t['structure'][i]['b']+=1
            assert not list(a.proposals(t,i,a.keyaudit.clock(raw(p)[1]))),key
        else:
            if key=='clauses':tr['clauses']=[i]
            elif key=='omit':tr['omit']=[i]
            elif key=='memory42':tr[key]=dict(status='accepted')
            elif key=='blocked':t['voicelines'][i]['masked']=True
            else:tr[key]={}
            tr['evidence']=evidence(t)
            start=canonical(t)
            assert precommit(t) is t and canonical(t)==start,key
        declined.append(key)
    data['declined']=declined
    tamper=[]
    for key in ('action','finger','trajectory','voices','support','source'):
        t=deepcopy(out['trials14'])
        if key=='action':t['actions'][0]['end']+=1/960
        elif key=='finger':t['fingering']['assignments'][0]['finger']=0
        elif key=='trajectory':t['trajectory'][5]['v'][0]+=1
        elif key=='voices':t['voicelines'][5]['voices'][0]=[]
        elif key=='support':t['round024']['arrival61']['after']=[0,0]
        else:t['round024']['arrival61']['source']=''
        try:reader.verified24(t)
        except ValueError:tamper.append(key)
        else:raise AssertionError(key)
    data['tamper']=tamper
    # The next note on the same thumb leaves too little time at 150 ms.
    u=src['line28'];v=out['line28'];trace=v['round024']['arrival61'];s=trace['slot']
    (tick,m,h,b,stop),=trace['changes'];assert stop==18343
    assert a.substitution15.verify(*raw(v),v['fingering']['assignments'])
    try:a.attempt(u,raw(u),a.join29.sevenths(u,None),s,[(tick,m,h,b,18432)])
    except ValueError as err:
        assert str(err)=='fingers'
        data['overshoot']=dict(first_legal=stop,rejected=18432,error=str(err))
    else:raise AssertionError('continuous finger should reject the 150 ms alternative')
    joins={}
    for key,v in out.items():
        if 'arrival61' not in v['round024']:continue
        sent=a.join29.judge(v,{},None,None)
        assert not sent['pause_ms'] and not sent['edits'] and sent['source']==mid(v)
        rows=sent['after']['body']['physical']['rows']
        assert Counter(map(canonical,rows))==Counter(map(canonical,v['fingering']['assignments']))
        joins[key]=dict(notes=len(rows),midi=mid(v),edits=sent['edits'],pause=sent['pause_ms'])
    data['exports']=joins
    # Exercise the complete API, including actual streamed and projected exclusions.
    with install():
        hand=reader.chains(**cfg,continuation={})
    t=hand['round024'];j=t['join29']
    assert mid(hand)==mid(q)==j['source'] and not j['edits'] and not j['pause_ms']
    assert precommit(hand) is hand and canonical(hand['fingering'])==canonical(q['fingering'])
    assert not fresh()
    data['empty_continuation']=mid(hand)
    controls={}
    for key,req in [('cut',dict(continuation=dict(keep=4))),('projection',dict(continuation={},projection=projection)),
                    ('bypass',dict(anticipate=False)),('study',dict(study=dict(mode='reference')))]:
        before=reader.chains(**cfg,**req)
        with install():after=reader.chains(**cfg,**req)
        assert not fresh() and canonical(after)==canonical(before) and 'arrival61' not in after['round024']
        controls[key]=mid(after)
    data['unchanged']=controls
    with install():again=reader.chains(**cfg)
    assert not fresh() and canonical(again)==canonical(q)
    data['isolated']=True
    print(data)
    result=D/'guards.json'
    if result.exists():assert get(result)==data
    else:result.write_text(json.dumps(data,indent=1)+'\n')
if __name__=='__main__':main()
