// Separate QA binary calls the original immutable Lucas plans independently.
#include "cado.cpp"
extern "C" int stage_lucas(mpz_srcptr n,mpz_ptr p,mpz_ptr q,unsigned trace) noexcept {
    if (!n || !p || !q || (trace!=5 && trace!=6)) return -1;
    try {
        static const Plans plans;
        cxx_mpz input;
        mpz_set(input,n);
        std::unique_ptr<FaculModulusBase> mod(FaculModulusBase::init_mpz(input));
        return mod ? attempt(*mod,trace==5 ? plans.lucas27 : plans.lucas65,n,p,q) : -1;
    } catch (...) { return -1; }
}
