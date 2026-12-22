"""Audit longer alternations embedded in the MR06 players' committed strand."""
from pathlib import Path
from hashlib import sha256
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'local/rhythm/micro-06'
sys.path.insert(0,str(OUT.parent/'micro-05/player'))
import keyaudit

MELODIC = {'print','practice','upper','lower','trill','turn'}


def scan(path,seed,expected):
    p = json.loads((path/'performance.json').read_text())
    data = (path/'piece.mid').read_bytes()
    audit = json.loads((path/'audit.json').read_text())
    digest = sha256(data).hexdigest()
    assert p['seed']==seed and digest==audit['midi']
    if expected:
        assert digest==expected
    ns,tempo,q = keyaudit.decode(data)
    assert q==960 and keyaudit.scan(ns,tempo,q)['passed']
    clock = keyaudit.clock(tempo)
    def sec(t):
        return clock(t)/(q*1e6)
    tags = {(round(a['on']*q),round(a['end']*q),a['m'],
             0 if a['bass'] else 2 if a['hand']=='R' else 1):a for a in p['actions']}
    assert sorted(tags)==ns and len(ns)==len(p['actions'])
    strand = [(a,b,m,tags[a,b,m,h]['i']) for a,b,m,h in ns
              if h==2 and tags[a,b,m,h]['kind']=='strand']
    solid,other = [],[]
    for v in p['voicelines']:
        if v.get('type') in MELODIC:
            continue
        line = [(a,b,m) for a,b,m,i in strand if i==v['slot']]
        keys = [m for a,b,m in line]
        def linked(i):
            a,b,m = line[i-1]
            t,u,n = line[i]
            return -.020<=sec(t)-sec(b)<=.065 and .045<=sec(t)-sec(a)<=.36
        candidates = []
        for j in range(len(line)-4):
            if abs(keys[j+1]-keys[j]) not in (1,2) or not linked(j+1):
                continue
            k = j+2
            while k<len(line) and keys[k]==keys[k-2] and linked(k):
                k+=1
            if k-j>=5:
                candidates.append((j,k))
        used = set()
        for j,k in sorted(candidates,key=lambda z:(z[0]-z[1],z[0])):
            if used.intersection(range(j,k)):
                continue
            used.update(range(j,k))
            ticks,off,pitches = map(list,zip(*line[j:k]))
            onset = [sec(t) for t in ticks]
            gaps = [b-a for a,b in zip(onset,onset[1:])]
            tail = []
            for t in range(k,min(k+3,len(line))):
                if not linked(t):
                    break
                tail.append(line[t])
            rec = dict(slot=v['slot'],count=k-j,keys=pitches,onsets=ticks,off=off,
                       midi_s=onset,start=round(.13+onset[0],6),end=round(.13+sec(off[-1]),6),
                       gaps_ms=[round(x*1000,3) for x in gaps],
                       tail=tail,soprano_cycle=bool(v.get('soprano_cycle')))
            (solid if max(gaps)<=.210 else other).append(rec)
    solid.sort(key=lambda r:r['start'])
    return dict(seed=seed,sha256=digest,passed=audit['passed'],strand_contacts=len(strand),
                slots=sorted({x['slot'] for x in solid}),runs=solid,slower=other)


def main():
    report = dict(notes=[
        'One maximal nonoverlapping run of at least five adjacent alternating key attacks per contiguous body. Count distinct slots to avoid multiplying a compound figure. Slot numbers are zero based.',
        'Only actual right-hand strand contacts within a slot, excluding print, practice, upper, lower, trill and turn. Full MIDI onsets, lifts, keys and tracks must equal the saved actions. Other concurrent voices can sound.',
        'One or two semitones. Adjacent gaps 45 to 210 ms, release separation from 20 ms overlap to 65 ms silence. Slower alternations up to 360 ms are separate and may be measured divisions. These motifs do not prove ornament intent.',
        'Onsets and off use 960 ticks per quarter. Tail gives up to three following linked contacts as onset, release and key, outside the count. MIDI seconds use the file tempo map. Start and end include the standard 130 ms rendering lead-in.'],
        exercises={})
    for uid in ('45','44','38','36','312','51c'):
        folder = OUT/uid
        choice = json.loads((folder/'selected.json').read_text())
        pair = report['exercises'][uid] = {}
        for mode in ('selected','free'):
            original = mode=='selected'
            path = folder/(str(choice['seed']) if original else mode)
            row = pair[mode] = scan(path,choice['seed'],choice['sha256'] if original else None)
            print(uid,mode,row['passed'],[(r['slot'],r['count'],r['start']) for r in row['runs']])
    (OUT/'strand-check.json').write_text(json.dumps(report,indent=1)+'\n')


if __name__=='__main__':
    main()
