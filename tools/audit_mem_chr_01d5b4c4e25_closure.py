"""Preserve the complete fixed public matrix and its negative evidence."""
import gzip
import hashlib
import json
from pathlib import Path
import sys
from rgd_memory.research.mem_chr_01d5b4c4e25_closure_audit import analyze

root=Path(__file__).resolve().parents[1]
artifact=Path(sys.argv[1])
source_artifact=Path(sys.argv[2])
out=Path(sys.argv[3])
out.mkdir(parents=True,exist_ok=True)
summary,rows=analyze(root,artifact,source_artifact)
detail=json.dumps(rows,sort_keys=True,separators=(",",":")).encode()
compressed=gzip.compress(detail,mtime=0)
(out/"rows.json.gz").write_bytes(compressed)
summary["raw_sha256"]=hashlib.sha256(detail).hexdigest()
summary["gzip_sha256"]=hashlib.sha256(compressed).hexdigest()
(out/"summary.json").write_text(json.dumps(summary,sort_keys=True,indent=2)+"\n")
print(json.dumps(summary,sort_keys=True))
