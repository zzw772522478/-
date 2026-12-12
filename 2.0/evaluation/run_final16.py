"""Compare the opening priority with committed dynamic final15."""
import asyncio,json,sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from audit_final14_platform import simulate
from run_final15 import ROOT,RAW,load,snapshot,replay_case,measure
from contextvars import ContextVar
import match
from match import game

first_pickup=ContextVar('first_pickup')

class OpeningArena(match.Arena):
    def pickup(self,seat):
        seen=first_pickup.get()
        if not seen:seen.append((self.turn,seat))
        super().pickup(seat)

OUT=ROOT/'final16-results'
OUT.mkdir(exist_ok=True)
NEW='yyglm_final16'
BASE='yyglm_final15'

def metrics(r,inputs):
    result=measure(r,inputs)
    _,_,_,data,s=inputs
    a=simulate(data)
    first_owner=None
    first_held=[0,0]
    for t,move in enumerate(r['branch'],1):
        a.prepare()
        if t==120 and a.holder>=0:first_owner=a.holder
        cmd=data['frames'][t-1]['cmds'].copy();cmd[s]=move
        a.step(cmd)
        if first_owner is None and a.holder>=0:first_owner=a.holder
        first_held[0]+=a.holder==s
        first_held[1]+=a.holder==1-s
    result.update(first=int(first_owner==s),first_held=first_held)
    return result

def replay(candidate=NEW,output='opening'):
    def inputs():
        for r in load():
            n=int(r['run'][4:])
            p=RAW/(r['run']+'.1.json')
            state=snapshot(p,1,145)
            for bot in (BASE,candidate):yield n,1,145,bot,state
    def task(case):
        r=replay_case(case)
        return dict(**r,**metrics(r,case[-1]))
    with ThreadPoolExecutor(3) as pool,(OUT/(output+'.jsonl')).open('w') as f:
        for row in pool.map(task,inputs()):print(json.dumps(row),file=f,flush=True)

async def paired(candidate=NEW,output="paired"):
    match.Arena=OpeningArena
    seeds=[137699,282571,419429,568147,765643,914429]
    gate=asyncio.Semaphore(3)
    async def pair(i,k):
        async with gate:
            for names in [(candidate,BASE),(BASE,candidate)]:
                seen=[]
                token=first_pickup.set(seen)
                try:
                    result=await game(list(names),k,i%3)
                finally:
                    first_pickup.reset(token)
                result['first_pickup']=seen[0][1] if seen else None
                result['first_turn']=seen[0][0] if seen else None
                print(json.dumps(result),file=f,flush=True)
    with (OUT/(output+'.jsonl')).open('w') as f:
        await asyncio.gather(*(pair(i,k) for i,k in enumerate(seeds)))

def report():
    for name in ('opening','paired','paired-strict','opening-strict'):
        p=OUT/(name+'.jsonl')
        if not p.exists():continue
        c={}
        for r in map(json.loads,p.read_text(encoding='utf8').splitlines()):
            if name.startswith('opening'):
                vals={key:r[key] for key in ('first','held','held_at_end','deaths','margin_delta')}
                vals.update(zone100=r['boost_at_100'][0],target100=r['pre_forecast'][0])
                k=r['bot']
                c.setdefault(k,Counter()).update(n=1,**vals)
            else:
                k=NEW if name=='paired' else 'f16_strict'
                i=r['names'].index(k)
                group=c.setdefault(k,Counter())
                group.update(n=1,wins=int(r['winner']==k),errors=sum(r['errors']),
                    score=r['score'][i]-r['score'][1-i],held=r['holder_turns'][i]-r['holder_turns'][1-i],
                    pickups=r['pickups'][i]-r['pickups'][1-i])
                group['peak']=max(group['peak'],r['peak_us'][i])
                if 'first_pickup' in r:
                    group.update(first=r['first_pickup']==i,first_base=r['first_pickup']==1-i)
        print(name,dict(c))

if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='opening':replay()
    elif mode=='paired':asyncio.run(paired())
    elif mode=='paired-strict':asyncio.run(paired('f16_strict',mode))
    elif mode=='opening-strict':replay('f16_strict',mode)
    else:report()
