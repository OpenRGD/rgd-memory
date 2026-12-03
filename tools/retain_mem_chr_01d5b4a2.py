"""Retain exact prior public audit ZIPs and current raw report, read-only CI.

The GitHub token is passed to curl only in trusted CI; never to policy workers.
Emit bounded base64 chunks, not credentials. The caller verifies and commits
the bytes separately. No scientific scoring.
"""
import base64
import hashlib
import gzip
import json
import os
from pathlib import Path
import subprocess
import sys
import zipfile

ARCHIVES={
    "baseline.zip":(15734701118,"f05976edd15aed37f9fa509f95afb5052faa4ba0bb91da18c89f92d52eb384cd",
                    "a18754348d2ed1be18d1fef6ac52e4eabfe8188b64701a7b3c679cfb7827059b",
                    "ebbb54bc24270de1f5885227168eb0b0e7fdea372cbf849edb4a1de0b12d9ba5"),
    "remediation-initial.zip":(15745717096,"e476191869f86e7c777c9a8c1886b919e61d2af9a4bdf1cd71195bdc9f2716b1",
                               "e3dd321eb6b21e72842b2a8ec3f67886a9e2b58c1af080e4f7062f92e982f389",
                               "4a3c36ffafb94b6550ec7d8aa2408538bdb131afcf45ba71554603850a60f1da")
}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def emit(name,data,extra):
    if not 0<len(data)<=524288:
        raise ValueError("archive bound")
    meta={"name":name,"bytes":len(data),"sha256":sha(data),
          "git_blob_sha1":hashlib.sha1(b"blob "+str(len(data)).encode("ascii")+b"\0"+data).hexdigest(),**extra}
    print("MEM01D5B4A2_ARCHIVE "+json.dumps(meta,sort_keys=True),flush=True)
    s=base64.b64encode(data).decode("ascii")
    for i in range(0,len(s),4096):
        print(f"MEM01D5B4A2_ARCHIVE_CHUNK {name} {i//4096:05d} {s[i:i+4096]}",flush=True)
    print("MEM01D5B4A2_ARCHIVE_END "+name,flush=True)


def main(current,target):
    target.mkdir(exist_ok=False)
    for name,(artifact,expected,report,summary) in ARCHIVES.items():
        path=target/name
        # No authorization header forwarded to a redirected foreign host;
        # curl's default is used, not --location-trusted.
        subprocess.run(["curl","--fail","--silent","--show-error","--location","--max-time","30",
                        "--header","Authorization: Bearer "+os.environ["GH_TOKEN"],
                        "https://api.github.com/repos/OpenRGD/rgd-memory/actions/artifacts/"+str(artifact)+"/zip",
                        "--output",str(path)],check=True)
        data=path.read_bytes()
        if sha(data)!=expected:
            raise ValueError("original ZIP digest mismatch")
        with zipfile.ZipFile(path) as z:
            if set(z.namelist())!={"report.json","summary.json"} or z.testzip() is not None:
                raise ValueError("original ZIP inventory")
            if sha(z.read("report.json"))!=report or sha(z.read("summary.json"))!=summary:
                raise ValueError("original entries digest mismatch")
        emit(name,data,{"source_artifact":artifact,"report_sha256":report,"summary_sha256":summary})
    # Lossless deterministic compression of this run's exact original report.
    # Do not claim it is the GitHub-generated artifact ZIP.
    raw=(current/"report.json").read_bytes()
    summary=(current/"summary.json").read_bytes()
    data=gzip.compress(raw,compresslevel=9,mtime=0)
    if gzip.decompress(data)!=raw:
        raise ValueError("gzip round trip")
    emit("remediation-final-report.json.gz",data,{"report_bytes":len(raw),
         "report_sha256":sha(raw),"summary_sha256":sha(summary)})


if __name__=="__main__":
    if len(sys.argv)!=3:
        raise SystemExit("usage: retain_mem_chr_01d5b4a2.py CURRENT_REPORT NEW_TEMP_DIR")
    main(Path(sys.argv[1]),Path(sys.argv[2]))
