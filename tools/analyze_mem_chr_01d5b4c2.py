"""Export original C.2 derived report. No policy runner."""
import base64
import gzip
import json
from pathlib import Path
import sys
from rgd_memory.research import mem_chr_01d5b4c2 as m
from rgd_memory.research.mem_chr_01d5b4c1 import sha,blob
from rgd_memory.research.mem_chr_01d5b3_ipc import wire


def emit(output,name,data):
    if not 0<len(data)<=1024*1024:
        raise ValueError("evidence log bound")
    with (output/name).open("xb") as f:
        f.write(data)
    meta={"name":name,"bytes":len(data),"sha256":sha(data),"git_blob_sha1":blob(data)}
    print("MEM01D5B4C2_FILE "+json.dumps(meta,sort_keys=True),flush=True)
    b64=base64.b64encode(data).decode("ascii")
    for i in range(0,len(b64),4096):
        print(f"MEM01D5B4C2_CHUNK {name} {i//4096:05d} {b64[i:i+4096]}",flush=True)
    print("MEM01D5B4C2_END "+name,flush=True)
    return meta


def main(output):
    output.mkdir(exist_ok=False)
    root=Path(__file__).resolve().parents[1]
    result,rows,diag=m.analyze(root)
    manifest=[]
    # Separate detail by capacity to bound transfer and preserve every row.
    for l in m.LEVELS:
        value={"primary":[r for r in rows if r["level"]==l],
               "diagnostic":[r for r in diag if r["level"]==l]}
        raw=wire(value)+b"\n"
        data=gzip.compress(raw,compresslevel=9,mtime=0)
        if gzip.decompress(data)!=raw:
            raise RuntimeError("gzip round trip")
        meta=emit(output,l+"-rows.json.gz",data)
        manifest.append({**meta,"raw_bytes":len(raw),"raw_sha256":sha(raw),
                         "primary_rows":len(value["primary"]),"diagnostic_rows":len(value["diagnostic"])})
    result["details"]=manifest
    emit(output,"summary.json",wire(result)+b"\n")
    print("MEM01D5B4C2_SUMMARY "+json.dumps({
        "primary":result["primary"],"by_level":result["by_level"],
        "diagnostic_by_level":result["diagnostic_by_level"],"paired":result["paired"],
        "selected_arm_groups":{k:v for k,v in result["by_arm_level"].items() if k.endswith("/medium")},
        "initialization_work":result["initialization_work"],"source_rows_reaudited":result["source_rows_reaudited"],
        "details":manifest},sort_keys=True),flush=True)
    print("MEM01D5B4C2_POSTHOC_ONLY; comparative_execution_allowed=False",flush=True)


if __name__=="__main__":
    if len(sys.argv)!=2:
        raise SystemExit("usage: analyze_mem_chr_01d5b4c2.py NEW_OUTPUT_DIRECTORY")
    main(Path(sys.argv[1]))
