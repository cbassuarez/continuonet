"""Replay only the excluded adapter check, independent of the research bank."""
import json
from pathlib import Path
import sys
import ablate

if __name__ == '__main__':
    baseline=json.loads((Path(__file__).parent/'observations.json').read_bytes())
    ablate.attach(Path(sys.argv[1]).resolve())
    pilot=ablate.check_pilot()
    assert pilot==baseline['pilot']
    print('Original objective exactly reconstructed on each native pilot keyboard')
    print('Internal key counts', [r['keys'] for r in pilot['internal']])
    print('Final key count',pilot['final']['keys'])
