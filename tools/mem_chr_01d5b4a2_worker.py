"""Staged, trusted worker. Imports precede Linux syscall lockdown."""
import ctypes
import errno
import os
import resource
import socket
import sys

sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from rgd_memory.research import mem_chr_01d5b4a2_policy as policy
from rgd_memory.research.mem_chr_01d5b4a2_accounting import Meter,Hold,need
from rgd_memory.research.mem_chr_01d5b3_ipc import receive,send,wire


def lockdown():
    if sys.platform!="linux" or os.uname().machine!="x86_64":
        raise RuntimeError("unsupported isolation platform")
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    resource.setrlimit(resource.RLIMIT_CPU,(5,5))
    resource.setrlimit(resource.RLIMIT_AS,(256*1024*1024,256*1024*1024))
    libc=ctypes.CDLL(None,use_errno=True)
    if libc.prctl(38,1,0,0,0)!=0:
        raise OSError("no_new_privs")
    lib=ctypes.CDLL("libseccomp.so.2")
    lib.seccomp_init.argtypes=[ctypes.c_uint32]
    lib.seccomp_init.restype=ctypes.c_void_p
    lib.seccomp_syscall_resolve_name.argtypes=[ctypes.c_char_p]
    lib.seccomp_syscall_resolve_name.restype=ctypes.c_int
    lib.seccomp_rule_add.argtypes=[ctypes.c_void_p,ctypes.c_uint32,ctypes.c_int,ctypes.c_uint]
    lib.seccomp_rule_add.restype=ctypes.c_int
    lib.seccomp_load.argtypes=[ctypes.c_void_p]
    lib.seccomp_load.restype=ctypes.c_int
    lib.seccomp_release.argtypes=[ctypes.c_void_p]
    ctx=lib.seccomp_init(0x00050000 | errno.EPERM)
    if not ctx:
        raise RuntimeError("seccomp init")
    allowed=("read","write","readv","writev","close","fstat","brk","mmap","munmap",
             "mremap","mprotect","madvise","rt_sigaction","rt_sigprocmask","rt_sigreturn",
             "sigaltstack","futex","clock_gettime","gettimeofday","getpid","gettid",
             "getrandom","sched_yield","exit","exit_group","restart_syscall")
    for name in allowed:
        nr=lib.seccomp_syscall_resolve_name(name.encode("ascii"))
        if nr<0 or lib.seccomp_rule_add(ctx,0x7fff0000,nr,0)!=0:
            raise RuntimeError("seccomp rule")
    resource.setrlimit(resource.RLIMIT_NOFILE,(3,3))
    if lib.seccomp_load(ctx)!=0:
        raise RuntimeError("seccomp load")
    lib.seccomp_release(ctx)


def port(ref,limit):
    send(1,{"kind":"source","ref":ref,"limit":limit})
    reply=receive(0)
    if set(reply)!={"kind","raw"} or reply["kind"]!="source_reply":
        raise RuntimeError("source reply shape")
    return None if reply["raw"] is None else reply["raw"].encode("ascii")


def probe(path):
    def check(fn):
        try:
            fn()
        except OSError as exc:
            return exc.errno==errno.EPERM
        return False
    def fork_probe():
        pid=os.fork()
        if pid==0:
            os._exit(0)
        os.waitpid(pid,0)
    return {"open_denied":check(lambda:open(path,"rb")),
            "list_denied":check(lambda:os.listdir(os.path.dirname(path))),
            "socket_denied":check(lambda:socket.socket(socket.AF_INET,socket.SOCK_STREAM)),
            "fork_denied":check(fork_probe),
            "exec_denied":check(lambda:os.execve("/bin/true",["true"],{})),
            "sentinel_env_absent":"MEMORY_EVAL_SENTINEL" not in os.environ,
            "generator_not_loaded":"rgd_memory.research.mem_chr_01d5b1" not in sys.modules,
            "oracle_not_loaded":"rgd_memory.research.mem_chr_01d5b3_oracle" not in sys.modules}


def diagnostic(request):
    raw=request["prior"].encode("ascii")
    cap=request["capacity"]
    m=Meter(cap,diagnostic=True)
    qraw=wire(request["queries"])
    praw=wire(request["packet"])
    m.base_scratch=len(raw)+len(qraw)+len(praw)
    m.scratch()
    s=m.decode(raw,16384)
    queries=m.decode(qraw,4096)
    p=m.decode(praw,4096)
    policy.validate_state(s,m)
    need(p["scope"]==s["scope"] and p["cycle"]==s["cycle"]
         and p["eligible_refs"]==s["eligible_refs"],"diagnostic scope")
    readable=set(p["source_readable_refs"])
    need(readable<=set(s["eligible_refs"]),"diagnostic readable")
    current=raw
    stop=None
    try:
        for q in queries:
            m.charge(operation_attempt=1,world_predicate_test=s["world_count"])
            status=policy.dep.classify(policy.local_worlds(s,m),q["truth"])
            if status!="UNKNOWN":
                continue
            for ref in sorted(r for r in readable if r.startswith("f-")):
                if ref in policy.exact_refs(s,m):
                    continue
                rec=m.read_source(port,ref)
                if rec is None:
                    continue
                policy.validate_factor(s,p,rec,readable,m)
                need(rec["ref"]==ref,"diagnostic source ref")
                m.scratch(2*len(current)+1024)
                trial=policy.invalidate(policy.add_factor(s,rec,m),m)
                size=m.size(trial)
                m.scratch(len(current),size)
                if size>cap:
                    continue
                m.charge(world_predicate_test=s["world_count"])
                answer=policy.dep.classify(policy.local_worlds(trial,m),q["truth"])
                need(answer!="INCONSISTENT_INPUT","diagnostic conflict")
                candidate=m.encode(trial)
                s,current=trial,candidate
                if answer in ("PROVED_TRUE","PROVED_FALSE"):
                    break
    except Hold as exc:
        if str(exc) not in ("WORK_BUDGET","SOURCE_BUDGET","SCRATCH_BUDGET"):
            raise
        stop=str(exc)
    return {"status":"READY","state":current.decode("ascii"),"receipt":m.receipt(len(current)),
            "optional_stop":stop}


def main():
    lockdown()
    send(1,{"kind":"ready","sandbox":"linux-x86_64-seccomp-v1","pid":os.getpid()})
    request=receive(0)
    mode=request["mode"]
    if mode=="probe":
        result=probe(request["sentinel"])
    elif mode=="diagnostic":
        result=diagnostic(request)
    else:
        if mode=="init":
            r=policy.initial_state(request["arm"],request["header"],request["capacity"])
        elif mode=="step":
            r=policy.step(request["prior"].encode("ascii"),request["packet"].encode("ascii"),
                          request["capacity"],mandatory=frozenset(request["mandatory"]),port=port)
        else:
            raise RuntimeError("unsupported mode")
        result={"status":r.status,"state":None if r.state is None else r.state.decode("ascii"),
                "receipt":r.receipt,"reason":r.reason}
    send(1,{"kind":"result","result":result})


if __name__=="__main__":
    try:
        main()
    except Exception:
        os._exit(74)
