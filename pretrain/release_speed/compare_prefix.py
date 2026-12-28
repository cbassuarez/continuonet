"""Paired warm R165 solves, one altered stateless classifier. No sample files."""
from pathlib import Path
from itertools import product
import sys, time, json, gc, importlib.util
sys.path.insert(0, str(Path(__file__).resolve().parent))
from study import HERE, stage, cases
from measure import digest, report, stats
from prefix import install

def prepare(folder):
    path=folder/'ornament11.py'
    spec=importlib.util.spec_from_file_location('unmodified_ornament',path)
    before=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(before)
    install(folder)
    import ornament11
    assert Path(ornament11.__file__)==path
    return before.family, ornament11.family

def check(functions):
    def outcome(fn, seq):
        try:
            return fn(seq)
        except IndexError as e:
            return type(e), str(e)
    patterns=0
    for n in range(9):
        for shape in product(range(-2,3),repeat=n):
            assert outcome(functions[0],shape)==outcome(functions[1],shape), shape
            patterns+=1
    print('Exhaustive shape checks',patterns,flush=True)
    return patterns

def pair(reader,functions,name,config,reverse):
    import ornament11
    # Populate the existing reader caches equally before measuring either arm.
    ornament11.family=functions[0]
    original=digest(reader.chains(**config))
    samples=[]
    for arm in ((1,0,0,1) if reverse else (0,1,1,0)):
        ornament11.family=functions[arm]
        gc.collect()
        start=time.perf_counter_ns()
        cpu=time.thread_time_ns()
        p=reader.chains(**config)
        took=time.thread_time_ns()-cpu
        wall=time.perf_counter_ns()-start
        assert digest(p)==original, (name,config['seed'])
        samples.append(dict(variant=arm,cpu_ms=took/1e6,wall_ms=wall/1e6))
        del p
    return dict(name=name,seed=config['seed'],**original,times=samples)

def run(starts,out,exhaustive=False):
    with stage() as folder:
        functions=prepare(folder)
        if exhaustive: check(functions)
        import reader
        for name,opts in cases(76800):
            reader.chains(**opts)
        rows=[]
        for i,start in enumerate(starts):
            for j,(name,opts) in enumerate(cases(start)):
                rows.append(pair(reader,functions,name,opts,bool((i+j//2+j)%2)))
                (HERE/(out+'.json')).write_text(json.dumps(rows,indent=2)+'\n')
            print(out,start,stats(rows),flush=True)
        summary=report(rows)
        print(json.dumps(summary,indent=2))
        (HERE/(out+'-summary.json')).write_text(json.dumps(summary,indent=2)+'\n')

if __name__=='__main__':
    if sys.argv[1:] == ['--confirm']:
        run([76856,76864,76872,76880,76888],'prefix-confirmation')
    else:
        run([76824,76832,76840,76848],'prefix-development',True)
