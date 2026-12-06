#!/usr/bin/env python3
"""Bind a complete reviewed calibration archive to an out-of-sample lock.

No signature or authority is inferred from the supplied review reference.
Review actual measurements and approve objectives BEFORE using this tool.
"""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from rgd_memory.research import mem_chr_01d5b4c4e28_protocol as protocol
from rgd_memory.research.mem_chr_01d5b3_ipc import wire

def sha(b):
    return hashlib.sha256(b).hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--calibration",type=Path,required=True)
    p.add_argument("--review-reference",required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    need=protocol.need
    sraw=(a.calibration/"summary.json").read_bytes()
    s=json.loads(sraw)
    m=json.loads((a.calibration/"manifest.json").read_text())
    raw=(a.calibration/"rows.json.gz").read_bytes()
    decoded=gzip.decompress(raw)
    parts=json.loads((a.calibration/"split.json").read_text())
    need(s["profile"]=="E28-hardware-measurement-v2" and s["split"]=="calibration" and
         s["measurement_complete"] is True and s["primary_clock_quality_pass"] is True and
         s["rows"]==s["complete"]==800 and
         s["target_hardware_match"] is True and
         m["summary_sha256"]==sha(sraw) and m["rows_gzip_sha256"]==sha(raw) and
         m["rows_raw_sha256"]==sha(decoded) and s["split_sha256"]==sha(wire(parts)) and
         s["rows_gzip_sha256"]==sha(raw) and s["rows_raw_sha256"]==sha(decoded),
         "complete target calibration custody")
    rows=json.loads(decoded)
    need(len(rows)==800 and {(r["life"],r["arm"],r["cycle"]) for r in rows}==
         set(protocol.inventory(parts,"calibration")),"calibration split identity")
    model=protocol.fit(rows)
    need(model==s["calibration_fit"],"recomputed fit")
    need(bool(a.review_reference.strip()) and not a.out.exists(),"review reference/new lock required")
    lock={"profile":"E28-validation-lock-v1","calibration_summary_sha256":sha(sraw),
          "calibration_rows_sha256":sha(raw),"model":model,"split_sha256":s["split_sha256"],
          "measurement_head":s["execution_head"],"environment_identity":s["environment_identity"],
          "worker_schedule":s["worker_schedule"],"protocol_sha256":s["protocol_sha256"],
          "tariff_sha256":s["tariff_sha256"],"review_reference":a.review_reference}
    with a.out.open("x") as f:
        json.dump(lock,f,sort_keys=True,indent=2);f.write("\n")
    print("Frozen validation lock SHA256:",sha(a.out.read_bytes()))

if __name__=="__main__":
    main()
