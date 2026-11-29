/* Export the native choice of sign of each generating form for an independent
   PARI witness replay. Input and output are local synthetic case identifiers. */
#include "stage.h"
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>

int main(void)
{
    char hex[28];
    unsigned k;
    qfb_t f;
    fmpz_t d;
    qfb_init(f);
    fmpz_init(d);
    while (scanf("%27s %u",hex,&k)==2) {
        FsWord n=0;
        for (unsigned i=0;hex[i];++i) {
            int x=hex[i]>='0' && hex[i]<='9' ? hex[i]-'0' :
                hex[i]>='a' && hex[i]<='f' ? hex[i]-'a'+10 : -1;
            if (x<0 || n>>100) return 2;
            n=n*16+(unsigned)x;
        }
        printf("%s %u",hex,k);
        for (unsigned j=0; j<4; ++j) {
            unsigned p;
            if (fs_generator(n,k,j,d,f,&p) || !p || fmpz_get_ui(f->a)!=p) return 2;
            printf(" %u %ld",p,(long)fmpz_get_si(f->b));
        }
        putchar('\n');
    }
    qfb_clear(f);
    fmpz_clear(d);
    return ferror(stdin) || fflush(stdout);
}
