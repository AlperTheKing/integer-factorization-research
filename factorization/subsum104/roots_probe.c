/* Balanced two-prime diagnostic; inputs and proper divisor outputs in hex. */
#include "roots_policy.h"
#include <inttypes.h>
#include <stdio.h>
#include <string.h>

int main(void)
{
    char line[32];
    SssRelations *relations = sss_relations_new();
    sss_cache_init();
    puts("n_hex\tbranch\tdivisor_hex\tdraws\tprogressions\tcandidates\tfull\tpartial\tduplicates\tpairs\tdependencies\tcapacity_drops");
    while (fgets(line, sizeof(line), stdin)) {
        size_t k = strspn(line, "0123456789abcdef");
        if (k < 18 || k > 26 || line[k] != '\n' || line[k+1]) abort();
        line[k] = '\0';
        Word n = 0;
        for (size_t i = 0; i < k; ++i)
            n = 16*n + (unsigned)(line[i] <= '9' ? line[i]-'0' : line[i]-'a'+10);
        SssBase base;
        if (sss_cached_base(&base,n)) abort(); /* all selected test inputs have two 36..52-bit factors */
        for (unsigned branch = 0; branch < 6; ++branch) {
            SssStats s = {0};
            Word d = sss_root_policy(&base,branch,&s,relations);
            if (d && (d >= n || d < 2 || n % d || d > UINT64_MAX)) abort();
            printf("%s\t%u\t%" PRIx64, line, branch, (uint64_t)d);
            printf("\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64,
                   s.draws,s.progressions,s.candidates,s.full,s.partial);
            printf("\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\n",
                   s.duplicates,s.pairs,s.dependencies,s.capacity_drops);
        }
    }
    sss_relations_free(relations);
    sss_cache_clear();
    return ferror(stdin) || fflush(stdout) || ferror(stdout);
}
