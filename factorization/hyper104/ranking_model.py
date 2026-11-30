"""Check the 104-bit residue-ranking bound using exact fractions."""

from collections import Counter
from fractions import Fraction
from math import gcd, isqrt, sqrt


def spectrum(prime, exponent, square):
    """Map each positive preimage count to the number of sums with that count."""
    lifts = prime ** (exponent - 1)
    if not square:
        return Counter({2: lifts * (prime - 1) // 2})
    counts = Counter()
    regular = lifts * (prime - 3) // 2
    if regular:
        counts[2] = regular
    for j in range(1, (exponent - 1) // 2 + 1):
        counts[2 * prime**j] += (prime - 1) * prime ** (exponent - 2*j - 1)
    counts[prime ** (exponent // 2)] += 2
    return counts


def binary_spectrum(exponent, number):
    """Preimage multiplicities over the odd residues modulo 2**exponent."""
    half_up = (exponent + 1) // 2
    mass = 2**(exponent - 1)
    if number % 8 != 1:
        v = 2 if number % 8 == 5 else 1
        weight = 2**(v+1) if v < half_up else 2**(exponent // 2)
        return Counter({weight: mass // weight})
    # For v = v_2(x²-N), Pr(v >= j) = min(1, 8/2**j).
    counts = Counter()
    for v in range(3, half_up):
        weight = 2**(v+1)
        counts[weight] += mass * 8 // (2**(v+1) * weight)
    weight = 2**(exponent // 2)
    tail = min(Fraction(1), Fraction(8, 2**half_up))
    tail_classes = mass * tail / weight
    assert tail_classes.denominator == 1
    counts[weight] += int(tail_classes)
    return counts


def moment(prime, exponent):
    counts = binary_spectrum(exponent, 1) if prime == 2 else spectrum(prime, exponent, True)
    mass = prime ** (exponent - 1) * (prime - 1)
    assert sum(w * n for w, n in counts.items()) == mass
    reciprocal_sum = sum(Fraction(n, w) for w, n in counts.items())
    return mass * reciprocal_sum / sum(counts.values())**2


def check_local_spectra():
    # Enumerate the actual unit map for every N at every prime power <= 150.
    checks = 0
    for prime in range(2, 150):
        if any(prime % d == 0 for d in range(2, isqrt(prime) + 1)):
            continue
        modulus = prime
        exponent = 1
        while modulus <= 150 or (prime == 2 and exponent <= 12):
            units = [(x, pow(x, -1, modulus)) for x in range(modulus)
                     if gcd(x, modulus) == 1]
            for number, _ in units:
                if modulus > 150 and number not in (1, 3, 5, 7):
                    continue
                preimages = Counter((x + number * inv) % modulus for x, inv in units)
                if prime == 2:
                    expected = binary_spectrum(exponent, number)
                else:
                    square = pow(number, (prime - 1) // 2, prime) == 1
                    expected = spectrum(prime, exponent, square)
                assert Counter(preimages.values()) == expected
                checks += 1
            modulus *= prime
            exponent += 1
    return checks


def moment_bound(bits, allow_even=True):
    # A prime >= 67 costs at least six bits and contributes at most 33/32.
    # Smaller primes can occur once each, at any exponent whose cost fits.
    budget_limit = 8 * bits
    bounds = [Fraction(1) for _ in range(budget_limit + 1)]
    for prime in range(2 if allow_even else 3, 67):
        if any(prime % d == 0 for d in range(2, isqrt(prime) + 1)):
            continue
        options = []
        exponent = 1
        power = prime
        while (cost := (power**8).bit_length() - 1) <= budget_limit:
            options.append((cost, moment(prime, exponent)))
            exponent += 1
            power *= prime
        previous = bounds
        bounds = previous.copy()
        for cost, value in options:
            for budget in range(cost, budget_limit + 1):
                bounds[budget] = max(bounds[budget], previous[budget-cost] * value)
    return max(bounds[budget_limit - 48*k] * Fraction(33, 32)**k
               for k in range(budget_limit // 48 + 1))


if __name__ == "__main__":
    print("Direct local spectra checked:", check_local_spectra())
    assert all(moment(2, e) < Fraction(9, 7) for e in range(1, 105))
    for even in (False, True):
        bound = moment_bound(104, allow_even=even)
        assert bound < (Fraction(169, 25) if even else Fraction(97, 16))
        print("All moduli" if even else "Odd moduli")
        print("Exact second-moment bound:", bound)
        print("Second-moment bound (decimal):", format(float(bound), ".12f"))
        print("Continuous 90% gain bound:", format(1 / (1 - sqrt((float(bound)-1)/9)), ".12f"))
        print("Mean rank gain bound:", format(float(9 * bound / 8), ".12f"))
