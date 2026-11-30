/* macOS-only untimed control: which tuning table did the actual service open? */
#include <fcntl.h>
#include <limits.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

static FILE *observed_fdopen(int fd, const char *mode)
{
    char path[PATH_MAX];
    if (fcntl(fd, F_GETPATH, path) == 0) {
        const char *last = strrchr(path, '/');
        if (last && strcmp(last, "/siqs.tuning") == 0) {
            fprintf(stderr, "SIQS_TABLE %s\n", path);
        }
    }
    return fdopen(fd, mode);
}

__attribute__((used, section("__DATA,__interpose")))
static const struct { void *replacement, *original; } hook = {
    (void *)observed_fdopen, (void *)fdopen
};
