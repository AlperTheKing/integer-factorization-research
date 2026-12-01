# One-thread Yamaquasi Auto control

The supplementary comparison runs Yamaquasi's full `factor(n, Algo::Auto, &preferences)` entry point. The adapter requests one thread and silent output. In this revision the one-thread path creates no Rayon pool. The measurement retains the upstream choice of factoring stages and ordinary architecture backend. Its locked Rust dependencies, including `wide`, are built in the release profile with the default compiler target and no additional Rust flags. [Pinned upstream source](https://github.com/remyoudompheng/yamaquasi/tree/dd5868b72079cff56db12672eb454fead6c4ef55) · [Build record](build.json)

The fixture adapter exports the same complete-call ABI as the other services. It accepts an index into the 181 public input integers covering warm-up, training and holdout. Only each product's limbs enter the compiled native fixture table. It gives the complete output list to the common reconstruction and A4 checks. The separate warm fixture and the first training example of each width passed both exact factor checks before the supplementary clock began. An index past the end and the partial-output flag returned errors in this check. [Adapter](adapter.rs) · [Supplementary timing driver](../../bench/release.py)

The build uses a clean archive of the specified upstream commit and verifies the original Cargo dependency lock and the benchmark input manifest. The upstream manifest at this commit declares version 0.3.0. Compile with the matching crate dependencies already available in the indicated Cargo home.

```sh
python3 -B build.py --upstream "$YAMA_SOURCE" --cargo-home "$CARGO_CACHE" --out "$YAMA_BUILD" > build.json
```
