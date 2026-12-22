"""Replay the registered grid in independent processes. Keep failed drafts."""
from hashlib import sha256
from collections import Counter
from pathlib import Path
import json
import os
import sys
import traceback

from build import ENGINE, RUN

CASES = dict(
    ground=dict(text='C3:53*4 | A2:6*4 | F2:53*4 | G2:4-3*4', key='C', meter=4,
                passes=3, finish='C3:53*4',bpm=88),
    short=dict(text='6 6 6 6 6 53',bass='G3 F3 E3 D3 C3 G2',key='G',meter=4,bpm=78),
    control=dict(text='C3:53*4',key='C',meter=4,bpm=80))
ARMS = ('baseline','pairs','ornaments')


def dump(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,default=lambda x:x.tolist())+'\n')


def run(arm):
    sys.path.insert(0,str(ENGINE))
    os.chdir(ENGINE)
    import adapter, assess10, keyaudit, reader, substitution15
    adapter.ARM = arm
    folder = RUN/arm
    folder.mkdir(exist_ok=True)
    result = {}
    for case,prompt in CASES.items():
        for seed in range(122201,122202 if case=='control' else 122205):
            label = f'{case}-{seed}'
            config = dict(prompt,seed=seed,instrument='harpsichord',timing='inegal',
                          rh_options={'school':'couperin'})
            row = result[label] = dict(config=config,passed=False)
            try:
                p = reader.chains(**config)
                data = assess10.encode(p)
                (folder/(label+'.mid')).write_bytes(data)
                dump(folder/(label+'.json'),p)
                notes,tm,q = keyaudit.decode(data)
                row['sha256'] = sha256(data).hexdigest()
                row['notes'] = len(notes)
                row['checks'] = c = dict(assess10.validate(data,p))
                assert not any(c.get(k) for k in ('missing','hard','cadential_gaps'))
                assert q==960 and substitution15.verify(notes,tm,q,p['fingering']['assignments'])
                assert p['temperament']['reference_hz']==415
                row['approaches'] = len(reader.approaches(p))
                row['passed'] = True
            except Exception:
                row['error'] = traceback.format_exc()[-1400:]
            print(arm,label,row.get('notes'),row['passed'],row.get('error','')[-250:],flush=True)
            dump(folder/'checks.json',result)


def compare():
    sys.path.insert(0,str(ENGINE))
    os.chdir(ENGINE)
    import keyaudit, micro
    def get(arm,k):
        folder = RUN/arm
        p = json.loads((folder/(k+'.json')).read_text())
        notes,t,q = keyaudit.decode((folder/(k+'.mid')).read_bytes())
        clock = keyaudit.clock(t)
        return p,notes,lambda a:clock(a)/(q*1e6)
    results = {arm:json.loads((RUN/arm/'checks.json').read_text()) for arm in ARMS}
    out = {}
    for arm in ARMS[1:]:
        count = Counter()
        changes = []
        pairs = {}
        for k,base in results['baseline'].items():
            alt = results[arm][k]
            count['complete'] += alt['passed']
            count['lost'] += base['passed'] and not alt['passed']
            if not (base['passed'] and alt['passed']):
                continue
            equal = base['sha256']==alt['sha256']
            if k.startswith('control'):
                assert equal
                continue
            count['different_midi'] += not equal
            old,ns,t = get('baseline',k)
            new,ms,u = get(arm,k)
            l = {(a,m,h) for a,b,m,h in ns}
            r = {(a,m,h) for a,b,m,h in ms}
            first = min((a for a,m,h in l^r),default=None)
            pairs[k] = dict(first_changed_tick=first,
                first_changed_seconds=t(first) if first is not None else None,
                pitches_equal=Counter((m,h) for a,b,m,h in ns)==Counter((m,h) for a,b,m,h in ms),
                bass_equal=[(a,m)for a,b,m,h in ns if h==0]==[(a,m)for a,b,m,h in ms if h==0],
                approach_delta=alt['approaches']-base['approaches'])
            count['changed_attack'] += first is not None
            if first is not None:
                assert [(a,m,h,t(a)) for a,b,m,h in ns if a<first]==[(a,m,h,u(a)) for a,b,m,h in ms if a<first]
            for x,y in zip(old['voicelines'],new['voicelines']):
                keys = x.get('keys',[])
                if len(keys)<3 or keys!=y.get('keys'):
                    continue
                a,b = x['onsets'],y['onsets']
                if a==b or a[0]!=b[0] or a[-1]!=b[-1]:
                    continue
                if any((v,m,2) not in l or (w,m,2) not in r for v,w,m in zip(a,b,keys)):
                    continue
                delta = max(abs(t(v)-u(w)) for v,w in zip(a,b))
                oa,ob = [[round(1000*(fn(j)-fn(i)),2) for i,j in zip(seq,seq[1:])]
                         for seq,fn in [(a,t),(b,u)]]
                osc = micro.pivot(keys)!=-1
                count['matched_retimed_lines'] += 1
                count['matched_retimed_oscillations'] += osc
                count['oscillation_floor_gaps'] += sum(g<=85 for g in ob) if osc else 0
                count['oscillation_gaps'] += len(ob) if osc else 0
                window = (t(a[0])-1.4,t(a[-1])+1.4)
                def context(notes,fn,seq):
                    target=set(zip(seq,keys))
                    return [(a,z,m,h,fn(a),fn(z)) for a,z,m,h in notes if fn(z)>window[0]
                            and fn(a)<window[1] and not(h==2 and (a,m) in target)]
                same = context(ns,t,a)==context(ms,u,b)
                changes.append(dict(case=k,slot=x['slot'],keys=keys,oscillation=osc,
                       start=t(a[0]),end=t(a[-1]),same_context=same,displacement_ms=round(delta*1000,3),
                       old=oa,new=ob,reviewable=bool(arm=='ornaments' and k.startswith('ground')
                       and osc and len(keys)>=5 and delta>=.020 and same)))
        out[arm] = dict(counts=count,comparisons=pairs,lines=changes)
        print(arm,count)
    dump(RUN/'playback.json',out)


if __name__=='__main__':
    if sys.argv[1]=='compare':
        compare()
    elif sys.argv[1] in ARMS:
        run(sys.argv[1])
    else:
        raise SystemExit('Use baseline, pairs, ornaments or compare')
