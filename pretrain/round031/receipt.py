"""Verify actual R031 deliverables from the frozen archives through emitted sound."""
from pathlib import Path
from collections import Counter
import sys,json
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
from round025.receipt import verify,load,digest

def main(player):
    read=lambda f:load(HERE/(f+'.json'))
    book=read('takes')
    result=verify(player,HERE,worker_count=book['workerCount'])
    info=result['checkpoint']
    uid=info['checkpoint']
    assert read('worker')['cases']==read('../round030/worker')['cases']
    old=read('../round030/takes')
    assert len(old['cases'])==129 and len(book['cases'])==133
    for name,entry in old['cases'].items():
        assert book['cases'][name]['sha256']==entry['sha256']
        assert book['cases'][name].get('schedule')==entry.get('schedule')
    cases=read('streamtests/'+uid[:12])
    prev=read('streamtests/'+old['checkpoint'][:12])
    assert cases['pins']['adapter']==info['transportBridge']
    assert cases['pins']['probe']==digest(HERE/'streamtests/probe.py')
    assert len(cases['rows'])==len(prev['rows'])==25 and len(prev['leaks'])==14 and not cases['leaks']
    assert cases['status']==dict(declined=15,explicit=10)
    browser=read('browser')
    tails=read('tails')
    assert not browser['errors'] and len(browser['cuts'])==17 and len(browser['examples'])==4
    for d in (browser,tails):
        assert d['session']==info['session'] and d['checkpoint']==uid
    for a,b in zip(prev['rows'],cases['rows'],strict=True):
        assert a['name']==b['name'] and a['plain_digest']==b['plain_digest']
        if b['claim']:
            assert b['retained']==a['retained'] and b['heard']
        else:
            assert b['same_plain'] and b['retained']==b['plain_digest']
        if b['name'] in browser['cuts']:
            row=browser['cuts'][b['name']]
            assert row['hand']==b['retained'] and row['source']==b['full']
            assert row['keys']==[v[2] for v in b['last_left']]
    for pair in book['bassPairs']:
        for name in pair['ids']:
            r=browser['examples'][name]
            assert r['source']==book['cases'][name]['sha256'] and r['error']<1e-8
            assert [n[0] for n in r['keys']]==([51,50,51] if name.endswith('pince') else [51])
            assert max(abs(x-pair[k]) for x,k in zip(r['moments'],('at','approach','arrival'),strict=True))<=.002501
        q=pair['quality']
        sound=tails['pairs'][q]
        assert sound['unchanged']==pair['untouched']==22
        assert all(v>0 if q=='major' else v<0 for v in sound['B_minus_Bb_dB'])
        section=sound['section']
        assert section['before']['peak']<1e-5 and min(section[k]['peak'] for k in ('neighbor','return'))>.001
    panel=read('sound')
    assert len(panel['gestures'])==54 and all(r['pre']<1e-5 and r['peak']>max(.001,r['nullPeak']*100)
                                             for r in panel['gestures'])
    files=['takes','checks','worker','tails','browser','parity','sound','mark/results','physical/probe',
           'physical/flank','evidence/counts','evidence/alternatives','streamtests/'+uid[:12],
           'streamtests/'+old['checkpoint'][:12]]
    if 'retest' in panel:
        tested,original=map(read,('listen/repeat','noise'))
        assert original['checkpoint']==tested['checkpoint']==uid and tested['session']==info['session']
        assert tested==panel['retest'] and tested['passed'] and tested['prefixContacts']==83
        assert tested['schedule']=='ABBABAAB'*4 and len(tested['pulse']['rawPre'])==16
        assert tested['pulse']['a']=='history-pulse-short'
        assert [v for v in original['gestures'] if v['a']=='history-pulse-short']==tested['original']
        assert panel['gestures']==[tested['pulse'] if v['a']=='history-pulse-short' else v for v in original['gestures']]
        result['repeat']=dict(original=tested['original'][0]['pre'],balanced=tested['pulse']['pre'],
                              replay=tested['pulse']['nullPeak'],effect=tested['pulse']['peak'])
        files.extend(('listen/repeat','noise'))
    mark=read('mark/results')
    assert all(digest(ROOT/f)==v for f,v in mark['pins'].items())
    result.update(mark={k:mark[k]['passed'] for k in ('all','neighbors')},browser=len(browser['cuts']),
                  stream=cases['status'],prior_false_claims=len(prev['leaks']),
                  sources={key:digest(HERE/(key+'.json')) for key in files})
    (HERE/'receipt.json').write_text(json.dumps(result,indent=2)+'\n')
    print(uid[:12],result['saved'],result['contacts'],result['stream'],result['browser'],result['mark'])

if __name__=='__main__':main(Path(sys.argv[1]).resolve())
