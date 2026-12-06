"""Fresh trusted diagnostic worker. No generator, oracle or target services.

Staged imports precede the retained B.3 seccomp lockdown. Only getrusage
is added to the existing syscall allowlist, for exploratory process peaks.
No source port, persistent state or accepted diagnostic result escapes.
"""
import ctypes
import errno
import gc
import hashlib
import os
import resource
import socket
import statistics
import sys
import time
import tracemalloc

sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from rgd_memory.research import mem_chr_01d5b4c4e27 as lab
from rgd_memory.research.mem_chr_01d5b4c4e2_meter import PhaseMeter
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
             "getrandom","getrusage","sched_yield","exit","exit_group","restart_syscall")
    for name in allowed:
        nr=lib.seccomp_syscall_resolve_name(name.encode("ascii"))
        if nr<0 or lib.seccomp_rule_add(ctx,0x7fff0000,nr,0)!=0:
            raise RuntimeError("seccomp rule")
    resource.setrlimit(resource.RLIMIT_NOFILE,(3,3))
    if lib.seccomp_load(ctx)!=0:
        raise RuntimeError("seccomp load")
    lib.seccomp_release(ctx)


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



def need(ok,msg):
    if not ok:
        raise ValueError(msg)


def usage():
    r=resource.getrusage(resource.RUSAGE_SELF)
    return {"peak_rss_bytes":r.ru_maxrss*1024,
            "minor_faults":r.ru_minflt,"major_faults":r.ru_majflt,
            "voluntary_context_switches":r.ru_nvcsw,"involuntary_context_switches":r.ru_nivcsw}


def same(plain,other):
    need(plain["status"]==other["status"] and plain["reason"]==other["reason"] and
         plain["phases"]==other["phases"] and plain["hypothetical"]==other["hypothetical"] and
         plain["counts"]==other["counts"] and plain["full_work"]==other["full_work"] and
         plain["scratch_highwater"]==other["scratch_highwater"] and
         not any(other[k] for k in ("accepted_state","chain_continuation","policy_consumption",
             "allocation_executed","recovery_executed","source_attempts","source_bytes",
             "comparative_execution_allowed","resource_conformance")),"diagnostic replay")


def timed(fn,prior,packet):
    w=time.perf_counter_ns()
    c=time.process_time_ns()
    thread=time.thread_time_ns()
    report=fn(prior,packet).report
    thread_cpu=time.thread_time_ns()-thread
    process_cpu=time.process_time_ns()-c
    wall=time.perf_counter_ns()-w
    return report,{"cpu_ns":thread_cpu,"process_cpu_ns":process_cpu,"wall_ns":wall}


def phase_sample(prior,packet):
    """Separate high-overhead profiling pass; never included in plain timing."""
    begin=PhaseMeter.begin.__code__
    end=PhaseMeter.end.__code__
    active=None
    phases=[]
    def profile(frame,event,arg):
        nonlocal active
        if frame.f_code is begin and event=="call":
            need(active is None,"profile nested phase")
            active=(frame.f_locals["name"],time.thread_time_ns(),time.process_time_ns(),time.perf_counter_ns())
        elif frame.f_code is end and event=="return":
            need(active is not None,"profile unmatched phase")
            phases.append({"phase":active[0],"cpu_ns":time.thread_time_ns()-active[1],
                           "process_cpu_ns":time.process_time_ns()-active[2],
                           "wall_ns":time.perf_counter_ns()-active[3]})
            active=None
    sys.setprofile(profile)
    try:
        report,elapsed=timed(lab.observe_plain,prior,packet)
    finally:
        sys.setprofile(None)
    need(active is None and [p["phase"] for p in phases]==[p["phase"] for p in report["phases"]],
         "profile phase inventory")
    return report,elapsed,phases


def checkpoint(stage):
    # The worker is blocked on the existing IPC channel; the parent reads
    # only this disposable process's /proc status, outside timing windows.
    send(1,{"kind":"checkpoint","stage":stage})
    need(receive(0)=={"kind":"ack","stage":stage},"checkpoint ack")


def clocks():
    import math
    return {k:{"implementation":time.get_clock_info(k).implementation,
               "resolution_ns":max(1,math.ceil(time.get_clock_info(k).resolution*1e9)),
               "monotonic":time.get_clock_info(k).monotonic}
            for k in ("perf_counter","process_time","thread_time")}


def measure(request):
    need(set(request)=={"mode","prior","packet"} and request["mode"]=="measure",
         "fixed worker request")
    need(type(request["prior"]) is str and type(request["packet"]) is str,
         "canonical input type")
    prior=request["prior"].encode("ascii")
    packet=request["packet"].encode("ascii")
    need(0<len(prior)<=4096 and 0<len(packet)<=4096,"worker input bound")
    initial=usage()
    cold,cold_time=timed(lab.observe_plain,prior,packet)
    # Any secondary censor/fault remains visible and gets no timing fit.
    if cold["status"]!="OBSERVED":
        return {"report":cold,"measurement_status":"CENSORED_OR_FAULT",
                "cold":cold_time,"usage_before":initial,"usage_after_plain":usage()}
    warmup=lab.observe_plain(prior,packet).report
    same(cold,warmup)
    del warmup
    samples=[]
    for _ in range(5):
        gc.collect()
        report,sample=timed(lab.observe_plain,prior,packet)
        same(cold,report)
        samples.append(sample)
        del report
    plain_usage=usage()
    checkpoint("after_plain")
    gc.collect()
    tracemalloc.start()
    try:
        trace=lab.observe_plain(prior,packet).report
        _,peak=tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    same(cold,trace)
    del trace
    trace_usage=usage()
    checkpoint("after_trace")
    gc.collect()
    profiled,profiled_time,phases=phase_sample(prior,packet)
    same(cold,profiled)
    del profiled
    gc.collect()
    attributed,attributed_time=timed(lab.observe,prior,packet)
    same(cold,attributed)
    del attributed
    checkpoint("after_all")
    return {"report":cold,"measurement_status":"COMPLETE","cold":cold_time,
            "warm":samples,"warm_cpu_median_ns":statistics.median(s["cpu_ns"] for s in samples),
            "warm_wall_median_ns":statistics.median(s["wall_ns"] for s in samples),
            "python_traced_peak_bytes":peak,"profiled_elapsed":profiled_time,
            "phase_profile":phases,"attributed_elapsed":attributed_time,
            "usage_before":initial,"usage_after_plain":plain_usage,
            "usage_after_trace":trace_usage,"usage_after_all":usage(),
            "equal_repetitions":9,"accepted_state":False}


def main():
    # Only this disposable worker's priority and optional CPU affinity change.
    need(len(sys.argv)==3,"worker launch args")
    cpu=int(sys.argv[1])
    nice=int(sys.argv[2])
    need(-1<=cpu and 0<=nice<=19,"worker scheduling")
    if cpu>=0:
        need(cpu in os.sched_getaffinity(0),"CPU outside current affinity")
        os.sched_setaffinity(0,{cpu})
    if nice:
        os.nice(nice)
    affinity=sorted(os.sched_getaffinity(0))
    priority=os.nice(0)
    clock_info=clocks()
    lockdown()
    send(1,{"kind":"ready","sandbox":"linux-x86_64-seccomp-e28-v1",
            "pid":os.getpid(),"affinity":affinity,"nice":priority,"clocks":clock_info})
    request=receive(0)
    if request.get("mode")=="probe":
        need(set(request)=={"mode","sentinel"},"probe shape")
        result=probe(request["sentinel"])
    else:
        result=measure(request)
    send(1,{"kind":"result","result":result})


if __name__=="__main__":
    try:
        main()
    except Exception as exc:
        # Diagnostic fault type only; no state, secrets or trace escape.
        try:
            send(1,{"kind":"fault","error_type":type(exc).__name__,"detail":str(exc)[:160]})
        except Exception:
            pass
        os._exit(74)
