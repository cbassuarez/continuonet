"""Isolate one earlier performance, without redrawing the proposal or moving the cut."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))
from form_test import bridge, score

api=bridge('viol')
import string_player
import bow_return
from hands import hand_release, reachable, pitches

class Quiet(bow_return.Returns):
    """Replace only the remembered intensity in the comparison."""
    def begin(self, event):
        super().begin(event)
        if event in self.starts:
            self.echo=bow_return.answer([dict(row,dynamic=0) for row in self.last])

class Forget(bow_return.Returns):
    """Withhold earlier gestures without changing the current physical hand."""
    def begin(self, event):
        super().begin(event)
        if event in self.starts:
            self.last=[]
            self.echo=None


def eligible(candidate):
    for g in candidate['trace']['grips']:
        assert reachable('viol',g['shape'])
        assert pitches('viol',g['shape'])==g['pitches']
        assert all(0<=x<=.60 for s in g['strokes'] for x in s['position'])
        d=g.get('division')
        if d and d['kind']=='return':
            assert d['split']==.5 and 0 < d['generalPairDotted'] < 1
            st=g['strokes'][-1]
            within=[(m,k) for m,t,u,k in candidate['notes'] if st['on']<=t<st['off']]
            root,=g['pitches']
            assert [m for m,k in within]==[root,d['pitch'],root]
            assert abs(root-d['pitch']) in (3,4)
            assert all(k>>1&7 == d['contact']['course'] for m,k in within)
            assert all(k&64 for m,k in within[1:])
    last={}
    for m,t,u,k in candidate['notes']:
        c=k>>1&7
        assert last.get(c,0.)<=t<u<=candidate['length']+1e-8
        last[c]=u
        if k&256:
            assert (m,c,k>>4&3) in string_player.POSITIONS['tasto']


def run(name,c):
    proposal=json.loads(api['_keyboard'](json.dumps(dict(c,instrument='harpsichord'))))
    assert 'error' not in proposal, proposal.get('error')
    def invoke(policy):
        with patch.object(string_player,'Returns',policy):
            result=deepcopy(proposal)
            string_player.project(c,result,'viol',{})
        assert proposal['sha256']==result['trace']['proposalSHA256']
        assert result['bass']==proposal['bass']
        result=json.loads(json.dumps(result))
        eligible(result)
        return result
    trial=invoke(bow_return.Returns)
    plain=invoke(Forget)
    quiet=invoke(Quiet)
    labels=trial['trace']['sections']
    assert labels[0]['previous']==0
    first_return=next(s for s in labels if s['previous'])
    cut=trial['bass'][first_return['first']]
    def prefix(q):
        return [n for n in q['notes'] if n[1]<cut]
    assert prefix(trial)==prefix(plain)==prefix(quiet)
    grips=trial['trace']['grips']
    assert [g['pitches'] for g in grips]==[g['pitches'] for g in plain['trace']['grips']]
    def plane(shape):
        return sum(c for c,f in shape)/len(shape)
    transitions=[]
    for j,(g,h) in enumerate(zip(grips,plain['trace']['grips'],strict=True)):
        if g['shape']==h['shape']:
            continue
        assert 0<j<len(grips)-1
        a,b=grips[j-1]['shape'],grips[j+1]['shape']
        def travel(x):
            return abs(plane(a)-plane(x))+abs(plane(b)-plane(x))
        def shift(x):
            return hand_release('viol',a,x)+hand_release('viol',x,b)
        before,after=h['shape'],g['shape']
        saved=travel(before)-travel(after)
        ms=1000*(shift(after)-shift(before))
        assert saved>0 and ms<=1e-6,(name,j,saved,ms)
        transitions.append(dict(event=g['event'],previous=a,original=before,chosen=after,
                                following=b,saved=saved,extraHandMs=ms))
    for section in labels:
        response=section['bowReturn']
        assert bool(section['previous'])==bool(response['previous'])
        if not section['previous']:
            assert not any(response[k] for k in ('answered','overFingerboard','changedCourse'))
    if name=='Rondeau':
        assert trial['notes']!=quiet['notes']
        assert trial['notes']!=plain['notes']
    return dict(name=name,notes=len(trial['notes']),answer=sum(bool(g['echo']) for g in grips),
                moves=sum(bool(g['division'] and g['division']['kind']=='return') for g in grips),
                rejoin=sum(bool(g['division'] and g['division']['kind']=='rejoin') for g in grips),
                moved=[t['event'] for t in transitions],transitions=transitions,
                tasto=sum(1 for n in trial['notes'] if n[3]&256),
                changed=trial['notes']!=plain['notes'],sensitive=trial['notes']!=quiet['notes'],
                trial=trial['sha256'],control=plain['sha256'],sections=[s['bowReturn'] for s in labels])


def streaming():
    c=dict(score('binary',71102),instrument='viol')
    lead=' '.join(c['text'].split()[:2])
    first=json.loads(api['realize'](json.dumps(dict(c,finish=lead,continuation=dict(after=None,keep=32)))))
    after=first['join29']['after']
    assert set(after['body']['stringHand']['returns'])=={'A','B'}
    next_part=json.loads(api['realize'](json.dumps(dict(c,continuation=dict(after=after,keep=None)))))
    assert next_part['join29']['before']==after['digest']
    assert next_part['trace']['sections'][0]['bowReturn']['previous']==8
    after['body']['stringHand']['returns']['A'][0]['dynamic']+=1
    assert 'error' in json.loads(api['realize'](json.dumps(dict(c,continuation=dict(after=after,keep=None)))))


if __name__=='__main__':
    cases=json.loads(subprocess.check_output(['node',HERE/'form_test.mjs'],cwd=ROOT))
    readings=[]
    for name in ['Rondeau']+[k for k in cases if k!='Rondeau']:
        report=run(name,dict(cases[name],seed=71102,instrument='viol'))
        print(*(report[k] for k in ('name','notes','answer','moves','rejoin','tasto','moved','changed','sensitive')),flush=True)
        readings.append(report)
    streaming()
    dest=ROOT/'local/instrument_practice/returns.json'
    dest.write_text(json.dumps(readings,indent=2)+'\n')
