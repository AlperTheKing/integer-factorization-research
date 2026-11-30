"""Relate K/L request timings to the independently traced SIQS operand."""
from collections import defaultdict
from statistics import mean, median
from compare import HERE, read_rows, save_rows
from compare_results import audit


def summarize():
    _, raw, _ = audit()
    cells = defaultdict(list)
    for row in read_rows(HERE/"case_routes.tsv"):
        widths = row["operand_bits"].split(",") if row["operand_bits"] else []
        assert len(widths) == int(row["siqs_calls"]) <= 1
        bits = int(widths[0]) if widths else 0
        cell = "none" if not bits else "89-128" if bits<=128 else "129-160" if bits<=160 else "161-194"
        cells[cell].append(row["id"])
    out=[]
    for cell,ids in sorted(cells.items()):
        v={arm:[median(int(r["external_ns"]) for r in raw[i,arm])/1e6 for i in ids]
           for arm in ("stock","retained","paired")}
        out.append(dict(operand_bits=cell,inputs=len(ids),**{arm+"_ms":round(mean(t),6) for arm,t in v.items()},
                        paired_wins_vs_retained=sum(a<b for a,b in zip(v["paired"],v["retained"])),
                        total_ms_saved_vs_retained=round(sum(v["retained"])-sum(v["paired"]),6)))
    save_rows(HERE/"operand_groups.tsv",out)


if __name__=="__main__":
    summarize()
