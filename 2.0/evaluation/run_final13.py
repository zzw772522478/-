import asyncio,json,sys
from concurrent.futures import ThreadPoolExecutor
from audit_final13 import OUT,RAW
from run_final4 import ROOT,snapshot,replay_case
from match import game

def read(name):
    p=OUT/(name+'.jsonl')
    return list(map(json.loads,p.read_text(encoding='utf8').splitlines())) if p.exists() else []

async def paired(mode):
    gate=asyncio.Semaphore(3)
    seeds=(127411,381743,617579) if mode=='dev' else (110597,286409,417583,650071,781559,967459)
    if mode=='dev':
        pairs=[(a,'yyglm_final12') for a in ('f13_3','f13_4','f13_7')]
    elif mode=='confirmation':
        pairs=[(a,'yyglm_final12') for a in ('f13_3','f13_4')]
    else:
        pairs=[('f13_7',b) for b in ('yyglm_final12','yyglm_final9-2')]
    async def play(a,b,i,k):
        async with gate:
            for names in ([a,b],[b,a]):
                r=await game(names,k,i%3)
                print(json.dumps(r),file=f,flush=True)
    with (OUT/(mode+'.jsonl')).open('w') as f:
        await asyncio.gather(*(play(a,b,i,k) for a,b in pairs for i,k in enumerate(seeds)))

def replay(mode):
    def cases():
        seen={}
        for row in read('audit'):
            run=int(row['run'][4:])
            if mode=='core':
                windows=[(100,145)]
                names=('yyglm_final12','f13_4','f13_7')
            elif mode=='late':
                key=row['opponent']
                seen[key]=seen.get(key,0)+1
                if seen[key]>2:continue
                windows=[(400,600)]
                names=('yyglm_final12','f13_3','f13_7')
            else:
                if not row['land_losses']:continue
                turn,_,_,_=max(row['land_losses'],key=lambda a:a[1])
                windows=[(max(1,turn-12),min(600,turn+3))]
                names=('yyglm_final12','f13_3','f13_7')
            for t,end in windows:
                init,prefix,a,data,s=snapshot(RAW/(row['run']+'.1.json'),t,end)
                if t>140:
                    history=snapshot(RAW/(row['run']+'.1.json'),1,t-41)[1]
                    prefix=[x for x in history if data['frames'][x[0]-1]['finals']['core']['respawn_in']==19]+prefix
                for name in names:
                    yield run,t,end,name,(init,prefix,a,data,s)
    with ThreadPoolExecutor(3) as pool,(OUT/(mode+'.jsonl')).open('w') as f:
        for row in pool.map(replay_case,cases()):print(json.dumps(row),file=f,flush=True)

if __name__=='__main__':
    for mode in sys.argv[1:]:
        if mode in ('dev','holdout','confirmation'):asyncio.run(paired(mode))
        else:replay(mode)
