"""Build one continuous audition from the six full PCM masters and verify all nine embedded takes."""
import base64,hashlib,json,re,subprocess,wave,zipfile
from pathlib import Path
import numpy as np

OUT=Path(__file__).resolve().parents[2]/'local/rhythm/micro-06'


def check(mp3,duration):
    samples=subprocess.check_output(['ffmpeg','-v','error','-i',str(mp3),'-ac','2','-ar','44100',
                                      '-f','f32le','-'])
    x=np.frombuffer(samples,dtype='<f4').reshape(-1,2)
    assert abs(len(x)/44100-duration)<.001 and np.isfinite(x).all()
    assert np.abs(x).max()<1. and np.min(x.std(axis=0))>.01
    return dict(seconds=len(x)/44100,peak=float(abs(x).max()),sha256=hashlib.sha256(mp3.read_bytes()).hexdigest())


def main():
    playlist=json.loads((OUT/'playlist.json').read_text())
    html=(OUT/'listen.html').read_text()
    embedded={m[1]:hashlib.sha256(base64.b64decode(m[2],validate=True)).hexdigest()
              for m in re.finditer(r'id="clip(\d+(?:alt)?)">([a-zA-Z0-9+/=]+)</script>',html)}
    assert len(embedded)==9
    audit={}
    total=0;parts=[]
    with zipfile.ZipFile(OUT/'Schulenberg-MIDI.zip','w',zipfile.ZIP_DEFLATED) as z:
        for i,row in enumerate(playlist):
            for version in ['','alt'] if 'other' in row else ['']:
                take=row if not version else row['other']
                key=str(i)+version
                path=OUT/take['mp3']
                m=check(path,take['seconds'])
                assert m['sha256']==embedded[key]
                m['title']=take['title'];m['role']='earlier' if version else 'primary'
                if not version:
                    m['album_start']=total
                    total+=m['seconds']
                    parts.append(path.with_suffix('.wav'))
                audit[key]=m
                z.write(path.with_name('piece.mid'),f"{1+i:02d} Schulenberg {take['title'].split()[0]}{' earlier' if version else ''}.mid")
    final=OUT/'Schulenberg.mp3'
    args=['ffmpeg','-y','-v','error','-nostdin']
    for path in parts:args+=['-i',str(path)]
    graph=''.join(f'[{i}:a]' for i in range(len(parts)))+f'concat=n={len(parts)}:v=0:a=1[out]'
    subprocess.run(args+['-filter_complex',graph,'-map','[out]','-map_metadata','-1',
       '-metadata','title=Schulenberg · Six free readings','-c:a','libmp3lame','-b:a','256k',str(final)],check=True)
    audit['album']=check(final,total)
    (OUT/'audio-audit.json').write_text(json.dumps(audit,indent=1,ensure_ascii=False)+'\n')
    print(audit['album'])


if __name__=='__main__':main()
