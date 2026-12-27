"""Prepare a single order concealed audition from the verified site recording."""
from pathlib import Path
import sys,subprocess,wave,json
from hashlib import sha256
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
R=L/'review'
tool=Path.home()/'.codex/skills/pretrain/scripts/review.py'
def runner(*args):subprocess.run([sys.executable,'-IB',str(tool),*map(str,args)],check=True)
def write(path,frame,rate):
    with wave.open(str(path),'wb') as f:
        f.setnchannels(2)
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes(frame)
def main():
    if R.exists():runner('status',R)
    else:
        x=json.loads((D/'excerpts.json').read_bytes())
        f=L/'opening.wav'
        assert sha256(f.read_bytes()).hexdigest()==x['files']['opening']['sha256']
        with wave.open(str(f)) as w:
            rate=w.getframerate()
            space=round(rate*.32)
            samples=(w.getnframes()-space)//2
            a=w.readframes(samples)
            assert not any(w.readframes(space))
            b=w.readframes(samples)
            assert not w.readframes(1) and a!=b
        first,second=L/'one.wav',L/'two.wav'
        write(first,a,rate)
        write(second,b,rate)
        runner('pack',R,'--baseline',L.parent/'round051/player-1a7ca55fea43.zip',
               '--candidate',L/'player-1b2a8b9c5ff3.zip','--plan',D/'PLAN.md',
               '--evidence',D/'excerpts.json','--evidence',D/'transfer/results.json',
               '--samples',first,second,'--case','First chord on F',
               '--question','Which spread settles more naturally into the next bass, A or B? A tie or neither is useful.')
    def sample(name):
        with wave.open(str(R/'listen'/(name+'.wav'))) as f:
            assert f.getframerate()==44100
            return f.readframes(f.getnframes())
    write(L/'review-AB.wav',sample('A')+bytes(4*round(.48*44100))+sample('B'),44100)
if __name__=='__main__':main()
