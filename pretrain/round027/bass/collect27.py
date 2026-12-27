"""Re-observe written upper occupancy beside S01/R024 exposed keyboard bass attacks."""
from collections import Counter, defaultdict
from fractions import Fraction as Q
from hashlib import sha256
import gzip
import json
from pathlib import Path
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / 'local/round027/bass'
sys.path.insert(0, str(ROOT))
from pretrain.round026.banks import scores
from pretrain.specials.left import extract

EDITIONS = ROOT/'pretrain/round026/banks/editions.json'
PINS = {
    EDITIONS: 'd2c2420b396d4f973eda5dccada503e722f1ce77af7d1c0622dc7b7b110b784b',
    Path(extract.__file__): '536c5fd3666de2687e1d545e531eade7ec20ecd7d4ac23b9e64c984d361a1c08',
    ROOT/'pretrain/specials/left/sources.json': 'b7908b4aba4bb0766aa83f5fd7b952aa1427d9aeeac520b2531297bcebdaa194',
}
OLD = 'b1ec2360477897111768d91f214a6fd55d1351718ad57b77e8b927d39ea16ab8'
BANK = 'c2dbb74f2b3d374d8da432f3020aab3ac9209f8b8a52a8e7c6127bbbc69abce0'


def refs():
    records = defaultdict(list)
    for raw, digest in (
        ((extract.DATA/'rows.jsonl').read_bytes(), OLD),
        (gzip.decompress((ROOT/'local/round024/bank/events.jsonl.gz').read_bytes()), BANK)
    ):
        assert sha256(raw).hexdigest() == digest
        for line in raw.splitlines():
            r = json.loads(line)
            if r.get('domain', 'keyboard') == 'keyboard' and r.get('side', 'lower') == 'lower':
                records[r['file']].append((r['x'], r['label']))
    return records


def upper(t, duration, key, heads):
    """Use half-open quarter units. Tied heads count as presence only."""
    start = held = inside = 0
    gap = None
    for a, b, pitch, tied in heads:
        if b <= t or a >= t+min(duration, Q(1,2)):
            continue
        gap = min(gap, pitch-key) if gap is not None else pitch-key
        if a < t or tied:
            held += 1
        elif a == t:
            start += 1
        else:
            inside += 1
    return dict(start=start, held=held, inside=inside, gap=gap)


def enrich(roll, bottom):
    heads = sorted((n.on, n.end, n.key, n.reject == 'tie') for n in roll if n.staff != bottom)
    ends = {n.on:n.end for n in roll if n.staff == bottom}
    active = []
    j = 0
    for r in extract.opportunities(roll, bottom, Counter()):
        x = r['x']
        t = Q(r['time'])
        active = [h for h in active if h[1] > t]
        # Read at most half a quarter ahead. Adjacent targets can overlap this read.
        while j < len(heads) and heads[j][0] < t+Q(1, 2):
            if heads[j][1] > t:
                active.append(heads[j])
            j += 1
        u = upper(t, ends[t]-t, x['bass'], active)
        assert u['gap'] is None or u['gap'] > 0
        yield dict(x=x, u=u, label=r['label'])


def signature(rows):
    x = [r['x'] for r in rows]
    edges = [(b['bass']-a['bass'], round(b['duration']/a['duration'], 4)) for a,b in zip(x,x[1:])]
    return {tuple(edges[i:i+16]) for i in range(len(edges)-15) if len(set(edges[i:i+16])) >= 5}


def source_files(editions):
    for family, info in scores.dcmlsets().items():
        subset = [e for e in editions if e['source'] == family]
        if not subset:
            continue
        path = next(scores.LOCAL/d/info['file'] for d in ('specials/left', 'pretrain/round-009/sources',
                    'work/v20/corpus20') if (scores.LOCAL/d/info['file']).is_file())
        assert sha256(path.read_bytes()).hexdigest() == info['sha256']
        with ZipFile(path) as z:
            assert z.comment.decode() == info['revision']
            assert b'CC BY-NC-SA 4.0' in z.read(z.namelist()[0]+'README.md')
            for e in subset:
                yield e, extract.read_dcml(z, e['file'], Counter())
        print(family, len(subset), flush=True)
    items = {e['member']:e for e in editions if 'member' in e}
    for e, raw in scores.pdmx.members(scores.pdmx.MXL, items):
        assert sha256(raw).hexdigest() == e['sha256']
        assert e['license'] in ('cc-zero', 'publicdomain')
        yield e, extract.read_mxl(raw, Counter())


def main():
    for filename, digest in PINS.items():
        assert sha256(filename.read_bytes()).hexdigest() == digest
    editions = [e for e in json.loads(EDITIONS.read_bytes()) if 'reject' not in e]
    expected = refs()
    groups = defaultdict(set)
    rows = {}
    inventory = {}
    for e, (roll, bottom) in source_files(editions):
        src = e['source']
        file = ('pdmx' if 'member' in e else src)+'/'+e['file']
        assert file not in inventory
        fold = e['split']
        if e['exposure'] == 'added':
            fold, src = 'test', 'added'
        elif src == 'scarlatti_sonatas':
            src = 'scarlatti_'+fold
        elif src == 'pdmx':
            src = e['exposure']
        if fold not in ('train','dev'):
            fold = 'test'
        try:
            xs = list(enrich(roll, bottom))
        except Exception as error:
            raise ValueError(file) from error
        if src not in ('added', 'handel_keyboard'):
            assert [(r['x'], r['label']) for r in xs] == expected.get(file, []), file
        groups[e['group']].add(fold)
        inventory[file] = dict(source=src,group=e['group'],fold=fold,attacks=len(xs))
        if not xs:
            inventory[file].update(reject='no clean attacks')
        else:
            rows[file] = xs
    assert len(inventory) == len(editions)
    assert all(len(v)==1 for v in groups.values())
    reserved = set()
    for file, xs in rows.items():
        if inventory[file]['fold'] != 'train':
            reserved.update(signature(xs))
    all_rows = []
    summary = defaultdict(Counter)
    for file, xs in sorted(rows.items()):
        info = inventory[file]
        if info['fold']=='train' and signature(xs) & reserved:
            info['reject']='lower phrase overlap'
            continue
        src = info['source']
        summary[src].update(r['label'] for r in xs)
        for r in xs:
            all_rows.append(dict(file=file, source=src, fold=info['fold'], group=info['group'], **r))
    raw = b''.join((json.dumps(r,separators=(',',':'))+'\n').encode() for r in all_rows)
    info = dict(editions=PINS[EDITIONS], prior=[OLD, BANK], sha256=sha256(raw).hexdigest(),
                files=len(inventory), retained=len({r['file'] for r in all_rows}),
                rows=len(all_rows), groups=len({r['group'] for r in all_rows}), labels=summary,
                excluded={file:f['reject'] for file,f in inventory.items() if 'reject' in f})
    print(json.dumps(info))
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'events.jsonl.gz').write_bytes(gzip.compress(raw,mtime=0))
    (OUT/'audit.json').write_text(json.dumps(inventory,indent=1)+'\n')
    (HERE/'inventory.json').write_text(json.dumps(info,indent=2)+'\n')


if __name__ == '__main__':
    main()
