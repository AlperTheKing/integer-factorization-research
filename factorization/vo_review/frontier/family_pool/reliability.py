"""Exact retention probabilities for independent sharing of each external label."""
from collections import Counter, defaultdict
from fractions import Fraction
from hashlib import sha256

RATES = [Fraction(a,b) for a,b in ((0,1),(1,2),(3,4),(7,8),(15,16),(63,64),(1,1))]


def label_requirements(cuts, sites):
    # Each bit of a witness mask represents one of the productive dependencies.
    # A label participates in a dependency if any worker uses it an odd number of times.
    bits_to_label = {j: label for (_,label), j in sites.items()}
    requirements = defaultdict(int)
    sizes = []
    for i, cut in enumerate(cuts):
        labels = set()
        while cut:
            bit = cut & -cut
            labels.add(bits_to_label[bit.bit_length()-1])
            cut ^= bit
        sizes.append(len(labels))
        for label in labels:
            requirements[label] |= 1 << i
    return requirements, sizes


def reliability(requirements, n_witnesses, rate):
    """Sum probability of at least one surviving witness, with no independence between witnesses."""
    multiplicities = Counter(requirements.values())
    live = (1 << n_witnesses) - 1
    states = {live: 1}
    for witnesses, count in multiplicities.items():
        keep = rate.numerator**count
        drop = rate.denominator**count - keep
        next_states = defaultdict(int)
        for mask, weight in states.items():
            if keep:
                next_states[mask] += weight*keep
            leftover = mask & ~witnesses
            if leftover and drop:
                next_states[leftover] += weight*drop
        states = next_states
    return Fraction(sum(states.values()), rate.denominator**len(requirements))


def inclusion_exclusion(requirements, n_witnesses):
    # Each monomial is indexed by the set of labels that must all be shared.
    sets = [0]*n_witnesses
    for k, mask in enumerate(requirements.values()):
        for i in range(n_witnesses):
            if mask & (1 << i):
                sets[i] |= 1 << k
    coefficients = {}
    for needed in sorted(set(sets)):
        change = Counter({needed: 1})
        for prior, value in coefficients.items():
            change[prior | needed] -= value
        for key, delta in change.items():
            value = coefficients.get(key,0) + delta
            if value:
                coefficients[key] = value
            else:
                coefficients.pop(key,None)
    degrees = Counter()
    for term, value in coefficients.items():
        degrees[term.bit_count()] += value
    return sorted((degree, coeff) for degree, coeff in degrees.items() if coeff)


def probability_rows(idx, mode, workers, cuts, sites, mask_cases=()):
    required, sizes = label_requirements(cuts, sites)
    all_witnesses = (1 << len(cuts))-1
    for row in mask_cases:
        allowed = int(row["eighths_shared"])
        survivors = all_witnesses
        for label, mask in required.items():
            key = f"vo-archive-thinning-v1/{row['seed']}/{label}"
            if (sha256(key.encode("ascii")).digest()[0] >> 5) >= allowed:
                survivors &= ~mask
        same_tick = row["productive_tick"] == row["full_tick"]
        if bool(survivors) != same_tick:
            raise ValueError(("witness event disagrees with row-by-row replay",row))
    must = sum(mask == all_witnesses for mask in required.values())
    polynomial = inclusion_exclusion(required,len(cuts))
    rates = []
    for rate in RATES:
        p = reliability(required,len(cuts),rate)
        if p != sum(c * rate**d for d,c in polynomial):
            raise ValueError("independent inclusion-exclusion check failed")
        if not rate**min(sizes) <= p <= min(1, sum(rate**k for k in sizes),rate**must):
            raise ValueError("event probability outside witness and union bounds")
        rates.append((idx,mode,workers,len(cuts),min(sizes),max(sizes),must,len(required),
                      str(rate),f"{float(p):.12g}",p.numerator,p.denominator))
    return rates, [(idx,mode,workers,d,c) for d,c in polynomial]
