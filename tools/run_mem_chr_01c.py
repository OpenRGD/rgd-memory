"""Execute frozen 01B exactly once per invocation; preserve raw outcome.

Public synthetic fixtures only. The caller provides a clean exact checkout
and a fresh output directory. No History, external service, or hardware.
"""
from pathlib import Path
import base64
import hashlib
import json
import os
import platform
import subprocess
import sys

FROZEN = "ba6d217d90e078fb500929a22b3561193b6d2175"
TREE = "94f5de07781b0490b558519ff4ee3bee7bc4991c"
PINS = {
    "docs/research/MEM_CHR_01B_PROTOCOL.md": "953e62e70d7f265172f2234660735791ac430a2c",
    "research/mem_chr_01b/fixtures.json": "b8e36f9212c6e3142c618c6ee3b71224940a369b",
    "research/mem_chr_01b/oracle_expectations.json": "b4dd4bd40926cfd477cc302c35cb34c5e12f0925",
    "src/rgd_memory/research/mem_chr_01b.py": "9ebc750080d76c4446bbe34de2b48683ecaebb31",
}


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()


def metadata(p):
    data = p.read_bytes()
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
            "git_blob_sha1": hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()}


def emit(path):
    # Retain exact bytes through the read-only workflow log as well as artifact.
    payload = base64.b64encode(path.read_bytes()).decode("ascii")
    print("MEM01C_FILE " + path.name + " " + json.dumps(metadata(path), sort_keys=True), flush=True)
    for i in range(0, len(payload), 4096):
        print(f"MEM01C_CHUNK {path.name} {i//4096:05d} {payload[i:i+4096]}", flush=True)
    print("MEM01C_END " + path.name, flush=True)


def main():
    if len(sys.argv) != 3:
        raise SystemExit("usage: run_mem_chr_01c.py FROZEN_CHECKOUT NEW_OUTPUT_DIR")
    root, out = (Path(arg).resolve() for arg in sys.argv[1:])
    check(git(root, "rev-parse", "HEAD") == FROZEN, "wrong study checkout")
    check(git(root, "rev-parse", "HEAD^{tree}") == TREE, "wrong study tree")
    check(not git(root, "status", "--porcelain", "--untracked-files=all"), "dirty study checkout")
    input_metadata = {}
    for path, expected in PINS.items():
        input_metadata[path] = metadata(root / path)
        check(input_metadata[path]["git_blob_sha1"] == expected, "frozen input mismatch: " + path)
    out.mkdir(mode=0o700, parents=False, exist_ok=False)
    env = {**os.environ, "PYTHONPATH": "src", "PYTHONDONTWRITEBYTECODE": "1",
           "PYTHONHASHSEED": "0", "LC_ALL": "C.UTF-8"}
    command = [sys.executable, "-m", "rgd_memory.research.mem_chr_01b", "--execute",
               "--output", str(out / "results.json")]
    # Preserve a failed study, including stdout/stderr. Never rewrite the result.
    with (out / "stdout.txt").open("xb") as stdout, (out / "stderr.txt").open("xb") as stderr:
        run = subprocess.run(command, cwd=root, env=env, stdout=stdout, stderr=stderr,
                             timeout=60, check=False)
    audit_exit = None
    if (out / "results.json").is_file():
        with (out / "audit_stdout.txt").open("xb") as stdout, (out / "audit_stderr.txt").open("xb") as stderr:
            ar = subprocess.run([sys.executable, str(Path(__file__).with_name("audit_mem_chr_01c.py")),
                                 str(root), str(out / "results.json"), str(out / "audit.json")],
                                env=env, stdout=stdout, stderr=stderr, timeout=60, check=False)
            audit_exit = ar.returncode
    manifest = {"profile": "mem-chr-01c-execution-v1", "synthetic_only": True,
                "frozen_commit": FROZEN, "frozen_tree": TREE, "frozen_inputs": input_metadata,
                "harness_commit": git(Path(__file__).resolve().parents[1], "rev-parse", "HEAD"),
                "runner": {"python": sys.version, "platform": platform.platform(),
                           "os_release": Path("/etc/os-release").read_text() if Path("/etc/os-release").is_file() else None,
                           "github_run_id": os.environ.get("GITHUB_RUN_ID"),
                           "github_run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT")},
                "command": command, "study_exit_code": run.returncode, "audit_exit_code": audit_exit,
                "checkout_unchanged": not git(root, "status", "--porcelain", "--untracked-files=all"),
                "files": {p.name: metadata(p) for p in sorted(out.iterdir()) if p.is_file()},
                "review": "same-assistant preflight and independent implementation audit; external review pending"}
    with (out / "execution.json").open("x", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, sort_keys=True)
        f.write("\n")
    for p in sorted(out.iterdir()):
        if p.is_file():
            emit(p)
    print("MEM01C_SUMMARY " + json.dumps({"study_exit_code": run.returncode,
          "audit_exit_code": audit_exit, "checkout_unchanged": manifest["checkout_unchanged"],
          "file_count": len(list(out.iterdir()))}), flush=True)
    return 0 if run.returncode == 0 and audit_exit == 0 and manifest["checkout_unchanged"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
