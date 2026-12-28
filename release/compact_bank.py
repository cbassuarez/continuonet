"""Read the inference-only touch bank, preserving row order and every source reference.

The original training scripts use JSON. The release stores those exact values in
uncompressed NumPy arrays inside the player's deflated ZIP. The source_sha256
entry identifies the original JSON bytes. See SOURCES.md and ACoRD-LICENSE.txt.
"""
from pathlib import Path

import numpy as np


FORMAT = 'continuonet.touches.v1'
BANK = Path(__file__).parent / 'models' / 'touches.npz'


def rows(path=BANK):
    """Yield independent Python rows in the order used by the sampling CDF."""
    with np.load(path, allow_pickle=False) as data:
        if data['format'].item() != FORMAT:
            raise ValueError('Unknown touch bank format')
        x = data['x'].T
        timing = data['timing'].tolist()
        distance = data['dist'].tolist()
        durations = data['d'].tolist()
        integers = data['integer'].T.tolist()
        sources = data['source'].tolist()
        keys = data['keys'].tolist()
        spans = data['spans'].T.tolist()

    n = len(integers)
    if x.shape != (n, 21) or len(keys) != len(spans) or not all(
            len(column) == n for column in (timing, distance, durations, sources)):
        raise ValueError('Inconsistent touch bank columns')
    start = 0
    for i, (bass, a, b, c, multi, y, count, work, take, slot) in enumerate(integers):
        if count < 0 or start + count > len(keys):
            raise ValueError('Invalid touch bank window')
        notes = [[keys[j][0], spans[j][0], spans[j][1], keys[j][1]]
                 for j in range(start, start + count)]
        start += count
        yield dict(x=x[i].tolist(), notes=notes, ref=[work, sources[i], take, slot],
                   d=durations[i], b=bass, tones=[a, b, c], multi=multi, y=y,
                   dist=distance[i], timing=timing[i])
    if start != len(keys):
        raise ValueError('Trailing touch bank data')
