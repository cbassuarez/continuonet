"""R044 post-exposure diagnosis. Use R043 data read-only. No alternative offers."""
from pathlib import Path
import json
import sys
from itertools import product
sys.path.insert(0,str(Path(__file__).resolve().parent))
import support as s

CANDIDATE='4b5e3e21d56cecb01151c155a727f66174defde664feb60fbd84ecaa1c5d159b'


def witnesses(rec,r):
    """Require literal bass, overlap with three RH keys, and no hidden gaps."""
    slot=r['slot']
    lo,t,hi=r['bounds']
    before=rec['structure'][slot]
    bass,voicing=before['b'],before['voicing']
    classes={p%12 for p in voicing+[bass]}
    assert len(classes)==4
    clock=s.clock(rec['tempo'])
    rows=[v for v in rec['rows'] if v['tick']<t and v['end']>lo]
    lower=[v for v in rows if v['track']==0 and v['pitch']==bass]
    voices=[[v for v in rows if v['track']==2 and v['pitch']%12==m%12] for m in voicing]
    matches={}
    def record(tag,a,b,pitches):
        if b<=a:
            return
        duration=clock(b)-clock(a)
        if tag not in matches or duration>matches[tag][0]:
            matches[tag]=duration,dict(ms=s.ms(duration),keys=pitches,ticks=[a,b])
    for contact in product(lower,*voices):
        x=max(lo,max(v['tick'] for v in contact))
        y=min(t,min(v['end'] for v in contact))
        if y<=x:
            continue
        pitches=[v['pitch'] for v in contact]
        labels=['classes']
        if pitches[1:]==voicing:
            labels.append('register')
        if r['anchor'] in contact:
            labels.append('classes_tied')
            if 'register' in labels:
                labels.append('register_tied')
        # Require the same literal contacts to continue. Split around any
        # other attack outside the four required classes on either hand.
        foreign=sorted((v['tick'],v['end']) for v in rows if v['pitch']%12 not in classes)
        for key in labels:
            record(key,x,y,pitches)
            u=x
            for v,w in foreign:
                record(key+'_clear',u,min(v,y),pitches)
                u=max(u,w)
            record(key+'_clear',u,y,pitches)
    out={k:v[1] for k,v in matches.items()}
    def value(k):
        return out.get(k,{}).get('ms',0)
    a=r['sides']['approach']
    assert value('register')==a['joint']['pitch']
    assert value('register_tied')==a['joint']['strict']
    assert value('classes')>=value('register')
    return out


def account(rec,job,expected):
    assert rec['recognized']==expected['approaches'] and rec['complete'] is True
    assert s.digest(json.dumps(rec['rows'],sort_keys=True).encode())==rec['fingers']
    for i in expected['approaches']:
        r=s.inspect(rec,job,i,expected['root'])
        r['witnesses']=witnesses(rec,r)
        yield r


def ms(r):
    a,b=[r['sides'][side] for side in ('approach','arrival')]
    return {**{k:r['witnesses'].get(k,{}).get('ms',0)
               for k in ('register_tied','register','classes','classes_clear','register_clear')},
            'cross_before':a['line']['held']['total'],'cross_after':b['line']['held']['total'],
            'alone':r['isolated_all']['total'],'arrival_tied':b['joint']['strict'],
            'third_gap':r['motion']['third']['signed_gap'],'sixth_gap':r['motion']['sixth']['signed_gap']}


def totals(rows):
    out={}
    for key in ('register_tied','register','register_clear','classes','classes_clear','arrival_tied'):
        values=[ms(r)[key] for r in rows]
        out[key]=dict(n=len(values),zero=values.count(0),at_least_80=sum(x>=80 for x in values))
    out['alone_over_80']=sum(ms(r)['alone']>80 for r in rows)
    return out


def exposure():
    first=s.load(s.ROOT/'local/round043/transfer/player-5e8929a885f9.json',s.PIN)
    next_read=s.load(s.ROOT/'local/round044/transfer/player-c54b40fc27ad.json',CANDIDATE)
    assert first['method']==next_read['method'] and first['frozen']==next_read['frozen']
    info=s.load(s.SOURCE/'frozen.json',first['frozen'])
    jobs=s.load(s.SOURCE/'panel.json',info['panel'])
    changed=[]
    old=[]
    new=[]
    sites=[]
    for i,(rec,q,job) in enumerate(zip(first['results'],next_read['results'],jobs,strict=True)):
        assert rec['index']==q['index']==i
        different=rec['midi']!=q['midi']
        if different:
            changed.append(i)
        else:
            assert rec['rows']==q['rows'] and rec['tempo']==q['tempo']
        design=info['designs'][job['design']]
        before=list(account(rec,job,design))
        after=list(account(q,job,design))
        old+=before
        new+=after
        if different:
            for a,b in zip(before,after,strict=True):
                assert (a['index'],a['slot'])==(b['index'],b['slot'])
                paired=dict(index=i,slot=a['slot'],before=ms(a),after=ms(b))
                if paired['after']['register_tied']<80:
                    paired['witnesses']=b['witnesses']
                sites.append(paired)
    assert changed==[72,74,90,92] and len(old)==len(new)==240 and len(sites)==10
    local=s.OUT/'exposure.json'
    local.parent.mkdir(parents=True,exist_ok=True)
    local.write_text(json.dumps(dict(before=old,after=new),sort_keys=True,allow_nan=False)+'\n')
    return dict(reference=s.PIN,candidate=CANDIDATE,local=s.digest(local.read_bytes()),
                changed=changed,before=totals(old),after=totals(new),sites=sites)


if __name__=='__main__':
    assert __debug__ and sys.dont_write_bytecode
    result=exposure()
    (s.HERE/'exposure.json').write_text(json.dumps(result,indent=1,allow_nan=False)+'\n')
    print(result['before'],result['after'])
    for pair in result['sites']:
        print(pair['index'],pair['slot'],pair['after'])
