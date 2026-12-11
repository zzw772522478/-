"""Check final3 movement predictions against recorded finals positions and step budgets."""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess

from match import Arena, ROOT, grid_text, pack, point


def check(path, binary):
    r = json.loads(path.read_bytes())
    m = r["map"]
    a = Arena(m["terrain"], m["calib"], m["boost_zones"], 0)
    a.sequence = [e["zone_idx"] for f in r["frames"] for e in f["events"] if e["t"] == "core_spawn"]
    init = [r["players"].index("team010"), 600, m["id"], *m["terrain"]]
    for xy in m["calib"]:
        init.extend(xy)
    for z in m["boost_zones"]:
        init.extend([*z["marker"], len(z["cells"])])
        for xy in z["cells"]:
            init.extend(xy)
    times = [0,0]
    counts = Counter()
    wrong = []
    holder_miss = []
    timer_miss = []
    event_fixture = binary == "final3_audit_events"
    with subprocess.Popen([str(ROOT/"build"/(binary+".exe"))], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as bot:
        bot.stdin.write(pack(init))
        bot.stdin.flush()
        assert bot.stdout.readline().strip() == b"ready"
        for frame in r["frames"]:
            a.prepare()
            core = a.core
            parts = [a.turn]
            for i in range(2):
                xy = point(a.pos[i]) if a.pos[i]>=0 else m["calib"][i]
                parts.extend([*xy, i, a.restart[i], int(a.pos[i]>=0), a.direction[i]])
            parts.extend([*a.score,*a.lead,*times,*a.bonus,core["state"],core["holder"],
                          core["hold_left"],core["zone_idx"],core["respawn_in"],*(core["pos"] or [-1,-1]),
                          grid_text(a.owner),grid_text(a.contour)])
            if event_fixture:
                # prepare() appends current preparation events to the last settled batch.
                events = [e for e in a.events if e["type"].startswith("core_")]
                parts.append(len(events))
                for e in events:
                    parts.extend([e["type"], e["turn"], e.get("seat", -1), e.get("zone_idx", -1)])
            bot.stdin.write(pack(parts))
            bot.stdin.flush()
            turn, holder, left, *steps = map(int,bot.stdout.readline().split())
            assert turn == a.turn
            if holder != a.holder:
                holder_miss.append(turn)
            if left != a.hold_left:
                timer_miss.append(turn)
            for i in range(2):
                expected = 0 if a.pos[i]<0 else 1 + int(a.holder==i or a.pos[i] in a.boost)
                if steps[i]!=expected:
                    wrong.append((turn,i,steps[i],expected))
                if a.holder==i:
                    counts[f"held_seat_{i}"] += 1
                    counts["held_correct"] += int(steps[i]==2)
                if a.pos[i]>=0 and frame["beams"][i]["alive"]:
                    b=frame["beams"][i]
                    x,y=point(a.pos[i])
                    assert abs(b["x"]-x)+abs(b["y"]-y)==expected
            a.step(frame["cmds"])
            assert a.score==frame["score"] and a.core==frame["finals"]["core"]
            times=frame["time_us"]
        bot.stdin.close()
        assert bot.wait() == 0
    if binary != "final3_audit_legacy":
        assert not (wrong or holder_miss or timer_miss), (wrong, holder_miss, timer_miss)
    print(m["id"],binary,dict(counts),"step differences",wrong,"holder differences",holder_miss,
          "timer differences",timer_miss,flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("paths",type=Path,nargs="+")
    parser.add_argument("--events",action="store_true",help="also run the optional core + events fixture")
    args=parser.parse_args()
    for path in args.paths:
        for binary in ("final3_audit","final3_audit_legacy") + (("final3_audit_events",) if args.events else ()):
            check(path,binary)
