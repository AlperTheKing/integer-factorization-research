# Integer factorization research

This repository studies classical algorithms for recovering the complete prime factorization of an integer. The performance target is a reproducible 10–20× reduction in time against a competitive baseline on a stated input family, counting per-input setup and retries. The current balanced-semiprime comparisons use independently generated, certified synthetic inputs, one CPU thread and verified complete outputs.

[Research results](factorization/README.md) · [Experiment protocols](factorization/PROTOCOL.md)

The Codex and Gemini 4 Neon xhigh investigations use separate candidate designs. The comparison freezes each candidate before opening a common holdout. Reports distinguish a candidate's own successful splits from those supplied by fallback. A paper is conditional on a verified improvement.
