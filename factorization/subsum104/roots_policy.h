#ifndef SUBSUM104_ROOTS_POLICY_H
#define SUBSUM104_ROOTS_POLICY_H
#include "subsum.h"

/* Each branch is allowed exactly the indicated scheduled work, or stops
   earlier on a proper divisor. The mixed branch keeps one shared row basis. */
static inline Word sss_root_policy(const SssBase *b, unsigned branch,
                                  SssStats *stats, SssRelations *relations)
{
    sss_relations_reset(relations, b, stats);
    if (branch < 3) {
        static const unsigned draws[] = {1, 3, 5};
        return sss_generate(b, 3, draws[branch], stats, sss_relation, relations);
    }
    if (branch == 3 || branch == 4)
        return sss_all_roots(b, branch+1, 1, stats, sss_relation, relations);
    if (branch != 5) abort();
    Word d = sss_generate(b, 0, 8, stats, sss_relation, relations);
    if (!d) d = sss_generate(b, 1, 8, stats, sss_relation, relations);
    if (!d) d = sss_generate(b, 3, 1, stats, sss_relation, relations);
    return d;
}
#endif
