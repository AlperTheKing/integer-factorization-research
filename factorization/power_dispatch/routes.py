"""Count input-side arithmetic branches and power certificates independently of timings."""
from collections import Counter, defaultdict
from math import gcd, prod
from statistics import mean
from bench import ARMS, HERE, read_rows, save_rows
from inputs import FAMILIES, SEEDS
from results import label_factors


def inspect():
    routes, outputs = [], []
    for panel in SEEDS:
        cases = {c["id"]: c for c in read_rows(HERE/f"{panel}_inputs.tsv.gz") if c["role"]=="formal"}
        labels = {i: label_factors(c) for i,c in cases.items()}
        counts = defaultdict(Counter)
        spans = defaultdict(list)
        for ident, c in cases.items():
            n = int(c["n_hex"],16)
            f = c["family"]
            small = [(p,e) for p,e in labels[ident] if p <= 65_535]
            d = prod(p for p,_ in small)
            singleton = prod(p for p,e in small if e==1)
            info = counts[f]
            info["inputs"] += 1
            if n.bit_length()<192 or int(c["max_exponent"])>1:
                info["bypass"] += 1
            elif 1<singleton<n:
                info["singleton_return"] += 1
            elif 1<d<n:
                m = min(e for _,e in small)
                r = n//d**m
                assert m>=2 and n == r*d**m and r%d
                if 1<r<2**28:
                    info["bounded_residual_return"] += 1
                elif r>1:
                    info["search_on_residual"] += 1
                    spans[f].append((n.bit_length(),r.bit_length(),m))
                else:
                    info["raw_return"] += 1
            else:
                info["search_on_original"] += 1
        each = defaultdict(Counter)
        for row in read_rows(HERE/f"{panel}_calls.tsv.gz"):
            ident = row["id"]
            if ident not in cases:
                continue
            m = row["method"]
            g = each[cases[ident]["family"],m]
            g["requests"] += 1
            d = int(row["divisor_hex"],16)
            if d:
                rest = d
                exponents = []
                for p,e in labels[ident]:
                    v = 0
                    while rest%p==0:
                        rest//=p
                        v+=1
                    assert v<=e
                    exponents.append(e-v)
                assert rest==1
                degree = gcd(*exponents)
                g["splits"] += 1
                g["exact_power_quotients"] += degree>1
                g["planted_multiplier"] += d==int(cases[ident]["s"])
        for f in FAMILIES:
            spans_f = spans[f]
            record = dict(panel=panel,family=f)
            for field in ("inputs","bypass","singleton_return","bounded_residual_return","search_on_residual",
                          "raw_return","search_on_original"):
                record[field] = counts[f][field]
            assert sum(v for k,v in record.items() if k not in ("panel","family","inputs"))==record["inputs"]
            for j,k in enumerate(("original_bits","residual_bits","multiplicity")):
                record["mean_"+k] = round(mean(t[j] for t in spans_f),4) if spans_f else "NA"
            routes.append(record)
            for m in ARMS:
                g = each[f,m]
                outputs.append(dict(panel=panel,family=f,method=m,requests=g["requests"],
                                    splits=g["splits"],exact_power_quotients=g["exact_power_quotients"],
                                    planted_multiplier=g["planted_multiplier"]))
    save_rows(HERE/"route_counts.tsv", routes)
    save_rows(HERE/"power_quotients.tsv", outputs)


if __name__=="__main__":
    inspect()
