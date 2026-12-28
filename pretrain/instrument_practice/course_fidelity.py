"""Audit only. Read the local Wolfe collection and compare actual dry voice levels."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from position_audit import ROOT, DEV, bridge, BANK
import viol_bank as v

LOCAL = v.ROOT
CACHE = LOCAL/'course-fidelity-71102.json'
MEASURE = LOCAL/'course-fidelity-measurements.json'


def capture():
    scores = json.loads(subprocess.check_output(['node',DEV/'form_test.mjs'],cwd=ROOT))
    api = bridge('viol')
    import string_player
    string_player.RESPONSE = False
    notes = []
    for name,score in scores.items():
        result = json.loads(api['realize'](json.dumps(dict(score,instrument='viol',seed=71102))))
        assert 'error' not in result
        notes.extend([[name,*n] for n in result['notes']])
    CACHE.write_text(json.dumps(notes,separators=(',',':')))


def scan(missing):
    rows = v.source(False)
    locations = set()
    for name in rows:
        if '-ord-' in name:
            continue
        r = v.inspect(name)
        if r and r['course'] and 0 <= r['m']-v.OPEN[r['course']-1] <= 7:
            locations.add((r['m'],r['course']))
    # Check embedded metadata in addition to filenames. Timestamps and adjacent
    # takes are not evidence of the string actually played.
    labels = []
    for name in rows:
        if '-ord-' not in name:
            continue
        x = (v.SRC/name).read_bytes()
        i = 12
        while i+8<=len(x):
            size = int.from_bytes(x[i+4:i+8],'little')
            if x[i:i+4] not in (b'fmt ',b'data'):
                if re.search(rb'(?i)\b(?:sul\s*[acdeg]|ordsul[acdeg]|course|string|ordopen)\b',x[i+8:i+8+size]):
                    labels.append(name)
            i += 8+size+(size%2)
    color = json.loads((BANK.parents[1]/'tasto/manifest.json').read_text())['notes']
    tasto = {(int(m),r['course']) for m,rs in color.items() for r in rs if r.get('course')}
    return dict(ordinary=len(rows), unlabelled=sum('-ord-' in n for n in rows), metadata_hits=labels,
                ordinary_locations=sorted(locations & missing), tasto_locations=sorted(tasto & missing))


def metrics(pairs):
    def quantiles(x):
        return np.round(np.percentile(x,[0,50,100]),5).tolist()
    result = {}
    for k in ('onset','body','rms','peak'):
        old,new,matched = [np.array([p[stage][k] for p in pairs]) for stage in ('old','candidate','matched')]
        result[k] = dict(before=quantiles(old),after=quantiles(new),matched=quantiles(matched),
                         db=quantiles(20*np.log10(new/old)),matched_db=quantiles(20*np.log10(matched/old)))
    result['correction_cents'] = quantiles([p['candidate']['cents'] for p in pairs])
    result['one_second_gain_db'] = quantiles([20*np.log10(p['gain']) for p in pairs])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture',action='store_true',help='Read local R106 and save the issued schedule')
    parser.add_argument('--measure',action='store_true',help='Run muted, offline Chrome through Node')
    args = parser.parse_args()
    if args.capture:
        capture()
    if args.measure:
        out = subprocess.check_output(['node',HERE/'course_fidelity.mjs'],input=CACHE.read_bytes(),cwd=ROOT)
        MEASURE.write_bytes(out)
    reference = json.loads((LOCAL/'positions-revised.json').read_text())
    assert sha256(BANK.read_bytes()).hexdigest()==reference['manifest']
    events = json.loads(CACHE.read_text())
    data = json.loads(MEASURE.read_text())
    rows,pairs = data['summary'],data['measured']
    changes = {r['index']:r for r in pairs}
    missed, before, after, changed = Counter(), Counter(), Counter(), Counter()
    for i,(event,r) in enumerate(zip(events,rows,strict=True)):
        piece,m,on,off,tag = event
        c = (tag>>1)&7
        assert (m,c,('p','mf','f')[(tag>>4)&3]) == (r['m'],r['c'],r['layer'])
        status = r['status']
        if status!='direct':
            missed[m,c,status] += 1
        substitute = i in changes
        assert substitute == ('proposed' in r)
        if substitute:
            p = changes[i]
            assert p['old']['file']==r['file'] and p['candidate']['file']==p['matched']['file']==r['proposed']
            assert status=='unknown' and c==4 and m==50 and off-on>=.45 and not tag&64
            assert abs(p['candidate']['cents'])<=100
            changed[piece] += 1
        for count,new in ((before,False),(after,substitute)):
            count['total'] += 1
            count['same_course_only' if new else status] += 1
            count['requested_layer'] += new or r['layer']==r['chosen']
            count['direct_requested_layer'] += status=='direct' and r['layer']==r['chosen']
    assert dict(before)==reference['attacks']
    sources = json.loads(BANK.read_text())['notes']
    files = {p[stage]['file'] for p in pairs for stage in ('old','candidate')}
    controls = {}
    for layer in ('50','51'):
        for r in sources[layer]:
            if r['file'] not in files:
                continue
            src = v.inspect(r['source'])
            prepared,pcm,level = v.prepare(src)
            assert prepared['hz']==r['hz'] and abs(level*r['gain']-v.TARGET[r['layer']])<1e-6
            assert np.array_equal(v.decode(r['file'],r['sha256']),pcm.astype(float)/32768)
            controls[r['file']] = dict(layer=r['layer'],source=r['source'],loop_rms=round(level*r['gain'],6),
                                        recorded_course=r.get('recordedCourse'),fret=r.get('fret'))
    assert files==set(controls)
    report = dict(seed=71102,manifest=reference['manifest'],schedule=sha256(CACHE.read_bytes()).hexdigest(),
                  before=before,after=after,changed_by_piece=changed,control=controls,
                  missing={f'{m}/{c}/{k}':n for (m,c,k),n in sorted(missed.items())},
                  scan=scan({(m,c) for m,c,k in missed}),levels=metrics(pairs),
                  by_layer={k:metrics([p for p in pairs if rows[p['index']]['layer']==k]) for k in ('p','mf')})
    print(json.dumps({k:report[k] for k in ('before','after','scan','changed_by_piece')},indent=1))
    (HERE/'course_fidelity.json').write_text(json.dumps(report,indent=1,allow_nan=False)+'\n')


if __name__=='__main__':
    main()
