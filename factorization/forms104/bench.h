#ifndef ASAL_FORMS_BENCH_H
#define ASAL_FORMS_BENCH_H
#include "../batch104/experiment.h"

enum { FORM_CONTROLS=8, FORM_PATHS=9, FORM_METHODS=FORM_CONTROLS+FORM_PATHS };
const char *service_name(unsigned method);
void service_init(void);
void service_clear(void);
void service(Word n, Factors *out, unsigned method);
Word bench_try(Word n, unsigned path);
Word bench_residual(Word n);
#endif
