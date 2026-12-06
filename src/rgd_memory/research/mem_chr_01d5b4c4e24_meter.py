"""E24 additive shared-ledger operations; no prior rate changes."""
from .mem_chr_01d5b4c4e22_meter import LessonMeter, MODEL as E22_MODEL
from .mem_chr_01d5b4c4e2_meter import need

EXTRA = {
  "e24.alias_lookup": {
    "fixed_scalar": 16,
    "unit_scalar": 1,
    "unit_read": 0,
    "unit_write": 0
  },
  "e24.alias_store": {
    "fixed_scalar": 24,
    "unit_scalar": 1,
    "unit_read": 0,
    "unit_write": 0
  },
  "e24.shape": {
    "fixed_scalar": 64,
    "unit_scalar": 8,
    "unit_read": 0,
    "unit_write": 0
  },
  "e24.project": {
    "fixed_scalar": 96,
    "unit_scalar": 8,
    "unit_read": 0,
    "unit_write": 0
  },
  "e24.witness": {
    "fixed_scalar": 64,
    "unit_scalar": 4,
    "unit_read": 0,
    "unit_write": 0
  },
  "e24.grammar": {
    "fixed_scalar": 32,
    "unit_scalar": 4,
    "unit_read": 0,
    "unit_write": 0
  },
  "e24.fragments": {
    "fixed_scalar": 32,
    "unit_scalar": 4,
    "unit_read": 0,
    "unit_write": 0
  },
  "e24.event": {
    "fixed_scalar": 16,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  }
}
EXTRA.update({
  "e24.span_scan": {
    "fixed_scalar": 32,
    "unit_scalar": 1,
    "unit_read": 0,
    "unit_write": 0
  },
  "e24.span_bind": {
    "fixed_scalar": 32,
    "unit_scalar": 8,
    "unit_read": 0,
    "unit_write": 0
  },
  "e24.span_compare": {
    "fixed_scalar": 24,
    "unit_scalar": 1,
    "unit_read": 0,
    "unit_write": 0
  },
  "e24.plan_shape": {
    "fixed_scalar": 64,
    "unit_scalar": 8,
    "unit_read": 0,
    "unit_write": 0
  },
  "e24.plan_lookup": {
    "fixed_scalar": 16,
    "unit_scalar": 4,
    "unit_read": 0,
    "unit_write": 0
  }
})
EXTRA.update({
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
  }
})
MODEL = {**E22_MODEL, **EXTRA}
need(not(set(E22_MODEL)&set(EXTRA)),"overlapping tariffs")

class FusionMeter(LessonMeter):
    def begin(self,name):
        row=super().begin(name)
        row["fusion_events"]=[]
        return row

    def model(self,label,units=1):
        if label not in EXTRA:
            return super().model(label,units)
        need(type(units) is int and units>=0 and self.row is not None
             and not self.in_model,"fusion tariff domain")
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

    def fusion(self,kind,cycle,**extra):
        self.model("e24.event")
        need(type(cycle) is int and 0<=cycle<=12,"fusion cycle")
        self.row["fusion_events"].append({"kind":kind,"cycle":cycle,**extra})
