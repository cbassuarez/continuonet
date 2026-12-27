"""Seal the unmodified R039 experiment in the same reader as every earlier decision."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import trial
from round025.build import edit,seal

def stage(player):
    trial.stage(player)
    reader=player/'reader.py'
    edit(reader,'ContinuoNet R038','ContinuoNet R039')
    edit(reader,'def round038(','def round039(')
    edit(reader,'round036 = round038','round036 = round038 = round039')
    edit(reader,'verified38 = verified36','verified39 = verified38 = verified36')
    edit(reader,"model='R038'","model='R039'")
    stroke=player/'r024/strokes/strokes24.py'
    edit(stroke,"trace['model']!='R038'","trace['model']!='R039'")
    edit(stroke,'untreated R038 reference','untreated R039 reference')
if __name__=='__main__':print(seal(stage,trial.ROOT/'local/round039',trial.PIN,'039'))
