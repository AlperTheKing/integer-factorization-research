/* Diagnostic-only sampler. Its own thread is excluded from the observed peak. */
#include <libproc.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdio.h>
#include <sys/proc_info.h>
#include <unistd.h>

static atomic_int done;
static pthread_t tid;
static int peak, samples;

static void *sample(void *unused)
{
    (void)unused;
    do {
        struct proc_taskinfo info = {0};
        int bytes = proc_pidinfo(getpid(), PROC_PIDTASKINFO, 0, &info, sizeof(info));
        if (bytes == sizeof(info)) {
            int threads = info.pti_threadnum - 1;
            if (threads > peak) peak = threads;
            samples++;
        }
        usleep(500);
    } while (!atomic_load(&done));
    return NULL;
}

__attribute__((constructor)) static void begin(void)
{
    pthread_create(&tid, NULL, sample, NULL);
}

__attribute__((destructor)) static void end(void)
{
    atomic_store(&done, 1);
    pthread_join(tid, NULL);
    fprintf(stderr, "yafu audit peak=%d samples=%d\n", peak, samples);
}
