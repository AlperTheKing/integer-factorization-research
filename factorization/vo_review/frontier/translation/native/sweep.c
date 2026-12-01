#include <stddef.h>
#include <stdint.h>

typedef int (*rank_fn)(unsigned, int);
typedef uint64_t (*base_fn)(unsigned, int);

uint64_t sweep(rank_fn rank, base_fn base, const unsigned *indices, size_t n,
               unsigned passes, int with_roots) {
    uint64_t checksum = 0;
    for (unsigned r = 0; r < passes; ++r) {
        for (size_t i = 0; i < n; ++i) {
            uint64_t step = with_roots ? base(indices[i], 1)
                                      : (uint64_t)(int64_t)rank(indices[i], 1);
            checksum += step;
        }
    }
    return checksum;
}
