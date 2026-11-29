"""Additional predeclared ordinary pairs for the geometric implementation."""
import argparse
import subprocess
from collective_inputs import sample

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--gp",default="gp")
    args=ap.parse_args()
    cases=[]
    for seed in (105101,105103):
        for bits in range(72,105):
            n,p,q,_=sample(seed,bits,"ordinary")
            cases.append((seed,bits-72,bits,n,p,q))
    assert len({n for _,_,_,n,_,_ in cases})==66
    expr="".join(f"print(isprime({p})*isprime({q}))\n" for _,_,_,_,p,q in cases)
    check=subprocess.run([args.gp,"-qf"],input=expr,text=True,capture_output=True,check=True)
    assert not check.stderr and check.stdout.splitlines()==["1"]*len(cases)
    print("seed","id","bits","n_hex","p_hex","q_hex","panel",sep="\t")
    for seed,i,b,n,p,q in cases:
        print(seed,i,b,f"{n:x}",f"{p:x}",f"{q:x}","ordinary",sep="\t")
