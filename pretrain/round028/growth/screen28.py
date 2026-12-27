"""Conservative keyboard metadata screen. Never read audio, MIDI or web resources."""
from collections import Counter
import csv,json,re,sys,unicodedata
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OUT=ROOT/'local/round028/growth'
sys.path.insert(0,str(ROOT/'pretrain/round026/banks'))
import scores as old
import extract as classic
pdmx=old.pdmx
CATALOG=ROOT/'pretrain/round026/banks/editions.json'
ASAP=ROOT/'local/pretrain/round-009/sources/asap.zip'
PINS={CATALOG:'d2c2420b396d4f973eda5dccada503e722f1ce77af7d1c0622dc7b7b110b784b',
      ASAP:'510857083c69ce8216a09d7b350119f34da4b4be88d2cb484d82312ba3cbfc54',
      ASAP.with_name('ASAP.md'):'4c0cf082cbed77fa4e1e471db0c5e4352aca8c3a1a6b025f8225c12228a638af'}
HELD=('Chopin','Schumann','Czerny','Haydn')
FAMILIES=('Beethoven','Mozart','Haydn','Schubert','Schumann','Mendelssohn','Chopin','Liszt',
          'Brahms','Czerny','Grieg','Scriabin','Tchaikovsky','Burgmuller','Kuhlau','Clementi',
          'Heller','Alkan','Hummel','Diabelli','Cramer','Cimarosa','Scharwenka','Reinecke','Balakirev')
ARCHIVE=('Beethoven','Mozart','Haydn','Schubert','Schumann','Chopin','Liszt','Brahms','Scriabin','Balakirev')
FAMILY=re.compile(r'\b('+('|'.join(n.lower() for n in FAMILIES))+r')\b')
ARR=re.compile(r'\barr\b|arrang|adapt|remix|orchestr|fantasy on|simplif|transcri|after |inspired|medley|fichier|cover|tutorial|easy piano|retrograde|paraphras|version|bearbeitung|reduc|paganini|wagner|tannhauser|theme[s]? from|improvis|recompos|beginner|easy |4 hands|four hands|duet|\b4h\b|concerto|symphon|quartet|trio|violin|cello|opera\b|flute|overture|two pianos|unfinished')
# Exclude genre transcriptions, misattributions, changes of medium, flagged editions and uncertain titles.
REJECT_IDS=set('6223907 4349971 518461 5868939 872331 5204056 5707163 1060041 5926909 5882762 5892479 5892493 5903705 6007082 1665676 5870814 5833250 6392836 58882 24858 5612913 6320132 2590311'.split())
REJECT_GROUPS={
 'Beethoven':('Op4','Op107'),'Brahms':('Op49','Op39'),'Chopin':('Op3',),
 'Grieg':('Op23','Op46'),'Mendelssohn':('Op109','Op61','Op68','Op88'),
 'Mozart':('K256','K350','K487','K5362','K54','K596','K608','K620','K7'),
 'Schubert':('D839','D889','D957','D550'),'Schumann':('Op48',),
 'Tchaikovsky':('Op20','Op71'),
}


def canonical(x):
    return unicodedata.normalize('NFKD',x.casefold()).encode('ascii','ignore').decode()


def pin():
    for file,digest in PINS.items():
        assert sha256(file.read_bytes()).hexdigest()==digest
    assert 'CC BY-NC-SA 4.0' in ASAP.with_name('ASAP.md').read_text()


def work(r):
    artist=canonical(r['artist_name'])
    composer=canonical(r['composer_name'])
    candidates=set(FAMILY.findall(artist+' '+composer))
    if len(candidates)!=1:
        return
    who=candidates.pop().capitalize()
    text=canonical(' '.join(r[k] for k in ('title','subtitle','song_name','composer_name','artist_name')))
    if ARR.search(text) or re.search('clara|fanny|wolfgang amad.*son|michael haydn',text):
        return
    fields=canonical(' '.join(r[k] for k in ('title','song_name','composer_name')))
    prefix={'Mozart':'K','Schubert':'D','Haydn':'Hob16','Liszt':'S'}.get(who,'Op')
    tag={'K':r'k\.?\s*v?','D':'d','S':'s','Hob16':r'hob[ .-]*(?:xvi|16)','Op':r'op(?:us)?'}[prefix]
    nos=set(int(n) for n in re.findall(r'\b'+tag+r'\s*[.:/-]?\s*(\d{1,4})\b',fields))
    if len(nos)!=1:
        return
    n=nos.pop()
    if not n or (who=='Liszt' and not 100<=n<=199):
        return
    if prefix+str(n) in REJECT_GROUPS.get(who,()) or 'arr.' in text or 'inspir' in text:
        return
    return who,prefix+str(n)


def catalog():
    csv.field_size_limit(2**24)
    path=pdmx.SRC/'PDMX.csv'
    pdmx.verify(path)
    counts=Counter()
    rows=[]
    prior={r['file'] for r in json.loads(CATALOG.read_bytes()) if 'member' in r}
    with path.open() as f:
        for r in csv.DictReader(f):
            counts['catalog']+=1
            if r['license'] not in ('publicdomain','cc-zero') or r['license_conflict']!='False':
                continue
            counts['rights']+=1
            if r['tracks'] not in ('0','1','2','4','6','7','19','20') or r['mxl']=='NA' or r['metadata']=='NA':
                continue
            counts['keyboard_hint']+=1
            identity=work(r)
            if not identity:
                continue
            who,group=identity
            k=Path(r['metadata']).stem
            if k in prior or k in REJECT_IDS:
                counts['manual_or_prior']+=1
                continue
            rows.append(dict(source='pdmx',file=k,composer=who,group=who+'-'+group,
                 member=r['mxl'].lstrip('./'),metadata=r['metadata'].lstrip('./'),
                 license=r['license'],license_url=r['license_url'],title=r['title'],credit=r['composer_name'],
                 split='test' if who in HELD else 'train',raw_notes=int(float(r['n_notes']))))
    return rows,counts


def asapgroup(who,work,number):
    if who=='Beethoven':
        n=int(number.split('-')[0])
        return 'Op'+str([2,2,2,7,10,10,10,13,14,14,22,26,27,27,28,31,31,31,49,49,53,54,57,78,79,81,90,101,106,109,110,111][n-1])
    if who=='Haydn':
        return 'Hob16'+number.split('-')[0]
    if who=='Mozart':
        return 'K'+('475' if 'Fantasie' in work else {'11':'331','12':'332','8':'310'}[number.split('-')[0]])
    if who=='Schubert':
        return 'D'+(number.split('-')[0] if work=='Piano_Sonatas' else
           {'Impromptu_op.90_D.899':'899','Impromptu_op142':'935','Moment_Musical_no_1':'780',
            'Moment_musical_no_3':'780','Wanderer_fantasie':'760'}[work])
    if who=='Chopin':
        if work=='Ballades':
            return 'Op'+{'1':'23','2':'38','3':'47','4':'52'}[number]
        if work in ('Polonaises','Scherzos'):
            return 'Op'+number
    return {'Arabeske':'Op18','Kreisleriana':'Op16','Toccata':'Op7',
            'Annees_de_pelerinage_2':'S161','Ballade_2':'S171','Concert_Etude_S145':'S145',
            'Hungarian_Rhapsodies':'S244','Mephisto_Waltz':'S514','Sonata':'S178',
            'Transcendental_Etudes':'S139','Etudes_op_8':'Op8','Sonatas':'Op53',
            'Six_Pieces_op_118':'Op118','Islamey':'Op18','Barcarolle':'Op60','Berceuse_op_57':'Op57',
            'Etudes_op_10':'Op10','Etudes_op_25':'Op25','Sonata_2':'Op35','Sonata_3':'Op58'}[work]


def asap():
    with ZipFile(ASAP) as z:
        assert z.comment.decode()=='afc815c75c42e83a79c03feb6da8a35e77d4c6b8'
        files={n for n in z.namelist() if n.endswith('/xml_score.musicxml')}
        for path in sorted(files):
            _,who,work,*num,_=path.split('/')
            if who not in ARCHIVE or 'Paganini' in work or ('repeat' in path and
                    (path.replace('_no_first_repeat','').replace('_no_repeat','').replace('_repeat','') in files)):
                continue
            group=asapgroup(who,work,next(iter(num),'').replace('_no_repeat',''))
            item=dict(source='asap',file='-'.join(path.split('/')[1:-1]),composer=who,
                      group=who+'-'+group,license='CC BY-NC-SA 4.0',score_path=path,
                      split='test' if who in HELD else 'train')
            assert z.getinfo(path).file_size < 24_000_000
            yield item,z.read(path)


if __name__=='__main__':
    pin()
    OUT.mkdir(parents=True,exist_ok=True)
    rows,catalog_counts=catalog()
    print(catalog_counts,len(rows),sum(r['raw_notes'] for r in rows))
    print('ASAP',Counter(r['composer'] for r,_ in asap()))
    for who in FAMILIES:
        xs=[r for r in rows if r['composer']==who]
        if xs:
            print(who,len(xs),sum(r['raw_notes'] for r in xs),sorted(set(r['group'].split('-')[1] for r in xs)))
    with (OUT/'review.txt').open('w') as f:
        for r in sorted(rows,key=lambda r:(r['group'],r['file'])):
            print(r['group'],r['file'],r['title'][:68],r['credit'][:40],file=f)
