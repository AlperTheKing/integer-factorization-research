"""Build the physical pure-lane variants with the original production collector and scoring."""
import argparse
from pathlib import Path
import subprocess
import tempfile

HERE=Path(__file__).resolve().parent

def once(s,before,after):
    if s.count(before)!=1: raise ValueError(f"source anchor changed: {before}")
    return s.replace(before,after)

def prepared_source(original=False,trace=False):
    s=(HERE/'family.rs').read_text()
    if not original:
        start=s.index('fn mark(')
        end=s.index('fn paint(',start)
        s=s[:start]+(HERE/'dedup_lanes.rs').read_text()+'\n'+s[end:]
        s=once(s,'fn paint(\n    scores: &mut [u16],\n    half: usize,','fn paint(\n    scores: &mut [u16],\n    lane: Lane,')
        s=s.replace('mark(scores, half,','mark(scores, lane,')
        start=s.index('    match s {',s.index('fn family('))
        end=s.index('\n}',start)
        s=s[:start]+'''    match s {
        "negdedup" => Some(Family::Dyadic),
        "negrefill" => Some(Family::Anchored),
        _ => None,
    }'''+s[end:]
        s=once(s,'let mut jobs = Jobs::new(n, k, half, &fb, kind);','let jobs = Jobs::new(n, k, half, &fb, Family::Dyadic);')
        start=s.index('    for _ in 0..cap {',s.index('fn search('))
        end=s.index('        for (idx, &score) in scores.iter().enumerate() {',start)
        s=s[:start]+'''    for (job,lane,new_poly) in lane_plan(jobs,n,k,half,cap,kind==Family::Anchored) {
        if scores.len()<lane.len {scores.resize(lane.len,0);}
        let scores=&mut scores[..lane.len];
        paint(scores, lane, &job, &fb, &mut inverses, &mut old);
        c.polynomials += u64::from(new_poly);
        c.positions += scores.len() as u64;
        let a = i128::from(job.a);
        let b = i128::from(job.b);
        let x0=i128::from(lane.start);
        let stride=i128::from(lane.stride);
        let mut f=(a*x0+b)*x0+job.c;
        let mut delta=stride*(a*(2*x0+stride)+b);
'''+s[end:]
        s=once(s,'delta += 2 * a;','delta += 2 * a * stride * stride;')
        s=once(s,'let x = idx as i128 - half as i128;', 'let x = x0 + idx as i128 * stride;')
    if trace:
        s=once(s,'            c.eligible += 1;', '''            if !collector.seen.contains(&u) {
                eprintln!("{n:x} {} {value} {rest} {:?}", 2*a*x+b,indices);
            }
            c.eligible += 1;''')
    return s

def build(output,original=False,trace=False):
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'dedup.rs'
        p.write_text(prepared_source(original,trace))
        shared=['--crate-type','cdylib'] if output.suffix in {'.dylib','.so'} else []
        subprocess.run(['rustc','--edition=2021','-C','opt-level=3','-C','target-cpu=generic',
                        '-C','no-vectorize-loops','-C','no-vectorize-slp','-A','dead_code',
                        *shared,str(p),'-o',str(output)],check=True)
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('output',type=Path)
    ap.add_argument('--original',action='store_true')
    ap.add_argument('--trace',action='store_true')
    a=ap.parse_args()
    build(a.output,a.original,a.trace)
