"""Bass and figure prompt only, packaged independently of the answers."""
import json
from pathlib import Path
def exercise():
    return json.loads(Path('inputs/sixths19.json').read_text())
