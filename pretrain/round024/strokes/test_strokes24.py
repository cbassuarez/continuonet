"""End-to-end positive and destructive controls using exactly one frozen player."""
from copy import deepcopy
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def checks():
    import keyaudit, reader, strokes24 as st
    from panel import config
    from r024 import ledger24
    passed = []
    def reject(name, call):
        try:
            call()
        except (ValueError,AssertionError):
            passed.append(name)
            return
        raise AssertionError('Unexpected acceptance: '+name)
    def check(name, ok):
        if not ok:
            raise AssertionError(name)
        passed.append(name)

    # These are feasibility examples, separate from the fresh-seed panel.
    p = reader.chains(**config('carry',24816))
    original = ledger24.fingerprint(p)
    source = reader.verified24(p)
    off = st.apply(p)
    check('off-identical',st.verify(off)==source and reader.performance(off)==reader.performance(p))
    check('off-detached',off is not p and off['actions'] is not p['actions'])
    reject('unknown-mode',lambda:st.apply(p,'more'))
    for event in (True,-1,len(p['bass'])):
        reject('wrong-event-'+str(event),lambda:st.apply(p,'passing',event=event))
    decline = st.apply(p,'passing',event=8)
    check('arrival-fixed',st.verify(decline)==source and decline['strokes24']['declines']==[
        dict(slot=8,event=8,reason='cadence')])
    reject('no-stacking',lambda:st.apply(off,'alternate'))
    for name,cfg in (('off',dict(florid=0)),('light',dict(light=[6])),
                     ('omitted',dict(rh_options={'omit':[6]}))):
        control = reader.chains(**dict(config('carry',24816),**cfg))
        q = st.apply(control,'alternate',event=6)
        check('guard-'+name,st.verify(q)==reader.verified24(control) and
              q['strokes24']['declines']==[dict(slot=6,event=6,reason='omitted')])
    divided = reader.chains(**config('figure',24021))
    q = st.apply(divided,'alternate',event=4)
    check('divided',not q['strokes24']['applied'] and len(q['strokes24']['declines'])==2
          and all(r['reason']=='divided figure' for r in q['strokes24']['declines']))
    held = reader.chains(**config('carry',24808))
    cases = {}
    for mode in st.MODES[1:]:
        carry = mode.startswith('held_')
        base,event = (held,2) if carry else (p,6)
        q = st.apply(base,mode,event=event)
        entry = q['strokes24']
        check(mode+'-applied',entry['applied']==1 and entry['change']['event']==event)
        result = st.verify(q)
        check(mode+'-roundtrip',result==st.verify(json.loads(ledger24.canonical(q))))
        check(mode+'-replay',ledger24.fingerprint(q)==ledger24.fingerprint(st.apply(base,mode,event=event)))
        record = reader.performance(q)
        cut = entry['change']['cut']
        notes,tempo,ppq = keyaudit.decode(result)
        # Independent microsecond integration, with no recording lead-in.
        def ms(t):
            total = 0
            for j,(at,pulse) in enumerate(tempo):
                nxt = min(t,tempo[j+1][0]) if j+1<len(tempo) else t
                total += max(0,nxt-at)*pulse
            return total/(1000*ppq)
        obs = entry['change']['observed']
        for r in obs['attacks']+obs['carried']:
            measured = record['contacts'][r['action']]
            a,b,m,h = [measured[k] for k in ('start','stop','pitch','track')]
            assert (a,b,m,h) in notes and m==r['pitch'] and h==r['track']
            assert abs(ms(a)-ms(cut)-r['on_ms'])<.001 and abs(ms(b)-ms(cut)-r['off_ms'])<.001
        check(mode+'-clock',obs['attacks'][0]['on_ms']>0)
        cases[mode] = q
    check('independent',ledger24.fingerprint(p)==original)
    def obs(mode):
        return cases[mode]['strokes24']['change']['observed']
    check('same-carry',obs('held_up')['carried']==obs('held_down')['carried'])
    check('opposite', [r['pitch'] for r in obs('held_up')['attacks']]==
          [r['pitch'] for r in reversed(obs('held_down')['attacks'])])
    check('dissonance',obs('crush')['overlap_ms']>30 and obs('passing')['overlap_ms']<0)
    check('pass-native',cases['passing']['strokes24']['change']['sonority']['role']=='passing')
    check('lifted',len(obs('alternate')['lifts_ms'])==2 and min(obs('alternate')['lifts_ms'])>=70)
    check('left',obs('redistribute')['attacks'][0]['track']==1 and
          obs('redistribute')['attacks'][0]['role']=='support')

    # Remove a real held note, the dissonance, or the returning sweep from a ledger.
    # Exercise the independent shape check even before any digest comparison.
    for mode,remove in (('held_up',-1),('crush',2),('passing',1),('alternate',5)):
        q = cases[mode]
        report = reader.performance(q)
        change = q['strokes24']['change']
        idx = (obs(mode)['attacks'][remove] if remove>=0 else obs(mode)['carried'][0])['action']
        report['contacts'].pop(idx)
        reject('missing-'+mode,lambda:st._observed(q,report,mode,change))
    for k in ('up','down','rasgueado'):
        pp = reader.chains(**dict(config('carry',24816),study={'mode':k}))
        reject('preexisting-'+k,lambda:st.apply(pp,'alternate'))
    for mode in ('held_down','passing','alternate','redistribute'):
        q = deepcopy(cases[mode])
        q['strokes24'] = deepcopy(q['strokes24'])
        q['strokes24']['mode'] = 'off'
        reject('detached-'+mode,lambda:st.verify(q))
    q = deepcopy(cases['crush'])
    q['strokes24']['change']['observed']['overlap_ms']=0
    reject('sealed-evidence',lambda:reader.verified24(q))
    # Even a freshly re-digested incorrect claim fails the decoded timing comparison.
    q['round024']['evidence'] = ledger24.evidence(q)
    reject('observed-overlap',lambda:st.verify(q))
    for name in ('action','finger','clock','events','checks'):
        q = deepcopy(p)
        if name=='action':
            q['actions'][0]['end']+=.05
        if name=='finger':
            q['fingering']['assignments'][0]['finger']=0
        if name=='clock':
            q['trajectory'][0]['mpb']+=1
        if name=='events':
            q['events'][0][1]+=.01
        if name=='checks':
            q['mr06']['checks']['summary']['hard']=1
        reject('bad-source-'+name,lambda:st.apply(q,'alternate'))
    return passed


def test_strokes24():
    if str(HERE) not in sys.path:
        sys.path.insert(0,str(HERE))
    from panel import isolated
    passed = isolated('test_strokes24')
    print(len(passed),'checks passed')


if __name__=='__main__':
    if sys.argv[1:]==['--inside']:
        sys.path[:0]=[str(Path.cwd()),str(HERE)]
        print(json.dumps(checks()))
    else:
        test_strokes24()
