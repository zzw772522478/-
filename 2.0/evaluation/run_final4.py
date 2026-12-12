"""Frozen final4 experiment: recorded decisions and paired matches on three new maps."""
import argparse
import asyncio
import copy
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from match import Arena, ROOT, game, grid_text, pack, point

BASE = "yyglm_final3"
VARIANTS = (BASE, "f4_defense", "f4_forecast", "yyglm_final4")
THIRD = "v5_full"
SEEDS = (586349, 804217, 972643)
# Inclusive decision windows chosen from the prior review, before running the candidate.
WINDOWS = {43169: [(527,541)], 43170: [(537,554)], 43171: [(100,125),(512,527)],
           43172: [(100,125),(408,422)], 43185: [(120,134)], 43186: [(230,246)]}


def message(a, m, times):
    parts = [a.turn]
    for s in range(2):
        xy = point(a.pos[s]) if a.pos[s]>=0 else m["calib"][s]
        parts.extend([*xy,s,a.restart[s],int(a.pos[s]>=0),a.direction[s]])
    c=a.core
    return pack([*parts,*a.score,*a.lead,*times,*a.bonus,c["state"],c["holder"],c["hold_left"],
                 c["zone_idx"],c["respawn_in"],*(c["pos"] or [-1,-1]),grid_text(a.owner),grid_text(a.contour)])


def snapshot(path, start, end):
    data=json.loads(path.read_bytes())
    m=data["map"]
    s=data["players"].index("team010")
    a=Arena(m["terrain"],m["calib"],m["boost_zones"],0)
    previous=None
    for f in data["frames"]:
        c=f["finals"]["core"]
        if c["state"]=="forecast" and previous!="forecast":
            a.sequence.append(c["zone_idx"])
        previous=c["state"]
    init=[s,600,m["id"],*m["terrain"]]
    for xy in m["calib"]:
        init.extend(xy)
    for z in m["boost_zones"]:
        init.extend([*z["marker"],len(z["cells"])])
        for xy in z["cells"]:
            init.extend(xy)
    prefix=[]
    times=[0,0]
    for f in data["frames"]:
        if f["turn"]==start:
            branch=copy.deepcopy(a)
        a.prepare()
        if start-40<=a.turn<=end:
            prefix.append((a.turn,message(a,m,times),f["cmds"][s]))
        a.step(f["cmds"])
        assert a.score==f["score"] and a.core==f["finals"]["core"], (path,a.turn)
        times=f["time_us"]
    return pack(init),prefix,branch,data,s


def replay_case(case):
    run,start,end,name,inputs=case
    init,prefix,initial,data,s=inputs
    recorded,branch_moves=[],[]
    events=[]
    a=copy.deepcopy(initial)
    for fork in (False,True):
        with subprocess.Popen([str(ROOT/"build"/(name+".exe"))],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as bot:
            def ask(msg):
                bot.stdin.write(msg)
                bot.stdin.flush()
                return bot.stdout.readline().decode().strip()
            assert ask(init)=="ready"
            for t,msg,official in prefix:
                f=data["frames"][t-1]
                if fork and t>=start:
                    a.prepare()
                    preparation_events=[e for e in a.events if e["turn"]==t]
                    msg=message(a,data["map"],data["frames"][t-2]["time_us"])
                turn,d=ask(msg).split()
                assert int(turn)==t and d in "UDLR"
                if t<start:
                    continue
                if fork:
                    cmds=f["cmds"].copy()
                    cmds[s]=d
                    a.step(cmds)
                    events.extend(preparation_events+a.events)
                    branch_moves.append(d)
                else:
                    recorded.append(d)
            bot.stdin.close()
            assert bot.wait()==0
    return dict(run=run,start=start,end=end,bot=name,seat=s,
                official="".join(f["cmds"][s] for f in data["frames"][start-1:end]),
                recorded="".join(recorded),branch="".join(branch_moves),
                official_score=data["frames"][end-1]["score"],score=a.score,events=events)


async def paired(out, parallel):
    gate=asyncio.Semaphore(parallel)
    async def run(a,b):
        path=out/f"{a}__{b}.jsonl"
        with path.open("x",encoding="utf8") as stream:
            for style,seed in enumerate(SEEDS):
                for names in ([a,b],[b,a]):
                    async with gate:
                        row=await game(names,seed,style)
                    stream.write(json.dumps(row)+"\n")
                    stream.flush()
    await asyncio.gather(*(run(a,b) for a in VARIANTS for b in (BASE,THIRD) if a!=b))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("mode",choices=("replay","holdout"))
    parser.add_argument("output",type=Path)
    parser.add_argument("--parallel",type=int,default=3)
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    if args.mode=="holdout":
        asyncio.run(paired(args.output,args.parallel))
    else:
        cases=[]
        for run,windows in WINDOWS.items():
            path,=(ROOT.parent/"replays").glob(f"*/run-{run}.1/restored.json")
            for start,end in windows:
                inputs=snapshot(path,start,end)
                cases.extend((run,start,end,name,inputs) for name in VARIANTS)
        with (args.output/"replay.jsonl").open("x",encoding="utf8") as stream, ThreadPoolExecutor(args.parallel) as pool:
            for row in pool.map(replay_case,cases):
                stream.write(json.dumps(row)+"\n")
                stream.flush()
