"""Publish aggregate priors and a pointer ledger for local use."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json, sys
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from fit import signatures
from scan import DATA, selection, ROOT

def distribution(table, vocabulary, smooth=0.0):
    raw = {k:table.get(k,[0])[0] for k in vocabulary}
    total = sum(raw.values())
    assert abs(total-1)<1e-6
    result = {k:round((1-smooth)*v/total+smooth/len(raw),12) for k,v in raw.items()}
    top=max(result,key=result.get)
    result[top] = round(1-sum(v for k,v in result.items() if k!=top),12)
    assert min(result.values())>0 and abs(sum(result.values())-1)<1e-11
    return result

def main():
    pop = json.loads((HERE/'law54.json').read_text())['broad.change.4']
    out = dict(contour=distribution(pop['contour'],signatures(4),.05),
               rates=distribution(pop['rates'],('2','4','6')),copy=.5)
    # Reopen the group inventory for source attribution only.
    x=json.loads((DATA/'counts.json').read_text())
    active = {k for k,r in x['groups'].items() if k.startswith('fit|')
              and any(s.startswith('broad/4/') and '/change/' in s for s in r)}
    assert len(active)==pop['groups']==32
    files=sorted((row['file'],row['license']) for row,k in selection() if k in active)
    ledger='pretrain/round026/banks/editions.json'
    credit=dict(study='Written upper broken-chord rank probabilities, local research',
        source='PDMX, Phillip Long, Zachary Novack, Julian McAuley and Taylor Berg-Kirkpatrick',
        release='https://doi.org/10.5281/zenodo.15571083', ledger=ledger,
        ledger_sha256=sha256((ROOT/ledger).read_bytes()).hexdigest(),
        terms={'cc-zero':'https://creativecommons.org/publicdomain/zero/1.0/',
               'publicdomain':'https://creativecommons.org/publicdomain/mark/1.0/'},
        catalogue_ids_by_declaration={lic:[k for k,v in files if v==lic]
                                    for lic in sorted(set(v for _,v in files))},
        scope='All retained editions in contributing groups, including any without an eligible change. Archive declarations only. No scores, performances or note sequences.',
        counts=dict(changes=pop['transitions'],groups=pop['groups'], composers=pop['composers']),
        method='Equal work groups within composer, equal composers. Ascending key ranks, four even attacks. Rates per quarter. 5% uniform contour smoothing. Half-copy weight fixed before evaluation.')
    for path,value in [('rhythm54.json',out),('credits54.json',credit)]:
        p=HERE/path
        p.write_text(json.dumps(value,sort_keys=True,indent=1)+'\n')
        print(sha256(p.read_bytes()).hexdigest(),path)
if __name__=='__main__':
    main()
