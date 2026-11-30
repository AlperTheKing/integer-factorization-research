"""Aggregate paired per-stream elapsed medians and verify the published equality checks."""
import csv
import json
from pathlib import Path
from statistics import median

HERE=Path(__file__).resolve().parent


def read(name):
    with (HERE/name).open() as f:
        return list(csv.DictReader(f,delimiter='\t'))


def main():
    raw=read('peel_compare-times.tsv')
    summary=read('peel_compare-summary.tsv')
    checks=json.loads((HERE/'peel_compare-check.json').read_text())['checks']
    assert len(raw)==120 and len(summary)==len(checks)==20
    for row in summary:
        h=row['n_hex']
        for mode in ('peel','native'):
            group=[r for r in raw if r['n_hex']==h and r['arm']==mode]
            assert {int(r['repeat']) for r in group}=={0,1,2}
            for key in ('classify_ns','basis_ns','total_ns','rows','dim','support_terms'):
                assert int(row[mode+'_'+key])==median(int(r[key]) for r in group)
        assert checks[h]['native']['basis_sha256']==checks[h]['peel']['basis_sha256']
        assert checks[h]['native']['factor_hex']==checks[h]['peel']['factor_hex']
    result=[]
    for bits in ('144','156','168','180','192','all'):
        group=[r for r in summary if r['bits']==bits or bits=='all']
        counts={k:sum(int(r[k]) for r in group) for k in ('input_rows','native_rows','peel_rows',
            'native_dim','native_support_terms','native_classify_ns','peel_classify_ns',
            'native_basis_ns','peel_basis_ns','native_total_ns','peel_total_ns')}
        ratios={stage+'_ratio':counts['peel_'+stage+'_ns']/counts['native_'+stage+'_ns']
                for stage in ('classify','basis','total')}
        result.append(dict(bits=bits,streams=len(group),**counts,**ratios))
    with (HERE/'peel_compare-widths.tsv').open('w') as f:
        w=csv.DictWriter(f,list(result[0]),delimiter='\t',lineterminator='\n')
        w.writeheader()
        w.writerows(result)

if __name__=='__main__':
    main()
