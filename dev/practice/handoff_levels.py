"""Reproduce the small gain-adjusted table from verified local single keys."""
import json
from hashlib import sha256
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from handoff_acoustics import ROOT, REF, TIMES, SITE, sources, measure

if __name__ == '__main__':
    keys = measure(sources()[0])
    table = dict(seconds=TIMES.tolist(), dB={m:k['envelope'] for m,k in keys.items()},
                 samples=REF['samples'], mapping=sha256((SITE/'instrument.json').read_bytes()).hexdigest())
    path = ROOT/'pretrain/instrument_practice/handoff_levels.json'
    path.write_text(json.dumps(table, separators=(',',':'))+'\n')
