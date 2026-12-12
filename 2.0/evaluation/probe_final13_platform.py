import copy,json
from audit_final13_platform import OUT,simulate
from audit_final13 import RAW
from arena import OPPOSITE
def counterfactual(a,d,s,end,hold=False):
    initial=a.holder
    def search(b,path):
        if b.turn==end and not b.prepared:
            return path if not hold or b.holder==s else None
        if not b.prepared:b.prepare()
        for move in 'UDLR':
            if move==OPPOSITE[b.direction[s]]:continue
            c=copy.deepcopy(b)
            cmd=d['frames'][c.turn-1]['cmds'].copy()
            cmd[s]=move;c.step(cmd)
            if c.pos[s]<0 or (initial==s and c.holder!=s):continue
            result=search(c,path+move)
            if result:return result
    return search(copy.deepcopy(a),'')
def probe(r):
    d=json.loads((RAW/(r['run']+'.1.json')).read_bytes())
    s=r['seat'];a=simulate(d);forks={};core={}
    for f in d['frames']:
        a.prepare();t=a.turn
        for e in r['deaths']:
            if e['t']-4<=t<=e['t']:
                alt=counterfactual(a,d,s,e['t'])
                if alt:forks[e['t']]=[t,alt]
        for x in r['eta']:
            if x.get('ours') is False and (x['spawn']-4==t or x['spawn']-2==t):
                if x['turn']-t>6:continue
                alt=counterfactual(a,d,s,x['turn'],True)
                if alt:core[x['turn']]=[t,alt]
        if r['run']=='run-44250' and t in (122,123,124):
            alt=counterfactual(a,d,s,126,True)
            if alt:core[126]=[t,alt]
        a.step(f['cmds'])
    return dict(run=r['run'],deaths=forks,core=core)
if __name__=='__main__':
    with (OUT/'probes.jsonl').open('w') as out:
        for r in map(json.loads,(OUT/'audit.jsonl').read_text(encoding='utf8').splitlines()):
            print(json.dumps(probe(r)),file=out,flush=True)
