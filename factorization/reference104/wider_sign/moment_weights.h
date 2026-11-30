/* Positive log gain at exponent one quarter, in native Knuth-Schroeppel units. */
static pthread_once_t moment_once = PTHREAD_ONCE_INIT;
static double moment_ramified[KS_NPRIMES];
static double moment_split[KS_NPRIMES];
static double moment_two[8];

static void moment_init(void)
{
    const double t = sqrt(sqrt(2.0));
    moment_two[1] = 4.0*log(0.5 + 0.5*t*t*t/(2.0-t));
    moment_two[3] = moment_two[7] = 4.0*log((1.0+t)/2.0);
    moment_two[5] = 4.0*log((1.0+t*t)/2.0);
    for (uint32_t i=1; i<KS_NPRIMES; ++i) {
        const double p = first_primes[i];
        const double root = sqrt(sqrt(p));
        moment_ramified[i] = 4.0*log1p((root-1.0)/p);
        moment_split[i] = 4.0*log1p(2.0*(root-1.0)/(p-root));
    }
}
