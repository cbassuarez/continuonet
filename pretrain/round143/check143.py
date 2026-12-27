"""Different approaches and exits, with the literal written semitone in six tonalities."""
from cases139 import report
BASS=[
    ('Dm','D3 E3 F3 G2 A2 Bb2 C3','#'),
    ('Cm','C3 D3 Eb3 F2 G2 Ab2 Bb2','n'),
    ('Gm','G2 A2 Bb2 C3 D3 Eb3 F3','#'),
    ('Am','A2 B2 C3 D3 E3 F3 G3','#'),
    ('Fm','F3 G3 Ab3 Bb2 C3 Db3 Eb3','n'),
    ('Em','E3 F#3 G3 A2 B2 C3 D3','#')]

def exercises(tag):
    if tag not in ('guard','later'):raise ValueError(tag)
    for n,(key,notes,mark)in enumerate(BASS):
        i,ii,iii,iv,v,vi,vii=notes.split()
        dominant=v+':85'+mark+'3'
        via=[([i,iii+':6',iv,ii+':6',dominant,i],[vii,iii+':6',iv,ii+':6',dominant,i]),
             ([i,vi,iv,iii,ii+':6',v],[iii,vi+':6',ii+':6',iv,dominant,i]),
             ([i,iv,vii,iii+':6',ii+':6',iv],[iv+':6',vii,iii,i,dominant,i])]
        for r,(lead,exit)in enumerate(via):
            if tag=='guard' and r!=0:continue
            for j in range(4 if tag=='later' else 1):
                q,sig=[(3,'3/4'),(6,'3/2'),(3,'6/8'),(4,'4/4')][(j+n+r)%4]
                def pairs(items):
                    return ' | '.join(f'{a}*{q/2:g} {b}*{q/2:g}'for a,b in zip(items[::2],items[1::2]))
                for quality,target in [('V',dominant),('v',v+':853')]:
                    def phrase(pre=vi+':763',last=target,length=2*q):
                        return ' | '.join([pairs(lead),pre+'*'+str(q),last+'*'+str(length),pairs(exit),i+'*'+str(q)])
                    cfg=dict(report,text=phrase(),key=key,meter=sig,closing='key',
                             seed=313012+1741*n+307*r+71*j,bpm=[62,47,82,58][(j+r)%4],
                             florid=(j+1)/4 if tag=='later'else .75,
                             style='unspecified'if (j+n)%2 else 'air',school=('diruta','couperin','santamaria','continuo')[(r+j)%4])
                    if tag=='later':
                        yield f'{quality}-{key}-{r}-{j}',cfg,(7,8)
                    else:
                        for name,extra in [
                            ('off',dict(florid=0)),('organ',dict(instrument='organ')),
                            ('light',dict(light=[6,7])),('omit',dict(rh_options=dict(omit=[6,7]))),
                            ('pass',dict(study=dict(mode='cadence',landings={7:'pass'}))),
                            ('study',dict(study=dict(mode='reference'))),
                            ('sixth',dict(text=phrase(pre=vi+':6'))),
                            ('short',dict(text=phrase(length=q/2))),
                            ('implicit',dict(text=phrase(last=v)))]:
                            yield f'{name}-{quality}-{key}',dict(cfg,**extra),(7,8)
