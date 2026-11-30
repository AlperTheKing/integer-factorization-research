#define _POSIX_C_SOURCE 200809L
#include "mapped_prime_table.h"
#include <fcntl.h>
#include <flint/fmpz.h>
#include <flint/fmpz_factor.h>
#include <flint/ulong_extras.h>
#include <limits.h>
#include <pthread.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>

static mpz_t prefixes[LEVELS], whole;
static unsigned count;
static int whole_ready;
static size_t active_limb_bytes[2], mapped_bytes[2];
static pthread_once_t sieve_once=PTHREAD_ONCE_INIT, whole_once=PTHREAD_ONCE_INIT;

static int header_valid(const struct disk_header *h, size_t file_bytes)
{
    if (memcmp(h->magic,table_magic,8) || h->version!=1 ||
        h->endian!=UINT64_C(0x0102030405060708) || h->limb_bits!=GMP_NUMB_BITS ||
        h->limb_bytes!=sizeof(mp_limb_t) || h->count!=LEVELS || h->bytes!=file_bytes)
        return 0;
    size_t offset=sizeof(*h);
    for (unsigned i=0; i<LEVELS; ++i) {
        const struct disk_entry *e=&h->entries[i];
        if (e->limit!=level_limit(i) || e->offset!=offset || !e->limbs ||
            e->limbs>INT_MAX || e->limbs>(file_bytes-offset)/sizeof(mp_limb_t)) return 0;
        offset+=(size_t)e->limbs*sizeof(mp_limb_t);
    }
    return offset==file_bytes;
}

static void map_products(unsigned mode)
{
    const char *path=getenv("SEQUENCE_PRIMORIAL_FILE");
    if (!path || !*path) path=MAPPED_PRIME_FILE;
    int fd=open(path,O_RDONLY);
    if (fd<0) return;
    struct stat st;
    struct disk_header h;
    if (fstat(fd,&st) || !S_ISREG(st.st_mode) || st.st_size<(off_t)sizeof(h) ||
        (uintmax_t)st.st_size>SIZE_MAX ||
        pread(fd,&h,sizeof(h),0)!=(ssize_t)sizeof(h) || !header_valid(&h,(size_t)st.st_size)) {
        close(fd);
        return;
    }
    unsigned first=mode==0 ? 0 : LEVELS-1;
    long page=sysconf(_SC_PAGESIZE);
    if (page<=0) { close(fd); return; }
    size_t from=(size_t)h.entries[first].offset;
    size_t start=from-from%(size_t)page;
    size_t length=(size_t)st.st_size-start;
    unsigned char *mapping=mmap(NULL,length,PROT_READ,MAP_PRIVATE,fd,(off_t)start);
    close(fd);
    if (mapping==MAP_FAILED) return;
    for (unsigned i=first; i<LEVELS; ++i) {
        const struct disk_entry *e=&h.entries[i];
        const mp_limb_t *limbs=(const mp_limb_t *)(mapping+((size_t)e->offset-start));
        if ((limbs[0]&3)!=2 || !limbs[e->limbs-1]) {
            munmap(mapping,length);
            return;
        }
    }
    for (unsigned i=first; i<LEVELS; ++i) {
        const struct disk_entry *e=&h.entries[i];
        const mp_limb_t *limbs=(const mp_limb_t *)(mapping+((size_t)e->offset-start));
        mpz_roinit_n(mode==0 ? prefixes[i] : whole,limbs,(mp_size_t)e->limbs);
        active_limb_bytes[mode]+=(size_t)e->limbs*sizeof(mp_limb_t);
    }
    mapped_bytes[mode]=length;
    if (mode==0) count=LEVELS; else whole_ready=1;
    /* GMP objects borrow these read-only pages for the lifetime of this process. */
}

static void initialize_primorials(void) { map_products(0); }
static void initialize_whole(void) { map_products(1); }

/* Unmodified smallest_prime and bounded_prime routines from the pinned resident control. */
#include "mapped_prime_search.inc"

int pp_hidden_init_mode(unsigned mode)
{
    if (mode==0) return pthread_once(&sieve_once,initialize_primorials)==0 && count==LEVELS ? 1 : -1;
    if (mode==1) return pthread_once(&whole_once,initialize_whole)==0 && whole_ready ? 1 : -1;
    return -1;
}

size_t pp_mapped_bytes(unsigned mode) { return mode<2 ? mapped_bytes[mode]:0; }
size_t pp_mapped_limbs_bytes(unsigned mode) { return mode<2 ? active_limb_bytes[mode]:0; }

int pp_hidden(mpz_ptr out, mpz_srcptr n, unsigned mode)
{
    if (!out || !n || mode>1) return -1;
    if (mpz_cmp_ui(n,3)<=0) return 0;
    if (pp_hidden_init_mode(mode)!=1) return -1;
    if (mode==0) {
        if (mpz_even_p(n)) { mpz_set_ui(out,2); return 1; }
        return bounded_prime(out,n);
    }
    mpz_t g;
    mpz_init(g);
    mpz_gcd(g,n,whole);
    int found=mpz_cmp_ui(g,1)>0 && mpz_cmp(g,n)<0;
    if (found) mpz_set(out,g);
    mpz_clear(g);
    return found;
}
