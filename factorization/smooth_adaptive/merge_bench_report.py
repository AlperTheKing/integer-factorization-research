"""Render the comparison from its stored, independently checkable numerical results."""
from study import HERE,read_rows
from collections import Counter

def main():
    vals=read_rows(HERE/"merge_summary.tsv");ratios=read_rows(HERE/"merge_ratios.tsv")
    runs=read_rows(HERE/"merge_calls.tsv.gz")
    overall=[r for r in vals if r["group"]=="all"]
    names={"k2":"Input-only square/carry selector","k4":"Original interval","merged":"Merged interval",
           "r3":"Archived serial carry"}
    out=["# Merging cofactor certificates on one number","",
        "The third sample includes 160 fresh products from two independent seeds, 256 through 8,192 bits and all four generation families. Each complete duration includes the two-worker communication when applicable, the real A4 v2 decisions, residual factorization if needed, and reconstruction of the complete factor list. The driver compares the returned result against separately proved labels. [Frozen design](merge_protocol.md) · [Distinct inputs](merge_panel.json) · [Binary identities and frozen roster](merge_pins.json)","",
        "| Worker cap | Method | Complete, µs | Extraction, µs | Process CPU, µs | A4, µs | Peak MiB |",
        "|---:|---|---:|---:|---:|---:|---:|"]
    for r in overall:
        out.append("| {} | {} | {:.2f} | {:.2f} | {:.2f} | {:.2f} | {:.2f} |".format(
            r["workers"],names.get(r["arm"],r["arm"]),*(float(r[k]) for k in ("wall_us","extract_us","cpu_us","a4_us","peak_MiB"))))
    out.extend(["","Each entry apart from RSS is the arithmetic mean of the 160 per-input five-rotation medians. RSS is the maximum observed process peak over five resident blocks for that method and cap. The scalar merged endpoint calls the same original dynamic library as the scalar control. Its near-equality check measures run-to-run variability on the host with the small dispatch cost. The two-worker methods compare different ways to compose the partial results on the same integer. [Means by width and family](merge_summary.tsv) · [CPU and elapsed scaling](merge_scaling.tsv)","",
        "| Cap | Reference divided by merged | Clock | Ratio | Paired 95% interval | Merged wins |",
        "|---:|---|---|---:|---:|---:|"])
    for r in ratios:
        if r["group"]=="all":
            out.append("| {} | {} | {} | {:.4f} | {:.4f}–{:.4f} | {}/{} |".format(
                r["workers"],names.get(r["reference"],r["reference"]),r["metric"].split("_")[0],float(r["ratio"]),
                float(r["lo"]),float(r["hi"]),r["wins"],r["inputs"]))
    observations=Counter(r["role"] for r in runs);checks=Counter();rejs=Counter()
    for r in runs:
        checks[r["role"]]+=int(r["a4_calls"]);rejs[r["role"]]+=int(r["composite_rejections"])
    out.extend(["",f"All {observations['formal']:,} measured requests and {observations['warm']:,} warm-ups returned the complete expected factorization. The formal requests performed {checks['formal']:,} A4 decisions, including {rejs['formal']:,} rejected composite tails whose factors were subsequently recovered and tested. The warm requests made {checks['warm']:,} A4 decisions. The unadjusted paired intervals resample complete inputs within seed, width and family. [Paired ratios across all strata](merge_ratios.tsv) · [Individual calls](merge_calls.tsv.gz) · [Process blocks](merge_blocks.tsv)",""])
    (HERE/"merge_results.md").write_text("\n".join(out))
if __name__=="__main__":main()
