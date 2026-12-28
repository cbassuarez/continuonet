from hashlib import sha256
SOURCE='c6b0a519ce7c15fd71688eebce7f8afd6708f80157a16c3279ee7d5822c1bb94'
ANCHOR="    if type(keep) is not int or not 0<keep<len(p['bass']):keep=None\n"
INSERT="""    # The preview itself is disposable. Only exact promises about its first
    # slot bind the next hand. Check them before this proposal can be issued.
    if keep is not None:
        owed=p['round024']['join29']['after']['body']['owed']
        if owed:
            first=next(s for s in p['structure'] if s['event']==keep)
            if (triad(first['role'],first['b'],home,first['degrees'])
                    and any(m%12 not in first['pcs'] for _,m in owed)):
                return True
"""

def apply(path):
    f=path/'r168/plain168.py'
    source=f.read_bytes()
    if sha256(source).hexdigest()!=SOURCE or source.count(ANCHOR.encode())!=1:
        raise ValueError('Review the changed plain168 predicate before applying')
    f.write_bytes(source.replace(ANCHOR.encode(),(ANCHOR+INSERT).encode()))
    compile(f.read_bytes(),f.name,'exec')
