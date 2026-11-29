#include "shift.h"
enum { POLICY_COUNT=18 };
#define FAST_LABELS(B,H) "minus-tree-wheel-" #B "-" #H, "minus-tree-grid-" #B "-" #H, \
                         "lucas-tree-wheel-" #B "-" #H, "lucas-tree-grid-" #B "-" #H
static const char *policy_names[POLICY_COUNT]={"classical","stock","FLINT","PARI","minus-one-1024","lucas-one-1024",
    FAST_LABELS(256,128),FAST_LABELS(1024,512),FAST_LABELS(1024,2048)};
static void policy_init(void) { }
static Word split_stage(Word n, unsigned m, Observation *o)
{
    static const unsigned spans[]={128,512,2048};
    ShiftStats s;
    unsigned b=m==4 || m==5 || m>=10 ? 1024 : 256;
    unsigned span=m<6 ? 1 : spans[(m-6)/4];
    unsigned mode=m<6 ? 4*(m-4) : 8+(m-6)%4;
    Word d=shift_split(n,b,span,mode,&s);
    if (o) {
        o->hit_a=s.stage; o->terms=s.comparisons; o->gcds=s.gcds;
        o->saturations=s.saturation; o->squares=s.square_hit; o->hit_b=s.recovered;
    }
    return d;
}
