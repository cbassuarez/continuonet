"""Summarize pitch/activity invariance separately from literal clock compliance."""
from pathlib import Path
import csv,json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from compare import INSTALLED,INDEX,TABLE,UNIT
from sensitivity import HERE,OUT,MODULE,ARCHIVE,REF,digest


def counts(rows):
    requests={x['file'] for x in rows}
    by_time=[x for x in rows if x['delta_ticks']]
    changed=[x for x in by_time if x['played']]
    return dict(offers=len(rows),requests=len(requests),tried=sum(x['tried'] for x in rows),
        declined_offers=sum(x['tried'] and not x['played'] for x in rows),
        played=sum(x['played'] for x in rows),misses=len(by_time),
        short_150=sum(x['old']['short150']>0 for x in rows),short_100=sum(x['old']['short100']>0 for x in rows),
        missed_and_played=len(changed),changed_declines=sum(x['tried'] and not x['played'] for x in by_time),
        max_ms_short=round(max([0]+[max(x['old']['short150'],x['old']['short100']) for x in rows])/UNIT,9),
        strict_misses=sum(bool(x['strict']['short150'] or x['strict']['short100']) for x in rows))


def summary(rows,n):
    offers=[o for x in rows for o in x['offers']]
    groups={}
    for k in ('instrument','timing','phase'):
        groups[k]={v:counts([r for r in offers if r[k]==v]) for v in sorted({r[k] for r in offers})}
    changes={r['file']:dict(sounds=r['sounds'],declines=r['declines']) for r in rows
             if any(o['delta_ticks'] for o in r['offers'])}
    files={r['file'] for r in rows if r['offers']}
    actual=[x['sounds'] for x in rows if x['sounds']]
    return dict(requests=n,without_offer=n-len(files),files_with_offer=len(files),
        declined_requests=sum(bool(x['offers']) and not x['played'] for x in rows),
        returned_requests=sum(x['played'] for x in rows),same_midi=n-len(actual),changed_midi=len(actual),
        contacts=sum(z['contacts'] for z in actual),onsets=sum(z['onsets'] for z in actual),
        releases=sum(z['releases'] for z in actual),all=counts(offers),groups=groups,changes=changes)


def main():
    data={k:json.loads((OUT/f'{k}.json').read_bytes()) for k in ('exposed','transfer')}
    report=dict(archive=ARCHIVE,proposal=MODULE,exposed_index=INDEX,exposed_csv=TABLE,
                nearest=dict(exposed=INSTALLED,transfer=REF),unit_per_ms=UNIT,
                files={f.name:digest(f.read_bytes()) for f in sorted(HERE.glob('*.py'))},
                traces={k:digest((OUT/f'{k}.json').read_bytes()) for k in data})
    columns=['population','file','instrument','degree','slot','role','phase','timing','tried','played','delta_ticks']
    measures=['shift','scale','settled','final','settled_ms','final_ms','release_phase','return_phase']
    columns+=[f'{k}_{m}' for k in ('old','strict') for m in measures]
    with (HERE/'offers.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=columns,extrasaction='ignore',lineterminator='\n')
        writer.writeheader()
        for k,rows in data.items():
            report[k]=summary(rows,384 if k=='exposed' else 128)
            for r in rows:
                for o in r['offers']:
                    vals={f'{arm}_{m}':o[arm][m] for arm in ('old','strict') for m in measures}
                    writer.writerow(dict(o,population=k,**vals))
                    if o['delta_ticks']:
                        print(o['file'],o['slot'],o['role'],o['phase'],o['instrument'],o['played'],
                              o['delta_ticks'],o['old']['settled_ms'],o['strict']['settled_ms'],
                              o['old']['final_ms'],o['strict']['final_ms'],r['declines'])
            print(k,report[k]['all'])
    report['csv']=digest((HERE/'offers.csv').read_bytes())
    (HERE/'results.json').write_text(json.dumps(report,indent=1)+'\n')


if __name__=='__main__':
    main()
