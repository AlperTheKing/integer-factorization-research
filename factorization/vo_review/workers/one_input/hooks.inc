#include <stddef.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include "panel.inc"
typedef struct {
    uint64_t lo,hi;
    uint32_t lp1,lp2,poly,pos,neg,offset,len;
} packet_row;
_Static_assert(sizeof(packet_row)==48, "row ABI");
extern int family_cancelled(void *);
extern void family_emit(void *,const packet_row *,const uint32_t *);
extern int family_finish(void *,int);
extern int family_receive(void *,int,const packet_row **,const uint32_t **);

static _Thread_local int fixture_id = -1, family_role, current_family;
static _Thread_local uint32_t current_sibling;
static _Thread_local void *exchange;
#ifdef FIXTURE_AUDIT
static _Thread_local FILE *ledger;
static _Thread_local unsigned work_polys,work_families;
static void trace_base(vo_ctx208_t *ctx,int k) {
    if (family_role==2) return;
    char path[1024];
    const char *dir=getenv("VO_CHECK_DIR");
    if (!dir || snprintf(path,sizeof(path),"%s/%02d-%s-base.tsv",dir,fixture_id,
                         family_role ? "coop":"serial") >= (int)sizeof(path)) abort();
    FILE *out=fopen(path,"w"); if (!out) abort();
    fprintf(out,"idx\tp\tk\n");
    for(int i=0;i<ctx->fb_size;i++) fprintf(out,"%d\t%u\t%d\n",i,ctx->fb_p[i],k);
    fclose(out);
}
static void trace_row(u128 X, uint32_t p1,uint32_t p2,uint32_t sign,
                      const uint32_t *fac,int len,uint32_t pos) {
    char buf[48]; char *p=buf+sizeof(buf); *--p='\0';
    do { *--p=(char)('0'+X%10); X/=10; } while(X);
    fprintf(ledger,"%d\t%u\t%u\t%s\t%u\t%u\t%u\t",current_family,current_sibling,pos,p,sign,p1,p2);
    for(int i=0;i<len;i++) fprintf(ledger,"%s%u^%u",i?",":"",fac[i]>>8,fac[i]&255);
    if (!len) fputc('-',ledger);
    fputc('\n',ledger);
}
#endif
