"""A separate transfer panel with literal thirds, and an exit before the final close."""
MINOR=[
    ('Cm','C3 D3 Eb3 F2 G2 Ab2 Bb2','n'),
    ('Fm','F3 G3 Ab3 Bb2 C3 Db3 Eb3','n'),
    ('Gm','G2 A2 Bb2 C3 D3 Eb3 F3','#'),
    ('Em','E3 F#3 G3 A2 B2 C3 D3','#'),
    ('Bm','B2 C#3 D3 E3 F#3 G3 A3','#'),
    ('Am','A2 B2 C3 D3 E3 F3 G3','#')]

def exercises(report):
    for n,(key,row,mark)in enumerate(MINOR):
        i,ii,iii,iv,v,vi,vii=row.split()
        for form in ('direct','sixth','retained','evaded'):
            for j in range(8):
                meter,q=[('4/4',4),('3/4',3),('3/2',6),('6/8',3)][(n+j)%4]
                seed=161110+1591*n+107*('direct','sixth','retained','evaded').index(form)+j*9
                lead=([i,iv+':6',vii,iii] if not j%2 else [i,vii,iii+':6',iv])
                approach=dict(direct=ii+':6',sixth=vi+':6',retained=vi+':763',evaded=v+':85'+mark+'3')[form]
                tail=[iv,vii,iii,iv,v+':#',i] if j%3 else [ii+':6',iv,iii+':6',ii+':6',v+':#',i]
                tail[-2]=v+':85'+mark+'3'
                def pair(a,b):return f'{a}*{q/2:g} {b}*{q/2:g}'
                before=[pair(*lead[:2]),pair(*lead[2:]),approach+'*'+str(q)]
                after=[pair(*tail[0:2]),pair(*tail[2:4]),pair(*tail[4:]),i+'*'+str(q)]
                for quality in (('VI',)if form=='evaded'else('V','v')):
                    target=(vi+':53'if form=='evaded'else v+':85'+(mark if quality=='V'else '')+'3')
                    text=' | '.join(before+[target+'*'+str(q*(1 if j in (0,7)else 2))]+after)
                    cfg=dict(report,key=key,text=text,seed=seed,meter=meter,closing='key',
                             bpm=(41,54,67,83,58,78,52,99)[j],florid=(.25,.5,.75,1.)[j%4],
                             style='air' if j%2 else 'unspecified',
                             school=('diruta','couperin','santamaria','continuo')[(j+n)%4])
                    yield f'{form}-{quality}-{key}-{j}',cfg,(5,6)
