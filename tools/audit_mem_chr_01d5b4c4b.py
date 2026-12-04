"""Persist the exact shadow lifecycle report; no evaluation execution."""
import gzip
import hashlib
import json
from pathlib import Path
import sys
from rgd_memory.research import mem_chr_01d5b4c4b_audit as audit
from rgd_memory.research.mem_chr_01d5b3_ipc import wire


def main():
    out=Path(sys.argv[1])
    out.mkdir(parents=True,exist_ok=True)
    summary,rows=audit.analyze(Path(__file__).resolve().parents[1])
    raw=wire(rows)+b"\n"
    detail=gzip.compress(raw,compresslevel=9,mtime=0)
    if gzip.decompress(detail)!=raw:
        raise ValueError("gzip round trip")
    summary["detail"]={"path":"rows.json.gz","bytes":len(detail),
        "sha256":hashlib.sha256(detail).hexdigest(),"raw_bytes":len(raw),
        "raw_sha256":hashlib.sha256(raw).hexdigest()}
    (out/"rows.json.gz").write_bytes(detail)
    data=wire(summary)+b"\n"
    (out/"summary.json").write_bytes(data)
    print("C4B_SUMMARY="+json.dumps(summary,sort_keys=True,separators=(",",":")))
    print("C4B_SUMMARY_SHA256="+hashlib.sha256(data).hexdigest())


if __name__=="__main__":
    main()
