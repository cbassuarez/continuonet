"""Attach the written bar coordinate only in the opt-in practice snapshot."""


def install(files,edit):
    # Retain the exact earlier module bytes on old mounts. This uses the
    # score and parts already resolved by the string projection once per pass.
    edit(files,'practice/bow_return.py','        self.starts={row', '''        self.position=None
        self.starts={row''')
    edit(files,'practice/bow_return.py','        if self.bar<0 or s.beat==0:', '''        if self.position:
            self.bar=self.position(self.section,s)
        elif self.bar<0 or s.beat==0:''')
    name='practice/string_player.py'
    edit(files,name,'from bow_return import Returns','''from bow_return import Returns
from bow_bars import onset_bar''')
    edit(files,name,"    memory=Returns(sections,prior.get('returns',{}),POSITIONS)",'''    memory=Returns(sections,prior.get('returns',{}),POSITIONS)
    # A signed chain started on the old clock keeps it until it closes.
    if sections and onset_bar and (not prior or prior.get('writtenBowBars')==1):
        width=float(Fraction(meter))*4
        memory.position=lambda section,s: onset_bar(section,s,parts,each,width)''')
    edit(files,name,'                returns=memory.finish())','''                returns=memory.finish(),**({'writtenBowBars':1} if memory.position else {}))''')
    for path in ('practice/bow_return.py',name):
        compile(files[path],path,'exec')
