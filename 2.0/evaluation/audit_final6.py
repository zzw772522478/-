"""Replay settled finals, and enumerate one-turn alternatives on large losses."""
import copy
import json
import sys
from collections import Counter
from pathlib import Path

from arena import Arena, OPPOSITE


def audit(path):
    r = json.loads(path.read_bytes())
    seat = r["players"].index("team010")
    other = 1 - seat
    m = r["map"]
    a = Arena(m["terrain"], m["calib"], m["boost_zones"], 0)
    previous = None
    for f in r["frames"]:
        c = f["finals"]["core"]
        if c["state"] == "forecast" and previous != "forecast":
            a.sequence.append(c["zone_idx"])
        previous = c["state"]
    def margin(score):
        return score[seat] - score[other]
    stats = [Counter(), Counter()]
    swings = []
    lead = []
    for f in r["frames"]:
        a.prepare()
        before = margin(a.score)
        after = margin(f["score"])
        lead.append(before)
        if a.holder >= 0:
            stats[a.holder]["held"] += 1
        for e in f["events"]:
            if e.get("s") in (0, 1):
                c = stats[e["s"]]
                c[e["t"]] += 1
                c["gain"] += e.get("gain", 0)
        if after - before <= -350:
            opts = {}
            if a.pos[seat] >= 0:
                for move in "UDLR":
                    if move == OPPOSITE[a.direction[seat]]:
                        continue
                    z = copy.deepcopy(a)
                    commands = f["cmds"].copy()
                    commands[seat] = move
                    z.step(commands)
                    opts[move] = margin(z.score)
            swings.append(dict(turn=a.turn, before=before, after=after, own_move=f["cmds"][seat],
                               choices=opts, holder=a.holder, enemy_trail=a.contour.count(other)))
        a.step(f["cmds"])
        assert a.score == f["score"] and a.core == f["finals"]["core"], (path, a.turn)
    bonus = margin(a.bonus)
    return dict(run=path.stem.split(".")[0], opponent=r["players"][other], seat=seat, map=m["id"],
                win=r["result"]["winner"]==seat, margin=margin(a.score), land=margin(a.score)-bonus,
                bonus=bonus, max_lead=max(lead), lead_550=lead[549], ours=stats[seat],
                theirs=stats[other], swings=swings)


if __name__ == "__main__":
    for p in sorted(Path(sys.argv[1]).glob("run-*.json")):
        print(json.dumps(audit(p)))
