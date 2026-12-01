"""Exhaustively check the parity identities on a stated finite arithmetic grid."""
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent


def main():
    fibers=points=even=odd=0
    for n in range(3,256,2):
        d=2*n
        for a in range(1,64,2):
            for residue in range(a):
                if (residue*residue-d)%a:
                    continue
                fibers+=1
                seen=set()
                for b in (residue,residue+a):
                    scale=a if b%2 else 2*a
                    constant,rem=divmod(b*b-d,scale)
                    assert rem==0 and constant%2==1
                    for x in range(-4,5):
                        argument=2*a*x+b
                        norm=argument*argument-d
                        value=(4*a*a//scale)*x*x+(4*a*b//scale)*x+constant
                        assert norm==scale*value and value%2==1
                        assert (norm%4==2) if not argument%2 else (norm%2==1)
                        assert argument not in seen
                        seen.add(argument)
                        even+=argument%2==0
                        odd+=argument%2==1
                assert seen=={a*t+residue for t in range(-8,10)}
                points+=len(seen)
    result=dict(min_odd_n=3,max_odd_n=255,max_odd_a=63,roots=fibers,arguments=points,
                odd_arguments=odd,even_arguments=even)
    assert odd==even and points==2*odd
    (HERE/"parity.json").write_text(json.dumps(result,indent=2)+"\n")
    print(result)


if __name__=="__main__":
    main()
