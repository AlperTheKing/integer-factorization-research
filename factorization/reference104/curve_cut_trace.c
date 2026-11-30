// Append to upstream ecm_schedule.c for an untimed replay of its curve sequence.
int main(void) {
    ecm_schedule_t *schedule = alloc_ecm_schedule(35);
    mpz_t n, factor;
    mpz_inits(n, factor, NULL);
    char input[40];
    while (scanf("%39s", input) == 1) {
        if (mpz_set_str(n, input, 16) || mpz_sgn(n) <= 0) return 2;
        const size_t bits = mpz_sizeinbase(n, 2);
        const unsigned cap = bits == 96 ? 7 : bits == 112 ? 11 : bits == 128 ? 18 : 0;
        if (!cap) return 2;
        unsigned tried = 0;
        int found = mont_pm1(factor, n, 2, schedule->pm1_plan) == 1;
        for (unsigned level = 0; !found && tried < cap; level++) {
            if (level >= schedule->nlevels) return 3;
            const mont_ecm_plan_t *plan = acquire_plan(schedule, level);
            if (!plan) return 4;
            for (unsigned j = 0; !found && j < levels[level].ncurves && tried < cap; j++) {
                found = mont_ecm_nth_curve(factor, n, tried, plan);
                tried++;
            }
            release_plan(schedule, level);
        }
        if (!found) mpz_set_ui(factor, 0);
        gmp_printf("%Zx\t%u\t%d\t%Zx\n", n, tried, found, factor);
    }
    mpz_clears(n, factor, NULL);
    free_ecm_schedule(schedule);
    return ferror(stdin) ? 1 : 0;
}
