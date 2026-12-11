"""Apply sections 8.1 and 8.2 to one completed, paired six-game record."""
import argparse
from collections import Counter
import json
from pathlib import Path


def summarize(rows):
    if len(rows) != 6:
        raise ValueError("expected six games")
    names = rows[0]["names"]
    pairings = Counter((r["seed"],tuple(r["names"])) for r in rows)
    seeds = {s for s,_ in pairings}
    if len(seeds)!=3 or any(pairings[s,tuple(order)]!=1 for s in seeds for order in (names,names[::-1])):
        raise ValueError("expected three maps, both seats")
    totals = {n:dict(wins=0,score=0,lead=0,time_us=0,errors=0) for n in names}
    for row in rows:
        if row["winner"] is not None:
            totals[row["winner"]]["wins"] += 1
        elif row["settled"]==600:
            raise ValueError("normal game tie requires organizer ruling")
        for i,n in enumerate(row["names"]):
            totals[n]["errors"] += row["errors"][i]
            if row["settled"]==600:
                for key in ("score","lead","time_us"):
                    totals[n][key] += row[key][i]
    ranks = [(t["wins"],t["score"],t["lead"],-t["time_us"]) for t in totals.values()]
    return dict(totals=totals,winner=None if ranks[0]==ranks[1] else names[int(ranks[1]>ranks[0])])


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("record",type=Path)
    path=parser.parse_args().record
    rows=[json.loads(line) for line in path.read_text(encoding="utf8").splitlines()]
    print(json.dumps(summarize(rows),indent=2))
