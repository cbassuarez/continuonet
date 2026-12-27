"""Aligned observations. Source materials and individual rows are never bundled."""
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys

import returns25 as runtime

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LOCAL = ROOT/'local'
OUT = LOCAL/'round025/returns'
STAFF = LOCAL/'pretrain/round-011/data'
PINS = {
    HERE/'PLAN.md':'c8ca6461ae0d5fb9928db9d89d94c6bed26797e94daccaabd36c41b503e8d8e1',
    LOCAL/'work/acord.zip':'4cb6efca4bb28b596aa97934e41084909b1fd7bb43e2caa0c11f1e9e04dbfe8c',
    LOCAL/'work/aligned.json':'ba605458b160fabceb1692aaa047043f9b1a34dab3abdd76b483834e6a6a3c7f',
    LOCAL/'rhythm/micro-05/performance/cells.jsonl':'f1c8b110225027a091f315f7f8b1d6b69f0de8f2bb3b4a79abab0c502368da03',
    STAFF/'train-staff.json.gz':'49f919ca42b8d60e2dd7774d12592a63240709290e7bdc326d964aae9be3ccbd',
    STAFF/'dev-staff.json.gz':'331cc929c2d2fedbedec67872e309dd3aaf780e363955d5925f0058099d6d18b',
    STAFF/'test-staff.json.gz':'a644881ecd46c0b350089b5af30fe637c74a48476b9ee93f88efdbf98bc40493'}


def verify():
    for p,d in PINS.items():
        assert sha256(p.read_bytes()).hexdigest()==d,p


def performed():
    sys.path.insert(0,str(ROOT/'pretrain/microrhythm'))
    import pair_scan as scan
    from placement_performance import signatures
    archive = LOCAL/'work/acord.zip'
    midi = scan.align.readzip(archive)[1]
    archive_score = scan.scores(archive)
    bars = scan.bar_map(archive)
    signatures,_ = signatures()
    anchors = json.loads((LOCAL/'work/aligned.json').read_bytes())
    valid = {}
    with (LOCAL/'rhythm/micro-05/performance/cells.jsonl').open() as f:
        for cell in map(json.loads,f):
            key = cell['work'],cell['player'],cell['take'],cell['position']
            assert key not in valid
            valid[key] = cell
    assert len(midi)==len(anchors)==175
    # Pick the cue from the complete WRITTEN bass. Absence in one take cannot
    # make us fall back to an earlier observed positive or negative.
    score, matches, denom = {},{},defaultdict(Counter)
    for work,events in archive_score.items():
        for i,e in enumerate(events):
            bar,beat,_ = scan.metric(bars[work],e['on'])
            n,d = signatures[work,bar]
            meter = f'{n}/{d}'
            x = runtime.written(e['d'],beat,meter)
            score[work,i] = dict(bass=e['b'],duration=e['d'],beat=beat,meter=meter,multi=e['multi'],
                                 code=(e['b'],e['d'],meter,*x[2:]),figures=e['figs'])
        for i in range(runtime.MIN_LAG,len(events)-1):
            s = score[work,i]
            if s['multi']:
                continue
            denom[work]['targets']+=1
            for lag in range(runtime.MIN_LAG,min(runtime.MAX_LAG,i)+1):
                t = score[work,i-lag]
                if not t['multi'] and t['code']==s['code']:
                    matches[work,i] = i-lag
                    denom[work]['written_pairs']+=1
                    break
    flags = {}
    for take in anchors:
        tag = take['piece'],take['player'],take['take']
        w = tag[0]
        keys = midi[tag]
        ids,times = scan.verified(archive_score[w],take['groups'],keys)
        bass = set(ids)
        seq = flags[tag] = {}
        for i,(a,b,q,d) in scan.spans(archive_score[w],times):
            s = score[w,i]
            c = valid.pop((*tag,i))
            assert (c['bass'],c['written'],c['meter'],c['quarter_offset'])==(
                s['bass'],s['duration'],s['meter'],s['beat'])
            assert (c['on'],c['end'],c['anchors'])==(a,b,ids[i:i+2])
            if s['multi']:
                continue
            attacks = [(keys[j][0],(keys[j][1]-a)*1000)
                       for j in range(ids[i]+1,ids[i+1]) if j not in bass]
            seq[i] = runtime.activity(s['bass'],(b-a)*1000,attacks)
    assert not valid
    records=[]
    for (w,player,take),sequence in sorted(flags.items()):
        for i in sorted(sequence):
            j = matches.get((w,i))
            if j is None:
                continue
            denom[w]['anchored_targets']+=1
            if j not in sequence:
                denom[w]['missing_old']+=1
                continue
            if any(k not in sequence for k in range(i-4,i)):
                denom[w]['missing_recent']+=1
                continue
            s,t = score[w,i],score[w,j]
            # A wrong cue should have similar exposure and be in the same
            # performance. Pick from strictly older observations outside the recent four.
            possible = [k for k in sequence if 8<=i-k<=64 and score[w,k]['code']!=s['code']]
            wrong = min(possible,key=lambda k:(score[w,k]['duration']!=s['duration'],
                              score[w,k]['code'][2:]!=s['code'][2:],abs(k-j),k), default=None)
            alternatives = sorted(u for k,p,u in flags if k==w and p==player and u!=take)
            other = next((u for u in [a for a in alternatives if a>take]+[a for a in alternatives if a<take]
                          if j in flags[w,player,u]),None)
            long = [sequence[k] for k in sequence if k<i-4 and k!=j]
            clean = lambda k:(score[w,k]['bass'],score[w,k]['duration'],score[w,k]['figures'])
            same_context = (j>0 and all(clean(j+k)==clean(i+k) for k in (-1,0,1)))
            recent = [sequence[k] for k in range(i-4,i)]
            records.append(dict(work=str(w),player=player,take=take,split=scan.SPLIT[w],event=i,source_event=j,
                duration=s['duration'],beat=s['beat'],meter=s['meter'],y=sequence[i],old=sequence[j],
                lag=i-j,recent=recent,rate=(sum(long)+1)/(len(long)+2),other_take=other,
                other=flags[w,player,other][j] if other else None,wrong_event=wrong,
                wrong=sequence.get(wrong),same_phase=t['beat']==s['beat'],same_figures=t['figures']==s['figures'],
                same_context=same_context))
            denom[w]['included']+=1
    return records,dict(denom)


def written():
    rows=[]
    for split in ('train','dev','test'):
        blocks = json.loads(gzip.decompress((STAFF/(split+'-staff.json.gz')).read_bytes()))
        for w in blocks:
            if w['role']!='key':
                continue
            beats = w['beats']
            previous = None
            for index,p in enumerate(w['passes']):
                # Already normalized beat coordinates. No invented physical clock.
                flags = [int(any(k+.20<=a<k+.80 for _,a,_ in bar))
                         for bar in p['bars'] for k in range(beats)]
                lag=len(flags)
                assert 8<=lag<=64
                if previous and p['count']:
                    assert len(previous)==lag
                    # Omitted sections or copies can separate annotated statements.
                    # Never use them as recent context in the first four beats.
                    for k in range(4,lag):
                        past = flags[k-4:k]
                        rows.append(dict(work=w['id'],group=w['group'],player=w['composer'],split=split,event=index*lag+k,
                            source_event=(index-1)*lag+k,lag=lag,old=previous[k],recent=past,y=flags[k],
                            wrong=previous[(k+lag//2)%lag],duration=1.,meter=beats,beat=k%beats))
                previous=flags
    return rows


def support(rows):
    return dict(n=len(rows),pairs=len({(r['work'],r.get('group'),r['event'],r['source_event']) for r in rows}),
                works=len(set(r['work'] for r in rows)),players=len(set(r['player'] for r in rows)))


def by_lag(rows):
    return {str(k):support([r for r in rows if r['lag']==k]) for k in sorted({r['lag'] for r in rows})}


if __name__=='__main__':
    verify()
    records,counts=performed()
    print(counts)
    for source,data in [('played',records),('score',written())]:
        for split in ('train','dev','test'):
            part=[r for r in data if r['split']==split]
            print(source,split,support(part),Counter(r['lag'] for r in part))
