"""Scope the existing R029 seventh check and recovery to sounding pairs."""


def apply(player, edit):
    path = player / 'r029/join29.py'
    edit(path, 'def complete(p,required,rows):', '''def sounding(p,required,rows):
    # The bridge can remove an entire harmony (rest, bare bass or octave).
    # A source which already lacked that harmony still owes the written notes.
    # Check each occurrence separately, including holds across the boundary.
    source=p['fingering']['assignments']
    def removed(s):
        lo,hi=round(960*s['t']),round(960*(s['t']+s['d']))
        def presence(keys):
            active=[n for n in keys if n['tick']<hi and n['end']>lo]
            return bool(active),any(n['track']==2 and n['pitch']!=s['b']+12 for n in active)
        before=presence(source)
        after=presence(rows)
        return any(old and not new for old,new in zip(before,after))
    return {i:r for i,r in required.items() if not any(removed(s) for s in p['structure'][i:i+2])}


def complete(p,required,rows):''')
    edit(path, """    if projection is None:
        complete(p,sevenths(p,keep),inc['rows'])""", """    wanted=sevenths(p,keep)
    if projection is not None and wanted:
        wanted=sounding(p,wanted,inc['rows'])
    complete(p,wanted,inc['rows'])""")
    edit(path, """                required=sevenths(first,continuation.get('keep')) if projection is None else {}""",
         """                required=sevenths(first,continuation.get('keep'))
                if projection is not None and required:
                    import reader
                    try:
                        rows=rendered(first,keyaudit.decode(reader.verified29(first)),projection)
                        required=sounding(first,required,rows)
                    except (ValueError,AssertionError):
                        # judge verifies each attempted reading, including any alternate entrance.
                        required={}""")
