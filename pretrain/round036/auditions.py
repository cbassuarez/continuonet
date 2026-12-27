"""Regenerate R034 and the four unmodified R035 requests. Retain the former responses for comparison."""
from pathlib import Path
from hashlib import sha256
import json,os,sys,shutil
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
from round033 import auditions
from round034 import add

def main(player):
    auditions.HERE=HERE
    auditions.inherited(player)
    auditions.examples(player)
    add.add(player,HERE)
    import reader,keyaudit,substitution15
    from r024.ledger24 import fingerprint
    read=auditions.parent.read
    report=read(HERE/'takes.json')
    old=read(HERE.parent/'round034/takes.json')
    assert len(report['cases'])==len(old['cases'])==143
    for k,r in old['cases'].items():
        assert report['cases'][k]['sha256']==r['sha256'],k
        assert report['cases'][k].get('schedule')==r.get('schedule'),k
    assert report['pulsePairs']==old['pulsePairs']
    folder=player.parent/('takes-'+player.name)
    src=read(folder/'source.json')
    lab=ROOT/'local/round035/takes-study'
    sample=read(HERE.parent/'round035/takes.json')
    earlier=read(lab/'source.json')
    report['preparations']={}
    for name,old in earlier['takes'].items():
        row=sample['cases'][name]
        tag='prepare-'+name
        cfg=old['config']
        take=old['take']
        raw=(lab/(name+'.mid')).read_bytes()
        assert sha256(raw).hexdigest()==row['sha256']
        if name.endswith('-earlier'):
            p=reader.chains(**cfg)
            assert reader.verified36(p)==raw
            decoded=keyaudit.decode(raw)
            assert keyaudit.scan(*decoded)['passed'] and substitution15.verify(*decoded,p['fingering']['assignments'])
            assert dict(auditions.parent.earlier.prior.takes.reading(p),rounds=cfg['passes'])==take
            log=p['round024']['ground28']
            assert log['earlier'] and (log['start'],log['approach'])==(1440,2880)
            report['preparations'][tag]=log
        src['takes'][tag]=dict(config=cfg,take=take,source='R034' if name.endswith('-base') else 'R036')
        report['cases'][tag]=dict(row,schedule=fingerprint(take))
        (folder/(tag+'.mid')).write_bytes(raw)
    report['probes']+=[['prepare-'+a,'prepare-'+b,*args] for a,b,*args in sample['probes']]
    report['workerCount']+=len(report['preparations'])
    assert len(report['cases'])==len(src['takes'])==151 and report['workerCount']==67
    (folder/'source.json').write_text(json.dumps(src)+'\n')
    (HERE/'takes.json').write_text(json.dumps(report,indent=2)+'\n')
    print(len(src['takes']),len(report['preparations']))
if __name__=='__main__':main(Path(sys.argv[1]).resolve())
