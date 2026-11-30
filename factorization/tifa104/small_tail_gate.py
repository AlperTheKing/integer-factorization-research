"""Evaluate local cofactor gates on the captured 80-bit quarter windows."""
import argparse
import csv
from collections import Counter, defaultdict
from pathlib import Path
import subprocess
import tempfile

import square_tail as audit

SLACKS = (-4, -2, 0, 2, 4)
POLICIES = [f'{valuation}_{slack:+d}' for valuation in ('none', 'once', 'twice', 'full') for slack in SLACKS]
POLICIES += ['native', 'low8', 'exact28', 'all_bounded']


def run(binary, frames):
    out = tempfile.TemporaryFile(mode='w+t')
    subprocess.run(binary, input=frames, stdout=out, text=True, check=True)
    out.seek(0)
    return out


def verify_case(n, context, correct_factors, native_stream, residual_stream, parity, halves_rows, cap, writer):
    _, ps, low, halves = context
    assert next(native_stream).split() == ['C', f'{n:x}']
    eligible = defaultdict(list)
    all_masks = []
    omitted_marks = [0]*3
    seen = set()
    for fill, (sign, width, d, a, b, c) in enumerate(halves, 1):
        tag, *marks = next(native_stream).split()
        assert tag == 'H'
        for j, value in enumerate(marks):
            omitted_marks[j] += int(value)
        scores = []
        observed = set()
        for i in range(width):
            s, mask = next(native_stream).split()
            s, mask = int(s), int(mask, 16)
            archived_fill, pos, r = next(residual_stream)
            assert (fill, i) == (archived_fill, pos)
            x = i if sign > 0 else -1-i
            z = d*x
            u = a*z+b
            v = a*((a*z+2*b)*z+c)
            scores.append(s)
            if s > 22:
                observed.add(u)
            odd = parity[r]
            allowed = len(odd) <= 2 and max(odd, default=0) <= 16384
            mask |= (int(s > 30) << 20) | (int(s > 22) << 21) | (int(r <= 1 << 28) << 22) | (int(allowed) << 23)
            all_masks.append(mask)
            if allowed:
                assert abs(u) not in seen  # this disjoint-numerator property holds on these eight panels
                seen.add(abs(u))
                rec = (fill, u, r, v)
                for j in range(len(POLICIES)):
                    if (mask >> j) & 1:
                        eligible[j].append(rec)
        meta = halves_rows[(n,fill)]
        assert int(meta['original_threshold']) == 30 and max(scores) == int(meta['max_credited_sum'])
        assert observed == low[fill]
        assert [sum(s > 30-cut for s in scores) for cut in (0,4,8)] == [int(meta[x+'_rows']) for x in ('stock','low4','low8')]
    total = len(all_masks)
    hist = Counter(all_masks)
    for j, label in enumerate(POLICIES):
        rows = eligible[j]
        live = audit.peel(rows, parity)
        depth, fill, g, last_u = audit.solve(n, ps, live, parity, correct_factors)
        visits = audit.offset(halves, fill, last_u)
        proposed = sum(c for mask,c in hist.items() if (mask >> j) & 1)
        until_end = visits or total
        prefix_candidates = sum((m >> j) & 1 for m in all_masks[:until_end])
        if label == 'all_bounded':
            assert (proposed, depth, visits) == tuple(int(cap[x]) for x in ('qualifying_positions','nullity','first_position'))
        writer.writerow([f'{n:x}',label,total,proposed,len(rows),depth,fill,visits,prefix_candidates,f'{g:x}' if g else '-',*omitted_marks])


def main():
    args = argparse.ArgumentParser(description=__doc__)
    for arg in ('gate', 'rough', 'oracle', 'output'):
        args.add_argument(arg, type=Path)
    args = args.parse_args()
    cases, labels, frames = audit.load()
    frames80 = []
    for frame in frames.splitlines():
        if frame.startswith('C '):
            is80 = int(frame.split()[1],16).bit_length() == 80
        if is80:
            frames80.append(frame)
    inp = '\n'.join(frames80)+'\n'
    native = run([args.gate], inp)
    residuals = run([args.rough, '--all-narrow'], inp)
    halves = {(int(h['n_hex'],16),int(h['fill'])):h for h in audit.records(audit.HALVES)}
    caps = {int(r['n_hex'],16):r for r in audit.records(audit.HERE/'square_tail-caps.tsv') if int(r['max_odd']) == 2 and int(r['bound']) == 16384}
    with native, residuals, args.output.open('w') as stream:
        writer = csv.writer(stream, delimiter='\t', lineterminator='\n')
        writer.writerow('n_hex policy total_positions candidates bounded_rows nullity first_fill first_position candidates_until_stop factor_hex omitted_first_marks omitted_second_marks omitted_extra_marks'.split())
        lines = iter(residuals)
        for n in caps:
            tag, hn, count = next(lines).split()
            assert (tag, hn) == ('C',f'{n:x}')
            rows = []
            for _ in range(int(count)):
                tag,fill,pos,r = next(lines).split()
                assert tag == 'R'
                rows.append((int(fill),int(pos),int(r,16)))
            parity = audit.prime_parities(args.oracle, [r for _,_,r in rows])
            verify_case(n,cases[n],labels[n],native,iter(rows),parity,halves,caps[n],writer)
        assert next(lines,None) is None and next(native,None) is None


if __name__ == '__main__':
    main()
