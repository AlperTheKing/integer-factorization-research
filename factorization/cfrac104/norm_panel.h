#ifndef CFRAC_NORM_PANEL_H
#define CFRAC_NORM_PANEL_H
#include "stage.h"

/* Each tuple gives radius, polynomial limit and family. The order-panel family
   labels are documented in order-protocol.md. */
#ifdef CFRAC_ORDER_PANEL
#define CF_POLICY_LIST [FIRST_CFRAC]={256,64,0}, {256,64,1}, {256,64,2}, \
    {256,64,3}, {256,64,4}, {256,64,5}, {256,64,6}
#else
#define CF_POLICY_LIST [FIRST_CFRAC]={64,16,0}, {64,16,1}, {64,16,2}, \
    {256,16,0}, {256,16,2}, {256,64,0}, {256,64,2}
#endif
#define cf_split norm_panel_split
void norm_panel_open(void);
void norm_panel_close(void);
CfWord norm_panel_split(CfWord n, unsigned radius, unsigned polynomials, unsigned family, CfStats *stats);
#endif
