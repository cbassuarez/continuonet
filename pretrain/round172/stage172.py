"""Stage source for the ordinary reader. Study code and user examples never ship."""
from pathlib import Path
D=Path(__file__).resolve().parent
P=D.parent

def preparation(p,edit):
    (p/'r172/prepare172.py').write_bytes((D/'prepare172.py').read_bytes())
    edit(p/'reader.py','@plain168.rehearse\n@notation73.shared',
         'from r172 import prepare172\n\n@plain168.rehearse\n@prepare172.revisit(NoReading)\n@notation73.shared')
    edit(p/'legacy06.py',"    log['stage'] = 'harmony, preparation and cadence'\n",
         """    log['stage'] = 'harmony, preparation and cadence'
    if piece['counterpoint']['unprepared']:
        from r172 import prepare172
        prepare172.notice(log,piece)
""")
    edit(p/'legacy06.py',"    summary = sonority9.analyze(midi,piece)['summary']\n",
         """    summary = sonority9.analyze(midi,piece)['summary']
    if summary['unprepared']:
        from r172 import prepare172
        prepare172.notice(log,piece)
""")
    edit(p/'decisions.py',"def grip_path(sl,home,seed,octaves=(),graph=None,excluded=None):\n",
         """def grip_path(sl,home,seed,octaves=(),graph=None,excluded=None):
    from r172 import prepare172
    if prepare172.active():
        return prepare172.path(_ordinary,sl,home,seed,octaves,graph,excluded)
    return _ordinary(sl,home,seed,octaves,graph,excluded)

def _ordinary(sl,home,seed,octaves,graph,excluded,additional=None):
""")
    edit(p/'decisions.py',"        vs=vocabulary(s,home,octaves,i,excluded)\n",
         """        vs=vocabulary(s,home,octaves,i,excluded)
        if additional:
            from r172 import prepare172
            vs=prepare172.add_pair(vs,s,i,additional,octaves,excluded)
""")
    edit(p/'play.py','    return enter,leave,carry,cp\n',
         """    from r172 import prepare172
    if prepare172.active():prepare172.carry(sl,path,leave,carry)
    return enter,leave,carry,cp
""")

def gestures(p,edit):
    for r,files in [('169',('bar169.py','bar169.json')),('170',('dispatch170.py','couple170.py'))]:
        here=p/('r'+r);here.mkdir()
        for f in files:(here/f).write_bytes((P/('round'+r)/f).read_bytes())
    old='    for net,trial,edits,family,after,gain in sorted(best,key=lambda a:-a[0]):\n'
    edit(p/'r119/dance119.py',old,
        """    from r169 import bar169
    best=bar169.propose(p,i,options,count,hist,j,w,sig,stay,f,before,best)
"""+old)
    edit(p/'r122/speak122.py',
        """        chosen=renew(p,i,events,p.window122)
        if chosen is not None:return chosen
""",
        """        chosen=renew(p,i,events,p.window122)
        if chosen is not None:
            from r170 import couple170
            return couple170.propose(p,i,events,chosen)
""")
    old='            if replay is not None:\n'
    edit(p/'voice15.py',old,
        """            if replay is None and kb.right is p:
                from r169 import bar169
                from r170 import couple170,dispatch170
                rescue=dispatch170.retry(run,args,config,result,check,(bar169,couple170))
                if rescue is not None:result,check=rescue
"""+old)
