"""Compare complete signed first-accepted row streams, counts and returned divisors."""
import argparse
import csv
import hashlib
from collections import defaultdict
from pathlib import Path
import subprocess
import tempfile
from dedup_build import build

HERE=Path(__file__).resolve().parent
def run(exe,stage,inputs):
    request=''.join(r['n_hex']+'\n' for r in inputs)
    proc=subprocess.run([str(exe),stage],input=request,text=True,capture_output=True,check=True)
    rows=defaultdict(list)
    for line in proc.stderr.splitlines():
        name,record=line.split(' ',1)
        rows[name].append(record)
    runs={}
    for expected,line in zip(inputs,proc.stdout.splitlines(),strict=True):
        hn,g,*counts=line.split()
        assert hn==expected['n_hex']
        counts=list(map(int,counts))
        assert len(counts)==8 and len(rows[hn])==counts[3]-counts[4]
        if g!='0':
            assert int(g,16) in (int(expected['p_hex'],16),int(expected['q_hex'],16))
            assert int(hn,16)%int(g,16)==0
        runs[hn]=(g,counts)
    return rows,runs

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('inputs',type=Path)
    ap.add_argument('out',type=Path)
    args=ap.parse_args()
    with args.inputs.open() as f: inputs=list(csv.DictReader(f,delimiter='\t'))
    with tempfile.TemporaryDirectory() as tmp:
        original=Path(tmp)/'original';revised=Path(tmp)/'revised'
        build(original,original=True,trace=True)
        build(revised,trace=True)
        stream1,orig=run(original,'cross1',inputs)
        stream2,dedup=run(revised,'negdedup',inputs)
        stream3,refill=run(revised,'negrefill',inputs)
    cols='panel bits shape n_hex orig_factor refill_factor orig_polys original_positions dedup_positions refill_positions orig_unique_rows refill_unique_rows original_duplicates dedup_duplicates refill_duplicates dedup_full refill_full dedup_pairs refill_pairs dedup_dependencies refill_dependencies row_sha256'.split()
    with args.out.open('w') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow(cols)
        for row in inputs:
            n=row['n_hex']
            base,cb=orig[n]; reduced,cd=dedup[n];new,cn=refill[n]
            assert base==reduced and cb[0]==cd[0] and cb[5:]==cd[5:]
            assert stream1[n]==stream2[n] and stream3[n][:len(stream1[n])]==stream1[n]
            assert cd[4]==cn[4]==0 and cd[1]<=cb[1]
            # Every refill lane paints at most the released budget; an early
            # divisor can terminate a lane scan after the whole lane was marked.
            assert cn[1]<=cb[1] and (new!='0' or cn[1]==cb[1])
            assert base=='0' or new==base
            digest=hashlib.sha256(('\n'.join(stream1[n])+'\n').encode()).hexdigest()
            w.writerow([row['panel'],row['bits'],row['shape'],n,base,new,cb[0],cb[1],cd[1],cn[1],
                        len(stream1[n]),len(stream3[n]),cb[4],cd[4],cn[4],cd[5],cn[5],cd[6],
                        cn[6],cd[7],cn[7],digest])
    print(len(inputs),'input streams matched;',
          sum(len(v) for v in stream1.values()),'signed rows;',
          sum(g!='0' for g,_ in orig.values()),'original hits;',
          sum(g!='0' for g,_ in refill.values()),'refill hits')
if __name__=='__main__':main()
