"""Validate the exact roster and file digests for the sealed three-investigator run."""
import argparse
import hashlib
import json
from pathlib import Path
import re

SCHEMA="asal-three-investigator-v1"
ROLES={"codex-primary","codex-secondary","neon-primary","fable-primary"}
RESERVED={"classical","conditioner","empty-native","empty-python"}
PREFIX="# comparison_attestation="


def hash_file(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def unique_fields(pairs):
    result={}
    for k,v in pairs:
        if k in result: raise ValueError(f"repeated JSON field {k}")
        result[k]=v
    return result


def digest(value):
    if not isinstance(value,str) or not re.fullmatch(r"[0-9a-f]{64}",value):
        raise ValueError("expected lowercase SHA-256 digest")
    return value


def parse(path):
    raw=path.read_bytes()
    doc=json.loads(raw,object_pairs_hook=unique_fields)
    if not isinstance(doc,dict) or set(doc)!={"schema","reference_sha256","candidates"} or doc["schema"]!=SCHEMA:
        raise ValueError("invalid three-investigator roster schema")
    digest(doc["reference_sha256"])
    candidates=doc["candidates"]
    if not isinstance(candidates,list): raise ValueError("candidate roster must be an array")
    names=set()
    roles=set()
    identities=set()
    for c in candidates:
        fields={"name","role","kind","path","entry","sha256"}
        if not isinstance(c,dict) or set(c) not in (fields,fields|{"dependencies"}) or not all(
                isinstance(c[k],str) and c[k] for k in fields):
            raise ValueError("invalid candidate declaration")
        name,role,kind,entry=c["name"],c["role"],c["kind"],c["entry"]
        if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*",name) or name in RESERVED or name in names:
            raise ValueError(f"invalid or duplicate candidate name {name}")
        if not re.fullmatch(r"(codex|neon|fable)-[a-z][a-z0-9-]*",role) or role in roles:
            raise ValueError(f"invalid or duplicate investigator role {role}")
        if kind not in ("native","python") or not entry.isidentifier():
            raise ValueError(f"invalid entry for {name}")
        ident=(kind,digest(c["sha256"]),entry)
        if ident in identities: raise ValueError("same executable entry registered twice")
        names.add(name)
        roles.add(role)
        identities.add(ident)
        deps=c.get("dependencies",[])
        if not isinstance(deps,list): raise ValueError("dependencies must be an array")
        dep_paths=set()
        for dep in deps:
            if not isinstance(dep,dict) or set(dep)!={"path","sha256"} or not isinstance(dep["path"],str) or not dep["path"] or dep["path"] in dep_paths:
                raise ValueError("invalid or duplicate candidate dependency")
            digest(dep["sha256"])
            dep_paths.add(dep["path"])
    if not ROLES.issubset(roles):
        raise ValueError(f"missing frozen roles {sorted(ROLES-roles)}")
    return hashlib.sha256(raw).hexdigest(),doc


def attestation(roster_hash,doc,mode):
    return {"mode":mode,"roster_sha256":roster_hash,"reference_sha256":doc["reference_sha256"],
            "candidates":[{k:c[k] for k in ("name","role","kind","entry","sha256","dependencies") if k in c}
                          for c in doc["candidates"]]}


def expected_methods(doc):
    result={"classical","empty-native"}|{c["name"] for c in doc["candidates"]}
    if any(c["kind"]=="python" for c in doc["candidates"]): result.add("empty-python")
    return result


def validate_files(path,reference,supplied=(),mode="final"):
    rh,doc=parse(path)
    if hash_file(reference)!=doc["reference_sha256"]: raise ValueError("reference binary SHA-256 mismatch")
    lookup={}
    for name,kind,file,entry in supplied:
        if name in lookup: raise ValueError(f"duplicate CLI candidate {name}")
        lookup[name]=(kind,Path(file),entry)
    if supplied and set(lookup)!={c["name"] for c in doc["candidates"]}:
        raise ValueError("CLI candidate set differs from frozen roster")
    registrations=[]
    for c in doc["candidates"]:
        name,kind,entry=c["name"],c["kind"],c["entry"]
        observed_kind,file,observed_entry=lookup[name] if supplied else (kind,path.parent/c["path"],entry)
        if observed_kind!=kind or observed_entry!=entry or hash_file(file)!=c["sha256"]:
            raise ValueError(f"frozen candidate kind, entry or SHA-256 mismatch for {name}")
        for dep in c.get("dependencies",[]):
            if hash_file(path.parent/dep["path"])!=dep["sha256"]:
                raise ValueError(f"frozen dependency SHA-256 mismatch for {name}")
        registrations.append((name,kind,str(file.resolve()),entry))
    return registrations,attestation(rh,doc,mode)


def header(data):
    return PREFIX+json.dumps(data,sort_keys=True,separators=(",",":"))


def raw_attestation(raw):
    with raw.open() as f:
        matches=[json.loads(line[len(PREFIX):],object_pairs_hook=unique_fields) for line in f if line.startswith(PREFIX)]
    if len(matches)!=1: raise ValueError("raw ledger must contain exactly one comparison attestation")
    return matches[0]


def verify_loaded(raw,doc):
    expect={c["name"]:(c["kind"],c["sha256"]) for c in doc["candidates"]}
    seen={}
    with raw.open() as f:
        for line in f:
            if not line.startswith("# candidate="): continue
            fields=unique_fields([token.split("=",1) for token in line.lstrip("# ").split()])
            name=fields.get("candidate")
            if name in seen: raise ValueError(f"duplicate load record for {name}")
            seen[name]=(fields.get("kind"),fields.get("source_sha256"))
    if seen!=expect: raise ValueError("loaded candidate artifact digests differ from the frozen roster")


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("roster",type=Path)
    ap.add_argument("reference",type=Path)
    a=ap.parse_args()
    _,info=validate_files(a.roster,a.reference)
    print(header(info))
