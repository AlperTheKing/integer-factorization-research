#ifdef __APPLE__
#define _DARWIN_C_SOURCE 1
#endif
#define _POSIX_C_SOURCE 200809L
#include "mapped_prime_table.h"
#include <inttypes.h>
#include <stdio.h>
#include <sys/resource.h>
#include <unistd.h>

int main(int argc, char **argv)
{
    if (argc!=2) return 2;
    FILE *fp = fopen(argv[1], "wb");
    if (!fp) return 2;
    struct disk_header header={0};
    memcpy(header.magic, table_magic, sizeof(table_magic));
    header.version=1; header.endian=UINT64_C(0x0102030405060708);
    header.limb_bits=GMP_NUMB_BITS; header.limb_bytes=sizeof(mp_limb_t);
    header.count=LEVELS; header.bytes=sizeof(header);
    if (fwrite(&header,sizeof(header),1,fp)!=1) return 2;
    mpz_t product;
    mpz_init(product);
    for (unsigned i=0; i<LEVELS; ++i) {
        struct disk_entry *entry=header.entries+i;
        entry->limit=level_limit(i);
        mpz_primorial_ui(product,(unsigned long)entry->limit);
        entry->limbs=mpz_size(product);
        entry->offset=header.bytes;
        if (!entry->limbs || fwrite(mpz_limbs_read(product),sizeof(mp_limb_t),entry->limbs,fp)!=entry->limbs)
            return 2;
        header.bytes+=entry->limbs*sizeof(mp_limb_t);
    }
    mpz_clear(product);
    if (fseek(fp,0,SEEK_SET) || fwrite(&header,sizeof(header),1,fp)!=1 ||
        fflush(fp) || fsync(fileno(fp)) || fclose(fp)) return 2;
    struct rusage stats;
    if (getrusage(RUSAGE_SELF,&stats)) return 2;
    uint64_t rss=(uint64_t)stats.ru_maxrss;
#ifndef __APPLE__
    rss*=1024;
#endif
    printf("%" PRIu64 "\t%" PRIu64 "\t%.6f\t%.6f\n",header.bytes,rss,
           (double)stats.ru_utime.tv_sec+1e-6*stats.ru_utime.tv_usec,
           (double)stats.ru_stime.tv_sec+1e-6*stats.ru_stime.tv_usec);
    return 0;
}
