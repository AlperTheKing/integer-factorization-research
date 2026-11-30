#ifndef TWIST104_SERVICE_H
#define TWIST104_SERVICE_H
#include "../batch104/experiment.h"
typedef struct { int a; unsigned d; } Rational;
typedef struct { Word d; unsigned stage,legs; int second_num; unsigned second_den,second_A; } TwistResult;
typedef struct { Word qx,qz,sx,sz; unsigned qvalid,svalid; } TwistTrace;
enum { SINGLE, UNCONDITIONED, SAME, OPPOSITE, DISTINCT, FIX3, PLAIN3, FIX4, PLAIN4, TABLE2, FIX2, SUYAMA11 };
TwistResult twist_policy(Word n,unsigned B1,unsigned kind);
TwistResult twist_one(Word n,unsigned B1,unsigned A,Rational x,TwistTrace *trace);
#endif
