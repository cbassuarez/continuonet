"""Does each recording settle before its release splice on the proposed bow?

No rendering or fitted labels. Use the actual row timing, tuning and inferred
bow travel to bound the available body across differing incoming contacts.
"""
from collections import Counter
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace as Slot

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from unisson_panel import OUT, mount

PENULTS={43:50,52:47,57:52,62:57}
HOSTS=(1.,1.125,1.25,1.50,1.625,1.75,1.875,2.,2.25,2.5,2.75,3.,3.5,4.,4.25,5.,6.,8.,12.,16.)


def timing(pairs):
    # A separate attack for both strings. A same-key retake may advance
    # further into the recorded attack, which only increases this margin.
    js="""
    import {readFileSync} from 'node:fs';
    import {sounding,sample} from './strings.js';
    const {notes}=JSON.parse(readFileSync('../../local/instrument_practice/banks/viol/manifest.json'));
    const rows={};
    for (const [id,{hashes}] of Object.entries(JSON.parse(readFileSync(0)))) {
      const [key,layer]=id.split('/').map(Number);
      rows[id]=hashes.map((hash,side)=>{
        const row=notes[key].find(r=>r.sha256===hash);
        const {course,attack,settle,hz}=row;
        if (sample(notes[key],{course,layer,open:!!side}).sha256!==hash || !(attack && settle))
          throw Error('Different sample selected');
        const rate=sounding('viol',key,course)/hz;
        const seconds=(settle-Math.max(0,attack-.026*rate))/rate;
        return {file:row.file,course,attack,settle,rate,seconds};
      });
    }
    console.log(JSON.stringify(rows));
    """
    return json.loads(subprocess.check_output(['node','--input-type=module','-e',js],cwd=HERE,
                                              text=True,input=json.dumps(pairs)))


def main():
    api,meta,_=mount(True)
    sp=api['string_player']
    play=sp.viol_gesture.play
    bank=sp.POSITIONS['unisson']
    u=api['unisson']
    times=timing(u.levels())
    counts=Counter()
    minima={}
    played=set()
    for key,dominant in PENULTS.items():
        leading=(key-1)%12
        grip,=sp.shapes('viol',key,(key,))
        penult=Slot(b=dominant,degrees={3:leading})
        for (prev,lead_duration,connected,strong) in product(
                sp.shapes('viol',dominant,()),range(2,51),[False,True],[False,True]):
            start=lead_duration/8
            prev_notes,g,prior=play(prev,0,start,connected=connected,strong=True)
            previous=dict(g,at=0,until=prev_notes[-1][2],shape=prev,written=dominant,pitches=[dominant])
            for duration in HOSTS:
                counts['offered']+=1
                s=Slot(b=key,text='_',part=0,d=4,beat=int(not strong))
                ordinary=play(grip[1:],start,duration,prior,connected=connected,strong=strong)[1]
                pair=u.offer(s=s,penult=penult,tonic=key%12,previous=previous,previous_notes=prev_notes,
                             source=[[60+leading,0,start,0]],bank=bank,prior=prior,start=start,span=duration,
                             connected=connected,grip=grip[1:],ordinary=ordinary)
                if not pair:
                    counts['refused']+=1
                    continue
                counts['accepted']+=1
                _,notes,info,_=pair
                for i,stroke in enumerate(info['strokes']):
                    counts['strokes']+=1
                    category='single' if len(info['strokes'])==1 else 'reversal' if i else 'initial'
                    code=f"{key}/{stroke['dynamic']}"
                    samples=times[code]
                    played.add(code)
                    margins=[]
                    for n,m in zip(notes[2*i:2*i+2],samples,strict=True):
                        assert m['course']==(n[3]>>1)&7
                        # Reserve the longest crossfade and both ends of
                        # the 5 ms saved-take grid against the shorter body.
                        margins.append(n[2]-n[1]-m['seconds']-.055-.005)
                    label=code+' '+category
                    margin=min(margins)
                    if label not in minima or margin<minima[label]['body']:
                        minima[label]=dict(body=margin,contact=min(n[2]-n[1] for n in notes[2*i:2*i+2]),
                                           sourceMargins=margins,previous=prev,previousSpan=start,
                                           duration=duration,connected=connected,strong=strong,index=i)
    assert played==set(times),played
    assert counts['offered']==counts['accepted']+counts['refused']
    assert minima and min(e['body'] for e in minima.values())>.080
    report=dict(session=meta['session'],script=sha256(Path(__file__).read_bytes()).hexdigest(),
                counts=counts,rows=times,minima=minima)
    (OUT.parent/'physics/speech.json').write_text(json.dumps(report,indent=2)+'\n')
    print(counts)
    for label,e in sorted(minima.items()):
        print(label,'contact %.3f s, settled %.3f s'%(e['contact'],e['body']))


if __name__=='__main__':
    main()
