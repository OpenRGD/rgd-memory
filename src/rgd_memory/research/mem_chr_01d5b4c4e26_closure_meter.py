"""Additive E26 work ledger. All historical rates retained."""
from .mem_chr_01d5b4c4e25_closure_meter import ClosureMeter, MODEL as E25_MODEL
from .mem_chr_01d5b4c4e2_meter import need
EXTRA = {
  "e26.borrow_span": {
    "fixed_scalar": 32,
    "unit_scalar": 6,
    "unit_read": 0,
    "unit_write": 0
  },
  "e26.fixed_numeric": {
    "fixed_scalar": 32,
    "unit_scalar": 8,
    "unit_read": 0,
    "unit_write": 0
  },
  "e26.plan_fragment": {
    "fixed_scalar": 16,
    "unit_scalar": 4,
    "unit_read": 0,
    "unit_write": 0
  },
  "e26.native_domain": {
    "fixed_scalar": 32,
    "unit_scalar": 4,
    "unit_read": 0,
    "unit_write": 0
  },
  "e26.event": {
    "fixed_scalar": 16,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  }
}
EXTRA.update({
  "e26.owned_lookup": {
    "fixed_scalar": 12,
    "unit_scalar": 4,
    "unit_read": 0,
    "unit_write": 0
  },
  "e26.owned_bind": {
    "fixed_scalar": 24,
    "unit_scalar": 6,
    "unit_read": 0,
    "unit_write": 0
  },
  "e26.owned_array": {
    "fixed_scalar": 32,
    "unit_scalar": 8,
    "unit_read": 0,
    "unit_write": 0
  }
})
MODEL = {**E25_MODEL, **EXTRA}
need(not(set(E25_MODEL)&set(EXTRA)),"overlap")
class NineMeter(ClosureMeter):
    def begin(self,name):
        row=super().begin(name)
        row["nine_events"]=[]
        return row

    def model(self,label,units=1):
        if label not in EXTRA:
            return super().model(label,units)
        need(type(units) is int and units>=0 and self.row is not None
             and not self.in_model,"nine-life tariff domain")
        x=self.row["model"].setdefault(label,{"attempted_calls":0,"attempted_units":0,
                "accepted_calls":0,"accepted_units":0,"failed_after_admission":0})
        x["attempted_calls"]+=1
        x["attempted_units"]+=units
        t=EXTRA[label]
        self.in_model=True
        try:
            self.charge(scalar_operation=t["fixed_scalar"]+units*t["unit_scalar"],
                        read_byte=units*t["unit_read"],write_byte=units*t["unit_write"])
        finally:
            self.in_model=False
        x["accepted_calls"]+=1
        x["accepted_units"]+=units

    def nine(self,kind,cycle,**extra):
        self.model("e26.event")
        need(type(cycle) is int and 0<=cycle<=12,"nine event cycle")
        self.row["nine_events"].append({"kind":kind,"cycle":cycle,**extra})
