"""Compare first-core arrival after opening branches."""
from collections import Counter
import json
from audit_final14_platform import RAW,simulate
from probe_final10 import race
from run_final15 import OUT

def check(mode):
    records=list(map(json.loads,(OUT/(mode+'.jsonl')).read_text().splitlines()))
    opens={}
    group={}
    with (OUT/(mode+'-arrival.jsonl')).open('w') as out:
        for r in records:
            n=r['run']
            if n not in opens:opens[n]=json.loads((RAW/f'run-{n}.1.json').read_bytes())
            d=opens[n];s=r['seat'];a=simulate(d)
            eta=None
            for t,m in enumerate(r['branch'],r['start']):
                a.prepare()
                if a.state=='forecast' and a.respawn_in==5:
                    eta=[race(a,i,True) if a.pos[i]>=0 else 99 for i in (s,1-s)]
                commands=d['frames'][t-1]['cmds'].copy()
                commands[s]=m
                a.step(commands)
            assert a.score==r['score']
            names=('unknown','ahead','tie','behind')
            kind=names[0 if eta is None or eta==[99,99] else 1 if eta[0]<eta[1] else 2 if eta[0]==eta[1] else 3]
            group.setdefault(r['bot'],Counter()).update([kind])
            print(json.dumps(dict(run=n,bot=r['bot'],eta=eta,timing=kind)),file=out)
    for b,v in group.items():print(mode,b,dict(v))
if __name__=='__main__':
    import sys
    for mode in sys.argv[1:]:check(mode)
