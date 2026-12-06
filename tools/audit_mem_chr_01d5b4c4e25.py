"""Export original diagnostic observations and independent summary."""
import gzip
import hashlib
import json
from pathlib import Path
import sys
from rgd_memory.research.mem_chr_01d5b4c4e25_audit import analyze

root=Path(__file__).resolve().parents[1]
artifact=Path(sys.argv[1])
out=Path(sys.argv[2])
out.mkdir(parents=True,exist_ok=True)
summary,rows=analyze(root,artifact)
raw=json.dumps(rows,sort_keys=True,separators=(",",":")).encode()
compressed=gzip.compress(raw,mtime=0)
(out/"rows.json.gz").write_bytes(compressed)
summary["raw_sha256"]=hashlib.sha256(raw).hexdigest()
summary["gzip_sha256"]=hashlib.sha256(compressed).hexdigest()
(out/"summary.json").write_text(json.dumps(summary,sort_keys=True,indent=2)+"\n")
# Keep CI log concise; full label and group decomposition in summary file.
print("E25_SUMMARY",json.dumps({k:v for k,v in summary.items()
     if k not in ("total","by_cohort","hold_by_cycle","first_chain_hold","by_original_hold_phase")},sort_keys=True))
for k,v in summary["by_cohort"].items():
    print("E25_COHORT",k,json.dumps({a:b for a,b in v.items()
             if a not in ("model_calls_completed_only","exclusive_group_work_completed_only")},sort_keys=True))
for k,v in summary["hold_by_cycle"].items():
    print("E25_CYCLE",k,json.dumps({a:b for a,b in v.items()
             if a not in ("model_calls_completed_only","exclusive_group_work_completed_only")},sort_keys=True))

for k,v in summary["by_original_hold_phase"].items():
    print("E25_ORIGINAL_PHASE",k,json.dumps({a:b for a,b in v.items()
             if a not in ("model_calls_completed_only","exclusive_group_work_completed_only")},sort_keys=True))
