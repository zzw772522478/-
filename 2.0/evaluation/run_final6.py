"""Controlled final6 replay branches and seat-swapped evaluation."""
import argparse
import asyncio
import importlib.util
import json
from concurrent.futures import ThreadPoolExecutor

from match import ROOT, game
from run_final4 import replay_case, snapshot

BUILDS = ("yyglm_final3_timing", "f6_cut", "f6_core", "yyglm_final6")
WINDOWS = {43266: (185, 201), 43268: (444, 465), 43273: (550, 577),
           43279: (484, 512), 43284: (245, 268), 43289: (573, 600),
           43296: (408, 431), 43297: (565, 599)}
SEEDS = (483207, 761052, 328619)
HOLDOUT = (275831, 612847, 907513, 184693, 536119, 820267)
CONFIRM = (301879, 647023, 970461, 162379, 482503, 759641)
OUT = ROOT / "final6-results"
REPLAYS = ROOT / "build" / "final6-replays"


def decode():
    replay_root = ROOT.parent / "replays"
    spec = importlib.util.spec_from_file_location("replay_decoder", replay_root / "merge_decode.py")
    decoder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(decoder)
    alphabet = decoder.build_dec_map()
    REPLAYS.mkdir(parents=True, exist_ok=True)
    decoded = set()
    for directory in sorted(replay_root.glob("20261212-*/run-*.1")):
        parts = sorted(directory.glob("[0-9][0-9][0-9].json"))
        if not parts or directory.name in decoded:
            continue
        raw = decoder.decode_from_zh("".join(p.read_text(encoding="utf-8-sig") for p in parts), alphabet)
        json.loads(raw)
        (REPLAYS / f"{directory.name}.json").write_bytes(raw)
        decoded.add(directory.name)
    print(f"Decoded {len(decoded)} matches")


def replay(builds, output):
    cases = []
    for run, (start, end) in WINDOWS.items():
        p = REPLAYS / f"run-{run}.1.json"
        inputs = snapshot(p, start, end)
        cases.extend((run, start, end, name, inputs) for name in builds)
    with ThreadPoolExecutor(3) as pool, (OUT / output).open("x", encoding="utf8") as stream:
        for row in pool.map(replay_case, cases):
            stream.write(json.dumps(row) + "\n")
            stream.flush()


async def matches(mode):
    gate = asyncio.Semaphore(4)
    base = BUILDS[0]
    if mode=="confirm":
        pairs=[(base,"v5_full"),("f6_late","v5_full"),("f6_late",base)]
    elif mode=="holdout":
        pairs=[(base,"v5_full"),("f6_early","v5_full"),("f6_early",base),("yyglm_final6",base)]
    else:
        pairs=[(b,base) for b in BUILDS[1:]]+[(base,"v5_full"),(BUILDS[-1],"v5_full")]
    seeds={"confirm": CONFIRM, "holdout": HOLDOUT, "matches": SEEDS}[mode]
    out = OUT if mode=="matches" else OUT / mode
    out.mkdir(exist_ok=True)
    async def paired(a, b):
        with (out / f"{a}__{b}.jsonl").open("x", encoding="utf8") as stream:
            for style, seed in enumerate(seeds):
                async with gate:
                    for order in ([a, b], [b, a]):
                        row = await game(order, seed, style % 3)
                        stream.write(json.dumps(row) + "\n")
                        stream.flush()
    await asyncio.gather(*(paired(a,b) for a,b in pairs))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=("decode","replay","matches","holdout","confirm"))
    p.add_argument("--builds", nargs="+", default=BUILDS)
    p.add_argument("--output", default="replay.jsonl")
    args=p.parse_args()
    if args.mode == "decode":
        decode()
    elif args.mode == "replay":
        replay(args.builds, args.output)
    else:
        asyncio.run(matches(args.mode))
