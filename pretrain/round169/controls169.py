"""Exercise explicit controls, pulse-normalized meters and actual continuing hands."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from panel169 import D,L,verify,run,report,case,prefer,fp
from evidence169 import groups,edges
from collections import Counter
import json
def checks():
    for j in range(3):
        x=case(1391300+j,'chaconne',84,'inegal','Am',
               'A2 C3 F3 D3 F3 E3:# A2 G2 B2:6 E3:# A2','3/4')
        for name,tags in dict(
            quiet=dict(florid=0),flat=dict(timing='straight'),organ=dict(instrument='organ'),
            light=dict(light=list(range(11))),omit=dict(rh_options=dict(omit=list(range(11)))),
            air=dict(style='air'),wrong=dict(style='sicilienne'),wrongTrip=dict(meter='6/8'),
            two=dict(meter='6/8',style='sicilienne'),
            equalPulse=dict(meter='6/8',style='sicilienne',bpm=126),
            triple=dict(),pas=dict(style='passacaille'),
            partial=dict(light=[1,2,4,5,7,8])).items():
            yield name+'-'+str(j),dict(x,**tags)
        yield 'slow-'+str(j),case(1391300+j,'chaconne',126,meter='3/2')
def play(c):
    import reader,keyaudit
    from grounds103 import continued
    after=None;states=[]
    for j in range(3):
        req=continued(dict(c,seed=c['seed']+j),after)
        p=reader.chains(**req);out=verify(p,req)
        join=p['round024']['join29'];after=join['after']
        body=after['body'];limit=join['keep']
        phase=round(p['structure'][0]['beat']*960)
        assert len(body['form106']['past'])==j+1
        assert all(round(s['beat']*960)==(round(s['t']*960)+phase)%2880 for s in p['structure'])
        hits=[]
        for slot,row in zip(p['structure'],p['voicelines'],strict=True):
            if 'bar169'not in row:continue
            mark=row['bar169']
            assert slot['event']<limit and slot['beat']==mark['phase']
            assert mark['start']-960*mark['phase']>=2880
            hits.append([slot['event'],mark['edits']])
        states.append(dict(midi=out['midi'],hand=after['digest'],phase=phase,
            count=out['contacts'],history=j+1,marks=hits))
    return states
def collect(mode):
    data={};step={}
    with prefer(mode):
        for k,c in checks():
            r=report(c)
            w=1440 if c['meter']=='6/8'else 1920 if c['meter']=='3/2'else 960
            t=edges(r)
            marks=[z[0]for z in r['changes']]
            if k.startswith('partial'):assert not set(marks)&set(c['light'])
            dist=Counter(round((x%w)/w*12)%12 for x,v in groups(r['notes'],t,0,r['clock'][-1][0]))
            data[k]=dict(midi=r['midi'],n=r['n'],hits=r['total'],marks=marks,bass=r['bass'],clock=fp(r['clock']),
                nominalMs=w/960*60000/c['bpm'],actualMs=t(w),histogram=sorted(dist.items()),
                waves=len(r['flow']))
        for j in range(2):
            for i,name in enumerate(('chaconne','passacaille','sicilienne')):
                c=case(1391400+j*50+i*10,style=name,meter='3/4'if i<2 else'6/8',bpm=102)
                if j:c['text']='D3*1 | G2*3 | B2:6*3 | C3*3 | A2*3 | D3*3 | G2*2'
                step[f'{name}-{j}']=play(c)
    return dict(data=data,stream=step)
def main(v,mode):
    pin=run.init(v)['checkpoint']
    rows=collect('control')
    trial=collect(mode)
    for k,x in rows['data'].items():
        r=trial['data'][k]
        if k.split('-')[0]not in ('partial','triple','pas'):assert r==x,k
        assert all(x[tag]==r[tag]for tag in ('clock','bass','hits'))
    print('direct',len(rows['data']),sum(z!=trial['data'][k]for k,z in rows['data'].items()))
    print('stream',len(rows['stream'])*3,sum(x['midi']!=y['midi']for k,vv in rows['stream'].items()for x,y in zip(vv,trial['stream'][k],strict=True)))
    (D/f'controls-{v}-{mode}.json').write_text(json.dumps(dict(pin=pin,ordinary=rows,rehearsal=trial),indent=1)+'\n')
if __name__=='__main__':main(*sys.argv[1:])
