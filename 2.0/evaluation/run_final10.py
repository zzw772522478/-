import asyncio,json,sys
from concurrent.futures import ThreadPoolExecutor
from audit_final10 import OUT,REPLAYS,game,snapshot,replay_case
base='yyglm_final9-2'
old='yyglm_final8'
variants=['f10_'+str(i) for i in (1,2,4,8,7,15)]
async def paired(stage):
    gate=asyncio.Semaphore(5)
    dev=stage=='dev'
    seeds=[183277,439813,957433] if dev else [151477,237821,458549,675721,882613,976009]
    pairs=[(a,base) for a in variants] if dev else [('f10_15',base),('f10_15',old),(base,old)]
    if stage=='fresh':
        seeds=[102931,314159,536447,644291,791729,889013]
        pairs=[('f10_31',base),('f10_31',old),(base,old)]
    if stage=='order72':
        seeds=[173273,393797,713399]
        pairs=[('f10_72',b) for b in ('f10_31',base,old)]
    async def play(a,b,i,k):
        async with gate:
            for names in [[a,b],[b,a]]:
                r=await game(names,k,i%3)
                print(json.dumps(r),file=f,flush=True)
    with (OUT/(stage+'.jsonl')).open('x') as f:
        await asyncio.gather(*(play(a,b,i,k) for a,b in pairs for i,k in enumerate(seeds)))

def branches(mode):
    def cases():
        if mode in ('key','narrow','key72'):
            windows=[(43583,408,414),(43553,526,532),(43526,510,515),(43584,437,440),(43585,363,367),(43551,195,203),(43584,406,414),(43598,209,216)]
            bots=[base]+variants if mode=='key' else ['f10_72' if mode=='key72' else 'f10_31']
        else:
            windows=[(int(p.name[4:9]),100,145) for p in sorted(REPLAYS.glob('run*.json'))]
            bots=['f10_72'] if mode=='external72' else [base,'f10_15','f10_31']
        for n,t,end in windows:
            p=REPLAYS/f'run-{n}.1.json'
            init,prefix,a,data,s=snapshot(p,t,end)
            if t>140:
                history=snapshot(p,1,t-41)[1]
                prefix=[x for x in history if data['frames'][x[0]-1]['finals']['core']['respawn_in']==19]+prefix
            for b in bots:yield (n,t,end,b,(init,prefix,a,data,s))
    with ThreadPoolExecutor(3) as pool,(OUT/(mode+'.jsonl')).open('x') as f:
        for r in pool.map(replay_case,cases()):print(json.dumps(r),file=f,flush=True)
if __name__=='__main__':
    stage=sys.argv[1]
    if stage in ('dev','test','fresh','order72'):asyncio.run(paired(stage))
    else:branches(stage)
