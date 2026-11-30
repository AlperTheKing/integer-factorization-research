"""Compare both retained-archive combinations to the independent K/L complete labels."""
import json

from combined_build import HERE,EXES,ident
from paired_check import service,counts
from tifa_run import inputs


def main():
    cases=[c for panel in ("k","l") for c in inputs(panel).values()]
    result={}
    build=json.loads((HERE/"combined_build.json").read_text())
    for name,exe in EXES.items():
        assert ident(exe)==build["methods"][name]["sha256"][str(exe)]
        prod,log=service(exe,cases)
        assert not log
        checked,trace=service(exe.parent/"verify",cases)
        assert checked==prod
        native=counts(trace)
        retained=[line for line in trace.splitlines() if line.startswith("RETAINED ")]
        assert len(retained)==1
        old=int(retained[0].split()[1])
        assert (name=="above")==bool(old)
        assert native["pairs"] and native["checked_bytes"] and native["used"]
        result[name]=dict(verified_vectors=2*len(cases),a4_calls=prod+checked,old_single_chunk_fills=old,
                          oracle=native,binary=ident(exe))
    assert result["all"]["oracle"]["pairs"]>result["above"]["oracle"]["pairs"]
    (HERE/"combined_check.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))


if __name__=="__main__":main()
