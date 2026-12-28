"""Verify the post-training handoff without loading a model or audio.

No arguments checks aggregate arithmetic only. --archive local/posttraining
also verifies the private run records and recomputes the main contrast.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

# Family totals, two requests per family. No order or work identifiers.
histogram = Counter({0:18, -25:2, -250:1, -850:1, 100:1, 350:1})
files = {
    'gesture-rsi-15/frozen.json':'08590abd45bbf3185ebfaf685cfc5fad74f4d3bdae5d842ce31ccc9c8eba5120',
    'gesture-rsi-15/confirm-choices.json':'cb84d791c8b5612c2418b72980400e88b5f1662d80187e7210e80e4644376038',
    'gesture-rsi-15/replayed.json':'886e5d5b32cf326fda78c176909beb9ff3fd21770c24fedb9462dbce5581fe56',
    'gesture-rsi-15/mechanism.json':'acabef6d451f7e3fde48ced929da559f0dd402c241637aceda5a7e1ee045101b',
    'gesture-rsi-15/room/report.json':'596f205fac31605a60790960e88802fffecfba057e1d22b1a90f1621960f32a3',
    'gesture-rsi-15/room/contribution-report.json':'81e6c151acd472cc6f7350f2fb0914d5a73eec7db188d563bc2792a207f595ef',
    'rotation-158/comparison.json':'9a715a90c194a07a72c1e614e1008cb9e8d51497f3f98a9ef4b5ad79e0c217e9',
    'reader-transfer-161/transfer.json':'58a342a869de569e9952731c1f872e23f9d0db9f85f71704bf192be3f7e5ec08',
}
def checked(path, expected):
    data = path.read_bytes()
    assert hashlib.sha256(data).hexdigest() == expected, path
    return data

def verify(root):
    data = {k:json.loads(checked(root/k, h)) for k,h in files.items()}
    prefix = 'gesture-rsi-15/'
    d = root / prefix
    for k in ('frozen','room/report','room/contribution-report','mechanism'):
        doc = data[prefix+k+'.json']
        for path, h in (doc.get('sources') or doc['source']).items():
            checked(d/path, h)
    assert len(data[prefix+'replayed.json']) == 48
    old, new = 'two-original-second-student', 'two-second-student'
    stats = data[prefix+'confirm-choices.json']['stats']
    assert stats[new]['offers'] == stats[old]['offers'] == 66
    assert (stats[new]['lostDelivery'],stats[new]['newDelivered']) == (6,4)
    assert stats[new]['weakGainVsOriginalMs'] == -1450
    roles = json.loads((d/'room/results.json').read_bytes())
    index = json.loads((d/'room/index.json').read_bytes())
    effect = {r['id']:r['parent']['centered']['12']['weak'] - r['student']['centered']['12']['weak']
              for r in roles['cases']}
    by_family = Counter()
    totals = Counter()
    for row in index['rows']:
        delta = {}
        for key in (old,new,'two-second-projection','two-original-estimate','two-estimate'):
            action = row['arms'][key]
            delta[key] = effect[action['key']] if action else 0
        assert row['arms'][new] == row['arms']['two-second-projection']
        totals.update(delta)
        by_family[row['family']] += delta[new]-delta[old]
    assert Counter(by_family.values()) == histogram
    assert (totals[old],totals[new],totals['two-original-estimate'],totals['two-estimate']) == (1725,1025,1850,1575)
    mix = data[prefix+'room/contribution-report.json']
    assert (mix['cases'],mix['renders']) == (32,102)
    assert round(mix['coordinated']['second-student']['family']['mean'],3) == -.148
    rotations = data['rotation-158/comparison.json']['rotations']
    assert sorted(v['refreshComparedTo']['frozen']['weak'] for v in rotations.values()) == [-200,0,0,0,0,0]
    transfer = data['reader-transfer-161/transfer.json']
    assert transfer['reader']['checkpoint'].startswith('b1cf39b7f205')
    t = transfer['totals']
    assert t['sameNative'] == t['withdrawal'] == t['sameOffers'] == t['attempted'] == 64
    assert t['matchedVetoes'] == t['trials'] == t['identicalTraces'] == 197
    assert t['retained'] == t['previouslyPassed'] == 65 and t['lost'] == t['gained'] == 0
    print('Local source, fit and evidence hashes checked. R158 role totals reconstructed. R161 transfer matched.')

if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive',type=Path)
    args = parser.parse_args()
    count = 2*sum(histogram.values())
    change = sum(s*freq for s,freq in histogram.items())
    assert count == 48 and change == 1025-1725 == -650+350-400 == -700
    print(f'R158 aggregate only, {count} readings. Wider minus original saving {change} ms, {change/count:.2f} ms per reading.')
    if args.archive:
        verify(args.archive)
