// macOS check library used only in the untimed worker smoke run. Report the
// DSO of the entry function for each helper actually created by a solver.
#include <dlfcn.h>
#include <pthread.h>
#include <stdio.h>
#include <string.h>
static int observed_create(pthread_t* t,const pthread_attr_t* a,void*(*fn)(void*),void* arg) {
    Dl_info info;
    int rc=pthread_create(t,a,fn,arg);
    if (!rc && dladdr((const void*)fn,&info) && info.dli_fname) {
        const char *base=strrchr(info.dli_fname,'/');
        fprintf(stderr,"MAIN_CREATE\t%s\n",base ? base+1 : info.dli_fname);
    }
    return rc;
}
__attribute__((used,section("__DATA,__interpose")))
static const struct { const void* replacement; const void* target; } hook={
    (const void*)observed_create,(const void*)pthread_create
};
