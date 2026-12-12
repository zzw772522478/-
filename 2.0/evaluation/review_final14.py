import asyncio,json,sys
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from run_final14 import OUT,cases,game,replay_case

async def paired():
    gate=asyncio.Semaphore(3)
    names=('yyglm_final14','f14_before_review')
    seeds=[177419,301007,562459,633041,857491,989623]
    async def one(i,seed):
        async with gate:
            for order in [names,names[::-1]]:
                r=await game(list(order),seed,i%3)
                print(json.dumps(r),file=f,flush=True)
    with (OUT/'review-paired.jsonl').open('w') as f:
        await asyncio.gather(*(one(i,k) for i,k in enumerate(seeds)))

def branches():
    todo=((n,t,e,'yyglm_final14',input_data) for n,t,e,b,input_data in cases('forecast') if b=='f14_3')
    with ThreadPoolExecutor(3) as pool,(OUT/'review-forecast.jsonl').open('w') as f:
        for r in pool.map(replay_case,todo):print(json.dumps(r),file=f,flush=True)

if __name__=='__main__':
    if sys.argv[1]=='paired':asyncio.run(paired())
    else:branches()
