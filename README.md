# Integer factorization research

This repository studies classical algorithms for recovering the complete prime factorization of an integer. The performance target is a reproducible 10–20× reduction in time against a competitive baseline on a stated input family, counting per-input setup and retries. The current balanced-semiprime comparisons use independently generated, certified synthetic inputs, one CPU thread and verified complete outputs.

[Research results](factorization/README.md) · [Experiment protocols](factorization/PROTOCOL.md)

The Codex, Gemini 4 Neon xhigh and Fable 5.2 investigations use separate candidate designs. The comparison freezes each candidate before opening a common holdout. Reports distinguish a candidate's own successful splits from those supplied by fallback. A paper is conditional on a verified improvement.

## License

The original project code and its documentation are available under the [MIT License](LICENSE). Upstream code used by the build scripts and benchmarks retains its respective licenses.
