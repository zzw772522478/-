"""Paired local finals evaluation. Each seed determines a map and shared core order."""
import argparse
import asyncio
from collections import deque
import json
from pathlib import Path
import random
import time

from arena import Arena, NEXT

ROOT = Path(__file__).resolve().parent
# Fixed before tuning. Development and selection have disjoint seeds.
SEEDS = {
    "dev": [23011, 23012, 23013],
    "holdout": [701913, 821541, 930871],
    "next-dev": [147211, 258322, 369433],
    "next-holdout": [513631, 682557, 749869],
}


def distances(grid, start):
    result = {start: 0}
    queue = deque([start])
    while queue:
        origin = queue.popleft()
        for cell in NEXT[origin].values():
            if grid[cell] != "#" and cell not in result:
                result[cell] = result[origin] + 1
                queue.append(cell)
    return result


def point(cell):
    return cell % 41, cell // 41


def make_map(seed, style):
    rng = random.Random(seed)
    spawns = [(6, 34), (34, 6)]
    def near_spawn(k):
        x,y = point(k)
        return any(max(abs(x-a),abs(y-b)) <= 4 for a,b in spawns)
    while True:
        grid = ["."]*1681
        for k in range(841):
            r = rng.random()
            tile = "#" if r < [0.04,0.12,0.19][style] and not near_spawn(k) else "3" if r > 0.84 else "."
            grid[k] = grid[1680-k] = tile
        for x,y in spawns:
            for i in range(-1,2):
                for j in range(-1,2):
                    grid[(y+j)*41+x+i] = "."
        d0,d1 = (distances(grid,y*41+x) for x,y in spawns)
        if len(d0) != len(grid)-grid.count("#"):
            continue
        eq = [k for k in d0 if d0[k]==d1[k]]
        if 840 not in eq:
            continue
        limit = min(d0[k] for k in eq)+2
        options = [k for k in eq if k<840 and d0[k]<=limit and not near_spawn(k)
                   and max(abs(k%41-20),abs(k//41-20))>=3]
        if d0[840]<=limit and options:
            break
    first = rng.choice(sorted(options))
    zones = []
    for k in (first,840,1680-first):
        x,y = point(k)
        cells = [(a,b) for a in range(max(0,x-1),min(41,x+2))
                 for b in range(max(0,y-1),min(41,y+2)) if grid[b*41+a]!="#"]
        zones.append(dict(marker=(x,y),cells=cells))
    return ["".join(grid[k:k+41]) for k in range(0,1681,41)], spawns, zones


def grid_text(values):
    s = bytes(v+48 if v>=0 else 46 for v in values).decode()
    return " ".join(s[k:k+41] for k in range(0,1681,41))


def pack(parts):
    return (" ".join(map(str,parts))+"\n").encode()


async def request(proc, data, turn, limit):
    start = time.perf_counter_ns()
    async def exchange():
        proc.stdin.write(data)
        await proc.stdin.drain()
        while True:
            line = await proc.stdout.readline()
            if not line:
                raise EOFError
            reply = line.split()
            if turn==0 or not reply or reply[0]==str(turn).encode():
                return reply[-1].decode() if reply else ""
    try:
        reply = await asyncio.wait_for(exchange(),limit)
        return reply, min(int(limit*1e6),(time.perf_counter_ns()-start)//1000), False
    except TimeoutError:
        return "",int(limit*1e6),False
    except (OSError,EOFError):
        return "",int(limit*1e6),True


async def game(names, seed, style):
    terrain, spawns, zones = make_map(seed,style)
    arena = Arena(terrain,spawns,zones,seed)
    processes = []
    errors, times, peak = [0,0],[0,0],[0,0]
    pickups, steals, bounty, holder_turns = [0,0],[0,0],[0,0],[0,0]
    try:
        for name in names:
            p = await asyncio.create_subprocess_exec(str(ROOT/"build"/(name+".exe")),
                stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE)
            processes.append(p)
        init = [600,seed,*[r.replace("3","*") for r in terrain]]
        for p in spawns: init.extend(p)
        for z in zones:
            init.extend([*z["marker"],len(z["cells"])])
            for p in z["cells"]: init.extend(p)
        responses = await asyncio.gather(*(request(p,pack([s,*init]),0,2) for s,p in enumerate(processes)))
        errors = [10 if dead else int(reply!="ready") for reply,_,dead in responses]
        settled = 0
        while settled<600 and max(errors)<10:
            arena.prepare()
            c = arena.core
            parts = [arena.turn]
            for s in range(2):
                xy = point(arena.pos[s]) if arena.pos[s]>=0 else spawns[s]
                parts.extend([*xy,s,arena.restart[s],int(arena.pos[s]>=0),arena.direction[s]])
            parts.extend([*arena.score,*arena.lead,*times,*arena.bonus,
                          c["state"],c["holder"],c["hold_left"],c["zone_idx"],c["respawn_in"],
                          *(c["pos"] or [-1,-1]),grid_text(arena.owner),grid_text(arena.contour)])
            data = pack(parts)
            replies = await asyncio.gather(*(request(p,data,arena.turn,0.2) for p in processes))
            moves = []
            for s,(reply,us,dead) in enumerate(replies):
                valid = reply in ("U","D","L","R")
                errors[s] += 10 if dead else int(not valid)
                times[s] += us
                peak[s] = max(peak[s],us)
                moves.append(reply if valid else arena.direction[s])
            if max(errors)<10:
                # The preparation phase can award a pickup at the spawn marker.
                for event in arena.events:
                    if event["turn"] == arena.turn and event["type"] == "core_pickup":
                        pickups[event["seat"]] += 1
                if arena.holder >= 0:
                    holder_turns[arena.holder] += 1
                arena.step(moves)
                for event in arena.events:
                    if event["type"] == "core_pickup":
                        pickups[event["seat"]] += 1
                    elif event["type"] == "core_steal":
                        steals[event["seat"]] += 1
                    elif event["type"] == "bounty":
                        bounty[event["seat"]] += event["amount"]
                settled += 1
        keys = [(arena.score[s],arena.lead[s],-times[s]) for s in range(2)]
        if max(errors)>=10:
            winner = None if min(errors)>=10 else int(errors[0]>=10)
        else:
            winner = None if keys[0]==keys[1] else int(keys[1]>keys[0])
        return dict(seed=seed,names=names,winner=None if winner is None else names[winner],
                    settled=settled,errors=errors,score=arena.score,bonus=arena.bonus,
                    lead=arena.lead,time_us=times,peak_us=peak, pickups=pickups, steals=steals,
                    holder_turns=holder_turns, bounty=bounty,
                    core_bonus=[arena.bonus[s]-bounty[s] for s in range(2)])
    finally:
        for p in processes:
            if p.returncode is None: p.kill()
            await p.wait()


async def main(args):
    # A completed or partial record belongs to its original binary pair.
    # A new evaluation needs its own output file.
    args.out.touch(exist_ok=False)
    for i,seed in enumerate(SEEDS[args.pool]):
        for names in ([args.a,args.b],[args.b,args.a]):
            entry = await game(names,seed,i)
            with args.out.open("a",encoding="utf8") as f:
                f.write(json.dumps(entry)+"\n")
            print(entry,flush=True)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    for name in ("a","b"): parser.add_argument(name)
    parser.add_argument("pool",choices=SEEDS)
    parser.add_argument("out",type=Path)
    asyncio.run(main(parser.parse_args()))
