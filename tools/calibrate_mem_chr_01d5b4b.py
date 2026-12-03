"""Sharded public development feasibility run; no experimental scoring."""
from pathlib import Path
import base64
import gzip
import hashlib
import json
import sys

from rgd_memory.research import mem_chr_01d5b4b as cal
from rgd_memory.research.mem_chr_01d5b3_ipc import strict,wire

ROOT=Path(__file__).resolve().parents[1]


def meta(data):
    return {"bytes":len(data),"sha256":cal.sha(data),
            "git_blob_sha1":hashlib.sha1(b"blob "+str(len(data)).encode("ascii")+b"\0"+data).hexdigest()}


def emit(label,data):
    if not 0<len(data)<=1024*1024:
        raise ValueError("evidence log bound")
    print("MEM01D5B4B_FILE "+json.dumps({"name":label,**meta(data)},sort_keys=True),flush=True)
    enc=base64.b64encode(data).decode("ascii")
    for i in range(0,len(enc),4096):
        print(f"MEM01D5B4B_CHUNK {label} {i//4096:05d} {enc[i:i+4096]}",flush=True)
    print("MEM01D5B4B_END "+label,flush=True)


def save(path,data):
    with path.open("xb") as f:
        f.write(data)


def shard(index,output):
    output.mkdir(parents=True,exist_ok=False)
    value=cal.run_shard(ROOT,index)
    raw=wire(value)+b"\n"
    if len(raw)>cal.MAX_RAW_SHARD:
        raise ValueError("raw shard bound")
    data=gzip.compress(raw,compresslevel=9,mtime=0)
    if gzip.decompress(data)!=raw:
        raise ValueError("compression mismatch")
    name=f"shard-{index:02d}.json.gz"
    record={"profile":cal.PROFILE,"shard":index,"name":name,
            "compressed":meta(data),"raw":meta(raw),"calibration_sha256":value["calibration_sha256"],
            "primary_rows":len(value["primary"]),"diagnostic_rows":len(value["diagnostic"])}
    save(output/name,data)
    save(output/"manifest.json",wire(record)+b"\n")
    print("MEM01D5B4B_SHARD "+json.dumps(record,sort_keys=True),flush=True)
    emit(name,data)


def aggregate(inputs,output):
    output.mkdir(parents=True,exist_ok=False)
    records={}
    values={}
    for manifest in sorted(inputs.glob("*/manifest.json")):
        record=strict(manifest.read_bytes().rstrip(b"\n"))
        i=record["shard"]
        if i in records or not 0<=i<cal.SHARDS or record["name"]!=f"shard-{i:02d}.json.gz":
            raise ValueError("shard manifest identity")
        data=(manifest.parent/record["name"]).read_bytes()
        if meta(data)!=record["compressed"]:
            raise ValueError("compressed digest")
        raw=gzip.decompress(data)
        if len(raw)>cal.MAX_RAW_SHARD or meta(raw)!=record["raw"]:
            raise ValueError("raw digest")
        value=strict(raw.rstrip(b"\n"))
        if value["calibration_sha256"]!=record["calibration_sha256"] or len(value["primary"])!=record["primary_rows"] or len(value["diagnostic"])!=record["diagnostic_rows"]:
            raise ValueError("shard manifest contents")
        records[i]=record
        values[i]=value
    if set(records)!=set(range(cal.SHARDS)):
        raise ValueError("incomplete shard inventory")
    report=cal.aggregate(ROOT,[values[i] for i in range(cal.SHARDS)])
    calibration=cal.derive(ROOT,cal.read_dev(ROOT))
    # Keep complete all-cycle structural input plus per-shard commitments.
    report["shards"]=[records[i] for i in range(cal.SHARDS)]
    report["calibration_sha256"]=cal.sha(wire(calibration)+b"\n")
    for name,value in (("summary.json",report),("calibration.json",calibration)):
        data=wire(value)+b"\n"
        save(output/name,data)
        emit(name,data)
    print("MEM01D5B4B_SUMMARY "+json.dumps({k:v for k,v in report.items()
          if k not in ("by_arm_and_level","by_stratum","shards")},sort_keys=True),flush=True)
    # Legitimate policy HOLD/error is kept as measurement evidence, never
    # interpreted as a successful calibration. The explicit gate controls GO.
    print("MEM01D5B4B_FEASIBILITY "+str(report["development_feasibility_pass"]),flush=True)


if __name__=="__main__":
    if len(sys.argv)==4 and sys.argv[1]=="shard":
        shard(int(sys.argv[2]),Path(sys.argv[3]))
    elif len(sys.argv)==4 and sys.argv[1]=="aggregate":
        aggregate(Path(sys.argv[2]),Path(sys.argv[3]))
    else:
        raise SystemExit("usage: calibrate_mem_chr_01d5b4b.py shard INDEX NEW_DIR | aggregate INPUT_DIR NEW_DIR")
