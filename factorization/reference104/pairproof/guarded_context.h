/* Each OS thread owns one OpenSSL scratch context for its lifetime. */
#include <pthread.h>
static pthread_key_t guarded_key;
static pthread_once_t guarded_once=PTHREAD_ONCE_INIT;
static void guarded_drop_context(void *context) { BN_CTX_free((BN_CTX*)context); }
static void guarded_setup_key(void) {
    if (pthread_key_create(&guarded_key,guarded_drop_context)) abort();
}
static BN_CTX *guarded_context(void) {
    if (pthread_once(&guarded_once,guarded_setup_key)) abort();
    BN_CTX *ctx=(BN_CTX*)pthread_getspecific(guarded_key);
    if (!ctx) {
        ctx=BN_CTX_new();
        if (!ctx || pthread_setspecific(guarded_key,ctx)) abort();
    }
    return ctx;
}
