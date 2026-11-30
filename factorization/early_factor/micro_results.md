# Cost of a fixed-stage factor search

The 71-bit promotion took 24.030 µs per operand in the scalar Rust/GMP implementation. On the same 55 previously reached 128–256-bit operands, TIFA's fixed-limb Montgomery $p-1$ took 8.628 µs at the same bounds. All eleven measured kernels returned zero splits on these inputs. These figures measure stage cost and exclude plan creation. Each figure is the mean of the 55 per-input medians across six blocks with eight stage evaluations per input per block. [Protocol](cover_protocol.md) · [All stage results](cover_clock_summary.tsv) · [Per-input observations](cover_clock_rows.tsv.gz)

| Stage | Mean time (µs) |
|---|---:|
| Dense stride 65, 1,088 comparisons | 56.772 |
| Paired table, 201 comparisons, 134-bit promotion | 24.807 |
| Same paired table, 71-bit promotion | 24.030 |
| TIFA Montgomery $p-1$, bounds 256 and 2,112 | 8.628 |
| TIFA Montgomery $p-1$, bounds 315 and 15,750 | 20.166 |

The dense/short time ratio was 2.363 with paired 95% bootstrap interval 2.335–2.389. Short won on all 55 operands. The long/short ratio was 1.032 (1.024–1.040), with short winning on 45. TIFA's matched-bounds stage won on all 55 against short, with an aggregate time advantage of 2.785×. The two implementations have different order-coverage semantics. [All paired ratios](cover_clock_ratios.tsv)

## A split lost through shortening

Take $p=998244353$, $q=1000000007$, $n=pq=998244359987710471$, and $h=2^{\operatorname{lcm}(1,\ldots,256)}\bmod n$. Direct modular powering gives $h\bmod p=781016352$, with $h^{8192}\equiv-1\pmod p$ and $h^{16384}\equiv1\pmod p$. Its order is therefore 16,384. On the other component $h\bmod q=216805843\ne1$ and $h^{500000003}\equiv1\pmod q$. Its order is 500,000,003. Trial division through the integer square root verifies primality of $p,q$ and 500,000,003.

The 134-bit exponent reduces the order at $p$ to 8. For grid entry $(25,17)$ the degree $65\cdot25-17=1608$ is divisible by 8. The order at $q$ survives. The trace difference at this entry, reduced modulo $n$, is 131790550383624255, and its gcd with $n$ is 998244353. The 71-bit exponent leaves order 64 at $p$. No retained degree is divisible by 64 and the order at $q$ survives again. Directly multiplying all differences modulo $n$ gives aggregate gcds **1** for the dense grid, **998244353** for the long paired grid and **1** for the short paired grid. This is consistent with the finite guarantee, which preserves every original hit for orders through 2,112 with dense recovery. [Retained indices](primitive_math_pairs.rs) · [Proof and recovery rule](primitive_math.md) · [Independent arithmetic oracle for modes 1, 8 and 9](primitive_check.py)
