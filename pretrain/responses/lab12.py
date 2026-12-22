"""Read the original response data partitions and store results separately."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from datasets import Study, digest, PLAYER

study = Study(__file__, "RESPONSE")
read = study.read
write = study.write
check = study.check
