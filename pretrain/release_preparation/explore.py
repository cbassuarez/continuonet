from run import *
import cadence9
for role in ['','6','7','65','64','43','42','6-5','7-6','4-3','9-8']:
    for n in ['C3','D3','E3','F3','G2','A2','B2']:
        text=f'D3*1 F3*2 | {n}{":" if role else ""}{role}*3 | G2:4-3*3 | E3*2 B2:6*1'
        try:
            src,sl,score,*_=decisions.written(text,'C',3,None,1,None)
            cadence9.plan(sl,score,src,3,'key')
            g=[]
            path=grip(sl,src['tonic'],76916,(),g)
        except ValueError as exc:
            print('error',str(exc)[:40]); break
        q=voices.audit(sl,path)
        if q['unprepared'] or q['parallels'] or any(x[-1] is None for x in q['required_motion']):
            print(role,n,q['unprepared'],q['parallels'],q['required_motion'],path)
