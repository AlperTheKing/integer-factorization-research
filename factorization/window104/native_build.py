"""Build private scalar MPQS copies that sieve and decompose actual subintervals."""
import argparse
import os
import re
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path[:0]=[str(HERE.parent/'lp104'),str(HERE.parent/'cm104')]
from multiplier_build import instrument as classical_scoring, header
from kmpqs_profile import PIN, replace_once


def replay_sources(v,prefix,macro):
    coeffs=(['A','B','C','twoB'] if v==1 else
            ['A_64','B_64','C_64','twoB_64','A_dbl','B_dbl','C_dbl','twoB_dbl'])
    arrays={'FB_start':('2*'+macro+'_MAX_FBSIZE','2*qs->nFB'),
            'FBk_start':('3','qs->nFBk'),
            'Adiv_start1':(macro+'_MAX_ADIV_ALL','qs->nAdiv_total'),
            'Adiv_start2':(macro+'_MAX_ADIV_ALL','qs->nAdiv_total'),
            'Adiv_active':(macro+'_MAX_ADIV_ALL','qs->nAdiv_total'),
            'sinit_tab':('8*'+macro+'_SI_NVALUES','8*'+macro+'_SI_NVALUES')}
    decl=['unsigned ordinal;']
    for c in coeffs:
        kind='long long' if v==1 else ('double' if c.endswith('_dbl') else 'uint64_t')
        decl.append(f'{kind} {c};')
    for k,(cap,_) in arrays.items():
        kind='uint8_t' if k=='Adiv_active' else 'uint16_t'
        decl.append(f'{kind} {k}[{cap}];')
    record='typedef struct {\n  '+'\n  '.join(decl)+'''
#ifdef WIN_AUDIT
  uint64_t full_hash;
  uint8_t coverage[384];
#endif
} '''+prefix+'_window_record;\n'
    body=(HERE/'native_replay.inc').read_text()
    for marker,dst,src in [('SAVE_FIELDS','r','qs'),('RESTORE_FIELDS','qs','r')]:
        statements=[f'{dst}->{c}={src}->{c};' for c in coeffs]
        statements.extend(f'memcpy({dst}->{k},{src}->{k},({length})*sizeof(*{src}->{k}));'
                          for k,(_,length) in arrays.items())
        body=body.replace(marker,'\n    '.join(statements))
    return record,body


def instrument(source,v,replay=False):
    prefix='mpqs' if v==1 else 'mpqs3'
    macro=prefix.upper()
    def expand(s):
        values={'WIN_AINT':'qs->A' if v==1 else '(int64_t)qs->A_64',
                'WIN_BINT':'qs->B' if v==1 else '(int64_t)qs->B_64',
                'WIN_A':'((double)qs->A)' if v==1 else 'qs->A_dbl',
                'WIN_B':'((double)qs->B)' if v==1 else 'qs->B_dbl'}
        return re.sub(r'\b(WIN_AINT|WIN_BINT|WIN_A|WIN_B)\b',lambda m:values[m[0]],
                      s.replace('PREFIX',prefix).replace('MACRO',macro))
    source=classical_scoring(source,v)
    fields="""
  uint16_t window_fb[2*MACRO_MAX_FBSIZE+KMPQS_VPAD], window_k[3];
  uint16_t window_a1[MACRO_MAX_ADIV_ALL], window_a2[MACRO_MAX_ADIV_ALL];
  uint16_t window_tiers[8*MACRO_SI_NVALUES+2];
  uint32_t window_length;
  int window_disp;
#ifdef WIN_AUDIT
  uint8_t window_reference[WIN_MAXLEN];
#endif
"""
    fields=expand(fields).replace('WIN_MAXLEN','MPQS_SIEVELENMAX' if v==1 else '3*MPQS3_SIEVELEN')
    if replay:
        record,replay_body=replay_sources(v,prefix,macro)
        marker='/* all per-factorization state; one context per thread */'
        source=replace_once(source,marker,record+'\n'+marker)
        fields=fields.replace('#ifdef WIN_AUDIT',prefix+'_window_record window_records[16];\n#ifdef WIN_AUDIT')
    source=replace_once(source,'} '+prefix+'_ctx_t;',fields+'} '+prefix+'_ctx_t;')
    def clone(begin,end):
        p=source.index(expand(begin))
        q=source.index(expand(end),p)
        return source[p:q].rstrip()
    sieve=clone('static void PREFIX_sieve(','static uint16_t PREFIX_evaluate(')
    evaluate=clone('static uint16_t PREFIX_evaluate(','static inline uint16_t PREFIX_hash_lp(')
    decomp=clone('static void PREFIX_decompose(','static int PREFIX_matrix_init(')
    code=(sieve+'\n'+evaluate+'\n'+decomp+'\n')
    for name in ('sieve','evaluate','decompose'):
        code=replace_once(code,prefix+'_'+name+'(',prefix+'_window_'+name+'(')
    for orig,new in {'FB_start':'window_fb','FBk_start':'window_k','Adiv_start1':'window_a1','Adiv_start2':'window_a2',
                     'sinit_tab':'window_tiers','disp':'window_disp','sievelen':'window_length'}.items():
        code=code.replace('qs->'+orig,'qs->'+new)
    if v==1:
        # For p>L/2 the original small-kernel loop would form sv + L - 2*p.
        # Enumerate the at-most-two hits with integer indices inside the window.
        marker='    p=*fb; fb+=2; sv=qs->sievearray; svend=sv+qs->window_length-2*p;'
        alternate="""
    p=*fb;
    if (2u*p>qs->window_length) {
      for (unsigned side=0;side<2;++side)
        for (unsigned ix=fbs[side];ix<qs->window_length;ix+=p) {
          unsigned which=qs->sievearray[ix];
          if (which) {
            nr=rels[which][4];
            rels[which][5+nr]=qs->nFBk_1+i;
            ++rels[which][4];
          }
        }
      fb+=2; fbs+=2; continue;
    }
"""
        code=replace_once(code,marker,alternate+marker)
    audit=expand((HERE/'native_audit.inc').read_text())
    roots=('unsigned wz[2]={(unsigned)(uint64_t)axb,(unsigned)((uint64_t)axb>>32)};'
           if v==1 else 'const unsigned *wz=axb;')
    marker='    if (ulqx==1) {\n#ifdef '+macro+'_STAT'
    validation=f"""
#ifdef WIN_AUDIT
    if (ulqx==1 || (ulqx>qs->pmax && ulqx<1048576)) {{
      {roots}
      {prefix}_window_check_relation(qs,rels[i]+{4 if v==1 else 6},ulqx,rels[i][0],wz,{2 if v==1 else 3});
    }}
#endif
"""
    code=replace_once(code,marker,validation+marker)
    marker=expand('static int PREFIX_factor0(')
    steps=expand((HERE/'native_steps.inc').read_text())
    if replay:
        steps=replace_once(steps,'unsigned ordinal,double sqrt_kn)','unsigned ordinal,double sqrt_kn,unsigned complement)')
        start=steps.index('    WinInterval windows[2];')
        end=steps.index('#ifdef WIN_AUDIT',start)
        chooser=steps[start:end].replace('windows[2]','windows[3]').replace('unsigned count=','unsigned count;\n    if (win_mode>=4) count='+prefix+'_replay_intervals(qs,ordinal,sqrt_kn,complement,windows);\n    else count=')
        schedule=expand((HERE/'native_schedule.inc').read_text()).replace('CHECK_SCHEDULE',f'check_kmpqs{v}_schedule')
        steps=schedule+expand(replay_body)+steps[:start]+chooser+steps[end:]
        check="""
    if (win_mode>=4) {
        PREFIX_window_record *r=&qs->window_records[(ordinal-1)%win_divisor];
        unsigned blocks=qs->sievelen/64;
        if (blocks>8*sizeof(r->coverage) || r->ordinal!=ordinal) abort();
        uint64_t h=UINT64_C(14695981039346656037);
        for (unsigned pos=0;pos<qs->sievelen;++pos)
            h=(h^qs->window_reference[pos])*UINT64_C(1099511628211);
        if (!complement) {
            r->full_hash=h;
            memset(r->coverage,0,(blocks+7)/8);
        } else if (h!=r->full_hash) abort();
        for (unsigned i=0;i<count;++i) {
            unsigned start=windows[i].start,end=start+windows[i].length;
            if ((start&63) || (end&63) || end>qs->sievelen) abort();
            for (unsigned block=start/64;block<end/64;++block) {
                unsigned mask=1u<<(block&7);
                if (r->coverage[block>>3]&mask) abort();
                r->coverage[block>>3]|=mask;
            }
        }
        if (complement) {
            for (unsigned block=0;block<blocks;++block)
                if (!(r->coverage[block>>3]&(1u<<(block&7)))) abort();
            ++win_checked_complements;
        }
    }
"""
        copy_marker='    memcpy(qs->window_reference,qs->sievearray,qs->sievelen);'
        steps=replace_once(steps,copy_marker,copy_marker+expand(check))
    source=replace_once(source,marker,'#ifdef WIN_AUDIT\n'+audit+'#endif\n'+code+steps+'\n'+marker)
    marker=expand('  while (1) {\n    if (!PREFIX_next_pol(qs))')
    init="""
#ifndef WIN_SILENT
  ++win_stats.attempts;
#endif
  unsigned ordinal=0;
  double sqrt_kn=win_mode>=2 ? sqrt(qs->kN_dbl) : 0.;
"""
    source=replace_once(source,marker,init+marker)
    if replay:
        marker=expand('  while (1) {\n    if (!PREFIX_next_pol(qs))')
        source=replace_once(source,marker,expand('''  WindowBatch batch={0};
  if (win_mode>=4 && (win_mode>5 || (win_divisor!=1 && win_divisor!=4 && win_divisor!=16))) abort();
  while (1) {
    unsigned active=0;
    unsigned phase=win_mode>=4 ? PREFIX_window_next(qs,&batch,&ordinal,&active) : PREFIX_next_pol(qs);
    if (!phase)'''))
    marker=expand('    PREFIX_sieve(qs);\n#ifdef MACRO_STAT')
    block="""
    ++ordinal;
#ifndef WIN_SILENT
    ++win_stats.polys; win_stats.full_positions+=qs->sievelen;
#endif
    if (win_mode) {
      ev=PREFIX_window_collect(qs,ordinal,sqrt_kn);
    } else {
    PREFIX_sieve(qs);
#ifdef MACRO_STAT"""
    if replay:
        block=block.replace('++ordinal;','if (win_mode<4) active=++ordinal;')
        block=block.replace('++win_stats.polys; win_stats.full_positions+=qs->sievelen;',
                            'if (phase==1) { ++win_stats.polys; win_stats.full_positions+=qs->sievelen; }')
        block=block.replace('qs,ordinal,sqrt_kn);','qs,active,sqrt_kn,phase==2);')
        marker_phase='if (win_mode<4) active=++ordinal;'
        block=block.replace(marker_phase,marker_phase+'''
#ifdef WIN_AUDIT
    if (win_mode>=4 && phase==1) {
      ++PREFIX_track_count[retry];
      PREFIX_track_hash[retry]=PREFIX_trajectory(qs,PREFIX_track_hash[retry]);
    }
#endif''')
        run=expand('  err=PREFIX_factor0(qs, N,max_bits,factors,0);')
        source=replace_once(source,run,expand('''#ifdef WIN_AUDIT
  memset(PREFIX_track_count,0,sizeof(PREFIX_track_count));
  memset(PREFIX_track_hash,0,sizeof(PREFIX_track_hash));
#endif
''')+run)
    source=replace_once(source,marker,expand(block))
    marker=expand('    ev=PREFIX_evaluate(qs);\n#ifdef MACRO_STAT')
    source=replace_once(source,marker,expand("""    ev=PREFIX_evaluate(qs);
#ifndef WIN_SILENT
    win_stats.positions+=qs->sievelen; win_stats.survivors+=ev;
#endif
    }
#ifdef MACRO_STAT"""))
    marker=expand('      PREFIX_decompose(qs);')
    source=replace_once(source,marker,'      if (!win_mode) '+marker.strip())
    sizes=f"""
#ifdef WIN_AUDIT
void check_kmpqs{v}_sizes(size_t result[3])
{{
    size_t alignment=_Alignof({prefix}_ctx_t);
    size_t original_end=offsetof({prefix}_ctx_t,window_fb);
    result[0]=(original_end+alignment-1)/alignment*alignment;
    result[1]=WIN_PRODUCTION_SIZE;
    result[2]=sizeof({prefix}_ctx_t);
}}
#endif
"""
    # A replay audit record adds exactly 392 bytes at 8-byte alignment for its
    # score digest and coverage bitmap; pad to the production record boundary.
    if replay:
        size=(f'sizeof({prefix}_ctx_t)-sizeof((({prefix}_ctx_t *)0)->window_reference)'
              f'-16*(sizeof({prefix}_window_record)-((offsetof({prefix}_window_record,full_hash)+'
              f'_Alignof({prefix}_window_record)-1)/_Alignof({prefix}_window_record)*_Alignof({prefix}_window_record)))')
    else:
        size=f'sizeof({prefix}_ctx_t)-sizeof((({prefix}_ctx_t *)0)->window_reference)'
    return '#include <stddef.h>\n#include "native_geometry.h"\n'+source+sizes.replace('WIN_PRODUCTION_SIZE',size)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for arg in ('src','out','gmp','flint','mpfr'): ap.add_argument(arg,type=Path)
    ap.add_argument('--check',type=Path,help='also build instrumented native_check against this stock archive')
    ap.add_argument('--replay',action='store_true',help='include late complementary-window processing in polynomial batches')
    args=ap.parse_args()
    src,out=args.src.resolve(),args.out.resolve()
    if src==out or src in out.parents: raise ValueError('build outside pinned checkout')
    git=['git','-C',str(src)]
    if subprocess.check_output([*git,'rev-parse','HEAD'],text=True).strip()!=PIN:
        raise ValueError('wrong upstream revision')
    subprocess.run([*git,'diff','--quiet',PIN],check=True)
    out.mkdir(parents=True,exist_ok=True)
    (out/'moment_weights.h').write_text(header())
    up=src/'factor/kmpqs'
    cc=[os.getenv('CC','cc'),'-std=gnu11','-O3','-DNDEBUG','-DKMPQS_NO_SIMD']
    cc+=['-I'+str(p) for p in (HERE,out,up,src/'arith/limb',src/'ytools',src/'include',
                               args.gmp/'include',args.flint/'include',args.mpfr/'include')]
    for v in (1,3):
        name=f'kmpqs{v}'
        path=out/(name+'.c')
        path.write_text(instrument((up/path.name).read_text(),v,args.replay))
        for mode in (('ad','silent','check') if args.check else ('ad','silent')):
            rename=[f'-D{name}_{s}={mode}_{name}_{s}' for s in ('ctx_new','ctx_free','run','row','param')]
            opts={'ad':[],'silent':['-DWIN_SILENT'],'check':['-DWIN_AUDIT']}[mode]
            subprocess.run(cc+rename+opts+['-c',str(path),'-o',str(out/(mode+'_'+name+'.o'))],check=True)
    subprocess.run(cc+['-c',str(HERE/'native_window.c'),'-o',str(out/'native_window.o')],check=True)
    if args.check:
        check_flags=['-DWIN_CHECK_REPLAY'] if args.replay else []
        subprocess.run(cc+check_flags+[str(HERE/'native_check.c'),str(out/'check_kmpqs1.o'),str(out/'check_kmpqs3.o'),
                           str(out/'native_window.o'),str(args.check.resolve()),'-L'+str(args.gmp/'lib'),'-lgmp','-lm',
                           '-o',str(out/'native_check')],check=True)


if __name__=='__main__': main()
