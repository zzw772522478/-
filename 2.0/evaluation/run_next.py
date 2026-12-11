"""Run paired games for the follow-up finals strategies and save each result."""
import argparse
import asyncio
import json
from pathlib import Path
from match import SEEDS, game


async def run(pool, build_pairs, out, parallel):
    out.mkdir(parents=True, exist_ok=True)
    semaphore = asyncio.Semaphore(parallel)

    async def paired(a, b, style, seed):
        rows = []
        for order in ([a, b], [b, a]):
            async with semaphore:
                row = await game(order, seed, style)
            rows.append(row)
            print(f"{seed} {order}: {row['score']} winner={row['winner']} errors={row['errors']}", flush=True)
        return rows

    async def match_pair(a, b):
        file = out / f"{a}__{b}.jsonl"
        file.touch(exist_ok=False)
        maps = await asyncio.gather(*(paired(a, b, i, seed) for i, seed in enumerate(SEEDS[pool])))
        with file.open("w", encoding="utf8") as stream:
            for pair in maps:
                for row in pair:
                    stream.write(json.dumps(row) + "\n")

    await asyncio.gather(*(match_pair(a, b) for a, b in build_pairs))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("pool", choices=("next-dev", "next-holdout"))
    parser.add_argument("output", type=Path)
    parser.add_argument("pairs", nargs="+", metavar="A:B")
    parser.add_argument("--parallel", type=int, choices=range(1, 9), default=3)
    args = parser.parse_args()
    asyncio.run(run(args.pool, [pair.split(":") for pair in args.pairs], args.output, args.parallel))
