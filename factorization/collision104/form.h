#ifndef ASAL_COLLISION104_FORM_H
#define ASAL_COLLISION104_FORM_H
#include <stddef.h>
#include <stdint.h>
typedef __uint128_t FormWord;
size_t form_init(void);
FormWord form_split(FormWord n,unsigned terms,uint64_t *tested);
#endif
