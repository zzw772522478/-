"""Summarize both seats; a timing tiebreak has no strategic point advantage."""
import json
from pathlib import Path
import sys


def summarize(path):
    left,right=path.stem.split("__")
    rows=[json.loads(line) for line in path.read_text().splitlines()]
    wins=ties=points=bonus=pickups=errors=0
    seeds={}
    for row in rows:
        i=row["names"].index(left)
        o=1-i
        errors+=sum(row["errors"])
        if row["settled"]!=600 or any(row["errors"]):
            raise ValueError(f"Incomplete game: {path}, {row['seed']}, {row['errors']}")
        delta=row["score"][i]-row["score"][o]
        key=delta,row["lead"][i]-row["lead"][o]
        wins+=key>(0,0)
        ties+=key==(0,0)
        points+=delta
        bonus+=row["bonus"][i]-row["bonus"][o]
        pickups+=row["pickups"][i]-row["pickups"][o]
        seats=seeds.setdefault(row["seed"],{})
        if i in seats:
            raise ValueError("Repeated seat")
        seats[i]=delta
    if any(len(seats)!=2 for seats in seeds.values()):
        raise ValueError("Missing reverse fixture")
    return dict(candidate=left,opponent=right,games=len(rows),wins=wins,ties=ties,
                win_equiv=wins+ties/2,score=points,territory=points-bonus,
                pickup_diff=pickups,by_map=seeds)


if __name__=="__main__":
    for path in sorted(Path(sys.argv[1]).glob("*__*.jsonl")):
        print(json.dumps(summarize(path)))
