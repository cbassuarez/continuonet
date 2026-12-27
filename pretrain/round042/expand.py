"""Supplement to the first 512 jobs. Keep three blocks separate and retain every seed."""
from pathlib import Path
from hashlib import sha256
import sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import sixteen
def run(path,shard):
    first=426512+shard*1024
    assert shard in (0,1)
    # Same comparisons as the primary panel, no tuning or replacement draws.
    source=D/'sixteen.py'
    assert sha256(source.read_bytes()).hexdigest()==(D/'sixteen.sha256').read_text().splitlines()[1].split()[0]
    text=source.read_text().replace("L/'sixteen.jsonl'",f"L/'more{shard}.jsonl'")
    text=text.replace('range(426000,426512)',f'range({first},{first+1024})')
    context=dict(sixteen.__dict__)
    exec(compile(text,str(source),'exec'),context)
    context['test'](path)
if __name__=='__main__':run(sys.argv[1],int(sys.argv[2]))
