#include "shift.h"
#include "shift_chirp.h"
enum { POLICY_COUNT=18 };
#define CHIRP_LABELS(B,H) "minus-tree-wheel-" #B "-" #H,"minus-tree-grid-" #B "-" #H, \
                          "minus-chirp-wheel-" #B "-" #H,"minus-chirp-grid-" #B "-" #H
static const char *policy_names[POLICY_COUNT]={"classical","stock","FLINT","PARI",CHIRP_LABELS(256,128),
    CHIRP_LABELS(1024,512),CHIRP_LABELS(1024,2048),"minus-chirp-wheel-1024-8192","minus-chirp-grid-1024-8192"};
static void policy_init(void) { }
static Word split_stage(Word n,unsigned m,Observation *o)
{
    static const unsigned hs[]={128,512,2048,8192};
    unsigned span=hs[(m-4)/4], bound=m<8 ? 256 : 1024;
    unsigned idx=(m-4)%4;
    unsigned mode=(m>=16 || idx>=2 ? 12 : 8) + (idx&1);
    ShiftStats s;
    Word z=shift_split(n,bound,span,mode,&s);
    if (o) {
        o->hit_a=s.stage; o->terms=s.comparisons; o->gcds=s.gcds;
        o->saturations=s.saturation; o->squares=s.square_hit; o->hit_b=s.recovered;
        if (mode>=12) o->pairs=shift_chirp_bytes(span,idx&1);
    }
    return z;
}
