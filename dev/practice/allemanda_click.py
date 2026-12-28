"""Opt-in correction for one measured burst on the recorded A2 bow.

Call install(files,edit) after sustain_patch.install on the in-memory snapshot.
Run .venv/bin/python -IB dev/practice/allemanda_click.py for offline diagnostics.
"""
from hashlib import sha256
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LOCAL=ROOT/'local/instrument_practice'
FOLDER=LOCAL/'viol_transitions'
LISTEN=FOLDER/'listen'
OUT=FOLDER/'click'
BANK=LOCAL/'banks/viol'
FILE='viol-ordsulG-Gs2-mf.flac'
SOURCE='VdG/BVdG-ordsulG-G#2-mf.wav'
PIN='ad56fe2e22cd52ade8f9f1c0566b46ef16c9338853f0b650957d4f2bea876156'


def install(files,edit):
    prefix='recorded/viol/'
    manifest=json.loads(files[prefix+'manifest.json'])
    entry=json.loads(files[prefix+'sustain.json'])['files'].get(FILE)
    rows=[r for r in manifest['notes']['45'] if r['file']==FILE]
    if (len(rows)!=1 or rows[0]['source']!=SOURCE or rows[0]['sha256']!=PIN or
            rows[0]['trim']!=0 or rows[0]['recordedCourse']!=5 or rows[0]['layer']!='mf'
            or not entry or entry['sample']!=PIN or
            sha256(files.get(prefix+FILE,b'')).hexdigest()!=PIN):
        raise ValueError('The A2 correction requires the original verified fifth-course bow')
    helper=(HERE/'allemanda_click.js').read_text()
    if PIN not in helper or FILE not in helper:
        raise ValueError('Inconsistent A2 source guard')
    line='this.get(name).then(f => f.arrayBuffer()).then(b => this.c.decodeAudioData(b))'
    edit(files,'strings.js',line,
         'this.get(name).then(f => f.arrayBuffer()).then(b => decodeBowSample(this.c,name,b))')
    edit(files,'strings.js','export class Strings',helper+'\nexport class Strings')


def evidence():
    """Trace the discontinuity to the original WAV, then test the JavaScript."""
    import base64
    import os
    import subprocess
    import sys
    import wave
    for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):
        os.environ[name]='1'
    sys.path.insert(0,str(HERE))
    from bass_cases import REQUIRED
    for k,v in REQUIRED.items():
        os.environ['CONTINUONET_'+k]=str(v)
    import preview, numpy as np
    import sustain_tick as tick

    fs=tick.FS
    a,b=67888,67932
    source=LOCAL/'sources/viol'/SOURCE
    x=tick.wav(source,1)
    d=np.diff(x)
    mask=np.abs(d)>.10
    assert np.flatnonzero(mask).tolist()==[a-1,b-1]
    pcm=subprocess.check_output(['flac','--decode','--silent','--stdout','--force-raw-format',
                                 '--endian=little','--sign=signed',BANK/FILE])
    installed=np.frombuffer(pcm,'<i2')/32768.
    assert np.array_equal(installed[a-550:b+550],x[a-550:b+550])
    sourceInfo=dict(source=SOURCE,sourceSHA256=tick.digest(source),file=FILE,flacSHA256=PIN,
                    frames=[a,b],ms=(b-a)*1000/fs,clipPeak=float(np.max(abs(x))),
                    steps=[round(v*32768) for v in d[mask]],
                    otherMax=round(np.max(abs(d[~mask]))*32768),
                    agreements=[])
    for begin,stop,shift in ((a-230,a,-425),(b,b+230,424)):
        here=x[begin:stop]
        neighbour=x[begin+shift:stop+shift]
        sourceInfo['agreements'].append(dict(frames=[begin,stop],offset=shift,
            correlation=float(np.corrcoef(here,neighbour)[0,1])))

    files,info=preview.snapshot()
    prefix='recorded/viol/'
    original=files.copy()
    if 'decodeBowSample' in files['strings.js'].decode():
        raise ValueError('Start with the paired parent before enabling A2 repair')
    install(files,preview.serve.edit)
    assert [k for k in files if files[k]!=original[k]]==['strings.js']
    row=next(r for r in json.loads(files[prefix+'manifest.json'])['notes']['45'] if r['file']==FILE)
    mapping=json.loads(files[prefix+'sustain.json'])
    report=dict(baseline=info['session'],source=sourceInfo,
                scripts={p.name:tick.digest(p) for p in HERE.glob('allemanda_click*')
                         if p.suffix in ('.js','.mjs','.py')},
                oldStrings=sha256(original['strings.js']).hexdigest(),
                newStrings=sha256(files['strings.js']).hexdigest(),
                offline=[],decode=[],installerRejections=[])
    for key in (FILE,'manifest.json','sustain.json'):
        edited=original.copy()
        if key==FILE:payload=edited[prefix+key][:-1]
        else:
            obj=json.loads(edited[prefix+key])
            if key=='manifest.json':
                next(t for t in obj['notes']['45'] if t['file']==FILE)['sha256']='wrong'
            else:obj['files'][FILE]['sample']='wrong'
            payload=json.dumps(obj).encode()
        edited[prefix+key]=payload
        try:install(edited,preview.serve.edit)
        except ValueError:report['installerRejections'].append(key)
        else:raise AssertionError('Unverified mount accepted')
        assert edited['strings.js']==original['strings.js']

    release=[]
    archived=set()
    pair=tick.wav(LISTEN/'Allemanda-71107-pair.wav',2)
    refs=tick.band(x)
    for pos,port in enumerate((65445,56084)):
        path=LISTEN/f'Allemanda-71107-{port}'
        record=json.loads(path.with_suffix('.json').read_bytes())
        wav=path.with_suffix('.wav')
        assert record['audio']['sha256']==tick.digest(wav)
        y=tick.wav(wav,2)
        offset=round(pos*6.6*fs)
        assert np.array_equal(y[:5*fs],pair[offset:offset+5*fs])
        assert record['stats']['strokes'][109]['file']==FILE
        filtered=tick.band(y)
        for h in record['stats']['strokes'][109:]:
            body=h['body']
            assert not body['loop'] and not body['restored'] and h['solo']
            if h['file']!=FILE:continue
            archived.update(body['channelHashes'])
            rate=body['rate']
            predicted=body['at']-64.4+(a/fs-body['offset'])/rate
            time=h['release']['at']-body['at']
            release.append([body['offset']+time*rate,(h['off']-h['release']['at'])*rate])
            ref=np.interp(np.arange(-441,441)*rate+a,np.arange(len(x)),refs)
            align=tick.align(filtered,ref,predicted)
            assert align['correlation']>.85
            assert abs(align['lagMs']-6)<.1
            assert h['on']+.2<align['at']+64.4<h['release']['at']-.2
            report['offline'].append(dict(port=port,i=h['i'],expected=predicted,
                pairTime=pos*6.6+align['at'],heard=align,release=h['release']['at']-64.4,
                on=h['on']-64.4))
    assert len(release)==3
    print('Source',sourceInfo,'pair times',[v['pairTime'] for v in report['offline']])

    def levels(data,sr):
        middle=round((a+b)/2*sr/fs)
        # The original energy and the repaired energy use identical filters.
        n=np.arange(-round(sr*.002),round(sr*.002)+1)
        def low(hz):return 2*hz/sr*np.sinc(2*hz*n/sr)*np.hanning(len(n))
        upper=np.convolve(data,low(12500)-low(4800),mode='same')
        w=round(.0015*sr)
        def rms(y,n):
            return tick.power(y[middle-n:middle+n])
        background=[tick.power(upper[j-w:j+w]) for j in
                    middle+np.arange(-14,15)*round(sr/row['hz']) if j!=middle]
        local=data[middle-w:middle+w]
        return dict(step=float(max(abs(np.diff(local)))),curvature=float(max(abs(np.diff(local,2)))),
                    high3ms=rms(upper,w),highLocalMedian=float(np.median(background)),
                    all20ms=rms(data,round(.010*sr)),all100ms=rms(data,round(.050*sr)))

    # Resolve the decoder's signed normalisation against all three archived
    # AudioBuffer hashes. The float multiply is distinct from double division.
    signed=np.frombuffer(pcm,'<i2')
    matched=signed.astype('<f4')*np.where(signed>=0,1/32767,1/32768).astype('<f4')
    assert archived=={sha256(matched.tobytes()).hexdigest()}
    report['archivedBuffer']=next(iter(archived))
    encode=lambda z:base64.b64encode(z.astype('<f4').tobytes()).decode()
    for sr in (44100,48000,88200,96000):
        if sr==fs:dry=matched.astype(float)
        else:
            raw=subprocess.check_output(['ffmpeg','-loglevel','error','-threads','1','-filter_threads','1',
                                         '-i',BANK/FILE,'-ar',str(sr),'-f','f32le','-'])
            dry=np.frombuffer(raw,'<f4').astype(float)
        args=dict(code=files['strings.js'].decode(),file=FILE,path=str(BANK/FILE),pcm=encode(dry),
                  row=row,rate=sr,release=release,sustain=mapping)
        if sr==fs:
            with wave.open(str(LOCAL/'sustain/calibration/sustain.wav')) as f:
                args['patch']=encode(np.frombuffer(f.readframes(f.getnframes()),'<i2')/32768.)
        child=subprocess.run(['node',HERE/'allemanda_click_test.mjs'],input=json.dumps(args),
                             capture_output=True,text=True)
        if child.returncode:
            raise AssertionError(child.stderr[-1000:])
        tested=json.loads(child.stdout)
        if sr==fs:
            assert tested['source']==report['archivedBuffer']
            assert tested['changed']==78
        trial=dry.copy()
        start,stop=tested['start'],tested['stop']
        trial[start:stop]=tested.pop('patch')
        assert np.count_nonzero(trial!=dry)==tested['changed']
        assert sha256(trial.astype('<f4').tobytes()).hexdigest()==tested['corrected']
        before,after=levels(dry,sr),levels(trial,sr)
        delta={k:v-before[k] for k,v in after.items()}
        tested.update(before=before,after=after,delta=delta,
                      changedMs=1000*tested['changed']/sr,
                      edgeSteps=[float(trial[i]-trial[i-1]) for i in (start,stop)])
        assert delta['high3ms']<-18 and abs(delta['all100ms'])<.1
        assert after['step']<.05 and after['curvature']<.03
        print('Decoder',sr,start,stop,tested['changed'],'step',before['step'],after['step'],
              'HF dB',delta['high3ms'],'100 ms dB',delta['all100ms'],flush=True)
        report['decode'].append(tested)
    OUT.mkdir(exist_ok=True)
    output=OUT/'report.json'
    output.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(output)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Run with assertions enabled')
    evidence()
