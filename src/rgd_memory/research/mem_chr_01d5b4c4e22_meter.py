"""E.2.2 shared ledger extension. Old tariff entries remain unchanged."""
from .mem_chr_01d5b4c4e21_meter import EnvelopeMeter, MODEL as E21_MODEL
from .mem_chr_01d5b4c4e2_meter import need

EXTRA = {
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
  },
  "e22.resolve": {
    "fixed_scalar": 64,
    "unit_scalar": 12,
    "unit_read": 0,
    "unit_write": 0
  },
  "e22.metadata": {
    "fixed_scalar": 48,
    "unit_scalar": 8,
    "unit_read": 0,
    "unit_write": 0
  },
  "e22.snapshot": {
    "fixed_scalar": 48,
    "unit_scalar": 1,
    "unit_read": 0,
    "unit_write": 0
  },
  "e22.equal": {
    "fixed_scalar": 32,
    "unit_scalar": 1,
    "unit_read": 0,
    "unit_write": 0
  },
  "e22.lookup": {
    "fixed_scalar": 16,
    "unit_scalar": 1,
    "unit_read": 0,
    "unit_write": 0
  },
  "e22.token": {
    "fixed_scalar": 12,
    "unit_scalar": 1,
    "unit_read": 1,
    "unit_write": 0
  },
  "e22.frame": {
    "fixed_scalar": 32,
    "unit_scalar": 6,
    "unit_read": 0,
    "unit_write": 0
  },
  "e22.event": {
    "fixed_scalar": 16,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  }
}
EXTRA.update({
  "e22.row_snapshot": {
    "fixed_scalar": 48,
    "unit_scalar": 1,
    "unit_read": 0,
    "unit_write": 0
  },
  "e22.row_compare": {
    "fixed_scalar": 32,
    "unit_scalar": 1,
    "unit_read": 0,
    "unit_write": 0
  },
  "e22.recipe": {
    "fixed_scalar": 48,
    "unit_scalar": 6,
    "unit_read": 0,
    "unit_write": 0
  },
  "e22.review_delta": {
    "fixed_scalar": 192,
    "unit_scalar": 16,
    "unit_read": 0,
    "unit_write": 0
  }
})
EXTRA.update({
  "e22.record_scan": {
    "fixed_scalar": 32,
    "unit_scalar": 1,
    "unit_read": 0,
    "unit_write": 0
  },
  "e22.record_emit": {
    "fixed_scalar": 48,
    "unit_scalar": 2,
    "unit_read": 0,
    "unit_write": 0
  },
  "e22.lazy_descriptor": {
    "fixed_scalar": 32,
    "unit_scalar": 8,
    "unit_read": 0,
    "unit_write": 0
  }
})
MODEL = {**E21_MODEL, **EXTRA}

need(not(set(E21_MODEL)&set(EXTRA)),"overlapping tariffs")


class LessonMeter(EnvelopeMeter):
    def begin(self,name):
        row=super().begin(name)
        row["lesson_events"]=[]
        return row

    def model(self,label,units=1):
        need(type(units) is int and units>=0 and label in MODEL,"modeled operation domain")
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
                        read_byte=units*t["unit_read"],write_byte=units*t["unit_write"])
        finally:
            self.in_model=False
        x["accepted_calls"]+=1
        x["accepted_units"]+=units

    def lesson_event(self,kind,cycle,cut,q,**extra):
        self.model("e22.event")
        need(type(cycle) is int and 0<=cycle<=12 and cut in (4,8,12) and q in ("x","y","z"),
             "lesson event domain")
        self.row["lesson_events"].append({"kind":kind,"cycle":cycle,"cut":cut,"q":q,**extra})
