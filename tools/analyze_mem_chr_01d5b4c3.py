"""Export original C.3 analysis; no scoring or new policy execution."""
import base64
import gzip
import json
from pathlib import Path
import sys
from rgd_memory.research import mem_chr_01d5b4c3 as m
from rgd_memory.research.mem_chr_01d5b4c1 import sha,blob
from rgd_memory.research.mem_chr_01d5b3_ipc import wire


def emit(output,name,data):
    if not 0<len(data)<=1024*1024:
        raise ValueError("evidence log bound")
    with (output/name).open("xb") as f:
        f.write(data)
    meta={"name":name,"bytes":len(data),"sha256":sha(data),"git_blob_sha1":blob(data)}
    print("MEM01D5B4C3_FILE "+json.dumps(meta,sort_keys=True),flush=True)
    b64=base64.b64encode(data).decode("ascii")
    for i in range(0,len(b64),4096):
        print(f"MEM01D5B4C3_CHUNK {name} {i//4096:05d} {b64[i:i+4096]}",flush=True)
    print("MEM01D5B4C3_END "+name,flush=True)
    return meta


def main(output):
    output.mkdir(exist_ok=False)
    root=Path(__file__).resolve().parents[1]
    result,rows,pairs,diag=m.analyze(root)
    manifest=[]
    for level in m.LEVELS:
        value={"rows":[r for r in rows if r["level"]==level],
               "pairs":[r for r in pairs if r["level"]==level],
               "diagnostic_pairs":[r for r in diag if r["level"]==level]}
        raw=wire(value)+b"\n"
        data=gzip.compress(raw,compresslevel=9,mtime=0)
        if gzip.decompress(data)!=raw:
            raise RuntimeError("gzip round trip")
        meta=emit(output,level+"-controls.json.gz",data)
        manifest.append({**meta,"raw_bytes":len(raw),"raw_sha256":sha(raw),
                         "rows":len(value["rows"]),"pairs":len(value["pairs"]),"diagnostic_pairs":len(value["diagnostic_pairs"])})
    result["details"]=manifest
    emit(output,"summary.json",wire(result)+b"\n")
    print("MEM01D5B4C3_SUMMARY "+json.dumps({k:v for k,v in result.items() if k not in ("by_cut","by_stratum")},sort_keys=True),flush=True)
    print("MEM01D5B4C3_POSTHOC_ONLY; comparative_execution_allowed=False",flush=True)


if __name__=="__main__":
    if len(sys.argv)!=2:
        raise SystemExit("usage: analyze_mem_chr_01d5b4c3.py NEW_OUTPUT_DIRECTORY")
    main(Path(sys.argv[1]))
