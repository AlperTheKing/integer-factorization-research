"""Account for native setup and summarize the observed, per-process memory envelope."""
from collections import defaultdict
from statistics import mean, median
from confirmation import ARMS, HERE, ROTS, read_rows, save_rows


def summarize():
    groups=defaultdict(list)
    for rot in ROTS:
        for row in read_rows(HERE/f"confirmation_{rot}.tsv.gz"):
            assert row["status"]=="ok"
            groups[row["arm"],row["id"]].append(row)
    out=[]
    for arm in ARMS:
        cells=[v for (m,_),v in groups.items() if m==arm]
        assert len(cells)==64 and all(len(c)==len(ROTS) for c in cells)
        peaks=[max(int(r["peak_bytes"]) for r in c) for c in cells]
        durations=[median((int(r["setup_ns"])+int(r["external_ns"]))/1e6 for r in c) for c in cells]
        setups=[median(int(r["setup_ns"])/1e6 for r in c) for c in cells]
        row=dict(arm=arm,n=len(cells),mean_setup_ms=round(mean(setups),6),
                 mean_setup_plus_request_ms=round(mean(durations),6),peak_MiB=round(max(peaks)/2**20,4))
        for mib in (16,32,40):
            row[f"all_rotations_at_most_{mib}_MiB"]=sum(x<=mib*2**20 for x in peaks)
        out.append(row)
    save_rows(HERE/"confirmation_resources.tsv",out)


if __name__=="__main__":
    summarize()
