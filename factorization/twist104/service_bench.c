#define main discarded_multiplier_benchmark
#include "../lp104/multiplier.c"
#undef main
#include "service.h"
#include "tinyecm_edw.h"
#include <string.h>
#include <sys/resource.h>

enum { DIRECT=4, KINDS=12, NM=DIRECT+2*KINDS };
static const char *const kinds[]={"single","plain","same","opposite","distinct","fixed3","plain3","fixed4","plain4","table2","fixed2","suyama11"};
static Kernel contexts[NM][2];
typedef struct {uint64_t w,c;Answer answer;TwistResult curve;} Result;

static uint64_t rss(void) {
    struct rusage r;if(getrusage(RUSAGE_SELF,&r))abort();
#ifdef __APPLE__
    return r.ru_maxrss;
#else
    return (uint64_t)r.ru_maxrss*1024;
#endif
}

static const char *name(unsigned m,char *buffer) {
    static const char *const direct[]={"stock","classical","edwards1","edwards2"};
    if(m<DIRECT)return direct[m];
    snprintf(buffer,48,"%s-%u",kinds[(m-DIRECT)%KINDS],m<DIRECT+KINDS?64:128);
    return buffer;
}

static Answer checked(Word n,Word d) {
    if(d<2 || d>=n || d>UINT64_MAX || n%d)abort();
    Word b=n/d;
    if(b>UINT64_MAX || !n_is_prime((ulong)d) || !n_is_prime((ulong)b))abort();
    return (Answer){(ulong)(d<b?d:b),(ulong)(d<b?b:d),0};
}

static Result run(unsigned m,mpz_t n,unsigned bits) {
    uint64_t cpu=nanos(CLOCK_THREAD_CPUTIME_ID),wall=nanos(CLOCK_MONOTONIC);
    unsigned classic=m!=0;
    kernels[classic][bits>KMPQS1_MAX_BITS]=contexts[m][bits>KMPQS1_MAX_BITS];
    TwistResult hit={0};
    if(m==2 || m==3) {
        mpz_t d;mpz_init(d);
        for(unsigned i=0;i<m-1;++i) {
            int stage=0;++hit.legs;
            if(tecm_edw_one_curve(n,TECM_EDW_TABLE|i,125,3125,d,&stage)){
                hit.d=word_from_mpz(d);hit.stage=10+stage;break;
            }
        }
        mpz_clear(d);
    }else if(m>=DIRECT) {
        hit=twist_policy(word_from_mpz(n),m<DIRECT+KINDS?64:128,(m-DIRECT)%KINDS);
    }
    Answer a=hit.d?checked(word_from_mpz(n),hit.d):complete(n,bits,classic);
    return (Result){nanos(CLOCK_MONOTONIC)-wall,nanos(CLOCK_THREAD_CPUTIME_ID)-cpu,a,hit};
}

static void hexword(Word x) {
    if(x>>64)printf("%" PRIx64 "%016" PRIx64,(uint64_t)(x>>64),(uint64_t)x);
    else printf("%" PRIx64,(uint64_t)x);
}

static void points(unsigned seed,unsigned id,const char *hex,Word n,ulong p,ulong q,int suyama) {
    for(unsigned b=64;b<=128;b*=2)for(unsigned i=suyama?34:0;i<(suyama?35u:34u);++i) {
        unsigned A=i==33?9:5;
        Rational x={i<30?(int)i+2:i==30?-24:i==31?-3:i==32?-2:2,i==30?5u:1u};
        if(suyama){A=11;x=(Rational){24389,1331};}
        TwistTrace t;TwistResult h=twist_one(n,b,A,x,&t);
        if(h.d && !(h.d==p||h.d==q))abort();
        printf("%u\t%u\t%s\t%lx\t%lx\t%u\t%d\t%u\t%u\t",seed,id,hex,p,q,A,x.a,x.d,b);hexword(h.d);
        printf("\t%u\t%u\t",h.stage,t.qvalid);hexword(t.qx);putchar('\t');hexword(t.qz);
        printf("\t%u\t",t.svalid);hexword(t.sx);putchar('\t');hexword(t.sz);putchar('\n');
    }
}

int main(int argc,char **argv) {
    int suyama=argc==2 && !strcmp(argv[1],"--suyama-points");
    int point_mode=suyama || (argc==2 && !strcmp(argv[1],"--points"));
    int memory=argc==3 && !strcmp(argv[1],"--memory");
    int smoke=argc==2 && !strcmp(argv[1],"--once");
    unsigned choose=memory?strtoul(argv[2],NULL,10):0;
    if((argc!=1 && !point_mode && !memory && !smoke)||choose>=NM)return 2;
#ifdef __APPLE__
    if(mach_timebase_info(&tb)!=KERN_SUCCESS || !tb.denom)abort();
#endif
    flint_set_num_threads(1);uint64_t boot=rss();
    if(!point_mode)for(unsigned m=0;m<NM;++m)if(!memory||m==choose)for(unsigned j=0;j<2;++j) {
        contexts[m][j]=kernels[m!=0][j];contexts[m][j].ctx=contexts[m][j].create();
        if(!contexts[m][j].ctx)abort();
    }
    uint64_t ready=rss();
    if(point_mode)puts("seed\tid\tn_hex\tp_hex\tq_hex\tA\tnum\tden\tB1\thit_hex\tstage\tqvalid\tqx_hex\tqz_hex\tsvalid\tsx_hex\tsz_hex");
    else if(!memory)puts("seed\tid\tbits\tn_hex\tp_hex\tq_hex\tmethod\tlegs\tsecond_A\tsecond_num\tsecond_den\tstage\thit_hex\tflint\twall_ns\tcpu_ns");
    mpz_t n;mpz_init(n);
    if(!point_mode && !memory && !smoke) {
        const char *warm[]={"a7141673992067ce071d","b3237d9c216fea97f37a948025"};
        for(unsigned m=0;m<NM;++m)for(unsigned w=0;w<2;++w){
            mpz_set_str(n,warm[w],16);(void)run(m,n,mpz_sizeinbase(n,2));
        }
    }
    char line[192],hex[28];if(!fgets(line,sizeof(line),stdin))return 2;
    unsigned row=0,miss=0,flint=0;
    while(fgets(line,sizeof(line),stdin)) {
        unsigned seed,id,bits;ulong p,q;
        if(sscanf(line,"%u %u %u %27s %lx %lx",&seed,&id,&bits,hex,&p,&q)!=6 || mpz_set_str(n,hex,16) ||
           bits!=mpz_sizeinbase(n,2) || bits<72 || bits>104 || p>=q || !n_is_prime(p) || !n_is_prime(q) || (Word)p*q!=word_from_mpz(n))abort();
        if(point_mode){points(seed,id,hex,word_from_mpz(n),p,q,suyama);++row;continue;}
        uint64_t wall[NM][NM],cpu[NM][NM];
        Result info[NM];
        unsigned reps=(memory||smoke)?1:NM;
        for(unsigned rep=0;rep<reps;++rep)for(unsigned slot=0;slot<(memory?1:NM);++slot) {
            /* Even-order Williams design; each ordered predecessor occurs once. */
            unsigned move=(slot&1)?(slot+1)/2:(NM-slot/2)%NM;
            unsigned m=memory?choose:(row+rep+move)%NM;
            Result r=run(m,n,bits);
            if(r.answer.p!=p || r.answer.q!=q)abort();
            if(rep==0)info[m]=r;
            else if(r.answer.fallback!=info[m].answer.fallback || r.curve.d!=info[m].curve.d ||
                    r.curve.stage!=info[m].curve.stage || r.curve.legs!=info[m].curve.legs ||
                    r.curve.second_num!=info[m].curve.second_num || r.curve.second_den!=info[m].curve.second_den)abort();
            wall[m][rep]=r.w;cpu[m][rep]=r.c;
            if(memory){miss+=!r.curve.d;flint+=r.answer.fallback;}
        }
        if(!memory)for(unsigned m=0;m<NM;++m) {
            char label[48];Result r=info[m];
            printf("%u\t%u\t%u\t%s\t%lx\t%lx\t%s\t%u\t%u\t%d\t%u\t%u\t",seed,id,bits,hex,p,q,name(m,label),
                   r.curve.legs,r.curve.second_A,r.curve.second_num,r.curve.second_den,r.curve.stage);
            hexword(r.curve.d);printf("\t%u",r.answer.fallback);
            for(unsigned clk=0;clk<2;++clk){putchar('\t');for(unsigned r=0;r<reps;++r)
                printf("%s%" PRIu64,r?",":"",clk?cpu[m][r]:wall[m][r]);}
            putchar('\n');
        }
        ++row;
    }
    if(memory){char label[48];printf("%s\t%u\t%u\t%u\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\n",name(choose,label),row,miss,flint,boot,ready,rss());}
    if(!point_mode)for(unsigned m=0;m<NM;++m)if(!memory||m==choose)for(unsigned v=0;v<2;++v)
        contexts[m][v].destroy(contexts[m][v].ctx);
    mpz_clear(n);return !row||ferror(stdin)||fflush(stdout);
}
