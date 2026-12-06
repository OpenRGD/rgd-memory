"""Diagnostic boundary, exact prefix and cost-decomposition conformance."""
import copy
from pathlib import Path
import unittest
from rgd_memory.research import mem_chr_01d5b4c4e25_closure as operational
from rgd_memory.research import mem_chr_01d5b4c4e1 as ref
from rgd_memory.research import mem_chr_01d5b4c4e26 as lab
from rgd_memory.research import mem_chr_01d5b4c4e26_audit as audit
from rgd_memory.research.mem_chr_01d5b4c4e26_observer import DiagnosticMeter, OP_LIMIT, DIAG_LIMIT
from rgd_memory.research.mem_chr_01d5b4c4e2_meter import activate
from rgd_memory.research.mem_chr_01d5b3_ipc import wire
from test_mem_chr_01d5b4c4e1 import HEADER,packets

SPEC=audit.prev.load_spec(Path(__file__).resolve().parents[1])


class NineLifeDiagnosticTests(unittest.TestCase):
    def test_operational_ceiling_not_changed(self):
        old=ref.initialize("M2",wire(HEADER)).state
        with self.assertRaises(ValueError):
            operational.step(old,wire(packets()[0]),work_limit=OP_LIMIT+1)

    def test_separate_meter_crossing_and_diagnostic_limit(self):
        m=DiagnosticMeter()
        m.begin("PRIOR")
        with activate(m):
            m.charge(scalar_operation=99999)
            m.charge(scalar_operation=2)
            self.assertEqual(m.crossing["denial"]["work_before"],99999)
            self.assertEqual(m.crossing["denial"]["requested_work"],2)
            self.assertEqual(m.work,100001)
            with self.assertRaisesRegex(ValueError,"WORK_BUDGET"):
                m.charge(scalar_operation=DIAG_LIMIT)
            self.assertEqual(m.work,100001)
            self.assertEqual(m.row["denials"][0]["work_before"],100001)
        m.end()

    def test_ready_control_exact_no_state(self):
        prior=ref.initialize("M3",wire(HEADER)).state
        p=wire(packets()[0])
        old=operational.step(prior,p)
        result=lab.observe(prior,p)
        self.assertEqual(result.status,"OBSERVED",result.reason)
        self.assertFalse(hasattr(result,"state"))
        self.assertFalse(result.report["accepted_state"])
        audit.verify(result.report,SPEC,{"status":"READY","receipt":old.receipt},
            {"state_bytes":len(old.state),"state_sha256":old.receipt["accepted_sha256"],
             "plan_sha256":old.receipt["plan_sha256"]})

    def test_reflective_prefix_comparison(self):
        for arm in ("M2","M4"):
            prior=ref.initialize(arm,wire(HEADER)).state
            for p in packets():
                packet=wire(p)
                old=operational.step(prior,packet)
                e1=ref.step(prior,packet)
                observed=lab.observe(prior,packet).report
                expected={"state_bytes":len(e1.state),"state_sha256":e1.receipt["accepted_sha256"],
                          "plan_sha256":e1.receipt["plan_sha256"]}
                audit.verify(observed,SPEC,{"status":old.status,"reason":old.reason,
                                           "receipt":old.receipt},expected)
                prior=e1.state

    def test_tampered_groups_rejected(self):
        prior=ref.initialize("M3",wire(HEADER)).state
        r=lab.observe(prior,wire(packets()[0])).report
        bad=copy.deepcopy(r)
        next(iter(bad["groups"]["PRIOR"].values()))["work"]+=1
        with self.assertRaises(ValueError):
            audit.verify(bad,SPEC)

    def test_malformed_input_no_hypothetical(self):
        prior=ref.initialize("M3",wire(HEADER)).state
        r=lab.observe(prior+b" ",wire(packets()[0]))
        self.assertEqual(r.status,"FAULT")
        self.assertIsNone(r.report["hypothetical"])
        self.assertIsNone(r.report["full_work"])
        audit.verify(r.report,SPEC)

    def test_diagnostic_censor_no_state(self):
        prior=ref.initialize("M2",wire(HEADER)).state
        for p in packets()[:11]:
            prior=ref.step(prior,wire(p)).state
        old=operational.step(prior,wire(packets()[11]))
        r=lab._observe(prior,wire(packets()[11]),limit=OP_LIMIT)
        if old.status=="HOLD":
            self.assertEqual(r.status,"CENSORED")
            self.assertIsNone(r.report["hypothetical"])
        audit.verify(r.report,SPEC,{"status":old.status,"reason":old.reason,
                                  "receipt":old.receipt})

    def test_no_source_port(self):
        m=DiagnosticMeter()
        m.begin("PRIOR")
        with activate(m):
            with self.assertRaisesRegex(ValueError,"DIAGNOSTIC_SOURCE_FORBIDDEN"):
                m.read_source(None,"x")
        m.end()
