"""Count cross-worker exterior representatives from the packed replay rows."""
import csv
import struct


def write_routing(inputs, target):
    with target.open("w") as out:
        writer = csv.writer(out,delimiter="\t",lineterminator="\n")
        writer.writerow(("trace","method","workers","assigned_rows_per_worker","shared_exterior_merges"))
        for path in sorted(inputs.glob("*.bin")):
            data = path.read_bytes()
            base, ext, n, _ = struct.unpack_from("<4I",data,8)
            step = 8 + 8*((base+63)//64)
            metadata = [struct.unpack_from("<II",data,24+i*step) for i in range(n)]
            for method in ("family","owner"):
                for workers in (2,4):
                    counts, labels = [0]*workers, [set() for _ in range(workers)]
                    for fam,e in metadata:
                        partition = (fam if method == "family" or not e else e-1) % workers
                        counts[partition] += 1
                        if e:
                            labels[partition].add(e)
                    merges = sum(map(len,labels)) - ext
                    if merges < 0 or (method == "owner" and merges != 0):
                        raise ValueError("invalid exterior partition")
                    writer.writerow((path.stem,method,workers,",".join(map(str,counts)),merges))
