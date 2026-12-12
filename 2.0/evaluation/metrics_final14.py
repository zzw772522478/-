import json
from collections import Counter
from run_final14 import OUT,RAW
from audit_final13_platform import simulate
def run(mode):
    files={}
    groups={}
    with (OUT/(mode+'-metrics.jsonl')).open('w') as out:
        for r in map(json.loads,(OUT/(mode+'.jsonl')).read_text().splitlines()):
            n=r['run']
            if n not in files:files[n]=json.loads((RAW/f'run-{n}.1.json').read_bytes())
            d=files[n];a=simulate(d);s=r['seat']
            for f in d['frames'][:r['start']-1]:
                a.prepare()
                a.step(f['cmds'])
            stats=Counter(n=1)
            opening=a.score[s]-a.score[1-s]
            for t,move in enumerate(r['branch'],r['start']):
                was_forecast=a.state=='forecast'
                a.prepare()
                if was_forecast and a.state!='forecast':
                    if a.holder==s:stats['spawn']+=1
                    elif a.holder==1-s:stats['spawn_opp']+=1
                cmds=d['frames'][t-1]['cmds'].copy()
                cmds[s]=move
                a.step(cmds)
                stats.update(held=int(a.holder==s),death=int(bool(a.death[s])))
            for e in r['events']:
                if e['type'] in ('core_pickup','core_steal'):
                    stats.update({e['type']+('' if e['seat']==s else '_opp'):1})
            assert a.score==r['score']
            stats['score']=a.score[s]-a.score[1-s]-opening
            groups.setdefault(r['bot'],Counter()).update(stats)
            print(json.dumps(dict(run=n,start=r['start'],bot=r['bot'],**stats)),file=out)
    for b,v in groups.items():print(mode,b,dict(v))
if __name__=='__main__':
    run('key')
    run('forecast')
