"""Retain C.4A archive-only state and witness evidence."""
import gzip
import hashlib
import json
from pathlib import Path
import sys

from rgd_memory.research import mem_chr_01d5b4c4a_audit as audit
from rgd_memory.research.mem_chr_01d5b3_ipc import wire


def main():
    root=Path(__file__).resolve().parents[1]
    out=Path(sys.argv[1])
    out.mkdir(parents=True,exist_ok=True)
    summary,detail=audit.analyze(root)
    raw=wire(detail)+b"\n"
    compressed=gzip.compress(raw,compresslevel=9,mtime=0)
    if gzip.decompress(compressed)!=raw:
        raise ValueError("evidence gzip mismatch")
    summary["detail"]={"path":"detail.json.gz","bytes":len(compressed),
        "sha256":hashlib.sha256(compressed).hexdigest(),"raw_bytes":len(raw),
        "raw_sha256":hashlib.sha256(raw).hexdigest()}
    (out/"detail.json.gz").write_bytes(compressed)
    data=wire(summary)+b"\n"
    (out/"summary.json").write_bytes(data)
    print("C4A_SUMMARY="+json.dumps(summary,sort_keys=True,separators=(",",":")))
    print("C4A_SUMMARY_SHA256="+hashlib.sha256(data).hexdigest())


if __name__=="__main__":
    main()
