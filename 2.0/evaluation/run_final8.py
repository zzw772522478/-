from audit_final8 import ROOT,OUT,REPLAYS,snapshot,replay_case,game,asyncio,json,ThreadPoolExecutor
import sys
A,B,C,D='yyglm_final6','yyglm_final8','yyglm_final7','f7_fixed'
seeds=[192371,349121,476381,573107,688159,932159]
async def matches(confirm=False,cash=False):
 out=OUT/'confirm' if confirm else OUT
 out.mkdir(exist_ok=True)
 pool=[142337,257731,389927,516209,779383,861019] if confirm else seeds
 if cash:
  pool=[109387,276731,351917,467213,602923,919589]
  out=OUT/'cash'
  out.mkdir(exist_ok=True)
 gate=asyncio.Semaphore(6 if cash else 4)
 async def play(i,seed,a,b):
  async with gate:
   for names in [[a,b],[b,a]]:
    row=await game(names,seed,i%3)
    with (out/f'{a}__{b}.jsonl').open('a') as f: print(json.dumps(row),file=f)
 pairs=[('f8_home',A),('f8_home',C),('f8_home',D),(A,D)] if confirm else [(B,A),(B,C),(B,D),(A,D)]
 if cash:pairs=[('f8_cash',A),('f8_cash',C),('f8_cash',D),(A,D)]
 for a,b in pairs:(out/f'{a}__{b}.jsonl').touch(exist_ok=False)
 await asyncio.gather(*(play(i,s,a,b) for a,b in pairs for i,s in enumerate(pool)))
def branches(home=False,cash=False):
 cases=[]
 for run,start in [(43349,400),(43357,407),(43364,203),(43368,206),(43383,100),(43389,198),(43394,482),(43415,193)]:
  end=start+37
  data=snapshot(REPLAYS/f'run-{run}.1.json',start,end)
  for name in (('f8_cash',) if cash else ('f8_home',) if home else (A,'f7_clock','f8_stage','f8_race',B)):
   cases.append((run,start,end,name,data))
 with ThreadPoolExecutor(3) as pool,(OUT/('cash.jsonl' if cash else 'home.jsonl' if home else 'branches.jsonl')).open('x') as f:
  for row in pool.map(replay_case,cases):print(json.dumps(row),file=f,flush=True)
def extend(cash=False):
 cases=[]
 for run,start in [(43357,407),(43394,482)]:
  data=snapshot(REPLAYS/f'run-{run}.1.json',start,600)
  for name in (('f8_cash',) if cash else (A,'f8_home')):
   cases.append((run,start,600,name,data))
 with ThreadPoolExecutor(2) as pool,(OUT/('cash_long.jsonl' if cash else 'long.jsonl')).open('x') as f:
  for row in pool.map(replay_case,cases):print(json.dumps(row),file=f,flush=True)


if __name__=='__main__':
 if sys.argv[1] in ('matches','confirm'):asyncio.run(matches(sys.argv[1]=='confirm'))
 elif sys.argv[1]=='cash':asyncio.run(matches(cash=True))
 elif sys.argv[1]=='cash_replay':branches(cash=True)
 elif sys.argv[1] in ('long','cash_long'):extend(sys.argv[1]=='cash_long')
 else:branches(sys.argv[1]=='home')
