"""Verify recorded browser outputs against the live preview and the current checkout."""
from hashlib import sha256
import argparse
import json
from pathlib import Path
import sys
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import preview
from serve import fingerprint


def verify_manual(comparisons, live):
    label='Gavotta-manual' if live.get('upbeat') else 'Rondeau-manual'
    assert set(comparisons['presets'])=={'Allemanda-bow','Sarabanda-division','Sarabanda-string',label}
    if live.get('upbeat'):
        trial=comparisons['presets'][label]
        registration=trial['registration']
        section=registration['section']
        rank=section['organ']
        assert registration['seed']==71102 and section['label']=='B' and section['previous']==1
        assert section['phase']==2 and rank['added']==11 and rank['entry_ms']>=73
        for edge in ('start','stop'):
            assert abs(trial[edge]-registration['origin']-rank[edge])<1e-6


def verify(live, *, pedals=False):
    files, fresh = preview.snapshot()
    # An unrelated commit during a test can change the enclosing checkout revision.
    # Use the live provenance, but hash every current UI, model, bank and practice byte.
    keys = set(fresh) | set(live)
    drift = {k for k in keys if fresh.get(k) != live.get(k)}
    assert drift <= {'checkout','baseSession','session'}, drift
    files.pop('checkpoint.json')
    identity = {k:v for k,v in live.items() if k != 'session'}
    files['identity'] = json.dumps(identity, sort_keys=True).encode()
    session = fingerprint(files)
    assert session == live['session'], 'Different playback bytes. Test a fresh snapshot.'
    folder = preview.ROOT/'local/instrument_practice'/session[:12]

    def load(file):
        data = json.loads((folder/(file+'.json')).read_text())
        assert data['session'] == session and not data.get('errors')
        return data

    def audio(label, expected):
        assert Path(label).name == label and label
        wave = (folder/(label+'.wav')).read_bytes()
        assert sha256(wave).hexdigest() == expected['sha256'], label

    if pedals:
        assert live.get('pedalPrior')
    if live.get('pedalPrior'):
        panel=json.loads((preview.STUDY/'pedal_played.json').read_text())
        assert panel['prior']==live['pedalPrior']==sha256(files['practice/pedal_prior.json']).hexdigest()
        item=load('plain-pedal')
        audio('plain-pedal',item['voice'])
        assert sha256((folder/'plain-pedal.png').read_bytes()).hexdigest()==item['screenSHA256']
        first=panel['panel'][0]
        assert first['requested']==item['seed']==71111 and first['instrument']=='harpsichord'
        assert first['prior']['sha']==item['sha'] and item['checkpoint']==live['checkpoint']
        assert [len(bar) for bar in item['opening']['bars']]==first['prior']['right']
        assert len(item['opening']['extra'])>=2 and item['voice']['peak']<1
        assert item['savedNotes']==len(item['notes'])
        if pedals:
            alt=load('plain-pedal-71136')
            assert alt['url'].split('#')[1]==item['url'].split('#')[1]
            expected=next(r for r in panel['panel'] if r['instrument']=='harpsichord' and r['requested']==71136)
            assert alt['seed']==71136 and alt['sha']==expected['prior']['sha']!=item['sha']
            assert alt['savedNotes']==len(alt['notes'])
            audio('plain-pedal-71136',alt['voice'])
            assert sha256((folder/'plain-pedal-71136.png').read_bytes()).hexdigest()==alt['screenSHA256']
            meter=load('pedal-meter')
            native=json.loads((preview.STUDY/'pedal_transfer.json').read_text())
            cases=[r for r in native['cases'] if r['key']=='C' and r['instrument']=='harpsichord']
            assert len(meter['results'])==len(cases)==15
            for actual,wanted in zip(meter['results'],cases,strict=True):
                assert actual['same'] and actual['closed'] and actual['seed']==native['seed']
                assert all(actual[k]==wanted[k] for k in ('key','fig','meter','sha'))
            from leonarda_hand_audit import request, audit, bridge
            c=request()
            api=bridge()
            for browser in (item,alt):
                contacts=audit(api,dict(c,seed=browser['seed']),browser=browser)
                assert contacts['verifiedContacts']==browser['savedNotes']
            print('Verified',session,len(files)-1,'files, two opening takes, 15 meter tests')
            return
        release=load('viol-release')
        assert release['sameFiles'] and release['checkpoint']==live['checkpoint']
        for name,digest in release['modules'].items():
            assert sha256(files[name]).hexdigest()==digest
        assert release['mapped']==162 and release['over4dB'][1]<release['over4dB'][0]
        assert release['e3']['corrected']<release['e3']['control'] and release['e3Held']['first']==-1
        assert abs(release['first']-3.098)<.01
        audio('Siciliana-release-pair',release)

    recorded = load('recorded')
    assert recorded['silentControl'] and recorded['decoded'] == 144 and recorded['tasto']==18
    browser = load('browser')
    assert set(browser['exercises']) == {'organ','harpsichord',*live['recordings']}
    for kind, entry in browser['exercises'].items():
        audio(kind,entry['audio'])
        if 'before' in entry:
            audio(kind+'-before',entry['before'])
    bowed = load('bowed')
    for report in (browser,bowed):
        assert report['checkpoint']==live['checkpoint']
        rows = report['presets']
        assert rows['Rondeau']['history']==[0,0,1,0,2]
        assert rows['Menuet' if report is browser else 'Siciliana']['history']==[0,1,0,1]
    for name, entry in bowed['presets'].items():
        audio('viol-'+name,entry['voice'])
    pedal=load('pedal')
    assert pedal['checkpoint']==live['checkpoint']
    assert set(pedal['presets'])=={'harpsichord','organ'}
    for kind,entry in pedal['presets'].items():
        audio('Leonarda-'+kind,entry['voice'])
        assert len(entry['bass'])==19 and len(entry['sha'])==64
        for i,m in enumerate([61,58,61],start=2):
            assert any(key==m and entry['bass'][i]<=on<entry['bass'][i+1]
                       for key,on,off,tag in entry['notes'])
    comparisons=load('responses')
    assert comparisons['checkpoint']==live['checkpoint']
    verify_manual(comparisons, live)
    for label, entry in comparisons['presets'].items():
        audio(label,entry['voice'])
        audio(label+'-control',entry['baseline'])
        assert entry['baseline']['sha256']!=entry['voice']['sha256'] and entry['relativeDb']>-50
        assert entry['start']-.002<=entry['first']+entry['offset']<entry['stop']+.08
    print('Verified', session, len(files)-1, 'files. Metadata differences', sorted(drift))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port',type=int,default=8850)
    parser.add_argument('--pedals',action='store_true',help='Check pedal captures and meter transfer only')
    args=parser.parse_args()
    with urlopen(f'http://127.0.0.1:{args.port}/labs/continuonet/checkpoint.json',timeout=5) as response:
        verify(json.load(response),pedals=args.pedals)
