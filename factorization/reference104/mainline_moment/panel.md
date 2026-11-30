# Generation and proof labels

The two fresh seeds, 1180007 and 1180031, were applied independently at each of 144, 168 and 192 bits. Each balanced background consists of the first 64 admissible products of two equally wide distinct primes. The first ten of those formed the unconditional timing group. Selection for the negative group began after the entire 64-input background and stopped on the sixth negative prediction. The two one-third-factor groups by seed and the warm-up draws use separate, explicitly named random streams at every width. The release-only quarter-moment selector received only the public modulus for its predictions. [Frozen protocol](protocol.md) · [Panel generator](panel.py)

| Width | Negative predictions, seed 1180007 | Negative predictions, seed 1180031 | Additional balanced draws for six negatives per seed |
|---:|---:|---:|:---|
| 144 | 8/64 | 9/64 | 45, 98 |
| 168 | 6/64 | 5/64 | 96, 38 |
| 192 | 14/64 | 5/64 | 52, 58 |

The holdout contains 60 ordinary balanced products, 36 additional score-negative products and 24 products with a one-third-width smaller factor. The six warm-ups are separate. Across the full screen, the one-third stream and warm-ups, all 801 products are distinct and their 1,602 distinct factors were each proven prime using PARI. The generator excluded the 1,230 distinct same-width moduli found in earlier numerical input, screened and corpus manifests. The stored factor labels support independent checking and are kept outside the factor-search input. The archive stores 771 balanced screening rows, including the entire background and all subsequent inspected candidates through the stopping selection. [Holdout and warm-ups](inputs.tsv) · [Complete balanced screen](screened.tsv.gz) · [Selection frequencies](frequency.tsv)

On the reference host, `python3 -B panel.py --replay` regenerates all three archives and checks byte identity. The original quarter-selector binary SHA-256 is `1aa9799c4073c340b69a45cff7da513826ff522bf10cb35d8355a7f13c003cf8`. The PARI library SHA-256 is `a524e8f1508cfa622e396c79ab56ede7cd2512dfcc548acb0179be1fde7a1002`.
