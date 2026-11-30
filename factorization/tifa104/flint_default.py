"""Compare the native FLINT complete API with the expanded TIFA integer-only policy."""
import argparse
import csv
import gzip
import json
import os
from pathlib import Path
import random
import statistics
import subprocess
import tempfile
from bench import sha, write_table
from flint_qs_study import batch
from joint_holdout import ARCHIVED_PANEL, GRID_SHA, GROUPS
from pari_build import sha_bytes_as_balanced
from msiqs_build import DRIVER_SHA
from tail_build import one

HERE = Path(__file__).resolve().parent


def build(executable, same_driver, flint, gmp, mpfr):
    source = same_driver.read_text()
    assert sha_bytes_as_balanced(source) == DRIVER_SHA
    source = one(source, '#include <tifa_factor.h>', '#include <gmp.h>')
    start = source.index('/* Only n reaches')
    stop = source.index('int main(void)', start)
    # Both inputs are prepared in their native representations before starting the timer.
    source = source[:start] + '''static fmpz_t native_input;
static int solve(const mpz_t unused, wide words, unsigned long *p, unsigned long *q)
{
    (void) unused;
    fmpz_factor_t result;
    fmpz_factor_init(result);
    fmpz_factor(result, native_input);
    if (result->sign != 1 || result->num != 2 || result->exp[0] != 1 || result->exp[1] != 1
        || !fmpz_abs_fits_ui(result->p) || !fmpz_abs_fits_ui(result->p+1)) abort();
    *p = fmpz_get_ui(result->p);
    *q = fmpz_get_ui(result->p+1);
    if (!valid_pair(words,*p,*q)) abort();
    if (*p > *q) { unsigned long tmp=*p; *p=*q; *q=tmp; }
    fmpz_factor_clear(result);
    return 0;
}

''' + source[stop:]
    source = one(source, '    mpz_init(n);', '    mpz_init(n);\n    fmpz_init(native_input);')
    source = one(source, '        uint64_t cpu =', '        fmpz_set_mpz(native_input,n);\n        uint64_t cpu =')
    source = one(source, '    mpz_clear(n);', '    fmpz_clear(native_input);\n    mpz_clear(n);')
    source = one(source, r'\ttifa\t', r'\tflint\t')
    cfile = executable.with_suffix('.c')
    cfile.write_text(source)
    subprocess.run(['clang','-O3','-std=c11','-fno-vectorize','-fno-slp-vectorize',
                    *['-I'+str(p/'include') for p in (flint,gmp,mpfr)], str(cfile),
                    '-L'+str(flint/'lib'),'-lflint','-L'+str(gmp/'lib'),'-lgmp',
                    '-lm','-o',str(executable)],check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('joint_build','grid','flint','gmp','mpfr','out'):
        parser.add_argument(arg,type=Path)
    a=parser.parse_args()
    out=a.out.resolve()
    out.mkdir(exist_ok=False)
    joint=a.joint_build.resolve()/'joint'
    binary=out/'flint'
    build(binary,joint.with_suffix('.c'),a.flint,a.gmp,a.mpfr)
    programs={'joint':joint,'flint':binary}
    assert sha(a.grid)==GRID_SHA and a.grid.name=='siqs.tuning'
    reference=json.loads((HERE/'pari-paired-freeze.json').read_text())
    assert reference['programs']['joint']==sha(joint)
    native=next((a.flint/'lib'/f for f in ('libflint.dylib','libflint.so') if (a.flint/'lib'/f).is_file()))
    freeze=dict(methods={k:sha(s) for k,s in programs.items()},native_flint_sha256=sha(native),panel=sha(ARCHIVED_PANEL),
                grid=sha(a.grid),study=sha(Path(__file__)),batch_driver=sha(HERE/'flint_qs_study.py'),
                protocol='eight AB/BA scalar observations, exact-width paired bootstrap, native inputs, one software thread')
    (out/'default-freeze.json').write_text(json.dumps(freeze,indent=2)+'\n')
    with ARCHIVED_PANEL.open() as input_file:
        panel=list(csv.DictReader(input_file,delimiter='\t'))
    raw=[]; runs=[]; summary=[]
    with tempfile.TemporaryDirectory() as empty:
        for group,widths in GROUPS.items():
            members=[r for r in panel if int(r['bits']) in widths]
            for repeat in range(8):
                rng=random.Random(0x8e5741+repeat)
                rows=members[:]
                rng.shuffle(rows)
                arms=tuple(programs) if repeat%4 in (0,3) else tuple(reversed(programs))
                for slot,arm in enumerate(arms):
                    table=str(a.grid.resolve().parent) if arm=='joint' and group.startswith('grid') else empty
                    records,wall,peak=batch(programs[arm],rows,1,dict(os.environ,OMP_NUM_THREADS='1',TIFA_TUNING_DIR=table))
                    runs.append([group,repeat,slot,arm,len(records),sum(int(r['fallback']) for r in records),wall,peak])
                    for r in records:
                        raw.append([group,repeat,slot,arm,r['n_hex'],int(r['bits']),r['p_hex'],r['q_hex'],int(r['wall_ns']),int(r['cpu_ns'])])
            for scope in [widths,*[(w,) for w in widths]]:
                strata=[]
                for w in scope:
                    pairs=[]
                    for row in (r for r in members if int(r['bits'])==w):
                        vals=[[r[8] for r in raw if r[3]==arm and r[4]==row['n_hex']] for arm in ('flint','joint')]
                        assert len(vals[0])==len(vals[1])==8
                        pairs.append(tuple(map(statistics.median,vals)))
                    assert len(pairs)==8
                    strata.append(pairs)
                pairs=[pair for values in strata for pair in values]
                x,y=map(statistics.mean,zip(*pairs))
                rng=random.Random(196613+sum(scope));boot=[]
                for _ in range(4000):
                    u,v=map(sum,zip(*(rng.choice(s) for s in strata for _ in s)))
                    boot.append(u/v)
                boot.sort()
                summary.append([group,'pooled' if len(scope)>1 else scope[0],len(pairs),f'{x/1000:.3f}',f'{y/1000:.3f}',
                                f'{x/y:.5f}',f'{boot[99]:.5f}',f'{boot[3899]:.5f}',sum(a>b for a,b in pairs)])
    assert len(raw)==1280 and len(runs)==32 and len(summary)==12
    with gzip.open(out/'default-cases.tsv.gz','xt') as out_file:
        writer=csv.writer(out_file,delimiter='\t',lineterminator='\n')
        writer.writerow('group repeat slot arm n_hex bits p_hex q_hex wall_ns cpu_ns'.split())
        writer.writerows(raw)
    write_table(out/'default-runs.tsv','group repeat slot arm verified fallbacks wall_ns peak_rss_bytes',runs)
    write_table(out/'default-summary.tsv','group bits inputs flint_us joint_us flint_div_joint ci_lo ci_hi joint_wins',summary)
    print((out/'default-summary.tsv').read_text(),end='')


if __name__=='__main__':
    main()
