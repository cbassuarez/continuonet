"""Matched performances using the unmodified worker requests and one score renderer."""
from pathlib import Path
import json,sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from round027 import auditions as prior
takes=prior.takes


def read(name):
    return json.loads((HERE/(name+'.json')).read_bytes())


def extra(render,bank):
    results=prior.extra(render,bank)
    assert json.loads(json.dumps(bank))==read('../round027/takes')['cases'] and len(bank)==98
    pilot=read('frozen')['pilot']
    checks=read('pilot')
    ref,change=checks['ordinary'],checks['reserved']
    for index in (0,1,2,3,8,9):
        item=pilot[index]
        cfg=item['cfg']
        before,after=ref[index],change[index]
        assert after['details']['ground28']['selected']
        assert before['fixed']==after['fixed'] and before['left']==after['left']
        assert after['guides'][0]['prior_keys']==before['guides'][0]['prior_keys']
        assert not any(r['issues'] for r in after['guides'])
        name=('organ' if index>=8 else 'ordered' if index>=2 else 'keys')
        quality='major' if item['degree']=='V' else 'minor'
        tags=[]
        for suffix,row in (('before',before),('after',after)):
            tag='ground-'+name+'-'+quality+'-'+suffix
            tags.append(tag)
            p=render(tag,cfg if suffix=='after' else dict(cfg,anticipate=False))
            assert bank[tag]['sha256']==row['midi']
            bank[tag].update(event=3,degree=item['degree'],instrument=cfg['instrument'],
                joins=[dict(second=g['down'],src=g['src'],dst=g['dst'],ties=g['ties'],
                    later=g['late'],issues=g['issues']) for g in row['guides']])
            if index in (0,1,8) and suffix=='after':
                results['follow'].append([tag,{0:11,1:7,8:3}[index]])
        results['probes'].append([*tags,2,0,3.1,cfg['instrument']])
    cfg=pilot[7]['cfg']
    restored=render('ground-restored',cfg)
    assert 'recovered28' in restored['round024'] and 'declined' in ref[7]
    assert bank['ground-restored']['sha256']==change[7]['midi']
    bank['ground-restored'].update(instrument=cfg['instrument'])
    # Both titles are explicit source studies. Check actual clock and entrance.
    cfg=dict(text='C3*3 | E3:6*2 F3 | A2*3 | D3*2 G2',finish='C3*3',key='C',meter='3/4',
             bpm=78,passes=2,seed=28038,instrument='harpsichord',school='continuo',timing='micro')
    for label,source in [('chaconne','pachelbel-p43'),('passacaille','bach-bwv582')]:
        tag='source-'+label
        p=render(tag,dict(cfg,style=label,upper=source))
        t=takes.reading(p)
        start=t['bass'][10]
        ns=[on for m,on,off,o in t['notes'] if m==77 and start<=on<t['bass'][11]]
        assert len(ns)==1
        bank[tag].update(instrument='harpsichord',event=10,start=start,entry=ns[0])
    assert .200<bank['source-chaconne']['entry']-bank['source-passacaille']['entry']<.202
    results['probes'].append(['source-chaconne','source-passacaille',10,0,1.5,'harpsichord'])
    results['workerCount']+=len(bank)-98
    return results


if __name__=='__main__':
    takes.main(Path(sys.argv[1]).resolve(),report=HERE,extra=extra)
