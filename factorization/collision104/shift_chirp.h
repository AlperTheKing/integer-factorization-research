#ifndef ASAL_SHIFT104_CHIRP_H
#define ASAL_SHIFT104_CHIRP_H
#include "shift.h"
#include <stddef.h>
void shift_chirp_base(ShiftWord n,unsigned bound,const uint16_t *primes,unsigned count,
                      ShiftWord *z,ShiftWord *zi);
size_t shift_chirp_bytes(unsigned span,int grid);
ShiftWord shift_chirp_scan(ShiftWord n,ShiftWord z,ShiftWord zi,unsigned span,ShiftWord stride,
                           int grid,ShiftStats *stats,void *user,
                           ShiftWord (*row_replay)(void *,unsigned));
#endif
