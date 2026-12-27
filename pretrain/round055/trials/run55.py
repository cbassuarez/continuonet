"""Change the output directory only. Load the same R054 requests and audit code."""
from pathlib import Path
import gzip,json,sys

HERE=Path(__file__).resolve().parent
PRE=HERE.parents[1]
OLD=PRE/'round054/trials'
OUT=PRE.parent/'local/round055/trials'
PREVIOUS='player-0be3c97ec64a'
sys.path.insert(0,str(OLD))
import run54
from run54 import sha,fp,encode,keys
PINS={OLD/'run54.py':'88580f2bcdc487f224afe96604239c307d323a12abc61553fcdfad4cee3098a6',
      OLD/'report.py':'d82f5003d59e63c19997bc3bac0c006ecc951562f4fc934fb892095a2430433b',
      OLD/'effects.py':'3064ce740dd098ed8261281ea6374e75b2d09f4bca8b676c023f472e051d3174',
      PRE/'round043/transfer/audit.py':'0e81f7d6dfb70952c800cb253d69f1fce0254b9c34f25f3097a6de51dacc8f99',
      PRE/'round042/transfer/run.py':'ce1c7406e624dd29ea7110f2ff94de31fc418529de21fa040d025b94a1873a1c'}

def original():
    for path,digest in PINS.items():run54.check(path,digest)
    path=PRE.parent/'local/round054/trials'/(PREVIOUS+'.json.gz')
    raw=gzip.decompress(path.read_bytes())
    assert sha(raw)=='fda599ade464a8e4b79063b9f46b198999448603fde058c6cafea1d6eac91c15'
    result=json.loads(raw)
    assert result['lock']==run54.PIN and result['method']==PINS[OLD/'run54.py']
    assert len(result['rows'])==318
    return result

def main():
    assert sys.dont_write_bytecode and __debug__ and len(sys.argv)==3
    player=Path(sys.argv[1]).resolve()
    assert player.parent==OUT.parent and player.name.startswith('player-')
    original()
    run54.OUT=OUT
    run54.main()

if __name__=='__main__':main()
