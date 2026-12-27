"""Hand-screened identities. The title, header and physical part must all support a role."""
from pathlib import Path
import sys,json,re,collections
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from cache74 import lists,eligible
from catalog74 import digest,save,normalize,PRE,OUT
# Group conservatively. Extra movements, alternate editions and duplicate
# settings receive a single vote. No Goldberg score is admitted here.
MANUAL="""
5135981 cabezon caballero
5702951 frescobaldi F2.16
5714458 chambonnieres collection
5921241 chambonnieres collection
5954695 jacquet Dminor
644761 purcell ground682
5544689 froberger FbWV655
5917354 sweelinck phrygian
4119786 pachelbel magnificat-I
4152591 pachelbel magnificat-I
5377550 pachelbel P43
3802126 handel HWV607
6117279 handel HWV605
5912365 handel HWV432
5916792 handel HWV432
5917090 handel HWV432
5969735 krebs bourree-Am
6281176 telemann TWV33
6281302 telemann TWV33
6281761 telemann TWV33
1814311 stanley Op6
795541 pescetti sonata-VI
795556 pescetti sonata-VI
5240137 seixas sonata24
5023258 soler sonata90
1938951 myslivecek cembalo
5926482 galuppi andante
5853966 buxtehude morgenstern
5628851 rameau Rameau-I
5641722 rameau Rameau-suite
5955135 rameau Rameau-suite
"""
SONATAS={'1887836':23,'2180221':27,'3779791':526,'3779856':116,'4891183':87,
         '5123119':98,'5909167':158,'5910233':346,'5918309':32,'5955813':35,
         '6119720':58,'6218482':466,'6219638':1,'6221435':4,'6396011':6}
ORGAN={'4820047':('bach','BWV582')}
for k,j in zip('5135608 5368380 5699070 5704253 5706662 5710249 5711254 5737919 5924212'.split(),
               (161,159,159,143,137,144,147,136,156),strict=True):
    ORGAN[k]=('buxtehude','BuxWV'+str(j))
SUITES={'5791456','5793634','5820629','5820731','5916002','5917165'}
GROUND={'5912365':'passacaille','644761':'ground','5954695':'chaconne','5377550':'chaconne',
        '4820047':'passacaille','5135608':'passacaille','5368380':'chaconne','5699070':'chaconne',
        '5702951':'folia','5917090':'gigue'}
# Named editions of the early voice + continuo study. The Schuetz editions
# overlap the old DCML studies and are reserved for cross-edition checks.
DUETS="""
francesca 5746318 5747959 5748128 5748461 5748785 5758506 5761006 5763328 5763400 5763818 5767989 5768896 5770794 5774581 5785662 5785851
giulio 5748543 5748866 5751217 5756036 5766876 5773844 5783020 5786325
strozzi 5752657 5754734 5758030 5761120 5775069
schutz 5745326 5746150 5750796 5752924 5763876 5767330 5768474 5771762 5774613
stefani 5746191 5752418
monteverdi 5746332
purcell 5753422 5767485
biber 128785 5983868
falconieri 1847861
"""
def mapping():
    origin={k:('pair',a,b)for k,a,b in (line.split()for line in MANUAL.strip().splitlines())}
    origin.update({k:('pair','scarlatti',f'K{v:03d}')for k,v in SONATAS.items()})
    origin.update({k:('pair','buxtehude','BuxWV250')for k in SUITES})
    origin.update({k:('manuals and pedal',*v)for k,v in ORGAN.items()})
    for line in DUETS.strip().splitlines():
        author,*ids=line.split()
        for k in ids:
            assert k not in origin
            origin[k]=('two parts',author,k)
    return origin
def load(p):return json.loads(p.read_bytes())
def prepare():
    rows,ed,rights=lists()
    old=load(PRE/'round026/banks/editions.json')
    dances=load(PRE/'round025/dances/sources.json')['credits']
    row56=load(PRE/'round056/dance/editions.json')['works']
    player=PRE.parent/'player'
    bars=load(player/'BAR-SPLITS.json')['split']
    a=load(player/'ANSWER-CREDITS.json')['files']
    r=load(player/'REENTRY-CREDITS.json')
    m=r['movement']['files'];past={k.split('/')[-1]for k in r['editions']}
    p26={v['file']:v for v in old if v['file'].isdigit()}
    groups=collections.defaultdict(set)
    for v in old:groups[v['group']].add(v['split'])
    admitted={}
    for k,(layout,who,group)in mapping().items():
        row,doc,credit=rows[k],ed[k],rights[k]
        assert doc['layout']==layout,(k,layout,doc['layout'])
        assert eligible(row,doc) and row['license']==credit['license']in ('publicdomain','cc-zero')
        assert not any(v['transpose']for v in doc['parts'])
        if layout!='two parts':assert not any(v['lyrics']for v in doc['parts'])
        else:
            assert re.search(r'(?i)\b(bc|continuo|b[. ]*c)\b',doc['parts'][-1]['name'])
            who1={'francesca':'francesca caccini','giulio':'giulio caccini','falconieri':'falconier'}.get(who,who)
            assert who1 in normalize(' '.join([row['title'],*doc['authors'],*doc['header'],*doc['names']])),k
        before=[]
        if k in bars:before.append('bar-'+str(bars[k]))
        if k in past:before.append('reentry')
        for col,data in [('answer',a),('motion',m)]:
            for lab in (k,'pdmx/'+k):
                if lab in data:before.append(col+'-'+str(data[lab]['split']))
        if k in dances:
            assert dances[k]['sha256']==doc['sha256'];before.append('dance25')
        if k in row56:before.append('dance56')
        if k in p26:before.append('bank26')
        # Both lines match K032. The edition's K. 23 title is inconsistent.
        if k=='1887836':before.append('title conflict K032')
        if who=='pescetti':before.append('overfull meter')
        if k=='5954695':entry_note='movement title conflict'
        else:entry_note=None
        before.extend('group26-'+v for v in sorted(groups[group]))
        if who=='schutz':before.append('cadence archive')
        if who in ('buxtehude','rameau'):before.append('external keyboard family')
        if who=='monteverdi':before.append('cadence family')
        kit='continuo'if layout=='two parts'else 'pedal'if layout!='pair'else 'keyboard'
        entry=dict(key=k,pool=kit,author=who,group=group,previous=before,genre=GROUND.get(k),note=entry_note,
                   tracks=row['tracks'],measures=doc['parts'][0]['measures'],title=row['title'],
                   header=doc['header'][:3],url=credit['url'],license=row['license_url'],
                   sha256=doc['sha256'],metadata=credit['hash'])
        admitted[k]=entry
    return admitted
if __name__=='__main__':
    records=prepare()
    save(D/'credits.json',records)
    print(collections.Counter((r['pool'],bool(r['previous']))for r in records.values()))
