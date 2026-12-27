"""Compact record of every tested seed, legal event, return response, and divergence."""
from pathlib import Path
import json,sys
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
import screen as s

def read(name):return json.loads((s.OUT/name).read_bytes())
def score(section,screen):
    path=s.OUT/f'{section}.jsonl'
    rows=[json.loads(t) for t in path.read_text().splitlines()]
    assert [(r['seed'],r['event'],r['mode']) for r in rows]==[
        (seed,v['local'],v['mode']) for seed,v in screen if 'mode' in v]
    played=[r for r in rows if 'error' not in r]
    def has(p):return any(st in ('same flag','changed') for st in p['tried'].values())
    report={}
    for event in sorted({r['local']for _,r in screen}):
        subset=[r for _,r in screen if r['local']==event]
        validated=[r for r in played if r['event']==event]
        changes=[r for r in validated if r['decision']]
        report[event]=dict(hosts=len(subset),legal=sum(map(has,subset)),activity=sum('mode'in v for v in subset),
              played=len(validated),offered=sum(bool(r['plain']['target']) for r in validated),
              different_draw=len(changes),different_midi=sum(r['different'] for r in validated),
              different_pitches=sum(r['changed_target'] for r in validated),
              verified_winners=sum(r['positive'] for r in validated))
    details=[]
    for r in played:
        if section=='primary' or r['decision'] or r['different']:
            f=f"proof-{r['seed']}-{r['event']}.json"
            detailed=read(f)
            assert detailed['cancel_replay']
            for k in ['later_diff','earlier_diff']:
                rows_changed=detailed[k].pop('fingers')
                detailed[k]['changed_finger_rows']=[len(ns) for ns in rows_changed]
            details.append(detailed)
    return dict(by_event=report,screened=len(screen),legal=sum(has(v)for _,v in screen),changed=len(rows),
        changed_seeds=len({r['seed'] for r in rows}),modes=Counter(r['mode']for r in rows),
        declined_reason_counts=Counter(v for _,r in screen for v in r['tried'].values()
                                      if v not in ('changed','same flag')),
        failures=[r for r in rows if 'error' in r],
        compared=len(played),different_decision=sum(r['decision']for r in played),
        different_midi=sum(r['different']for r in played),verified_winners=sum(r['positive']for r in played),
        distinct_winner_pairs=len({(r['plain']['sha'],r['stroke']['sha']) for r in played if r['positive']}),
        same_close=sum(r['plain']['hand']==r['stroke']['hand'] for r in played),details=details)
def main():
    rows=[read(f'{seed}.json') for seed in s.SEEDS]
    primary=[(r['seed'],r['primary']) for r in rows if 'primary' in r]
    extra=[(seed,r) for seed,_ in primary for r in read(f'extra-{seed}.json')]
    out=dict(zip=s.PIN,panel=s.sha(s.PANEL),plan=s.sha(s.D/'PLAN.md'),first=s.A,second=s.B,
        first_seeds_inclusive=[s.SEEDS[0],s.SEEDS[-1]],declined_first=[r for r in rows if 'error' in r],
        primary=score('primary',primary),discovery=score('explore',extra),same_midi_history_only=read('tails.json'))
    (s.D/'results.json').write_text(json.dumps(out,indent=1,allow_nan=False)+'\n')
    for name in ['primary','discovery']:
        print(name,out[name]['by_event'])
        for r in out[name]['details']:
            print(r['seed'],r['earlier_event'],r['return_movements'],r['interrupted'])
if __name__=='__main__':main()
