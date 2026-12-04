"""C.4A exact state codec and bounded rejection tests; synthetic only."""
import copy
import unittest

from rgd_memory.research import mem_chr_01d5b4c4a as m
from rgd_memory.research import mem_chr_01d5b4a2_policy as old


def fixture(arm="M2", n=8, rev=1):
    life="l"+"1"*32
    scope=f"{life}-r{rev}"
    start=(rev-1)*6
    r1,r2=[f"s-{scope}-{i}" for i in (1,2)]
    f2,f4=[f"f-{scope}-{i}" for i in (2,4)]
    e2,e4=[f"e-{life}-{start+i}" for i in (2,4)]
    w=[{"cycle":start+2,"topic":"xy","outcome":"FAIL","q":"x"},
       {"cycle":start+4,"topic":"xy","outcome":"OK","q":"y"}]
    traces=[dict(w[0],episode=e2,refs=[f2,r1],recorded_reason=None),
            dict(w[1],episode=e4,refs=[r2,f4,r1],recorded_reason="SCHEDULED_TASK")]
    review={"scope":scope,"cycle":start+4,"shuffled":arm=="M4",
            "assignments":[{"q":"y","weight":100,"refs":[f4,r2,f2,r1],
                "episodes":[e2,e4],"tag":"REVISIT","reminder":"CHECK_CONTEXT",
                "lesson":"TEST_CANDIDATE"}]}
    slots={r1:{"kind":"root","capture":start+1,"tier":"HOT"},
           r2:{"kind":"root","capture":start+2,"tier":"HOT"},
           f2:{"kind":"factor","capture":start+2,"tier":"HOT","width":1,
               "mask":old.factor_mask(n,1,1),"roots":[r1]},
           f4:{"kind":"factor","capture":start+4,"tier":"HOT","width":1,
               "mask":old.factor_mask(n,1,1),"roots":[r2,r1]}}
    return {"profile":old.PROFILE,"life":life,"arm":arm,"world_count":n,
            "catalog":[{"id":q,"truth":old.mask_for(n,q)} for q in old.QIDS],
            "cycle":start+4,"revision":rev,"scope":scope,"slots":slots,
            "window":w if arm in old.ADAPTIVE else [],
            "traces":traces if arm in old.REFLECTIVE else [],
            "review":review if arm in old.REFLECTIVE else None,
            "eligible_refs":[f4,r2,r1,f2],
            "last_review_cycle":start+4 if arm in old.REFLECTIVE else 0}


class CompactTests(unittest.TestCase):
    def roundtrip(self,s):
        raw=m.wire(s)
        packed=m.encode(raw)
        self.assertEqual(m.decode(packed),raw)
        self.assertEqual(m.encode(m.decode(packed)),packed)
        self.assertLess(len(packed),len(raw))
        return packed

    def test_all_arms_worlds_and_revisions(self):
        for arm in ("M0","M1","M2","M3","M4"):
            for n in (8,16,32):
                for rev in (1,2):
                    with self.subTest(arm=arm,n=n,rev=rev):
                        self.roundtrip(fixture(arm,n,rev))

    def test_initial_and_fence_across_revision(self):
        s=fixture()
        s.update(cycle=0,revision=0,scope=None,slots={},window=[],traces=[],
                 review=None,eligible_refs=[],last_review_cycle=0)
        self.roundtrip(s)
        s=fixture(rev=2)
        s.update(review=None,last_review_cycle=4)
        self.roundtrip(s)

    def test_order_and_shared_roots_exact(self):
        s=fixture()
        p=self.roundtrip(s)
        t=copy.deepcopy(s)
        t["eligible_refs"].reverse()
        self.assertNotEqual(p,self.roundtrip(t))
        t=copy.deepcopy(s)
        next(r for r in t["slots"].values() if len(r.get("roots",[]))==2)["roots"].reverse()
        self.assertNotEqual(p,self.roundtrip(t))
        self.assertNotEqual(p,self.roundtrip(fixture("M4")))

    def test_coarse_and_missing_dependency_not_repaired(self):
        s=fixture("M3")
        root=next(r for r,row in s["slots"].items() if row["kind"]=="root")
        del s["slots"][root]
        factor=next(row for row in s["slots"].values() if row["kind"]=="factor")
        factor.update(width=2,mask=old.factor_mask(8,2,1),tier="COLD")
        self.roundtrip(s)

    def test_invalid_provenance(self):
        s=fixture()
        del s["slots"][s["review"]["assignments"][0]["refs"][0]]
        with self.assertRaises(ValueError):
            m.encode(m.wire(s))
        s=fixture()
        s["review"]["assignments"][0]["episodes"][0]="e-l"+"2"*32+"-2"
        with self.assertRaises(ValueError):
            m.encode(m.wire(s))
        s=fixture()
        s["eligible_refs"][0]=s["eligible_refs"][0].replace("-r1-","-r2-")
        with self.assertRaises(ValueError):
            m.encode(m.wire(s))

    def test_unknown_fields_catalog_and_constant_not_erased(self):
        for change in ("field","catalog","lesson"):
            s=fixture()
            if change=="field":
                s["new_field"]=0
            elif change=="catalog":
                s["catalog"][0]["truth"] ^= 1
            else:
                s["review"]["assignments"][0]["lesson"]="OTHER"
            with self.assertRaises(ValueError):
                m.encode(m.wire(s))

    def test_compact_malformed(self):
        p=m.parse(self.roundtrip(fixture()),m.MAX_COMPACT)
        for change in ("profile","duplicate","code","bool","arity","order","extra"):
            t=copy.deepcopy(p)
            if change=="profile": t[0]="MC2"
            if change=="duplicate": t[7].append(t[7][0])
            if change=="code": t[6][0]=11
            if change=="bool": t[7][0][1]=False
            if change=="arity": t[7][0].append(0)
            if change=="order": t[7].reverse()
            if change=="extra": t.append(0)
            with self.subTest(change=change),self.assertRaises(ValueError):
                m.decode(m.wire(t))

    def test_raw_limits_and_noncanonical(self):
        p=self.roundtrip(fixture())
        for raw in (b"",p+b" ",b"["*5000,b'{"a":1,"a":1}',b"NaN",b"null"):
            with self.assertRaises(ValueError):
                m.decode(raw)
        with self.assertRaises(ValueError):
            m.encode(m.wire(fixture())+b" ")

    def test_distinct_life_is_not_alias(self):
        s=fixture()
        raw=m.wire(s)
        different=raw.replace(b"l"+b"1"*32,b"l"+b"2"*32)
        self.assertNotEqual(m.encode(raw),m.encode(different))
        self.assertEqual(m.decode(m.encode(different)),different)

    def test_review_witness_fits_without_changing_provenance(self):
        s=fixture()
        s["window"]=[]
        raw=m.wire(s)
        r=m.measure(raw)
        self.assertGreater(r["legacy_bytes"],896)
        self.assertLess(r["compact_bytes"],896)
        self.assertEqual(m.decode(m.encode(raw)),raw)


if __name__=="__main__":
    unittest.main()
