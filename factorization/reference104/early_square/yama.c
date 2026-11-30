#include <gmp.h>
#include <stdint.h>

extern int yama_factor(const uint64_t *, uint64_t *, uint64_t *, unsigned);

int parallel_factor(mpz_srcptr n, mpz_ptr p, mpz_ptr q, unsigned cap)
{
    if ((cap != 1 && cap != 2) || mpz_sgn(n) <= 0 || mpz_even_p(n)) return 0;
    size_t bits = mpz_sizeinbase(n, 2);
    if (bits < 198 || bits > 206) return 0;
    uint64_t input[4] = {0}, left[4] = {0}, right[4] = {0};
    size_t count;
    mpz_export(input, &count, -1, sizeof(uint64_t), 0, 0, n);
    if (count != 4 || !yama_factor(input, left, right, cap)) return 0;
    mpz_import(p, 4, -1, sizeof(uint64_t), 0, 0, left);
    mpz_import(q, 4, -1, sizeof(uint64_t), 0, 0, right);
    return 1;
}

#ifdef YAMA_WORKER_QA
#include <libproc.h>
#include <sys/proc_info.h>
#include <unistd.h>

int yama_process_threads(void)
{
    struct proc_taskinfo info;
    int bytes = proc_pidinfo(getpid(), PROC_PIDTASKINFO, 0, &info, sizeof(info));
    return bytes == sizeof(info) ? info.pti_threadnum : -1;
}
#endif
