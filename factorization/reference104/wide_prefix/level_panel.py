"""Create fresh training and confirmation panels for the level-order rule."""
from pathlib import Path
import random
from panel import Cert, PARI, draw_candidate_prime, encode, history, rows

HERE = Path(__file__).resolve().parent


def main():
    used = history() | {int(r["n_hex"],16) for r in rows(HERE/"inputs.tsv")}
    cert = Cert(PARI)
    try:
        for section,seeds,count in (("training",(1264001,),64),("confirmation",(1264007,1264031),8)):
            panel = []
            for seed in seeds:
                for bits in (144,168,192):
                    for group,divisor in (("balanced",2),("third",3),("quarter",4),("warm",2)):
                        small = bits//divisor
                        rng = random.Random(f"wide-level/{section}/{seed}/{bits}/{group}")
                        for index in range(1 if group == "warm" else count):
                            while True:
                                p,q = sorted((draw_candidate_prime(small,rng),draw_candidate_prime(bits-small,rng)))
                                n = p*q
                                if n.bit_length()==bits and p!=q and n not in used:
                                    break
                            assert cert.prime(p) and cert.prime(q)
                            used.add(n)
                            panel.append(dict(seed=seed,bits=bits,group=group,index=index,
                                              n_hex=f"{n:x}",p_hex=f"{p:x}",q_hex=f"{q:x}"))
            path = HERE/f"level_{section}_inputs.tsv"
            blob = encode(panel[0].keys(),panel,False)
            if path.exists():
                assert path.read_bytes()==blob
            else:
                path.write_bytes(blob)
            print(section,len(panel))
    finally:
        cert.close()


if __name__ == "__main__":
    main()
