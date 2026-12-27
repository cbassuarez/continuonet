"""Inspect exact contacts and the guide chosen after motion in ordinary R026."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import os
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
P=ROOT/'local/round026/player-536b00dd570f'
OUT=ROOT/'local/round027/travel'
PIN='536b00dd570f59d865cc0a4dbb4ad68eade9ab7415224259b187fb2f68dd119c'

def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def check():
    f=json.loads((P/'r026/manifest.json').read_bytes())
    assert f['sha256']==PIN and all(digest(P/k)==v for k,v in f['files'].items())


def save(path,obj):
    path.write_text(json.dumps(obj,sort_keys=True,allow_nan=False,indent=1)+'\n')

os.chdir(P)
sys.path[:0]=[str(P),str(HERE)]
import reader,legacy06,keyaudit,voice11,keybed,play
from r024 import ledger24,fixed24,arrival24
from r024.physical import physical24
from r022.travel import centre
from r026.binds import binds26

DEV=(
    ('descent','C','4/4','C3 B2:6 A2 G2 | F2 E2:6 D2 G2','C3*4'),
    ('rise','C','2/4','C3 D3 | E3 F3 | G3 A3 | F3 G3','C3*2'),
    ('leap','Dm','3/4','D3*2 F3 | A3*2 Bb3 | G3*2 E3:6 | C#3:6*2 A2:#','D3*3'),
    ('low','G','3/4','G2 A2 B2 | C3 D3 E3 | C3 A2 D2','G2*3'),
    ('compound','Em','6/8','E3*1.5 G3*1.5 | A3*1.5 B3*1.5 | C3*1.5 B2:#*1.5','E3*3'),
    ('high','F','6/8','F3*1.5 D3*1.5 | C3*1.5 A2*1.5 | Bb2*1.5 C2*1.5','F3*3'),
    ('fourths','C','2/4','C3 F3 | G3 C4 | A3 D3 | F2 G2','C3*2'),
    ('octaves','Am','4/4','A3*2 E3:#*2 | F3*2 C3*2 | D2 F2 G2 E2:#','A3*4'),
)


def requests():
    for j,(name,key,meter,text,finish) in enumerate(DEV):
        for k in range(4):
            yield dict(name=name,cfg=dict(text=text,key=key,meter=meter,finish=finish,passes=3,
                seed=27001+4*j+k,school=('continuo','diruta','couperin','santamaria')[k],
                bpm=(78,104,80,108)[k],instrument=('organ','harpsichord')[(k//2+j)%2],
                florid=1,timing='micro'))


def scope(p):
    cycles={}
    for r in p['structure']:
        cycles[r['event']]=r['cycle']
    n=len(cycles)
    for i in range(1,n):
        if cycles[i]!=cycles[i-1]:
            yield i,'return'
        elif i==n-1:
            yield i,'arrival'
        elif i==n-2:
            yield i,'approach'
        elif i==n-3:
            yield i,'preparation'
        elif i+1 in cycles and cycles[i+1]!=cycles[i]:
            yield i,'pre_return'


def row(p,j):
    i,s,r=j['event'],j['slot'],j['R']
    v=p['voicelines'][s]
    before,after=r['before'],r['after']
    shift=abs(r['shift']) if r['shift'] is not None else None
    planned=v.get('previous_grip')
    actual=p['structure'][s]['voicing']
    old=abs(centre(before)-centre(planned)) if before and planned else None
    same=bool(planned and sorted(m%12 for m in planned)==sorted(m%12 for m in actual))
    near=bool(same and old is not None and shift is not None and old>=5 and shift<old and
              abs(centre(actual)-centre(before))<old)
    prior=p['voicelines'][s-1]
    cue=[m for line in prior['voices'] if len(line)>1 for m,a,b in line[-1:]
         if (j['tick']-b)*p['trajectory'][i-1]['mpb']<75*960000]
    attacks=[n for n in p['actions'] if n['i']==s and n['hand']=='R']
    bare=bool(attacks and all(n['kind'] in ('place','spread') for n in attacks))
    destination='preparation'
    angle=abs(centre(actual)-centre(before)) if before else None
    return dict(event=i,slot=s,breath=r['breath'],reduced=r['reduced'],late=r['late_fill'],
        count=len(after),valid=bool(before and after and r['valid_snapshot']),held=len(r['held']),
        busy=len(r['busy_before']),gap=r['gap_ms'],entry=r['entry_ms'],margin=r['min_margin_ms'],
        movement=shift,planned=old,inversion=near,voiced=same,guide=angle,
        duties=len(j['obligations']),cue=cue,bare=bare,strikes=len(attacks),action=v['action'],
        keys=len(r['first_slot_keys']),beat=p['structure'][s]['beat'])


def evaluate(spec):
    cfg=spec['cfg']
    try:
        p=reader.round026(**cfg)
    except reader.NoReading as ex:
        return dict(spec,declined=[s['stage'] for s in ex.args[1]])
    report=reader.performance(p)
    rows=[]
    for i,phase in scope(p):
        r=row(p,report['joins'][i-1])
        rows.append(dict(r,phase=phase))
    return dict(spec,sha=report['midi'],rows=rows)


def overview(data):
    counts={}
    for item in data:
        for x in item.get('rows',[]):
            t=counts.setdefault(x['phase'],Counter())
            t['all']+=1
            for field in ('breath','reduced','late','valid','held','busy','duties','cue','bare','voiced','inversion'):
                t[field]+=int(bool(x[field]))
            if x['movement'] is not None and x['movement']>=5:
                t['far']+=1
            if x['margin'] is not None and x['margin']<10:
                t['tight']+=1
    return counts


def main():
    check()
    data=[]
    for spec in requests():
        data.append(evaluate(spec))
        if len(data)%8==0:
            print(len(data),sum('sha'in t for t in data),flush=True)
    save(OUT/'ordinary.json',data)
    stats=overview(data)
    print(stats)
    save(HERE/'ordinary.json',dict(player=PIN,code=digest(HERE/'observe.py'),raw=digest(OUT/'ordinary.json'),
        total=len(data),played=sum('sha'in t for t in data),by_phase=stats))

if __name__=='__main__':
    main()
