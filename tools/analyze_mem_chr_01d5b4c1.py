"""Emit original post-hoc analysis bytes, no policy runs or answer scores."""
import base64
import gzip
import hashlib
import json
from pathlib import Path
import sys

from rgd_memory.research import mem_chr_01d5b4c1 as m
from rgd_memory.research.mem_chr_01d5b3_ipc import wire


def emit(name,data):
    if not 0<len(data)<=1024*1024:
        raise ValueError("evidence log bound")
    meta={"name":name,"bytes":len(data),"sha256":m.sha(data),"git_blob_sha1":m.blob(data)}
    print("MEM01D5B4C1_FILE "+json.dumps(meta,sort_keys=True),flush=True)
    s=base64.b64encode(data).decode("ascii")
    for i in range(0,len(s),4096):
        print(f"MEM01D5B4C1_CHUNK {name} {i//4096:05d} {s[i:i+4096]}",flush=True)
    print("MEM01D5B4C1_END "+name,flush=True)
    return meta


def main(output):
    output.mkdir(exist_ok=False)
    root=Path(__file__).resolve().parents[1]
    result,rows=m.analyze(root)
    raw=wire(rows)+b"\n"
    compressed=gzip.compress(raw,compresslevel=9,mtime=0)
    if gzip.decompress(compressed)!=raw:
        raise RuntimeError("gzip round trip")
    result["detail_raw_bytes"]=len(raw)
    result["detail_raw_sha256"]=m.sha(raw)
    result["detail_compressed_sha256"]=m.sha(compressed)
    for name,data in (("summary.json",wire(result)+b"\n"),("exposure-rows.json.gz",compressed)):
        with (output/name).open("xb") as f:
            f.write(data)
        emit(name,data)
    print("MEM01D5B4C1_SUMMARY "+json.dumps({"groups":result["groups"],"total":result["total"],
          "source_rows_reaudited":result["source_rows_reaudited"],
          "nonreflective_control_rows_checked":result["nonreflective_control_rows_checked"],
          "detail_raw_sha256":result["detail_raw_sha256"],"detail_raw_bytes":result["detail_raw_bytes"]},sort_keys=True),flush=True)
    print("MEM01D5B4C1_POSTHOC_ONLY; comparative_execution_allowed=False",flush=True)


if __name__=="__main__":
    if len(sys.argv)!=2:
        raise SystemExit("usage: analyze_mem_chr_01d5b4c1.py NEW_OUTPUT_DIRECTORY")
    main(Path(sys.argv[1]))
