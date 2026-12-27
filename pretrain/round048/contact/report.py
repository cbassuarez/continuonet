"""Contrast sealed public paths. Read only the two independent capture sets."""
from collections import Counter
from pathlib import Path
import csv,io,json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from capture import jobs,MODES,sha,HERE,PIN,LOCAL
from pilot import ARCHIVE,ROUND,PLAYER


def state(r):
    if 'error' in r:return 'E'
    if r['exact_control']:return '='
    if r['status']!='explicit':return 'X'
    if r['exact_offer']:return '+'
    if any(r['unrelated']) or not r['same_reference']:return '!'
    if r['protected']:return 'P'
    if r['shared_refingered']:return 'F'
    return '?'


def summary(xs):
    out=Counter()
    for q in xs:
        out['calls']+=1
        if 'error' in q:
            out['exceptions']+=1
            continue
        out[q['status']]+=1
        out['changed_reference']+=not q['same_reference']
        out['changed_outside_keys']+=any(q['unrelated'])
        out['refingered_shared']+=bool(q['shared_refingered'])
        out['changed_clock']+=not q['tempo']
        out['changed_score']+=bool(q['score'])
        out['changed_carry']+=not q['held_intact']
        out['changed_prefix']+=q['changed_prefix']
        out['protected']+=bool(q['protected'])
        out['exact_control']+=q['exact_control']
        out['exact_offer']+=q['exact_offer']
        out['failed_join_calls']+=bool(q['dropped_joins'])
        out['failed_joins']+=len(q['dropped_joins'])
        out['lost_root_holds']+=len(q['lost_hold'])
        out['altered_root_holds']+=len(q['changed_hold'])
        out['changed_history']+=bool(q['history'])
        out['changed_other_history']+=bool(q['foreign_history'])
        out['changed_old_cue']+=bool(q['old_cue_changed'])
        out['lost_accepted_memory']+=q['dropped_memory']
    return out


def stats(rows,source):
    def get(mode):return [r[source][mode] for r in rows]
    active=[r for m in MODES[1:] for r in get(m)]
    result=dict(off=summary(get('off')),active=summary(active),
                played=summary([r for r in active if r.get('status')=='explicit']),
                declined=summary([r for r in active if r.get('status')=='declined']))
    modes={}
    for mode in MODES[1:]:
        arms=get(mode)
        clean=[r['motion'] for r in arms if r.get('exact_offer')]
        modes[mode]=dict(status=Counter(state(r) for r in arms))
        for key in ('span','reach','overlap','lift'):
            values=[r[key] for r in clean if key in r]
            if values:modes[mode][key]=[min(values),max(values)]
        if mode.startswith('held_'):
            modes[mode]['inner']=sum(k['inner'] for k in clean)
    result['modes']=modes
    return result


def save(path,data):
    if path.exists():assert path.read_bytes()==data
    else:path.write_bytes(data)


def main():
    source=(LOCAL/'checked.json').read_bytes()
    items=json.loads(source)
    assert set(items)=={j['id'] for j in jobs()}
    ordinary={k:v for k,v in items.items() if not k.startswith('reference')}
    studies={k:v for k,v in items.items() if k.startswith('reference')}
    assert len(ordinary)==44 and len(studies)==2
    assert all('base' not in v and v['judge']=='accepted' for v in items.values())
    report=dict(archive=ARCHIVE,player=PLAYER.name,captures=sha(source),panel=PIN,
                ordinary_count=len(ordinary),ordinary_unique_midi=len({v['midi'] for v in ordinary.values()}),
                ordinary_joins=sum(v['joins'] for v in ordinary.values()),
                ordinary_memory=Counter(v['memory'] or 'absent' for v in ordinary.values()),
                public=stats(ordinary.values(),'public'),direct=stats(ordinary.values(),'direct'),
                study_controls=summary([r for v in studies.values() for r in v['public'].values()]))
    csvfile=io.StringIO()
    writer=csv.writer(csvfile,lineterminator='\n')
    writer.writerow(('id','sevenths','memory','public','direct','off_failed_joins','off_lost_holds',
                     'off_changed_history','protected_offers','changed_fingers','old_cue_shift'))
    for name,q in items.items():
        off=q['public']['off']
        marks=[''.join(state(q[src][m]) for m in MODES) for src in ('public','direct')]
        describe=lambda k:' '.join(m for m in MODES if q['public'][m].get(k))
        writer.writerow((name,q['joins'],q['memory'] or '-',*marks,len(off.get('dropped_joins',[])),
                         len(off.get('lost_hold',[])),len(off.get('history',[])),
                         describe('protected'),describe('shared_refingered'),describe('old_cue_changed')))
    if ROUND=='048':
        older=json.loads((LOCAL.parent/'checked.json').read_bytes())
        same=Counter()
        for name,q in items.items():
            assert older[name]['midi']==q['midi']
            assert older[name]['direct']==q['direct'],name
            if name in studies:
                assert older[name]['public']==q['public']
                continue
            for mode,r in q['public'].items():
                assert state(r) in ('=','+'),(name,mode,r)
                assert not r['new_faults'] and not r['target_change'] and not r['changed_hold']
                assert not r['dropped_memory'] and not r['foreign_history']
                target=q['direct'][mode]
                if state(target) in ('=','+'):
                    assert (r['midi'],r['fingers'])==(target['midi'],target['fingers']),(name,mode)
                same[state(older[name]['public'][mode])+' to '+state(r)]+=1
        report['transition']=same
    save(HERE/f'cases{ROUND}.csv',csvfile.getvalue().encode())
    save(HERE/f'counts{ROUND}.json',(json.dumps(report,sort_keys=True,indent=2)+'\n').encode())
    print(ROUND,report['public']['active'],report['public']['modes'],report.get('transition'))


if __name__=='__main__':main()
