"""Two brief CC0 excerpts from one performance. Keep recording and models separate."""
from hashlib import sha256
import json
import subprocess
from build import ROOT, RUN

data = ROOT/'local/micro-data'
src = json.loads((data/'scan-sources.json').read_text())['stith-fcouperin-ordre1']
assert src['license']=='CC0 1.0'
audio = ROOT/'local/work'/src['local_audio']
assert sha256(audio.read_bytes()).hexdigest()==src['sha256']
folder = RUN/'listen'
folder.mkdir(exist_ok=True)
segments = []
for onset in [1068.8325,1091.7025]:
    segments.append(subprocess.check_output(['ffmpeg','-v','error','-ss',str(onset-1.5),
        '-i',str(audio),'-t','4.5','-af','afade=t=in:d=0.08,afade=t=out:st=4.35:d=0.15',
        '-ar','44100','-ac','2','-f','s16le','-']))
raw = segments[0]+bytes(44100*2)+segments[1]
subprocess.run(['ffmpeg','-v','error','-y','-f','s16le','-ar','44100','-ac','2','-i','-',
                '-map_metadata','-1',str(folder/'Stith-Couperin.wav')],input=raw,check=True)
print('David Joseph Stith, François Couperin, Ordre I, CC0. Attacks at 1.5 and 6.5 s.')
