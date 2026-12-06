"""Export E27 observations, independently replayed archive and compact CI log."""
import gzip
import hashlib
import json
from pathlib import Path
import sys
from rgd_memory.research.mem_chr_01d5b4c4e27_audit import analyze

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
# Machine-readable compact summary. Full receipt/label evidence in artifact.
print("E27_SUMMARY",json.dumps({k:v for k,v in summary.items()
     if k not in ("total","by_cohort","hold_by_cycle","first_chain_hold","by_original_hold_phase",
                  "independent_archive_replay","runtime_observation")},sort_keys=True))
a=summary["independent_archive_replay"]
print("E27_REPLAY",json.dumps({k:v for k,v in a.items() if k not in ("label_work","accepted_calls")},sort_keys=True))
for k,v in summary["by_cohort"].items():
    print("E27_COHORT",k,json.dumps({a:b for a,b in v.items()
             if a not in ("model_calls_completed_only","exclusive_group_work_completed_only")},sort_keys=True))
print("E27_RUNTIME",json.dumps(summary["runtime_observation"],sort_keys=True))
for x in rows:
    print("E27_ROW",json.dumps({"life":x["life"],"arm":x["arm"],"cycle":x["cycle"],
         "full_work":x["observation"]["full_work"],"commit":x["commit_prediction"],
         "families":x["independent_replay"]["families"],"hashes":x["independent_replay"]["hashes"],
         "runtime":{k:v for k,v in x["runtime_observation"].items() if k not in ("cpu_ns","wall_ns")},
         "phases":{p["phase"]:p["observed_work"] for p in x["observation"]["phases"]}},sort_keys=True))
