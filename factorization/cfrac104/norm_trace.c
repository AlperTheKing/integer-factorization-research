/* Emit each accepted signed norm for independent integer-recurrence replay. */
#include "norm_panel.h"
#include <stdio.h>
#include <stdlib.h>
#include <inttypes.h>
#include <gmp.h>
#include "../batch104/experiment.h"

static void hexword(Word x)
{
    uint64_t hi=(uint64_t)(x>>64),lo=(uint64_t)x;
    if (hi) printf("%" PRIx64 "%016" PRIx64,hi,lo);
    else printf("%" PRIx64,lo);
}

void norm_observation(Word n,Word x,__int128 norm,Word rest)
{
    (void)n;
    hexword(x);
    putchar(' ');
    if (norm<0) putchar('-');
    hexword((Word)(norm<0 ? -norm : norm));
    putchar(' ');
    hexword(rest);
    putchar('\n');
}

int main(void)
{
    norm_panel_open();
    mpz_t z;
    mpz_init(z);
    char hex[28];
    unsigned radius,count,family;
    while (scanf("%27s %u %u %u",hex,&radius,&count,&family)==4) {
        if (mpz_set_str(z,hex,16)) abort();
        Word n=word_from_mpz(z);
        printf("I %s %u %u %u\n",hex,radius,count,family);
        CfStats s={0};
        Word d=norm_panel_split(n,radius,count,family,&s);
        printf("E %" PRIu64 " %" PRIu64 " %u %u ",s.smooth,s.partials,s.k[0],s.k[1]);
        hexword(d);
        putchar('\n');
    }
    mpz_clear(z);
    norm_panel_close();
    return ferror(stdin) || ferror(stdout);
}
