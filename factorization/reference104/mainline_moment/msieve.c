/* Resident Msieve 1.53 reference for generated small semiprimes. */
#include <dirent.h>
#include <gmp.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include "msieve.h"

static int clean_scratch(const char *path) {
    DIR *dir=opendir(path);
    if (!dir) return 0;
    struct dirent *entry;
    int ok=1;
    while ((entry=readdir(dir)) != NULL) {
        if (!strcmp(entry->d_name,".") || !strcmp(entry->d_name,"..")) continue;
        if (unlinkat(dirfd(dir),entry->d_name,0)) ok=0;
    }
    if (closedir(dir)) ok=0;
    return rmdir(path)==0 && ok;
}

int parallel_factor(mpz_srcptr n, mpz_ptr p, mpz_ptr q, unsigned cap) {
    if (mpz_cmp_ui(n,2)<=0 || mpz_sizeinbase(n,2)>192 || cap<1 || cap>2) return 0;
    const char *tmp=getenv("TMPDIR");
    if (!tmp || !tmp[0]) tmp="/tmp";
    char dir[PATH_MAX],save[PATH_MAX],logfile[PATH_MAX],fb[PATH_MAX],number[80];
    if (snprintf(dir,sizeof(dir),"%s/msieve153.XXXXXX",tmp)>=(int)sizeof(dir) ||
        !mkdtemp(dir)) return 0;
    int ok=0;
    if (snprintf(save,sizeof(save),"%s/relations",dir)>=(int)sizeof(save) ||
        snprintf(logfile,sizeof(logfile),"%s/log",dir)>=(int)sizeof(logfile) ||
        snprintf(fb,sizeof(fb),"%s/fb",dir)>=(int)sizeof(fb)) goto done;
    mpz_get_str(number,10,n);
    uint32 l1,l2;
    get_cache_sizes(&l1,&l2);
    /* Fixed repeatable seeds depend only on the mathematical input. */
    uint32 seed1=1+(uint32)mpz_fdiv_ui(n,4294967291UL);
    uint32 seed2=1+(uint32)mpz_fdiv_ui(n,4294967279UL);
    msieve_obj *job=msieve_obj_new(number,0,save,logfile,fb,seed1,seed2,0,
                                   get_cpu_type(),l1,l2,cap,0,NULL);
    if (!job) goto done;
    msieve_run(job);
    msieve_factor *first=job->factors;
    if ((job->flags & MSIEVE_FLAG_FACTORIZATION_DONE) && first && first->next &&
        !first->next->next && first->factor_type!=MSIEVE_COMPOSITE &&
        first->next->factor_type!=MSIEVE_COMPOSITE) {
        ok=!mpz_set_str(p,first->number,10) && !mpz_set_str(q,first->next->number,10);
    }
    msieve_obj_free(job);
done:
    return clean_scratch(dir) && ok;
}
