"""Compute exact membership and productive counts in a four-generator coefficient box."""
import argparse
import subprocess
from pathlib import Path
from order_audit import read

HERE=Path(__file__).resolve().parent


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("orders")
    parser.add_argument("--gp",default="gp")
    parser.add_argument("--width",type=int,default=8)
    parser.add_argument("--limit",type=int)
    args=parser.parse_args()
    if not 1<=args.width<=8:
        raise ValueError("width outside verified implementation domain")
    rows=list(read(args.orders))
    if args.limit is not None:
        rows=rows[:args.limit]
    print("seed","id","bits","n_hex","k","B","width","torsion_pairs","productive_pairs","witness_hex",
          sep="\t",flush=True)
    for start in range(0,len(rows),16):
        commands=[]
        cases=[]
        for r in rows[start:start+16]:
            n=int(r["n_hex"],16)
            orders="["+",".join(r[f"order{j}"] for j in range(4))+"]"
            for bound in (32,128,512):
                cases.append((r,n,bound))
                commands.append(f'w=fscountcube({n},{r["k"]},{orders},{bound},{args.width});'
                                'print(w[1]," ",w[2]," ",w[3])')
        run=subprocess.run([args.gp,"-qf","-s","64000000",str(HERE/"order.gp"),str(HERE/"cube_oracle.gp")],
                           input="\n".join(commands)+"\n",capture_output=True,text=True,check=True)
        lines=run.stdout.splitlines()
        if run.stderr or len(lines)!=len(cases):
            raise ValueError("cube audit failed: "+run.stderr[:1500])
        for (r,n,bound),line in zip(cases,lines,strict=True):
            c,count,g=map(int,line.split())
            if not 0<=count<=c<=( (2*args.width+1)**4-1)//2:
                raise ValueError("bad enumeration counts")
            if bool(count)!=bool(g) or g and (not 1<g<n or n%g or not int(r["productive_forms"])):
                raise ValueError("unverified constructive divisor")
            print(r["seed"],r["id"],r["bits"],r["n_hex"],r["k"],bound,args.width,c,count,
                  f"{g:x}",sep="\t",flush=True)


if __name__=="__main__":
    main()
