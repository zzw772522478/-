"""Summarize the first-listed strategy in each paired evaluation record."""
import argparse
import json
from pathlib import Path

from summarize import summarize


def description(path):
    rows = [json.loads(line) for line in path.read_text(encoding="utf8").splitlines()]
    summary = summarize(rows)
    name, opponent = rows[0]["names"]
    own, other = (summary["totals"][key] for key in (name, opponent))
    peak, received_bounty = 0, 0
    totals = dict(core_bonus=0, pickups=0, steals=0, holder_turns=0, bounty=0)
    for row in rows:
        i = row["names"].index(name)
        peak = max(peak, row["peak_us"][i])
        for key in totals:
            totals[key] += row[key][i]
        received_bounty += row["bounty"][1-i]
    return dict(bot=name, opponent=opponent, wins=own["wins"], losses=other["wins"],
                score_margin=own["score"]-other["score"], lead_margin=own["lead"]-other["lead"],
                peak_ms=peak/1000, errors=own["errors"], opposing_errors=other["errors"],
                bounty_conceded=received_bounty, **totals)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    for path in sorted(parser.parse_args().directory.glob("*.jsonl")):
        if path.stat().st_size:
            print(json.dumps(description(path)))
