"""Regression checks on emitted notes, with no corpus, network or audio dependency."""
from hashlib import sha256
import argparse
import json
from collections import Counter

from perform_study import HERE, ROOT, prepare, play_one
from study_bank import cases


def run(mr06):
    evidence = json.loads((HERE/'playback-checks.json').read_text())
    for name, digest in evidence['inputs'].items():
        if name.startswith('local/') and not mr06:
            continue
        assert sha256((ROOT/name).read_bytes()).hexdigest() == digest, name
    frozen = evidence['mr06' if mr06 else 'standalone']['examples']
    bank = dict(cases())
    mr = prepare(mr06)
    import assess10, keyaudit, cadence9, play, decisions, voice15
    hooks = lambda: (cadence9.plan, cadence9.classify, cadence9.excluded, cadence9.alter,
                     decisions.vocabulary, decisions.constraint, play.protect, voice15.Player.finger)
    initial = hooks()

    def take(name, *, steps='learned', left='off', landings=None, **updates):
        packet = dict(config=dict(bank[name], **updates), steps=steps, left=left,
                      landings=landings or {}, study='312' if name=='312' else '')
        try:
            p = play_one(packet, mr)
        finally:
            assert initial == hooks()
        when = ('base' if steps=='off' else 'steps') if left=='off' else left
        if not (updates or landings) and name in frozen and when in frozen[name]:
            assert p['specials']['midi']==frozen[name][when], (name,when)
        return p

    def decode(p):
        return keyaudit.decode(assess10.encode(p))[:2]

    def roles(p):
        return p['cadential']['tonus']

    def reject(name, choice, reason):
        try:
            take(name, landings=choice)
        except ValueError as e:
            assert reason in str(e), str(e)
        else:
            raise AssertionError('Accepted incompatible request')

    major, minor = [take('gcf-'+x) for x in ('major','minor')]
    (aa, ta), (bb, tb) = map(decode,(major,minor))
    assert ta == tb
    for old, new, mid in ((aa,bb,71), (bb,aa,70)):
        changed, = list((Counter(old)-Counter(new)).elements())
        assert changed[0] == 3840 and changed[2:] == (mid,2)
        assert any(t==3840 and h==0 and m==43 for t,u,m,h in old)
    assert sorted((t,u,h) for t,u,m,h in aa)==sorted((t,u,h) for t,u,m,h in bb)
    for p, degree, key in [(major,'V',71),(minor,'v',70)]:
        r, = roles(p)
        assert r['degree']==degree and r['explicit']
        assert r['connected']==[[67,67],[72,key],[77,74]]
        p = take('tonus',text='C3:53*2 Ab2:763*2 | G2:5*2 C3:53*2',landings={2:degree})
        r, = roles(p)
        assert r['degree']==degree and r['connected'][1][1]==key
        assert r['primary']=='Cm' and p['sig']==-3 and p['bass'][-1][0]==48
        assert any(t>=5760 and m%12==3 and h==2 for t,u,m,h in decode(p)[0])
    reject('gcf-major',{2:'v'},'conflicts')
    reject('gcf-minor',{1:'V'},'root-position')
    assert not roles(take('gcf-major',landings={2:'pass'}))
    for source in ('plain','passing','chromatic','ninfa','dance-814'):
        assert not roles(take(source))
    assert take('plain')['specials']['midi']==take('plain',steps='off')['specials']['midi']
    suspension = take('suspension')
    r, = roles(suspension)
    assert r['route']=='suspended-mi'
    f, g = r['connected'][0]
    sus = decode(suspension)[0]
    assert any(m==g and t<1920 and u==2880 and h==2 for t,u,m,h in sus)
    assert any(m==f and t==2880 and u==3840 and h==2 for t,u,m,h in sus)
    largo = take('largo')
    change, = roles(largo)
    assert change['degree']=='V' and change['continuation']=={'at':7,'degree':'v'}
    for beat, pc in [(6,11),(7,10)]:
        assert any(beat*960<=t<(beat+1)*960 and m%12==pc and h==2
                   for t,u,m,h in decode(largo)[0])
    for name, degree in [('phinot-35','V'),('phinot-115','v'),('padovano-37','v'),('padovano-203','V')]:
        row, = roles(take(name))
        assert row['degree']==degree and row['route']=='mi' and row['connected']

    take('312',steps='off')
    s = take('312')
    assert [x['at'] for x in roles(s)]==[9,21,33,45]
    assert [a['arrival'] for a in s['cadential']['hemiolas']]==[21,45]
    for row in roles(s):
        assert row['route']=='mi' and row['degree']=='V'
        assert any(x%12==4 and y==x+2 for x,y in row['connected'])

    # Different tonic, a local fifth and a cadence transposed away from the study bank.
    short = take('tonus',text='F3:53*2 Db3:763*2 | C3*4',key='Fm',seed=1009,landings={2:'v'})
    assert roles(short)[0]['third']==3 and roles(short)[0]['local_pc']==0
    local = take('tonus',text='C3:53*2 D3:#3*2 | G2:5*4',seed=1009,landings={2:'V'})
    assert roles(local)[0]['route']=='local-fifth'
    repeat = take('return-813',seed=1009,passes=3)
    assert len(repeat['bass'])==24 and len(roles(repeat))==3
    for name in ('safe-low','312','short-turn','return-813'):
        p, q = (take(name,steps='off',left=policy) for policy in ('off','keyboard'))
        (a, t), (b, u) = map(decode,(p,q))
        assert u==t and [x for x in a if x[3]==2]==[x for x in b if x[3]==2]
        event = q['bass_turn']['selected']
        if name in ('safe-low','312'):
            assert a==b and event is None
            continue
        chosen, = [r for r in q['bass_turn']['decisions'] if r['event']==event]
        first, lower, back = chosen['notes']
        assert first[2]==back[2]>=48 and lower[2]<first[2] and first[1]<lower[0]<lower[1]<back[0]
        assert all(tuple(n)+(h,) in b for n,h in zip(chosen['notes'],(0,1,1)))
        assert len(b)==len(a)+2
    print('Passed V/v, retained G, suspension, fifth approaches, 3.12, returns, bass and no-op tests.')


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--mr06',action='store_true')
    run(parser.parse_args().mr06)
