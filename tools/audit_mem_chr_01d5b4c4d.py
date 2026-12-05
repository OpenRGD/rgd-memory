"""Write pinned negative-control evidence and bounded transport chunks."""
import base64
import gzip
import hashlib
import json
from pathlib import Path
import sys
from rgd_memory.research import mem_chr_01d5b4c4d_audit as audit
from rgd_memory.research.mem_chr_01d5b3_ipc import wire


def record(raw):
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
            "git_blob_sha1":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}


def main():
    out=Path(sys.argv[1])
    out.mkdir(parents=True,exist_ok=True)
    summary,rows=audit.analyze(Path(__file__).resolve().parents[1])
    raw=wire(rows)+b"\n"
    detail=gzip.compress(raw,compresslevel=9,mtime=0)
    if gzip.decompress(detail)!=raw:
        raise ValueError("gzip round trip")
    summary["detail"]={"path":"rows.json.gz",**record(detail),"raw_bytes":len(raw),
                        "raw_sha256":hashlib.sha256(raw).hexdigest()}
    (out/"rows.json.gz").write_bytes(detail)
    data=wire(summary)+b"\n"
    (out/"summary.json").write_bytes(data)
    print("C4D_SUMMARY="+json.dumps(summary,sort_keys=True,separators=(",",":")))
    print("C4D_SUMMARY_RECORD="+json.dumps(record(data),sort_keys=True))
    for i,start in enumerate(range(0,len(detail),9000)):
        print("C4D_CHUNK %04d %s"%(i,base64.b64encode(detail[start:start+9000]).decode("ascii")),flush=True)


if __name__=="__main__":
    main()
