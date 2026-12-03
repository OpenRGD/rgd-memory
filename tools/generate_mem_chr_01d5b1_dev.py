"""Export the fixed public development cohort. No test mode or arm runner."""
from pathlib import Path
import base64
import hashlib
import json
import sys

from rgd_memory.research import mem_chr_01d5b1 as g


def main():
    if len(sys.argv)!=2:
        raise SystemExit("usage: generate_mem_chr_01d5b1_dev.py NEW_OUTPUT_DIRECTORY")
    output=Path(sys.argv[1])
    output.mkdir(parents=False,exist_ok=False)
    policy=output/"policy"
    evaluator=output/"evaluator"
    policy.mkdir()
    evaluator.mkdir()
    lives=g.development_cohort()
    manifest=g.manifest(lives)
    for public,private in lives:
        name=public["life"]+".json"
        for folder,value in ((policy,public),(evaluator,private)):
            with (folder/name).open("xb") as f:
                f.write(g.wire(value)+b"\n")
    for row in manifest["files"]:
        for folder,field in ((policy,"policy_sha256"),(evaluator,"evaluator_sha256")):
            if g.sha((folder/(row["life"]+".json")).read_bytes())!=row[field]:
                raise RuntimeError("export byte mismatch")
    raw=g.wire(manifest)+b"\n"
    with (output/"manifest.json").open("xb") as f:
        f.write(raw)
    print("MEM01D5B1_SUMMARY "+json.dumps({k:v for k,v in manifest.items() if k!="files"},sort_keys=True))
    print("MEM01D5B1_RAW "+json.dumps({"bytes":len(raw),"sha256":g.sha(raw),
        "git_blob_sha1":hashlib.sha1(b"blob "+str(len(raw)).encode("ascii")+b"\0"+raw).hexdigest()},sort_keys=True))
    data=base64.b64encode(raw).decode("ascii")
    for i in range(0,len(data),4096):
        print(f"MEM01D5B1_CHUNK {i//4096:05d} {data[i:i+4096]}")
    print("MEM01D5B1_END")


if __name__=="__main__":
    main()
