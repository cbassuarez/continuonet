"""Post hoc transport checks, without changing any selected coefficient."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from fit import (HERE, OUT, np, json, target, data, fit_one, output, constant, weight,
                 extract22, filter_rows, metrics, write, pooled, support, digest, join24, m)


def main():
    package=join24._data()
    frozen=json.loads((OUT/'fit.json').read_bytes())['configs']
    config=frozen['split']
    selection=config['models'][config['chosen']]
    assert selection['block']=='current' and package['temperature']==1.
    source=extract22.inputs(extract22.ARCHIVE)
    train,y=target(data(source,'train')[0],'split')
    test,v=target(data(source,'test')[0],'split')
    assigned=np.zeros((len(v),2))
    control=np.zeros((len(v),2))
    checks={}
    for player in np.unique(test['player']):
        include=train['player']!=player
        hold=test['player']==player
        a=filter_rows(train,include)
        b=filter_rows(test,hold)
        assert not set(a['player'])&set(b['player'])
        model=fit_one(a,y[include],'split',selection['block'],selection['penalty'])
        prior=constant(y[include],weight(a),'split')
        assigned[hold]=output(model,b,'split')
        control[hold]=pooled(prior,int(hold.sum()))
        checks[str(player)]=dict(rows=int(hold.sum()),
             current=metrics(v[hold],assigned[hold],weight(b),'split'),
             constant=metrics(v[hold],control[hold],weight(b),'split'))
    def subset(d):
        names=list(m.FEATURES['recent'])
        x=d['x']
        bars=(x[:,names.index('from_duration')]==2)&(x[:,names.index('to_duration')]==2)
        down=(x[:,names.index('from_accent')]==1)&(x[:,names.index('to_accent')]==1)
        size=x[:,names.index('size')]==3
        pace=x[:,names.index('time_available')]>=2.5
        return {n:int(k.sum()) for n,k in {'four_quarters_either_side':bars,'both_accents':down,
                  'both_accents_and_three_keys':down&size,'longer_2p5_seconds':pace,
                  'four_quarters_three_keys':bars&size,'similar_to_24034':bars&down&size&pace}.items()}
    report=dict(test_pin=digest(HERE/'results.json'),players=checks,
                aggregate=dict(current=metrics(v,assigned,weight(test),'split'),
                               constant=metrics(v,control,weight(test),'split')),
                improved=sum(row['current']['nll']<row['constant']['nll'] for row in checks.values()),
                support=dict(train=subset(train),test=subset(test)))
    print(report['aggregate'],report['improved'],report['support'])
    write(HERE/'sensitivity.json',report)


if __name__=='__main__':
    main()
