"""Additive closure ledger; no historical tariff modified."""
from .mem_chr_01d5b4c4e24_meter import FusionMeter, MODEL as E24_MODEL
from .mem_chr_01d5b4c4e2_meter import need
EXTRA = {
  "e24.support_recipe": {
    "fixed_scalar": 32,
    "unit_scalar": 6,
    "unit_read": 0,
    "unit_write": 0
  },
  "e24.token_lookup": {
    "fixed_scalar": 8,
    "unit_scalar": 1,
    "unit_read": 0,
    "unit_write": 0
  },
  "e24.token_store": {
    "fixed_scalar": 24,
    "unit_scalar": 1,
    "unit_read": 0,
    "unit_write": 0
  },
  "e24.delimiter": {
    "fixed_scalar": 0,
    "unit_scalar": 3,
    "unit_read": 0,
    "unit_write": 0
  },
  "e24.lex_integer": {
    "fixed_scalar": 8,
    "unit_scalar": 1,
    "unit_read": 0,
    "unit_write": 0
  },
  "e25.domain_walk": {
    "fixed_scalar": 64,
    "unit_scalar": 2,
    "unit_read": 0,
    "unit_write": 0
  },
  "e25.object_order": {
    "fixed_scalar": 16,
    "unit_scalar": 1,
    "unit_read": 0,
    "unit_write": 0
  },
  "e25.token_lookup": {
    "fixed_scalar": 16,
    "unit_scalar": 1,
    "unit_read": 0,
    "unit_write": 0
  },
  "e25.record_fields": {
    "fixed_scalar": 32,
    "unit_scalar": 6,
    "unit_read": 0,
    "unit_write": 0
  },
  "e25.hash_copy": {
    "fixed_scalar": 192,
    "unit_scalar": 8,
    "unit_read": 0,
    "unit_write": 0
  },
  "e25.closure_check": {
    "fixed_scalar": 64,
    "unit_scalar": 4,
    "unit_read": 0,
    "unit_write": 0
  }
}
EXTRA.update({
  "e25.retire_delta": {
    "fixed_scalar": 32,
    "unit_scalar": 1,
    "unit_read": 0,
    "unit_write": 0
  },
  "e25.row_tokens": {
    "fixed_scalar": 32,
    "unit_scalar": 6,
    "unit_read": 0,
    "unit_write": 0
  }
})
MODEL = {**E24_MODEL, **EXTRA}
need(not(set(E24_MODEL)&set(EXTRA)),"overlap")

class ClosureMeter(FusionMeter):
    def begin(self,name):
        row=super().begin(name)
        row["closure_events"]=[]
        return row

    def model(self,label,units=1):
        if label not in EXTRA:
            return super().model(label,units)
        need(type(units) is int and units>=0 and self.row is not None
             and not self.in_model,"closure tariff domain")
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
