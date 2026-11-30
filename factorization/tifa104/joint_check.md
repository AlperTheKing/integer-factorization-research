# Packaged library and one-integer CLI verification

The combined 1,024-entry single-chunk fill and direct-root library passed all 19 registered C library tests in TIFA 0.5.1. Each test compiled against the upstream headers and the exact static archive below. The tests cover SIQS, other factoring routines, multiple factors, primality certificates, matrix operations, multithreading, time limits and tuning. The upstream C++ header consumer also linked against this archive and returned success. [C library test driver](upstream_tests.py)

The packaged command-line example returned both expected prime factors with multiplicity one in **5,472 of 5,472** calls. Each call passed only one integer and an optional balanced-input flag. We checked 1,368 distinct public synthetic products in eleven manifests spanning 72 to 128 bits. Every product ran with both input hints and with both built-in and archived tuned SIQS parameters. The parent process checked each product and width against its manifest and compared both output factors to the separately held labels. The inputs include the 350 tuner-training products and previously measured panels. These calls test correctness on known inputs. [Counts per manifest](joint_check.tsv) · [Independent CLI checker](joint_check.py)

The same example passed 14 additional calls covering small primes, repeated factors, mixed multiplicities, and 120- and 150-bit products with either hint. Five malformed or out-of-domain arguments gave the documented exit status. This smaller existing check also repeated the 132-input replication panel in default mode. [CLI controls](fast_check.py)

The arm64 macOS archive SHA-256 was `39f5a38d4b80e9045eb7a5b568989b691b31f3f6ef4f4f6334b923a4c801ea54`. The CLI SHA-256 was `713b7e71c7b14fc9d8c778bb14daa79d64af2fc5082baa3c569f1159d0d827ae`. From the experiments directory, run the two checkers against the desired package. Compiler, dependency and path differences can change rebuilt binary hashes.

~~~sh
python3 -B tifa104/upstream_tests.py "$STOCK_BUILD" "$PACKAGE/libtifa-fast.a" "$GMP"
python3 -B tifa104/joint_check.py "$PACKAGE/tifa-fast"
~~~

The package builder now sets deterministic archive timestamps. The resulting local archive SHA-256 was `5c13f81bcf20c78754f28cec6597a8de3c12fc5a45794bf8e139453e7f544d64`. Two builds from different output directories produced identical archives. All 49 object members were byte-for-byte identical to those in the originally measured archive, as were the linked CLI and timed service. An independent signed-coordinate reference verified 743,805,990 sieve bytes on 252 inputs in three panels. [Oracle results](joint-oracle.tsv) · [Source and verification](joint_oracle.py)

The optional C++ consumer can be reproduced with the same upstream source and generated headers.

~~~sh
src="$STOCK_BUILD/tifa_factor-0.5.1"
clang++ -std=c++17 -O2 -fno-vectorize -fno-slp-vectorize \
  -I"$STOCK_BUILD/build" -I"$src/lib" -I"$src/lib/algo/include" \
  -I"$src/lib/data/include" -I"$src/lib/utils/include" -I"$src/tests" -I"$GMP/include" \
  "$src/tests/test_cxx_headers.cpp" "$PACKAGE/libtifa-fast.a" \
  -L"$GMP/lib" -lgmp -lm -pthread -o "$CHECK_DIR/test_cxx_headers"
"$CHECK_DIR/test_cxx_headers"
~~~
