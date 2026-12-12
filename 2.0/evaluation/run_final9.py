"""Ablations on development maps. Freeze candidates before using holdout."""
import asyncio
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from match import ROOT,game
from run_final4 import snapshot,replay_case

OUT=ROOT/'final9-results'
OUT.mkdir(exist_ok=True)
BASE='yyglm_final8'
VARIANTS=['f9_0','f9_1','f9_2','f9_3']
FIXED=['f7_fixed','teamyycpp']
DEV=[139571,420271,785629]
TEST=[180419,293821,375137,563887,692813,916421]
WINDOWS=[(43456,285),(43457,286),(43459,285),(43462,288),(43467,319),
         (43469,312),(43476,283),(43480,312),(43492,313),(43455,100),
         (43468,100),(43475,100)]
def decode():
    import importlib.util
    root=ROOT.parent/'replays'
    spec=importlib.util.spec_from_file_location('decoder',root/'merge_decode.py')
    decoder=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(decoder)
    alphabet=decoder.build_dec_map()
    out=ROOT/'build/platform8'
    out.mkdir(exist_ok=True)
    for path in sorted(root.glob('20261212-12*/run-*.1')):
        number=int(path.name.split('-')[1].split('.')[0])
        if not 43455<=number<=43492:
            continue
        parts=sorted(path.glob('[0-9][0-9][0-9].json'))
        if not parts:
            continue
        raw=decoder.decode_from_zh(''.join(p.read_text(encoding='utf-8-sig') for p in parts),alphabet)
        assert 'team010' in json.loads(raw)['players']
        dest=out/(path.name+'.json')
        if dest.exists():
            assert json.loads(dest.read_bytes())==json.loads(raw)
        else:
            dest.write_bytes(raw)


async def paired(stage,variants):
    seeds=DEV if stage=='dev' else TEST
    gate=asyncio.Semaphore(5)
    folder=OUT/stage
    folder.mkdir(exist_ok=True)
    jobs=[]
    async def pair(a,b,seed,style,path):
        async with gate:
            for order in [[a,b],[b,a]]:
                result=await game(order,seed,style)
                with path.open('a') as stream:
                    print(json.dumps(result),file=stream)
    for opponent in FIXED+[BASE]:
        for bot in [BASE]+variants:
            if bot==opponent:continue
            path=folder/f'{bot}__{opponent}.jsonl'
            path.touch(exist_ok=False)
            for i,seed in enumerate(seeds):
                jobs.append(pair(bot,opponent,seed,i%3,path))
    await asyncio.gather(*jobs)

def replay(long=False):
    cases=[]
    for run,t in WINDOWS:
        if long and run not in (43456,43459,43462):continue
        start,end=t-20,t+(85 if long else 36)
        path=ROOT/'build/platform8'/f'run-{run}.1.json'
        init,prefix,a,data,s=snapshot(path,start,end)
        # Feed historical public announcements, then 40 consecutive warmup turns.
        earlier=[f['turn'] for f in data['frames'] if f['turn']<start-40 and
                 f['finals']['core']['state']=='forecast' and f['finals']['core']['respawn_in']==19]
        if earlier:
            history=snapshot(path,1,start-41)[1]
            prefix=[entry for entry in history if entry[0] in earlier]+prefix
        for name in [BASE]+VARIANTS:
            cases.append((run,start,end,name,(init,prefix,a,data,s)))
    with ThreadPoolExecutor(2) as pool,(OUT/('long.jsonl' if long else 'branches.jsonl')).open('x') as stream:
        for row in pool.map(replay_case,cases):print(json.dumps(row),file=stream,flush=True)

if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='decode':decode()
    elif mode=='replay':replay()
    elif mode=='long':replay(True)
    elif mode=='dev':asyncio.run(paired(mode,VARIANTS))
    elif mode=='test':asyncio.run(paired(mode,sys.argv[2:]))
