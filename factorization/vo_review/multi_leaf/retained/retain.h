/* Only the case-index API from the ordinary fixture adapter is public. */
typedef struct { uint64_t lo, hi, prime; } piece;
typedef struct { piece parts[64]; size_t count; } partition;
typedef struct {
    uint64_t first_polys, first_deps, final_polys, final_deps;
    uint64_t first[4];
    int stop, blocks, fallback;
} run_info;
extern int fixture_seed(partition *, piece, piece);
extern int fixture_refine(partition *, piece);
extern int fixture_native_prime(uint64_t, uint64_t);
extern int fixture_collect(vo_ctx208_t *, u256, u256 *, partition *);
extern void fixture_details(run_info *);
