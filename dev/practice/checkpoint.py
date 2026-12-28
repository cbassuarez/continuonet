"""Select a recorded reader explicitly. Never infer a model from the latest checkout."""
import json
import os
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
ROUND=os.environ.get('CONTINUONET_ROUND','106')
PINS={'106':'b395658cc482','115':'bf8c2b1df795','120':'4f134d4cd3f6'}
if ROUND not in PINS:
    raise ValueError('Choose a practice reader with CONTINUONET_ROUND=106, 115 or 120')
candidate=json.loads((ROOT/f'pretrain/round{ROUND}/candidate.json').read_text())
if candidate['source']!='player-'+PINS[ROUND] or not candidate['checkpoint'].startswith(PINS[ROUND]):
    raise ValueError('The selected reader differs from the pinned practice checkpoint')
PLAYER=ROOT/f'local/round{ROUND}'/candidate['source']
