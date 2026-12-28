"""Find the exact issued response in the shared R172 reader and two withdrawals."""
from pathlib import Path
import sys,json
from contextlib import nullcontext
from unittest.mock import patch
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
from panel169 import plans,read,run,L,verify
from evidence169 import edges
TESTS=['range:Gm-7-chaconne','range:Bb-11-chaconne','range:Cm-0-passacaille',
       'range:C-0-passacaille','reserve:G-9-passacaille','range:G-7-passacaille']
OUT=L/'secondary'
def actual(c):
    import reader,keyaudit
    p=reader.chains(**c)
    tag=verify(p,c)
    notes,tempo,_=keyaudit.decode(reader.verified24(p))
    doc=reader.performance(p)
    changes=[(j,v['bar169'])for j,v in enumerate(p['voicelines'])if 'bar169'in v]
    return dict(sha=tag['midi'],clock=tempo,notes=notes,contacts=doc['contacts'],registration=p.get('registration'),
                fingers=p['fingering']['assignments'],altered=changes)
def locator(row):
    time=edges(row);events=[]
    index=0
    for j,(x,u,m,k)in enumerate(row['notes']):
        if k!=2:continue
        z=next(i for i,r in enumerate(row['contacts'])if r['start']==x and r['pitch']==m and r['track']==2)
        events.append((j,index,z,x,u,m,round(time(x),3)))
        index+=1
    return events
def contrast(rows):
    current=rows['active']
    print('changed',[(k,r['sha'][:11],len(r['notes']))for k,r in rows.items()])
    for k in ('withdraw','ordinary'):
        r=rows[k]
        print(k,'clock',r['clock']==current['clock'],'differences',len(set(r['notes'])-set(current['notes'])))
    for i,item in current['altered']:
        print('slot',i)
        for mode,moves in [('active',item['edits']),('withdraw',item['original'])]:
            events=locator(rows[mode])
            for m,a,lift,t,u in moves:
                print(mode,[z for z in events if z[3]==t])
def main(v='172'):
    spec=run.init(v);import reader
    OUT.mkdir(exist_ok=True)
    for which in TESTS:
        panel,name=which.split(':')
        c=dict(plans(panel))[name]
        print(which,c)
        rows=dict(active=actual(c))
        if v=='172':
            from r169 import bar169
            from r170 import dispatch170
            with patch.object(bar169,'targets',lambda hand:None):
                rows['withdraw']=actual(c)
            with patch.object(dispatch170,'retry',lambda *args:None):
                rows['ordinary']=actual(c)
            contrast(rows)
        (OUT/f'{v}-{name}.json').write_text(json.dumps(dict(pin=spec['checkpoint'],which=which,config=c,arms=rows),separators=(',',':')))
if __name__=='__main__':main(*sys.argv[1:])
