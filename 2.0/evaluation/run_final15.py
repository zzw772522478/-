"""Fixed-instruction opening/cooldown tests and paired new-map validation."""
import asyncio,copy,json,sys
from concurrent.futures import ThreadPoolExecutor
from audit_final14_platform import OUT as PLATFORM,RAW,ROOT,simulate
from report_final14_platform import load
from run_final4 import snapshot,replay_case
from match import game
OUT=ROOT/'final15-results'
OUT.mkdir(exist_ok=True)
BASE='yyglm_final14'
BOTS=(BASE,'f15_1','f15_3')
def cases(mode):
    cooldown={r['run']:r for r in map(json.loads,(PLATFORM/'cooldown.jsonl').read_text().splitlines())}
    for r in load():
        n=int(r['run'][4:])
        p=RAW/(r['run']+'.1.json')
        if mode in ('opening','opening_target'):
            if mode=='opening_target' and n not in (44425,44426,44449,44450,44505,44506,44535,44536,44571,44572,44583,44584):continue
            windows=[(1,145)]
            bots=BOTS if mode=='opening' else (BASE,'f15_7')
        elif mode in ('exit','exit_quick'):
            if mode=='exit_quick' and n not in (44425,44449,44450,44506,44519,44572,44583,44584):continue
            end=next((x['turn'] for x in r['deaths'] if x['held'] and x['left']>=46),0)
            windows=[(end-5,end+4)] if end else []
            bots=(BASE,'f15_2','f15_3')
        else:
            if mode=='cooldown_quick' and n not in (44425,44426,44449,44450,44505,44506,44571,44572):continue
            start=next((x['turn'] for x in cooldown[r['run']]['cool'] if len(x['candidates'])==2 and 'actual' in x and x['turn']<=550),0)
            windows=[(start,start+48)] if start else []
            bots=BOTS
        for t,end in windows:
            init,prefix,a,d,s=snapshot(p,t,end)
            if t>141:
                history=snapshot(p,1,t-41)[1]
                prefix=[x for x in history if d['frames'][x[0]-1]['finals']['core']['respawn_in']==19]+prefix
            for b in bots:yield (n,t,end,b,(init,prefix,a,d,s))
def measure(r,inputs):
    _,_,a,data,s=inputs
    a=copy.deepcopy(a);own=s;opp=1-s
    stats=dict(deaths=0,held=0,held_at_end=0,our_pickups=0,opp_pickups=0,exit_pickups=0,
               boost_at_100=None,boost_at_120=None,pre_forecast=None)
    start=a.score[s]-a.score[opp]
    for t,move in enumerate(r['branch'],r['start']):
        a.prepare()
        if t in (100,120):
            stats[f'boost_at_{t}']=[sum(a.owner[k]==i for k in a.boost) for i in (own,opp)]
        if stats['pre_forecast'] is None and a.state=='forecast' and a.respawn_in==20:
            cells=[y*41+x for x,y in data['map']['boost_zones'][a.zone]['cells']]
            stats['pre_forecast']=[sum(a.owner[k]==i for k in cells) for i in (own,opp)]
        cmds=data['frames'][t-1]['cmds'].copy()
        cmds[s]=move;a.step(cmds)
        stats['deaths']+=bool(a.death[s])
        stats['held']+=a.holder==s
    stats['held_at_end']=int(a.holder==s)
    stats['margin_delta']=a.score[s]-a.score[opp]-start
    for e in r['events']:
        if e['type']=='core_pickup':
            stats['our_pickups' if e['seat']==s else 'opp_pickups']+=1
    assert a.score==r['score']
    return stats
def run(mode):
    def task(case):
        r=replay_case(case)
        return dict(**r,**measure(r,case[-1]))
    with ThreadPoolExecutor(3) as pool,(OUT/(mode+'.jsonl')).open('w') as f:
        for r in pool.map(task,cases(mode)):print(json.dumps(r),file=f,flush=True)
async def paired(mode):
    seeds=[183969,364273,581009] if mode=='dev' else [147139,268933,395227,571421,672667,986021]
    pairs=[('f15_1',BASE),('f15_2',BASE),('f15_3',BASE)] if mode=='dev' else [('f15_7',BASE)] if mode=='target_paired' else [('f15_3',BASE),('f15_3','yyglm_final9-2')]
    gate=asyncio.Semaphore(3)
    async def pair(a,b,i,k):
        async with gate:
            for names in ([a,b],[b,a]):
                print(json.dumps(await game(names,k,i%3)),file=f,flush=True)
    with (OUT/(mode+'.jsonl')).open('w') as f:
        await asyncio.gather(*(pair(a,b,i,k) for a,b in pairs for i,k in enumerate(seeds)))
if __name__=='__main__':
    for mode in sys.argv[1:]:
        if mode in ('dev','holdout','target_paired'):asyncio.run(paired(mode))
        else:run(mode)
