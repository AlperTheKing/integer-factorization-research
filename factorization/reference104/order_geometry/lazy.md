# Initializing CADO's full strategy on first use

The earlier adapter constructed seven individually named cofactor methods and the independent 103-method automatic strategy inside the same C++ object. Every call to `facul_prepare()` therefore prepared all 110 methods. The alternative keeps the seven named methods in their existing function-local static object. A second function-local static holds the unchanged upstream one-sided automatic strategy with parameters (0, 128, 128, −1, 0). The first `default` request constructs that object. A caller that wants to move this work before its clock can call the additional C entry point `int facul_prepare_default(void)` and require return code zero. Both pathways complete the named-plan initialization first. C++ thread-safe block-scope initialization serializes concurrent first users and allows a retry if construction throws. All old C ABI entry points keep their signatures. [Original adapter](../cofactor_strategy/facul_bridge.cpp) · [Exact source transformation and build commands](lazy_build.py)

The builder checks the old adapter hash and upstream checkout, compiles only the changed C++ translation unit and links the same upstream objects, utility archive and arithmetic libraries. The output directory receives the generated C++, its unified source diff and a manifest covering the compile/link invocations and inherited link inputs. The previously measured shared library remains available for a paired comparison. Both builds use CADO's published cofactor arithmetic and stage bounds. [Build record](lazy-build.json) · [Upstream CADO configuration](../cofactor_strategy/facul_notes.md)

The differential check uses the first two historical panel-e moduli in each of twelve width and factor-size cells. The original adapter, the cold lazy adapter, and a fresh lazy process starting eight concurrent calls to the two preparation entry points all returned identical raw statuses and divisors on the 192 combinations of modulus and method, including `default`. Each combination also agreed across its cached modulus and a freshly allocated equivalent. The three processes made 1,152 valid-method calls. They separately checked invalid input and unknown-method handling. The numerical equality is an empirical check on these inputs. [Differential checker](lazy_check.py) · [Observed decisions and binary hashes](lazy-check.json)

~~~sh
python3 -B lazy_build.py "$CADO_BUILD" "$LAZY_BUILD"
python3 -B lazy_check.py "$CADO_BUILD/libfaculbench.dylib" \
    "$LAZY_BUILD/libfaculbench.dylib" "$LAZY_BUILD/lazy-check.json"
~~~
