#include "shift.h"
enum { POLICY_COUNT = 4 + 2*8 };
#define SHIFT_LABELS(B,H) "minus-one-" #B, "minus-wheel-" #B "-" #H, "minus-grid-" #B "-" #H, "minus-both-" #B "-" #H, \
                         "lucas-one-" #B, "lucas-wheel-" #B "-" #H, "lucas-grid-" #B "-" #H, "lucas-both-" #B "-" #H
static const char *policy_names[POLICY_COUNT]={"classical","stock","FLINT","PARI",SHIFT_LABELS(64,32),SHIFT_LABELS(256,64)};
static void policy_init(void) { }
static Word split_stage(Word n, unsigned method, Observation *o)
{
    unsigned id=method-FIRST_STAGE;
    ShiftStats s;
    Word g=shift_split(n,id<8 ? 64:256,id<8 ? 32:64,id%8,&s);
    if (o) {
        o->hit_a=s.stage;
        o->terms=s.comparisons;
        o->gcds=s.gcds;
        o->saturations=s.saturation;
        o->squares=s.square_hit;
        o->hit_b=s.recovered;
    }
    return g;
}
