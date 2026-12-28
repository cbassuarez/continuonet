"""Synthetic landing fit and projected acoustic margins, frozen before integration."""
WEIGHTS=[0.0083756193, -0.167443214, -0.1414683422, 0.024860584, 0.0697272045, 0.1801510787, -0.1553373059, 0.1218331495, -0.0080872938, -0.097016952, 0.0051095719, 0.116615902, -0.167443214, -0.1362128217, -0.0858456148, 0.010052617, 0.0635636152, -0.0690442994, 0.1290420702, 0.2310804182, 0.1613922485]
MARGIN=1.0
TEXTURE={'line': {'n': 19, 'positive': 16, 'coef': [1.0578314906, 0.182442726, -0.0469491448, -0.0028559634, 0.3686727626, -0.1880572819, -0.0556770214, 0.8085396054]}, 'lift': {'n': 21, 'positive': 20, 'coef': [2.4195160258, 0.1694494876, -0.1027439062, -0.0549955705, 0.3009386719, -0.3260476973, -0.1186024716, 0.826374107]}, 'passing': {'n': 3, 'positive': 3, 'coef': [1.9547780298, -0.0038209618, 0.0330073645, -0.0, -0.0372607941, -0.0355836203, 0.0, 0.0]}, 'pair': {'n': 18, 'positive': 0, 'coef': [-1.8959439898, -0.0575423803, -0.345481441, 0.2600927143, -0.067751473, -0.1903120511, -0.1772985219, 0.4617970019]}}

def predictors(p,kw):
    return [1,p['seconds']-.65,(p['third']-66)/12,(p['third']-p['bass'])/12-1.,
            kw['florid']-.5,p['tick']/960-.75,
            int(p['third']==min(p['grip'])),int(str(kw['meter']).endswith('/8'))]


def order(x,kinds,level):
    if not x:return []
    scores={k:sum(a*b for a,b in zip(x,TEXTURE[k]['coef'],strict=True))for k in kinds}
    # Prefer a connected third if the projected margin is already sufficient.
    # The rarer ornament is opt-in via amount and must still pass the hand.
    def preference(k):
        return (min(MARGIN,scores[k]),{'passing':3,'line':2,'lift':1,'pair':0}[k])
    return sorted((k for k in kinds if k!='pair' and (k!='passing' or level>=.75)),
                  key=preference,reverse=True)[:2]


def rank(base,plans,kw):
    by={p['kind']:p for p in plans}
    cfg=dict(meter=kw.get('meter') or '/'.join(map(str,base['time_signature'])),florid=kw.get('florid',1))
    return [by[k] for k in order(predictors(plans[0],cfg),by,cfg['florid'])]


def rating(r,weights):
    x=r['x']
    age=(r['edge']-r['at'])/960
    h=(r['m']-67)/12
    features=[x[7],x[8],x[9],x[10],x[11],x[12],x[14],x[18],x[19],x[20],x[21],x[22],
              h,h*h,int(r['m']%12 in (1,3,6,8,10)),age,int(r['slot']>1)*x[11],
              int(r['slot']>1)*x[14],int(r.get('extra')=='through'),x[3]*x[11],x[4]*x[11]]
    return sum(a*b for a,b in zip(features,weights,strict=True))


def clear(p,row):
    import record
    sec=record.clock(p)[1]
    edge=row['edge']/960
    return any(n['hand']=='R' and n['on']>=edge and sec(n['on'])-sec(edge)<.100 for n in p['actions'])
