# Composing the modular and Pollard–Brent searches

The Rust adapter tries the complete bounded modular-image search and then the frozen FLINT Pollard–Brent probe on a miss (mode 0). Mode 1 reverses that order. It forwards the first successful divisor to the existing complete-factorization driver. Any provider failure propagates. Each normal call makes at most two provider calls, and at most one when the first provider returns a divisor. A case in which both providers find different divisors can have different downstream factoring costs in the two orders. [Implementation](sequence.rs) · [Original probe and factorization contract](../power_decomposition/residue_driver.md) · [Brent parameters](../power_decomposition/classical.md)

The driver loads `libsequence` through `RESIDUE_LIB` and invokes `pp_hidden_init_mode` during measured setup. From its pinned paths the adapter loads the two prior libraries, resolves both entry points once and initializes the original search plans. The inputs to each call remain a GMP integer, an output GMP integer and the selected public mode. The table construction and library visits consume the process's measured setup and resident memory. `SEQUENCE_IMAGE_LIB` and `SEQUENCE_BRENT_LIB` can select equivalent native paths on another installation. The stock Brent implementation retains its original `PROBE_ROTATION_SEED` convention. [Source and library hashes](sequence_build.json)

`pp_hidden` selects the uninstrumented implementation. Separate `pp_sequence_replay` writes the two return codes in execution order into a caller-owned integer array; −2 denotes an uncalled provider, 0 a miss, and 1 a found divisor. The compiler removes all diagnostic writes from the timed implementation. The independent ABI test used 104 distinct positive integers and verified both orders against calls made directly to the two pinned libraries. In 33 cases both probes succeeded and their divisors differed. There were examples of a second-stage success for both orders and examples of a double miss. The checks also exercised in-place output and invalid inputs. [Verification](sequence_check.py) · [Observed statuses](sequence_check.json)

~~~sh
python3 -B sequence_build.py
python3 -B sequence_check.py
~~~
