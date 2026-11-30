#include "cado.h"
#include "facul.hpp"
#include "modset.hpp"
#include <array>
#include <climits>
#include <memory>
#include <vector>

namespace {
constexpr unsigned b1 = 1000, b2 = 50000;

struct Plans {
    facul_method pm1{{PM1_METHOD, b1, b2}};
    facul_method lucas27{{PP1_27_METHOD, b1, b2}};
    facul_method lucas65{{PP1_65_METHOD, b1, b2}};
    facul_method curve_a{{EC_METHOD, b1, b2, MONTYTWED12, 2}};
    facul_method curve_b{{EC_METHOD, b1, b2, MONTYTWED12, 1}};
    facul_method curve_c{{EC_METHOD, b1, b2, MONTY16, 1}};
    facul_method curve_d{{EC_METHOD, b1, b2, BRENT12, 19}};
};

int split(mpz_srcptr n, mpz_srcptr divisor, mpz_ptr p, mpz_ptr q) {
    if (mpz_cmp_ui(divisor, 1) <= 0 || mpz_cmp(divisor, n) >= 0 || !mpz_divisible_p(n, divisor))
        return -1;
    mpz_set(p, divisor);
    mpz_divexact(q, n, p);
    return 1;
}

int attempt(FaculModulusBase &mod, facul_method const &plan, mpz_srcptr n, mpz_ptr p, mpz_ptr q) {
    std::vector<cxx_mpz> primes;
    std::vector<std::unique_ptr<FaculModulusBase>> composites;
    mod.facul_doit_onefm(primes, plan, composites, 192, 0, 0);
    if (!primes.empty()) return split(n, primes.front(), p, q);
    if (!composites.empty()) return split(n, composites.front()->get_z(), p, q);
    return 0;
}
}

extern "C" int prelude_factor(mpz_srcptr n, mpz_ptr p, mpz_ptr q, unsigned cap,
                             unsigned policy, unsigned *stage) noexcept {
    if (!n || !p || !q || !stage || p == q || p == n || q == n) return -1;
    *stage = 0;
    const auto width = mpz_sizeinbase(n, 2);
    if (mpz_sgn(n) <= 0 || mpz_even_p(n) || width < 132 || width > 192 ||
        (cap != 1 && cap != 2) || (policy != 0 && policy != UINT_MAX)) return -1;
    try {
        for (unsigned long d : {3UL, 5UL, 7UL}) {
            if (mpz_divisible_ui_p(n, d)) {
                mpz_set_ui(p, d);
                mpz_divexact(q, n, p);
                *stage = 1;
                return 1;
            }
        }
        static const Plans plans;
        const bool alternate = policy == UINT_MAX && mpz_si_kronecker(-3, n) == 1 &&
                               mpz_si_kronecker(-1, n) == -1;
        const std::array<facul_method const *, 6> methods = {
            &plans.pm1, alternate ? &plans.lucas65 : &plans.lucas27,
            &plans.curve_a, &plans.curve_b, &plans.curve_c, &plans.curve_d};
        const std::array<unsigned, 6> stages = {3U, alternate ? 6U : 5U, 7U, 8U, 9U, 10U};
        cxx_mpz input;
        mpz_set(input, n);
        std::unique_ptr<FaculModulusBase> mod(FaculModulusBase::init_mpz(input));
        if (!mod) return -1;
        for (size_t i = 0; i < methods.size(); ++i) {
            const int result = attempt(*mod, *methods[i], n, p, q);
            if (result != 0) {
                if (result == 1) *stage = stages[i];
                return result;
            }
        }
        return 0;
    } catch (...) {
        return -1;
    }
}
