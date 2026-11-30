#include "service.h"
#include "../cm104/cm_internal.h"

static const unsigned baby_index[BABIES]={1,7,11,13};
typedef struct { uint64_t limb[3]; unsigned bits; } Exponent;
static const Exponent stage1_64={{UINT64_C(0x35c8f1736f93d040),UINT64_C(0x3d1f2c0),0},90};
static const Exponent stage1_128={{UINT64_C(0xc4d61d61478b2780),UINT64_C(0xfc5a7c5fa4ff1061),
                                   UINT64_C(0x8b6b72b1e90d10)},184};
enum { SETUP=1, STAGE1, STRIDE, DENOMINATOR, COLLISION };

static Word encoded(Ring *r,int x)
{
    uint64_t limbs[2]={(uint64_t)(x<0 ? -x:x),0};
    to_monty128(&r->m,limbs);
    Word t=unpack(limbs);
    return x<0 ? sub(r,0,t):t;
}

static Point twice(Ring *r,Point p,unsigned A,Word coeff)
{
    Word aa=sqr(r,add(r,p.x,p.z)), bb=sqr(r,sub(r,p.x,p.z)), e=sub(r,aa,bb);
    if(A==11)return (Point){mul(r,aa,bb),mul(r,e,add(r,bb,mul(r,e,coeff)))};
    /* For every odd n, n is its own inverse modulo four. */
    unsigned correction=(unsigned)(0-(uint64_t)e*(uint64_t)r->n)&3u;
    Word quarter=(e+(Word)correction*r->n)>>2;
    Word multiple=add(r,e,e);
    if(A==9) multiple=add(r,multiple,e);
    Word a24e=sub(r,multiple,quarter);  /* 7e/4 or 11e/4 */
    return (Point){mul(r,aa,bb),mul(r,e,add(r,bb,a24e))};
}

static Point xadd(Ring *r,Point p,Point q,Point delta,int affine)
{
    Word da=mul(r,sub(r,q.x,q.z),add(r,p.x,p.z));
    Word cb=mul(r,add(r,q.x,q.z),sub(r,p.x,p.z));
    Word x=sqr(r,add(r,da,cb)), z=sqr(r,sub(r,da,cb));
    return (Point){affine?x:mul(r,delta.z,x),mul(r,delta.x,z)};
}

static Point ladder_bits(Ring *r,Point p,const Exponent *m,unsigned A,Word coeff,int affine)
{
    if(m->bits==1)return p;
    Point a=p,b=twice(r,p,A,coeff);
    for(int bit=(int)m->bits-2;bit>=0;--bit) {
        Point odd=xadd(r,a,b,p,affine);
        if((m->limb[(unsigned)bit>>6]>>(bit&63))&1u) {
            a=odd;b=twice(r,b,A,coeff);
        } else {
            a=twice(r,a,A,coeff);b=odd;
        }
    }
    return a;
}

static Point small_ladder(Ring *r,Point p,unsigned index,unsigned A,Word coeff)
{
    Exponent e={{index,0,0},32u-(unsigned)__builtin_clz(index)};
    return ladder_bits(r,p,&e,A,coeff,0);
}

static Word point_factor(Ring *r,Point p)
{
    /* A single product gcd covers both projective coordinates. Only an
       exceptional product needs the individual gcds, in Z then X order. */
    Word h=gcd_word(r->n,mul(r,p.z,p.x));
    if(h==1)return 0;
    return exceptional_factor(r,p);
}

static Word small_gcd(Word n,uint64_t a)
{
    if(!a)return n;
    uint64_t b=(uint64_t)(n%a);
    while(b){uint64_t t=a%b;a=b;b=t;}
    return a;
}

static int64_t character(unsigned A,Rational x)
{
    int64_t a=x.a,d=x.d;
    return a*d*(a*a+(int64_t)A*a*d+d*d);
}

static uint64_t absolute(int64_t z) {return z<0?(uint64_t)-z:(uint64_t)z;}

static int jacobi(uint64_t a,Word n)
{
    int sign=1;
    while(a) {
        unsigned twos=__builtin_ctzll(a);a>>=twos;
        if((twos&1) && ((n&7)==3 || (n&7)==5))sign=-sign;
        if(a==1)return sign;
        if((a&3)==3 && (n&3)==3)sign=-sign;
        uint64_t rem=(uint64_t)(n%a);n=a;a=rem;
    }
    return n==1 ? sign:0;
}

static TwistResult leg(Ring *r,unsigned bound,unsigned A,Rational x,TwistTrace *trace)
{
    TwistResult result={.legs=1};
    unsigned count;uint64_t check[6];Word coeff=0;
    if(A==11) {
        /* Suyama sigma=11, x=24389/1331, A24=−35721/268279.
           Check denominator, both discriminant factors and f(x) as rationals. */
        uint64_t constants[]={268279,142884,1216000,1331,UINT64_C(12545272353600),2357947691u};
        count=6;for(unsigned i=0;i<count;++i)check[i]=constants[i];
    }else{
        check[0]=A-2;check[1]=A+2;check[2]=x.d;check[3]=absolute(character(A,x));count=4;
    }
    for(unsigned i=0;i<count;++i) {
        Word g=small_gcd(r->n,check[i]);
        if(g>1) {
            if(g<r->n) {result.stage=SETUP;result.d=g;}
            return result;
        }
    }
    if(A==11)coeff=mul(r,encoded(r,-35721),inverse(r,encoded(r,268279)));
    Point p={encoded(r,x.a),encoded(r,(int)x.d)};
    Point q=ladder_bits(r,p,bound==64?&stage1_64:&stage1_128,A,coeff,x.d==1);
    if(trace) {trace->qvalid=1;trace->qx=mul(r,q.x,1);trace->qz=mul(r,q.z,1);}
    Word g=point_factor(r,q);
    if(g) {result.stage=STAGE1;result.d=g;return result;}
    if(!q.x || !q.z)return result;
    Point stride=small_ladder(r,q,30,A,coeff);
    if(trace){trace->svalid=1;trace->sx=mul(r,stride.x,1);trace->sz=mul(r,stride.z,1);}
    g=point_factor(r,stride);
    if(g) {result.stage=STRIDE;result.d=g;return result;}
    Point table[POINTS], strides[LAST_K+1];
    for(unsigned j=0;j<BABIES;++j)table[j]=small_ladder(r,q,baby_index[j],A,coeff);
    strides[1]=stride;
    for(unsigned i=FIRST_K;i<=LAST_K;++i) {
        if(!stride.x || !stride.z)strides[i]=small_ladder(r,q,30*i,A,coeff);
        else if(i&1)strides[i]=xadd(r,strides[i/2],strides[i/2+1],stride,0);
        else strides[i]=twice(r,strides[i/2],A,coeff);
        table[BABIES+i-FIRST_K]=strides[i];
    }
    Word xcoords[POINTS];
    g=normalize(r,table,xcoords,POINTS);
    if(g) {result.stage=DENOMINATOR;result.d=g;return result;}
    for(unsigned start=BABIES;start<POINTS;start+=8) {
        unsigned end=start+8<POINTS?start+8:POINTS;
        int event=0;
        g=compare_block(r,table,xcoords,xcoords,start,end,0,&event);
        if(g) {result.stage=COLLISION;result.d=g;return result;}
    }
    return result;
}

static void require_input(Word n,unsigned B1)
{
    if(n<3 || !(n&1) || n>>104 || (B1!=64 && B1!=128)) abort();
}

TwistResult twist_one(Word n,unsigned B1,unsigned A,Rational x,TwistTrace *trace)
{
    require_input(n,B1);
    if(A!=5 && A!=9 && !(A==11 && x.a==24389 && x.d==1331))abort();
    if(trace)*trace=(TwistTrace){0};
    Ring r;ring_init(&r,n);
    return leg(&r,B1,A,x,trace);
}

TwistResult twist_policy(Word n,unsigned B1,unsigned kind)
{
    require_input(n,B1);
    if(kind>SUYAMA11)abort();
    Ring r;ring_init(&r,n);
    if(kind==SUYAMA11)return leg(&r,B1,11,(Rational){24389,1331},NULL);
    TwistResult ret=leg(&r,B1,5,(Rational){2,1},NULL);
    if(ret.d || kind==SINGLE)return ret;
    unsigned count=(kind==FIX4||kind==PLAIN4)?4:(kind==FIX3||kind==PLAIN3)?3:2;
    unsigned A=kind==DISTINCT?9:5;
    Rational second={kind==DISTINCT?2:3,1};
    if(kind==FIX3 || kind==FIX4 || kind==FIX2 || kind==TABLE2)second=(Rational){-24,5};
    if(kind==TABLE2 && (n&3)==1) {
        if((n&7)==5)second=(Rational){-3,1};
        else if(n%12==5 || n%12==7)second=(Rational){-2,1};
    }
    if(kind==SAME || kind==OPPOSITE) {
        int wanted=kind==SAME?1:-1;
        unsigned x;
        for(x=3;x<=31;++x) {
            uint64_t value=30u*(uint64_t)character(5,(Rational){(int)x,1});
            int symbol=jacobi(value,n);
            if(!symbol) {
                Word g=small_gcd(n,value);
                if(g>1 && g<n){ret.d=g;ret.stage=SETUP;return ret;}
            }
            if(symbol==wanted){second.a=(int)x;break;}
        }
        if(x>31)return ret;
    }
    Rational points[]={second,{kind==FIX3||kind==FIX4?-3:4,1},{kind==FIX4?-2:5,1}};
    for(unsigned j=0;j<count-1;++j) {
        TwistResult trial=leg(&r,B1,A,points[j],NULL);
        ret=trial;ret.legs=j+2;
        ret.second_num=second.a;ret.second_den=second.d;ret.second_A=A;
        if(ret.d)break;
    }
    return ret;
}
