"""Descriptive controls only. These vocal polyphonies have no editorial HC labels."""
import argparse
from collections import defaultdict
from pathlib import Path
from statistics import mean
from zipfile import ZipFile
import json

from keyboard import ROOT
from cadence_sources import OUT, OLD, PPQ
from cadence_source_crim import read


def window(t, parts, width=4):
    start = t-width*PPQ
    attacks = {k:[(n.on/PPQ-t/PPQ,n.midi) for n in notes if start<n.on<t]
               for k,notes in parts.items()}
    sounding = {k:sum(max(0,min(t,n.end)-max(start,n.on)) for n in ns) for k,ns in parts.items()}
    assert all(v<=width*PPQ for v in sounding.values())
    return dict(distinct=len({on for seq in attacks.values() for on,m in seq}),
                attacks=sum(map(len,attacks.values())),lines=len(parts),
                full_lines=sum(v==width*PPQ for v in sounding.values()),
                busiest=max(map(len,attacks.values())))


def run(inputs, archive):
    ledger = json.loads((ROOT/'player/REENTRY-CREDITS.json').read_text())['scores']
    cases = defaultdict(list)
    for v in json.loads((inputs/'crim-verticals.json').read_text()):
        if v['fifth_proxy'] and v['complete']:
            cases[v['source']].append(v)
    results = []
    with ZipFile(archive) as z:
        for name,examples in cases.items():
            bass, parts, pos = read(z.read(name),ledger['crim/'+name])
            final = bass[-1]
            for v in examples:
                at = round(v['offset']*PPQ)
                assert (v['bass'][1]-final.midi)%12==7
                p, = [i for i,n in enumerate(bass) if n.on==at]
                assert [n.midi for n in bass[p-1:p+1]]==v['bass']
                assert sorted(n.midi for ns in parts.values() for n in ns
                              if n.on<=at<n.end)==v['upper']
                results.append(dict(source=name,work=v['work'],measure=v['measure'],quality=v['quality'],
                        fifth=window(at,parts),ending=window(final.on,parts),rest_after=v['all_rest'],
                        terminal_measure=pos[final.on][0], bass_final=final.midi))
    assert len(results)==12 and len({r['work'] for r in results})==6
    groups = {}
    for q in ('M','m','both'):
        grouped = defaultdict(lambda:defaultdict(list))
        for r in results:
            if q=='both' or q==r['quality']:
                grouped[r['work']][r['source']].append(r)
        def score(k):
            return mean(mean(mean(r[k]['distinct'] for r in rs) for rs in movements.values())
                        for movements in grouped.values())
        groups[q]=dict(works=len(grouped),fifth=round(score('fifth'),4),ending=round(score('ending'),4))
    return dict(quarters=4,distinct_upper_onsets=groups,cases=results)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--data',type=Path,default=OUT)
    parser.add_argument('--archive',type=Path,default=OLD/'round-009/sources/mei4.zip')
    parser.add_argument('--out',type=Path,required=True)
    opt=parser.parse_args()
    result=run(opt.data,opt.archive)
    print(result['distinct_upper_onsets'])
    opt.out.write_text(json.dumps(result,indent=2)+'\n')
