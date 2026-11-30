#include "cado.h"  // must precede the upstream headers
#include "facul.hpp"
#include "modset.hpp"
#include <array>
#include <cstdint>
#include <memory>
#include <string_view>

namespace {
using word = std::uint64_t;
struct stage {
    std::string_view name;
    facul_method method;
    stage(std::string_view s, facul_method::parameters p) : name(s), method(p) {}
};

struct plans {
    std::array<stage, 7> stages {{
        {"p1",      {PM1_METHOD, 315, 2205}},
        {"pplus27", {PP1_27_METHOD, 525, 3255}},
        {"pplus65", {PP1_65_METHOD, 525, 3255}},
        {"ecm12a",  {EC_METHOD, 105, 3255, MONTYTWED12, 2}},
        {"ecm12b",  {EC_METHOD, 315, 5355, MONTYTWED12, 1}},
        {"ecm16",   {EC_METHOD, 105, 3255, MONTY16, 1}},
        {"ecmsigma",{EC_METHOD, 105, 3255, BRENT12, 19}}
    }};
    // Unpresieved odd cofactors. All proper factors fit within the bound.
    facul_strategy_oneside baseline {0, 128, 128, -1, 0};
};

plans const & prepared() {
    static plans const instance;
    return instance;
}

struct input {
    cxx_mpz n;
    std::unique_ptr<FaculModulusBase> modulus;
    input(word hi, word lo) {
        std::array<word, 2> words {lo, hi};
        mpz_import(n, words.size(), -1, sizeof(word), 0, 0, words.data());
    }
};

int export_factor(input const & in, cxx_mpz const & f, word *hi, word *lo) {
    if (mpz_cmp_ui(f, 1) <= 0 || mpz_cmp(f, in.n) >= 0 || !mpz_divisible_p(in.n, f))
        return -1;
    std::array<word, 2> words {};
    mpz_export(words.data(), nullptr, -1, sizeof(word), 0, 0, f);
    *lo = words[0];
    *hi = words[1];
    return 1;
}
} // namespace

extern "C" int facul_prepare() noexcept {
    try { (void) prepared(); return 0; }
    catch (...) { return -1; }
}

extern "C" void *facul_open(word hi, word lo) noexcept {
    if (hi < 128 || !(lo & 1)) return nullptr; // odd, 72 to 128 bits
    try { return new input(hi, lo); }
    catch (...) { return nullptr; }
}

extern "C" void facul_close(void *ctx) noexcept {
    delete static_cast<input *>(ctx);
}

extern "C" int facul_apply(void *ctx, char const *stage_name, word *hi, word *lo) noexcept {
    if (!ctx || !stage_name || !hi || !lo || lo == hi) return -1;
    *hi = *lo = 0;
    try {
        auto & in = *static_cast<input *>(ctx);
        auto const & p = prepared();
        if (std::string_view(stage_name) == "default") {
            // Let upstream initialize its own modulus and run its whole chain.
            auto result = facul(in.n, p.baseline);
            for (auto const & f : result.primes)
                if (mpz_cmp(f, in.n) < 0) return export_factor(in, f, hi, lo);
            return 0;
        }
        for (auto const & s : p.stages) {
            if (s.name != stage_name) continue;
            if (!in.modulus) in.modulus.reset(FaculModulusBase::init_mpz(in.n));
            if (!in.modulus) return -1;
            std::vector<cxx_mpz> primes;
            std::vector<std::unique_ptr<FaculModulusBase>> composites;
            in.modulus->facul_doit_onefm(primes, s.method, composites, 128, 0, 0);
            if (!primes.empty()) return export_factor(in, primes.front(), hi, lo);
            if (!composites.empty()) return export_factor(in, composites.front()->get_z(), hi, lo);
            return 0;
        }
    } catch (...) {}
    return -1;
}

extern "C" int facul_stage(char const *stage_name, word hi, word lo,
                            word *fhi, word *flo) noexcept {
    auto ctx = facul_open(hi, lo);
    auto result = facul_apply(ctx, stage_name, fhi, flo);
    facul_close(ctx);
    return result;
}
