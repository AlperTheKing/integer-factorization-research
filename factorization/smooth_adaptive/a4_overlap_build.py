"""Build a separately pinned extension of the previous guarded A4 driver."""
import json
from pathlib import Path
import subprocess
from a4_parallel_build import A4_DIR,BUILD,HERE,GMP,attach,replace,sha


def build():
    prior=json.loads((HERE/'a4_parallel_build.json').read_text())
    parent=HERE/'a4_parallel.h'; orig=HERE/'driver.c'
    assert prior['header']==sha(parent) and prior['original']==sha(orig)
    assert sha(A4_DIR/'liba4pair.dylib')==prior['a4']
    header=parent.read_text()
    header=replace(header,'A4_SERIAL, A4_GUARD40, A4_ALWAYS','A4_SERIAL, A4_GUARD40, A4_ALWAYS, A4_OVERLAP24')
    header=replace(header,'    prime_fn decide;','''    int spans;
    uint64_t helper_start,helper_end;
    prime_fn decide;''')
    header=replace(header,'        int ok=a4_visit_ids(s,1,2,&calls);',
                   '''        int whole=s->split==2;
        uint64_t start=whole && s->spans ? now(CLOCK_MONOTONIC) : 0;
        int ok=a4_visit_ids(s,whole?0:1,whole?1:2,&calls);
        if (whole && s->spans) {
            s->helper_end=now(CLOCK_MONOTONIC);
            s->helper_start=start;
        }''')
    header=replace(header,'    s->policy=A4_GUARD40;','    s->policy=A4_OVERLAP24;')
    header=replace(header,'        else if (strcmp(p,"guard40")) return 0;',
                   '''        else if (!strcmp(p,"guard40")) s->policy=A4_GUARD40;
        else if (strcmp(p,"overlap24")) return 0;''')
    header=replace(header,'    s->ledger=getenv("SA_A4_LEDGER")!=NULL;',
                   '''    s->ledger=getenv("SA_A4_LEDGER")!=NULL;
    s->spans=getenv("SA_A4_SPANS")!=NULL;''')
    header+='\n#include "a4_overlap.h"\n'
    dest=BUILD/'a4_overlap_generated.h'; dest.write_text(header)
    text=attach(orig.read_text())
    text=replace(text,'#include "a4_parallel.h"','#include "a4_overlap_generated.h"')
    lo=text.index("        if (mode!='f' && mpz_cmp_ui(r,1)>0) {")
    hi=text.index('        mpz_set_ui(product,1);',lo)
    phase=HERE/'a4_overlap_phase.inc'
    text=text[:lo]+phase.read_text()+'\n'+text[hi:]
    marker='        if (verifier.ledger)\n'
    text=replace(text,marker,'''        if (verifier.spans) {
            uint64_t h0=overlap ? verifier.helper_start : 0, h1=overlap ? verifier.helper_end : 0;
            fprintf(stderr,"A4_SPANS %s %" PRIu64 " %" PRIu64 " %" PRIu64 " %" PRIu64 "\\n",
                    line,h1-h0,tail_end-tail_begin,a4_intersection(h0,h1,tail_begin,tail_end),
                    a4_intersection(h0,h1,fallback_begin,fallback_end));
        }
'''+marker)
    out=BUILD/'a4_overlap_driver.c'; out.write_text(text)
    cmd=[str(out) if item.endswith('/a4_parallel_driver.c') else
         str(BUILD/'driver_a4_overlap') if item.endswith('/driver_a4_parallel') else item
         for item in prior['command']]
    subprocess.run(cmd,check=True)
    result=dict(parent_manifest=sha(HERE/'a4_parallel_build.json'),
                parent_builder=sha(HERE/'a4_parallel_build.py'),builder=sha(Path(__file__)),
                header=sha(HERE/'a4_overlap.h'),phase=sha(phase),
                generated_header=sha(dest),generated_driver=sha(out),driver=sha(BUILD/'driver_a4_overlap'),
                a4=prior['a4'],command=cmd)
    (HERE/'a4_overlap_build.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result['driver'])


if __name__=='__main__': build()
