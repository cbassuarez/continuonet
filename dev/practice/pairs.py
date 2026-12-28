"""Join the exact control and trial PCM for each local diagnostic, without normalization."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import wave

ROOT=Path(__file__).resolve().parents[2]
LOCAL=ROOT/'local/instrument_practice'


def pair(folder,label,info):
    clips=[]
    for source,result in ((label+'-control','baseline'),(label,'voice')):
        path=folder/(source+'.wav')
        assert sha256(path.read_bytes()).hexdigest()==info[result]['sha256']
        with wave.open(str(path),'rb') as f:
            assert (f.getsampwidth(),f.getnchannels(),f.getframerate())==(2,2,44100)
            clips.append(f.readframes(f.getnframes()))
    assert len(clips[0])==len(clips[1]) and clips[0]!=clips[1]
    silence=bytes(4*round(44100*.6))
    combined=clips[0]+silence+clips[1]
    path=folder/(label+'-pair.wav')
    with wave.open(str(path),'wb') as f:
        f.setparams((2,2,44100,0,'NONE','not compressed'))
        f.writeframes(combined)
    with wave.open(str(path),'rb') as f:
        assert f.readframes(f.getnframes())==combined
    shift=(len(clips[0])+len(silence))/(4*44100)
    onset=info['first']
    return dict(file=path.name,sha256=sha256(path.read_bytes()).hexdigest(),
                control=round(onset,3),trial=round(shift+onset,3),secondClip=round(shift,3))


def make(folder):
    data=json.loads((folder/'responses.json').read_text())
    assert folder.name==data['session'][:12] and not data['errors'] and len(data['presets'])==4
    pairs={label:pair(folder,label,item) for label,item in data['presets'].items()}
    body=dict(session=data['session'],pairs=pairs)
    (folder/'pairs.json').write_text(json.dumps(body,indent=2)+'\n')
    print(json.dumps(body,indent=1))


if __name__=='__main__':
    make(LOCAL/sys.argv[1])
