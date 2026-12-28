from run import *
import shadow
for role in ['65','6-5','6','7']:
    c=config(('example','C','3/4',f'D3*1 F3*2 | A2:{role}*3 | G2:4-3*3 | E3*2 B2:6*1'),76917)
    r=trace(c)
    print(role,r['paths'][0]['missing'],r['stages'][0]['cp'],r.get('failed','')[:330],flush=True)
    log=[]
    with shadow.shadow(log):
        try:
            p=reader.chains(**c)
            print('OK',p['counterpoint']['unprepared'],log)
        except ValueError as exc: print('Failed',str(exc)[:355])
