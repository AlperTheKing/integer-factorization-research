/* macOS setup-only heap probe. Run each family in a fresh process. */
#include <malloc/malloc.h>
#include <stdio.h>
#include <string.h>

void tree_init(void), tree_clear(void);
void limb_init(void), limb_clear(void);
void support_init(void), support_clear(void);
void multimod_init(void), multimod_clear(void);

static size_t heap_in_use(void)
{
    malloc_statistics_t current;
    malloc_zone_statistics(NULL, &current);
    return current.size_in_use;
}

int main(int argc, char **argv)
{
    struct family { const char *name; void (*init)(void), (*clear)(void); };
    const struct family families[] = {
        {"tree", tree_init, tree_clear}, {"limb", limb_init, limb_clear},
        {"support", support_init, support_clear}, {"multimod", multimod_init, multimod_clear}
    };
    if (argc != 2) return 1;
    for (size_t i = 0; i < sizeof(families) / sizeof(*families); ++i) {
        if (strcmp(argv[1], families[i].name)) continue;
        /* Initialize library bindings and the statistics interface before measuring. */
        families[i].init();
        families[i].clear();
        (void)heap_in_use();
        size_t before = heap_in_use();
        families[i].init();
        size_t after = heap_in_use();
        families[i].clear();
        printf("%s\t%lld\n", families[i].name, (long long)after - (long long)before);
        return 0;
    }
    return 1;
}
