"""Seal a local listening reader from a previously checked private fit."""
import sys, tempfile, json, argparse
from pathlib import Path
here=Path(__file__).resolve().parent
root=here.parents[1]
sys.path.insert(0,str(root/'release'))
import build, serve
def seal(out, weights):
    out.mkdir(parents=True,exist_ok=True)
    parent,files=build.load_parent('175')
    if parent['after_sha256'] != 'a5a2f45b477471d35cf18f51d29019057fc0ecda742cce9c756619ceebabcfba':
        raise ValueError('Expected the exact R175 listening parent')
    for old,new in [
        ('ContinuoNet R175','ContinuoNet R176'),
        ('def round175(','def round176('),
        (' = round175\n',' = round175 = round176\n'),
        ('verified23 = verified175 =','verified23 = verified176 = verified175 ='),
        ("model='R175'","model='R176'"),
        ('@spacing.place','import adapt176\n\n@adapt176.perform\n@spacing.place')]:
        serve.edit(files,'reader.py',old,new)
    for old in ("trace['model']!='R175'",'untreated R175 reference'):
        serve.edit(files,'r024/strokes/strokes24.py',old,old.replace('175','176'))
    for name,path in [('gesture176.py','gesture.py'),('adapt176.py','adapt.py'),('weights176.json',weights)]:
        files[name]=(here/path).read_bytes()
    files['README.md']=b'# Private listening checkpoint\n\nLocal R176 includes preference weights and exact contact masks. Do not publish.\n\n'+files['README.md'].replace(b'R175',b'R176')
    validate(json.loads(files['weights176.json']))
    with tempfile.TemporaryDirectory(dir=out) as t:
        folder=Path(t)/'player'
        for name,content in files.items():
            dest=folder/name
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(content)
        return build.seal(folder,out,parent,'176')

def validate(w):
    import math
    import re
    sys.path.insert(0, str(here))
    import gesture as g
    def require(condition):
        if not condition:
            raise ValueError('Invalid private timing model')
    def number(x):
        return type(x) in (int, float) and math.isfinite(x)
    require(set(w) == {'compiled', 'axes', 'w', 'regions'} and w['compiled'] is True)
    require(w['axes'] == list(g.AXES) and len(w['w']) == len(g.AXES))
    require(all(map(number, w['w'])))
    for code, rules in w['regions'].items():
        require(re.fullmatch('[0-9a-f]{64}', code) and rules)
        seen = set()
        for rule in rules:
            require(set(rule) == {'admitted','ids','offset','axis','axes'})
            require(type(rule['admitted']) is int and rule['admitted'] >= 0)
            require(rule['axis'] in rule['axes'] and rule['axis'] != 'turn')
            require(set(rule['axes']) <= set(g.AXES))
            require(all(k in set(map(str, range(len(g.AXES)))) and number(v)
                        for k, v in rule['offset'].items()))
            require(rule['ids'] and all(type(i) is int and i >= 0 for i in rule['ids']))
            for idx in rule['ids']:
                require(idx not in seen)
                seen.add(idx)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--weights', required=True, type=Path)
    cli.add_argument('--out', required=True, type=Path)
    args = cli.parse_args()
    print(json.dumps(seal(args.out.resolve(), args.weights.resolve()), indent=2))
