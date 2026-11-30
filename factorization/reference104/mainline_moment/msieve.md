# Msieve 1.53 reference

The adapter calls the public Msieve 1.53 library on each generated semiprime using a resident process, with fresh private relation storage on each call. It passes the worker budget through to Msieve and uses its default factorization policy, cache detection and CPU detection. The seeds are deterministic functions of the input modulo two fixed primes. Building the C library disabled compiler vectorization and CPU-specific optimization flags. The release uses GMP and zlib, with the optional external ECM library disabled. [Official release and source checksum](https://sourceforge.net/projects/msieve/files/msieve/Msieve%20v1.53/msieve153_src.tar.gz/download) · [Adapter](msieve.c)

The measured scope includes decimal conversion, fresh directory creation and removal, relation file I/O, factor parsing and the caller’s exact product and two A4 v2 verdicts. Msieve’s QS sieve is serial in this release. Its block Lanczos code can use a worker pool when the matrix passes its built-in size threshold. The two-worker setting is the maximum available to that code. [Adapter and build flags](msieve_build.py)

The standard A4 runner returned the two recorded factors and A4 codes 2 and 2 on each of six calls, covering both budgets at 132, 160 and 192 bits. The six calls left the dedicated temporary directory empty. The manifest records the release source, adapter, archive, compiled library, runner and A4 hashes. [Smoke evidence](msieve-check.json)

To rebuild on the macOS/GMP study host, pass the pinned tarball to the following command. The builder accepts an output directory, GMP installation, panel, A4 library and resident verification runner as command-line options.

```sh
python3 -B msieve_build.py --tar /private/tmp/qs-reference-msieve153.tar.gz
```
