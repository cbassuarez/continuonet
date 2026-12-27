"""Keep the intended dance across site language, ordinary placement and pulse study."""
from r033.pulse33 import ALIASES

TITLES={'C':'chaconne','P':'passacaille','S':'sicilienne','G':'gigue'}
NAMES={tag:TITLES[key] for key,words in ALIASES.items() for tag in words.split()}

def canonical(style):
    # Other inherited labels (and original file names) keep their previous interpretation.
    return NAMES.get(style.strip().casefold(),style)
