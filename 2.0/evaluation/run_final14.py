"""Fixed-history rollout of complete forecasts and targeted regressions."""
import asyncio,json,sys,copy
from concurrent.futures import ThreadPoolExecutor
from audit_final13 import ROOT,RAW
from audit_final13_platform import OUT as PLATFORM
from run_final4 import snapshot,replay_case
from match import game
OUT=ROOT/'final14-results'
OUT.mkdir(exist_ok=True)

def cases(mode):
    for r in map(json.loads,(PLATFORM/'audit.jsonl').read_text(encoding='utf8').splitlines()):
        n=int(r['run'][4:])
        if mode=='key':
            windows={44231:[(100,125)],44232:[(205,212),(230,238)],44250:[(120,128)]}.get(n,[])
        else:
            windows=[(e['announced'],min(600,e['spawn']+10)) for e in r['eta'] if e['spawn']<=590]
        for t,end in windows:
            d=RAW/(r['run']+'.1.json')
            init,prefix,a,data,s=snapshot(d,t,end)
            if t>141:
                history=snapshot(d,1,t-41)[1]
                prefix=[x for x in history if data['frames'][x[0]-1]['finals']['core']['respawn_in']==19]+prefix
            for b in ('f13_7','f14_3'):
                yield n,t,end,b,(init,prefix,a,data,s)
def branches(mode):
    with ThreadPoolExecutor(3) as pool,(OUT/(mode+'.jsonl')).open('w') as f:
        for r in pool.map(replay_case,cases(mode)):
            print(json.dumps(r),file=f,flush=True)
async def paired():
    gate=asyncio.Semaphore(3)
    seeds=[152311,348799,570653,683347,837001,993499]
    async def pair(i,k):
        async with gate:
            for names in [('f14_3','f13_7'),('f13_7','f14_3')]:
                r=await game(names,k,i%3)
                print(json.dumps(r),file=f,flush=True)
    with (OUT/'paired.jsonl').open('w') as f:
        await asyncio.gather(*(pair(i,k) for i,k in enumerate(seeds)))

if __name__=='__main__':
    for mode in sys.argv[1:]:
        if mode=='paired':asyncio.run(paired())
        else:branches(mode)
