"""Exact lesson-row retirement deltas and already-qualified token reuse.

Only the original owned, canonical row slice is reused. Compare every
immutable field and require the sole permitted change null -> terminal
retirement. Newly admitted rows consume the catalog's exact typed
descriptor and canonical commitment token, without re-emitting them.
No prior lesson status or current-scope authorization is cached.
"""
from .mem_chr_01d5b4c4e2_meter import current, need
from .mem_chr_01d5b4c4e24_fusion import canonical
from .mem_chr_01d5b4c4e24_slices import PriorSlices, row_value, batch_value
from .mem_chr_01d5b4c4e22_lessons import number
from . import mem_chr_01d5b4c4e2_ml as ml


class DeltaSlices(PriorSlices):
    def parts(self,s,batches,catalog):
        m=current()
        cycle=s["cycle"]
        outer=[b"["]
        for i,b in enumerate(batches):
            if i:
                outer.append(b",")
            old=self.batches.get(b[0])
            m.model("e24.span_compare",len(b[3])*8)
            if old is not None and batch_value(b)==old[0]:
                outer.append(old[1])
                m.fusion("BATCH_SLICE",cycle,cut=b[0],bytes=len(old[1]))
                continue
            first=catalog.get(s,b[0],b[3][0][0])
            need(first.origin==b[1] and b[2] is False,"batch token binding")
            m.model("e25.row_tokens",3)
            outer.extend((b"[",number(b[0]),b",",first.origin_token,b",false,["))
            for k,r in enumerate(b[3]):
                if k:
                    outer.append(b",")
                oldrow=self.rows.get((b[0],r[0]))
                value=row_value(r)
                m.model("e24.span_compare",len(r[2])+len(r[3])+8)
                if oldrow is not None and value==oldrow[0]:
                    outer.append(oldrow[1])
                    m.fusion("ROW_SLICE",cycle,cut=b[0],q=r[0],bytes=len(oldrow[1]))
                    continue
                if oldrow is not None:
                    # Complete immutable value comparison; old retirement
                    # may not be rewritten. Exact source bytes bound by
                    # the prior lexical and semantic qualification.
                    m.model("e25.retire_delta",len(oldrow[1]))
                    need(oldrow[0][:5]==value[:5] and oldrow[0][5] is None
                         and type(r[5]) is list and len(r[5])==2 and
                         r[5][0] in ml.RETIRE and type(r[5][1]) is int and
                         r[5][1]==cycle and oldrow[1][-5:]==b"null]",
                         "non-retirement row mutation")
                    tail=canonical(r[5],128)
                    m.own("retirement_tail",len(tail),cycle)
                    outer.extend((oldrow[1][:-5],tail,b"]"))
                    m.fusion("ROW_RETIRE_DELTA",cycle,cut=b[0],q=r[0],
                             bytes=len(oldrow[1])-5)
                    continue
                # New row: use its complete catalog-validated metadata.
                # All original numeric/vector fields still emitted, while
                # the already emitted commitment token is aliased exactly.
                desc=catalog.get(s,b[0],r[0])
                m.model("e25.row_tokens",len(r[2])+len(r[3])+4)
                need(b[0]==cycle and r[5] is None and desc.q==r[0] and
                     type(r[1]) is int and r[1]==desc.weight and
                     tuple(r[2])==desc.codes and tuple(r[3])==desc.ordinals and
                     desc.commitment==r[4] and type(desc.commitment_token) is bytes,
                     "new row descriptor")
                head=canonical(r[:4],256)
                m.own("new_lesson_head",len(head),cycle)
                outer.extend((memoryview(head)[:-1],b",",desc.commitment_token,b",null]"))
                m.fusion("NEW_ROW_TOKENS",cycle,cut=b[0],q=r[0],
                         bytes=len(desc.commitment_token))
            outer.append(b"]]")
        outer.append(b"]")
        need(len(outer)<=80,"lesson fragment inventory")
        m.model("e24.fragments",len(outer))
        m.reserve(16*len(outer))
        return tuple(outer)
