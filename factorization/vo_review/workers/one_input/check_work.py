"""Check speculative polynomial-work bounds against the independently recovered endpoint."""
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
SIZE = 128


def rows(path):
    with path.open() as stream:
        return {int(row["fixture"]):row for row in csv.DictReader(stream,delimiter="\t")}


def main():
    work = rows(HERE/"work.tsv")
    audit = rows(HERE.parent/"equivalence/summary.tsv")
    assert set(work)==set(audit)==set(range(24))
    totals = {"balanced":[0,0], "warm":[0,0]}
    attained = 0
    for idx,endpoint in audit.items():
        w = work[idx]
        family = int(endpoint["stop_family"])
        r = int(endpoint["stop_poly"])+1
        assert 1 <= r <= SIZE and int(endpoint["trailing_rows"])==0
        caller,helper,serial,extra = (int(w[col]) for col in ("caller","helper","serial","extra"))
        # Every family before the endpoint supplied all its siblings on this panel.
        assert serial == family*SIZE+r and caller+helper==serial+extra
        assert caller == ((family+1)//2)*SIZE + (r if family%2==0 else 0)
        extra_limit = SIZE+(SIZE-r if family%2 else 0)
        assert helper%SIZE==0 and 0 <= extra <= extra_limit < 2*SIZE
        assert w["group"]==endpoint["group"] and w["bits"]==endpoint["bits"]
        attained += (extra==extra_limit)
        part=totals[w["group"]]
        part[0]+=serial
        part[1]+=extra
    for group,(serial,extra) in totals.items():
        print(f"{group}: {serial} serial visits, {extra} extra ({extra/serial:.3%})")
    print(f"Upper bound attained in {attained} of {len(audit)} captured schedules.")


if __name__=="__main__":
    main()
