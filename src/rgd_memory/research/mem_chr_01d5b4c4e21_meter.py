"""E2.1 additive shared-meter tariffs; no modification of the E2 table."""
from .mem_chr_01d5b4c4e2_meter import PhaseMeter, current, need
from .mem_chr_01d5b4c4e2_tariffs import MODEL as E2_MODEL

EXTRA = {
  "e21.compare": {
    "fixed_scalar": 8,
    "unit_scalar": 1,
    "unit_read": 0,
    "unit_write": 0
  },
  "e21.own": {
    "fixed_scalar": 32,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "e21.copy": {
    "fixed_scalar": 16,
    "unit_scalar": 4,
    "unit_read": 0,
    "unit_write": 0
  },
  "e21.compose": {
    "fixed_scalar": 32,
    "unit_scalar": 0,
    "unit_read": 1,
    "unit_write": 0
  },
  "e21.event": {
    "fixed_scalar": 16,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "e21.alias": {
    "fixed_scalar": 24,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  }
}
EXTRA.update({
  "e21.lex": {
    "fixed_scalar": 32,
    "unit_scalar": 2,
    "unit_read": 1,
    "unit_write": 0
  },
  "e21.token": {
    "fixed_scalar": 4,
    "unit_scalar": 1,
    "unit_read": 0,
    "unit_write": 0
  },
  "e21.project": {
    "fixed_scalar": 384,
    "unit_scalar": 8,
    "unit_read": 0,
    "unit_write": 0
  },
  "e21.stream": {
    "fixed_scalar": 32,
    "unit_scalar": 8,
    "unit_read": 0,
    "unit_write": 0
  },
  "e21.lookup": {
    "fixed_scalar": 16,
    "unit_scalar": 1,
    "unit_read": 0,
    "unit_write": 0
  },
  "e21.view": {
    "fixed_scalar": 64,
    "unit_scalar": 8,
    "unit_read": 0,
    "unit_write": 0
  }
})
EXTRA.update({
  "e21.node": {
    "fixed_scalar": 8,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "e21.atom_static": {
    "fixed_scalar": 8,
    "unit_scalar": 0,
    "unit_read": 1,
    "unit_write": 0
  },
  "e21.atom_dynamic": {
    "fixed_scalar": 16,
    "unit_scalar": 2,
    "unit_read": 1,
    "unit_write": 0
  },
  "e21.atom_hit": {
    "fixed_scalar": 8,
    "unit_scalar": 0,
    "unit_read": 1,
    "unit_write": 0
  },
  "e21.part": {
    "fixed_scalar": 4,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  }
})
MODEL = {**E2_MODEL, **EXTRA}
need(not (set(E2_MODEL) & set(EXTRA)), "overlapping tariffs")


class EnvelopeMeter(PhaseMeter):
    def __init__(self,cap,work_limit):
        super().__init__(cap,work_limit)
        self.generation=0
        self.atoms={}
        self.atom_bytes=0
        self.support_pool={}
        self.support_bytes=0

    def begin(self,name):
        row=super().begin(name)
        row["envelope_events"]=[]
        row["stream_events"]=[]
        row["atom_bytes_before"]=self.atom_bytes
        row["atom_entries_before"]=len(self.atoms)
        row["atom_events"]=[]
        row["fragment_events"]=[]
        return row

    def end(self):
        self.row.update(atom_bytes_after=self.atom_bytes,
                        atom_entries_after=len(self.atoms))
        return super().end()

    def model(self,label,units=1):
        need(type(units) is int and units>=0 and label in MODEL,
             "modeled operation domain")
        row=self.row
        need(row is not None and not self.in_model,"model phase")
        x=row["model"].setdefault(label,{"attempted_calls":0,"attempted_units":0,
                "accepted_calls":0,"accepted_units":0,"failed_after_admission":0})
        x["attempted_calls"]+=1
        x["attempted_units"]+=units
        t=MODEL[label]
        self.in_model=True
        try:
            self.charge(scalar_operation=t["fixed_scalar"]+units*t["unit_scalar"],
                        read_byte=units*t["unit_read"],
                        write_byte=units*t["unit_write"])
        finally:
            self.in_model=False
        x["accepted_calls"]+=1
        x["accepted_units"]+=units

    def mark(self,kind,generation):
        self.model("e21.event")
        need(type(generation) is int and 0<=generation<=12,"generation")
        self.row["envelope_events"].append({"kind":kind,"generation":generation})

    def own(self,name,n,generation):
        self.model("e21.own")
        need(type(generation) is int and 0<=generation<=12 and
             type(n) is int and 0<n<=16384,"owned envelope bound")
        self.retain(n)
        self.row["envelope_events"].append({"kind":"OWN","name":name,
                                            "generation":generation,"bytes":n})


def exact(a,b):
    """Type-strict equality over finite owned JSON values. No digest identity."""
    m=current()
    m.model("e21.compare",0)
    if type(a) is not type(b):
        return False
    if a is b:
        return True
    if type(a) is str:
        m.model("e21.compare",len(a)+len(b))
        return a==b
    if type(a) is int:
        m.model("e21.compare",32)
        return a==b
    if type(a) in (bool,type(None)):
        return a==b
    if type(a) is list:
        m.model("e21.compare",len(a)+len(b))
        return len(a)==len(b) and all(exact(x,y) for x,y in zip(a,b))
    if type(a) is dict:
        m.model("e21.compare",len(a)+len(b))
        if len(a)!=len(b):
            return False
        for k,v in a.items():
            need(type(k) is str,"owned JSON key")
            m.model("e21.compare",2*len(k))
            if k not in b or not exact(v,b[k]):
                return False
        return True
    raise ValueError("unsupported owned JSON value")


def array(parts,limit):
    """Only private, already canonical JSON fragments; never caller input."""
    m=current()
    need(type(parts) is tuple and 1<=len(parts)<=4 and
         all(type(x) is bytes and x for x in parts),"canonical fragments")
    n=2+len(parts)-1+sum(len(x) for x in parts)
    need(n<=limit,"framing bound")
    m.model("e21.compose",n)
    m.model("emit.bytes",n)
    m.reserve(2*n)
    raw=b"["+b",".join(parts)+b"]"
    need(len(raw)==n,"framing size")
    return raw
