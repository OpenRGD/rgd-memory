"""Bounded local frame protocol, no application policy."""
import json
import os
import struct

MAX_FRAME=100000


def wire(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True,
                      allow_nan=False).encode("ascii")


def strict(raw):
    def pairs(items):
        if len(dict(items))!=len(items):
            raise ValueError("duplicate key")
        return dict(items)
    def invalid(_):
        raise ValueError("nonfinite")
    value=json.loads(raw.decode("ascii"),object_pairs_hook=pairs,parse_constant=invalid)
    if wire(value)!=raw:
        raise ValueError("noncanonical IPC")
    return value


def frame(value):
    raw=wire(value)
    if not 0<len(raw)<=MAX_FRAME:
        raise ValueError("IPC frame bound")
    return struct.pack(">I",len(raw))+raw


def read_exact(fd,n):
    out=bytearray()
    while len(out)<n:
        b=os.read(fd,n-len(out))
        if not b:
            raise EOFError("IPC ended")
        out.extend(b)
    return bytes(out)


def receive(fd):
    n=struct.unpack(">I",read_exact(fd,4))[0]
    if not 0<n<=MAX_FRAME:
        raise ValueError("IPC frame bound")
    return strict(read_exact(fd,n))


def send(fd,value):
    raw=frame(value)
    while raw:
        n=os.write(fd,raw)
        if n<=0:
            raise EOFError("IPC write")
        raw=raw[n:]
