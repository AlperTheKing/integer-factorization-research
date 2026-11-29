#ifndef ASAL_WORDFORM_H
#define ASAL_WORDFORM_H

#include <stdint.h>
#include <flint/qfb.h>

/* Canonically reduced, primitive positive definite form, |D| <= 2^112.
   The leading and middle coefficients fit 56 bits; c can take 111 bits. */
typedef struct {
    uint64_t a;
    int64_t b;
    unsigned __int128 c;
} WfForm;

void wordform_import(WfForm *out, const qfb_t f);
void wordform_export(qfb_t out, const WfForm *f);
void wordform_square(WfForm *out, const WfForm *f);
void wordform_compose(WfForm *out, const WfForm *f, const WfForm *g);

#endif
