/* External prime certification/output is shared with the unrestricted affine oracle. */
#include "atom_output.inc"
#include "geometry.h"

typedef struct {
    unsigned p, count, root[2];
    int all;
} BasePrime;

static void strip_progression(unsigned start, unsigned step, unsigned length, unsigned p)
{
    for (unsigned j=start;j<length;j+=step) {
        check(residual[j]%p==0,"incorrect homogeneous base root");
        do { residual[j]/=p; } while (residual[j]%p==0);
    }
}

static unsigned band(hm_band bnd, unsigned first, unsigned v, int64_t a, int64_t b, wide c,
                     wide kn, const BasePrime *base, unsigned nbase)
{
    check(bnd.len<=MAXLEN,"band too wide");
    for (unsigned j=0;j<bnd.len;++j) {
        wide u=bnd.lo+(int64_t)j;
        wide y=(wide)a*u+(wide)b*v;
        wide q=((wide)a*u+2*(wide)b*v)*u+c*v*v;
        check(q && (wide)a*q==y*y-kn*v*v,"signed homogeneous identity");
        residual[j]=(uwide)(q<0 ? -q : q);
    }
    for (unsigned m=0;m<nbase;++m) {
        unsigned p=base[m].p, vp=v%p, lo=mod_small(bnd.lo,p);
        if (!vp) {
            if (a%p==0) strip_progression(0,1,bnd.len,p);
            else strip_progression((p-lo)%p,p,bnd.len,p);
        } else if (base[m].all) {
            strip_progression(0,1,bnd.len,p);
        } else {
            for (unsigned r=0;r<base[m].count;++r) {
                unsigned at=((uint64_t)vp*base[m].root[r]+p-lo)%p;
                strip_progression(at,p,bnd.len,p);
            }
        }
    }
    unsigned primitives=0;
    for (unsigned j=0;j<bnd.len;++j) {
        int64_t u=bnd.lo+(int64_t)j;
        if (hm_primitive(u,v)) {
            emit(first+j,u,residual[j]);
            ++primitives;
        }
    }
    return primitives;
}

static void collect(char *line, uwide n)
{
    char *s=line+1;
    unsigned length=strtoul(s,&s,10), disp=strtoul(s,&s,10);
    int64_t a=strtoll(s,&s,10), b=strtoll(s,&s,10);
    unsigned k=strtoul(s,&s,10);
    (void)strtoul(s,&s,10);
    (void)strtoul(s,&s,10);
    check(n && k && k<=65535 && a>0 && length && length<=MAXLEN && disp<=length,
          "invalid public geometry");
    wide kn=(wide)(n*k);
    uint64_t h=hm_isqrt128(kn);
    wide num=(wide)b*b-kn;
    check(num%a==0 && (uwide)h*h<=(uwide)kn && (uwide)(h+1)*(h+1)>(uwide)kn,
          "coefficient or root");
    wide c=num/a;
    BasePrime base[2048];
    unsigned nbase=0;
    for (;;) {
        char *end;
        unsigned p=strtoul(s,&end,10);
        if (s==end) break;
        s=end;
        check(nbase<2048 && p>=2 && p<CACHE,"invalid base");
        certify_word(p);
        BasePrime item={.p=p};
        unsigned ap=mod_small(a,p), bp=mod_small(2*(wide)b,p), cp=mod_small(c,p);
        item.all=!(ap||bp||cp);
        if (!item.all) {
            for (unsigned r=0;r<p;++r) {
                if ((((uint64_t)ap*r+bp)%p*r+cp)%p) continue;
                check(item.count<2,"too many affine roots");
                item.root[item.count++]=r;
            }
        }
        base[nbase++]=item;
    }
    fputs(line,stdout);
    for (unsigned v=1;v<=16;++v) {
        hm_band bands[2];
        unsigned nb=hm_bands(a,b,h,length,disp,v,bands);
        unsigned total=bands[0].len+(nb==2 ? bands[1].len : 0);
        printf("V %u %u %u",v,total,nb);
        for (unsigned j=0;j<nb;++j) printf(" %" PRId64 " %u",bands[j].lo,bands[j].len);
        putchar('\n');
        unsigned offset=0, primitives=0;
        for (unsigned j=0;j<nb;++j) {
            primitives+=band(bands[j],offset,v,a,b,c,kn,base,nbase);
            offset+=bands[j].len;
        }
        printf("C %u %u %u\n",v,total,primitives);
    }
}

int main(void)
{
    char *line=NULL;
    size_t space=0;
    uwide n=0;
    unsigned poly=0;
    while (getline(&line,&space,stdin)>=0) {
        if (line[0]=='I') {
            char hex[32];
            check(!n && sscanf(line+1,"%*u %*u %*u %31s",hex)==1,"bad input header");
            for (char *h=hex;*h;++h) {
                int d=*h>='a' && *h<='f' ? *h-'a'+10 :
                      *h>='0' && *h<='9' ? *h-'0' : -1;
                check(d>=0 && !(n>>100),"invalid 104-bit hex value");
                n=(n<<4)+(unsigned)d;
            }
            poly=0;
            fputs(line,stdout);
        } else if (line[0]=='P') {
            if (++poly<=4) collect(line,n);
        } else if (line[0]=='Z') {
            check(poly>=4,"incomplete public four-polynomial prefix");
            n=0;
            fputs("Z 2\n",stdout);
        } else {
            check(line[0]=='D'||line[0]=='S'||line[0]=='K',"unexpected rank trace record");
        }
    }
    check(!n,"truncated input");
    free(line);
    return ferror(stdin)||fflush(stdout);
}
