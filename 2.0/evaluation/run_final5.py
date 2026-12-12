"""Paired comparison. Specify fresh output directories to keep results immutable."""
import argparse
import asyncio
import json
from pathlib import Path
from match import game

POOLS = {
    "dev": (674901, 805419, 369811),
    "qualify": (712839, 409783, 863105),
    "holdout": (527031, 694803, 852761, 415209, 916347, 263817, 743115, 510607, 651379, 938421),
    "recovery": (832609, 317059, 999371, 458933, 678823, 214993, 702721, 560891, 598127, 349201),
}
BASE, THIRD = "yyglm_final3", "v5_full"


async def run(pool, out, builds, parallel, baseline):
    out.mkdir(parents=True, exist_ok=True)
    gate = asyncio.Semaphore(parallel)
    async def seat_pair(a, b, style, seed):
        result = []
        for order in ([a,b],[b,a]):
            async with gate:
                row = await game(order, seed, style)
            result.append(row)
        return result
    async def match(a,b):
        path=out/f"{a}__{b}.jsonl"
        with path.open("x",encoding="utf8") as stream:
            pending=[seat_pair(a,b,i%3,s) for i,s in enumerate(POOLS[pool])]
            for task in asyncio.as_completed(pending):
                for row in await task:
                    stream.write(json.dumps(row)+"\n")
                stream.flush()
    pairs=[(a,b) for a in builds for b in (BASE,THIRD)]
    if baseline:
        pairs.append((BASE,THIRD))
    await asyncio.gather(*(match(a,b) for a,b in pairs))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("pool",choices=POOLS)
    p.add_argument("output",type=Path)
    p.add_argument("builds",nargs="+")
    p.add_argument("--parallel",type=int,default=4)
    p.add_argument("--skip-baseline",action="store_true")
    args=p.parse_args()
    asyncio.run(run(args.pool,args.output,args.builds,args.parallel,not args.skip_baseline))
