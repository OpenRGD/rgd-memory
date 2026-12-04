"""C.4A candidate lossless state representation, offline development only.

No policy, source port, evaluator, persistence, or authority change. The
legacy validated synthetic domain is deliberately narrower than arbitrary
Chronon IDs. Exact round trips preserve the original canonical bytes.
"""
from __future__ import annotations

import hashlib
import json

from . import mem_chr_01d5b4a2_policy as legacy

PROFILE = "MC1"
MAX_COMPACT = 4096
MAX_LEGACY = legacy.MAX_STATE
TIERS = ("HOT", "COLD")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")


def parse(raw, limit):
    require(type(raw) is bytes and 0 < len(raw) <= limit, "byte bound")
    def pairs(items):
        require(len(dict(items)) == len(items), "duplicate key")
        return dict(items)
    def invalid(_):
        raise ValueError("nonfinite JSON")
    try:
        value = json.loads(raw.decode("ascii"), object_pairs_hook=pairs,
                           parse_constant=invalid)
        require(wire(value) == raw, "noncanonical JSON")
        return value
    except (UnicodeError, RecursionError, TypeError, OverflowError) as exc:
        raise ValueError("invalid bounded encoding") from exc


def integer(value, low, high):
    require(type(value) is int and low <= value <= high, "integer domain")
    return value


def sequence(value, *, length=None, limit=12):
    require(type(value) is list and len(value) <= limit and
            (length is None or len(value) == length), "array shape")
    return value


def context(life, cycle):
    require(type(life) is str and len(life) == 33 and life[0] == "l" and
            all(c in "0123456789abcdef" for c in life[1:]), "Life identity")
    integer(cycle, 0, 12)
    rev = 0 if cycle == 0 else 1 + (cycle-1)//6
    return rev, None if rev == 0 else f"{life}-r{rev}"


def ref_code(scope, ref):
    require(scope is not None and type(ref) is str, "reference scope")
    for offset, kind in ((0, "s"), (5, "f")):
        prefix = f"{kind}-{scope}-"
        if ref.startswith(prefix) and ref[len(prefix):] in ("1","2","3","4","5"):
            return offset + int(ref[len(prefix):])
    raise ValueError("unknown or cross-scope reference")


def ref_value(scope, code):
    integer(code, 1, 10)
    require(scope is not None, "reference without scope")
    return f'{"s" if code <= 5 else "f"}-{scope}-{1+(code-1)%5}'


def episode_value(life, cycle):
    return f"e-{life}-{integer(cycle, 1, 12)}"


def episode_code(life, ref):
    require(type(ref) is str, "episode type")
    for ordinal in range(1, 13):
        if ref == episode_value(life, ordinal):
            return ordinal
    raise ValueError("unknown or cross-Life episode")


def check_state(s):
    # Existing validator used as a compatibility check, not as evidence of
    # audited conversion costs. No accepted budget or receipt is issued.
    m = legacy.Meter(MAX_LEGACY)
    legacy.validate_state(s, m)
    if s["review"] is not None:
        require(legacy.review_valid(s, m), "invalid review closure")
        require(all(episode_code(s["life"], e) <= s["review"]["cycle"]
                    for a in s["review"]["assignments"] for e in a["episodes"]),
                "future review dependency")


def pack(s):
    check_state(s)
    life, cycle = s["life"], s["cycle"]
    rev, scope = context(life, cycle)
    code = lambda r: ref_code(scope, r)
    slots = []
    for r, row in sorted(s["slots"].items(), key=lambda p: code(p[0])):
        head = [code(r), TIERS.index(row["tier"])]
        if row["kind"] == "factor":
            head += [row["width"], row["mask"], [code(x) for x in row["roots"]]]
        slots.append(head)
    def win(row):
        return [row[k] for k in ("cycle", "topic", "outcome", "q")]
    traces = [win(t)+[[code(r) for r in t["refs"]], t["recorded_reason"]]
              for t in s["traces"]]
    review = s["review"]
    if review is not None:
        review = [review["cycle"], review["shuffled"],
                  [[a["q"], a["weight"], [code(r) for r in a["refs"]],
                    [episode_code(life, e) for e in a["episodes"]]]
                   for a in review["assignments"]]]
    return [PROFILE, life, s["arm"], s["world_count"], cycle,
            s["last_review_cycle"], [code(r) for r in s["eligible_refs"]],
            slots, [win(w) for w in s["window"]], traces, review]


def unpack(value):
    profile, life, arm, n, cycle, fence, eligible, slots, window, traces, review = (
        sequence(value, length=11))
    require(profile == PROFILE, "unsupported compact profile")
    require(type(n) is int and n in (8,16,32), "world count")
    rev, scope = context(life, cycle)
    ref = lambda r: ref_value(scope, r)
    def refs(items):
        return [ref(r) for r in sequence(items)]
    expanded = {}
    for entry in sequence(slots):
        sequence(entry, limit=5)
        require(len(entry) in (2,5), "slot arity")
        ident, tier = entry[:2]
        r = ref(ident)
        require(r not in expanded, "duplicate slot")
        row = {"kind": "root" if ident <= 5 else "factor",
               "capture": (rev-1)*6+1+(ident-1)%5,
               "tier": TIERS[integer(tier, 0, 1)]}
        if ident <= 5:
            require(len(entry) == 2, "root arity")
        else:
            require(len(entry) == 5, "factor arity")
            row.update(width=entry[2], mask=entry[3], roots=refs(entry[4]))
        expanded[r] = row
    def win(items):
        return dict(zip(("cycle","topic","outcome","q"), sequence(items,length=4)))
    win_rows = [win(w) for w in sequence(window,limit=4)]
    trace_rows = []
    for t in sequence(traces,limit=4):
        sequence(t,length=6)
        row = win(t[:4])
        row.update(episode=episode_value(life,row["cycle"]),
                   refs=refs(t[4]), recorded_reason=t[5])
        trace_rows.append(row)
    if review is not None:
        review_cycle, shuffled, rows = sequence(review,length=3)
        assignments = []
        for a in sequence(rows,limit=3):
            q, weight, rr, ee = sequence(a,length=4)
            assignments.append({"q":q,"weight":weight,"refs":refs(rr),
                "episodes":[episode_value(life,e) for e in sequence(ee,limit=4)],
                "tag":"REVISIT","reminder":"CHECK_CONTEXT","lesson":"TEST_CANDIDATE"})
        review = {"scope":scope,"cycle":review_cycle,"shuffled":shuffled,
                  "assignments":assignments}
    return {"profile":legacy.PROFILE,"life":life,"arm":arm,"world_count":n,
            "catalog":[{"id":q,"truth":legacy.mask_for(n,q)} for q in legacy.QIDS],
            "cycle":cycle,"revision":rev,"scope":scope,"last_review_cycle":fence,
            "eligible_refs":refs(eligible),"slots":expanded,"window":win_rows,
            "traces":trace_rows,"review":review}


def encode(raw):
    """Legacy canonical bytes -> compact canonical bytes, or fail closed."""
    try:
        s = parse(raw, MAX_LEGACY)
        packed = pack(s)
        compact = wire(packed)
        require(len(compact) <= MAX_COMPACT, "compact byte bound")
        # No implicit repair, normalization, set reordering or dropped fields.
        require(wire(unpack(packed)) == raw, "non-lossless state")
        return compact
    except (KeyError, IndexError, TypeError, AttributeError, RecursionError) as exc:
        raise ValueError("unsupported legacy state") from exc


def decode(raw):
    """Compact canonical bytes -> original legacy canonical bytes."""
    try:
        packed = parse(raw, MAX_COMPACT)
        s = unpack(packed)
        legacy_raw = wire(s)
        require(len(legacy_raw) <= MAX_LEGACY, "expanded byte bound")
        require(wire(pack(s)) == raw, "noncanonical compact representation")
        return legacy_raw
    except (KeyError, IndexError, TypeError, AttributeError, RecursionError) as exc:
        raise ValueError("unsupported compact state") from exc


def measure(raw):
    compact = encode(raw)
    require(decode(compact) == raw, "round trip mismatch")
    return {"legacy_bytes":len(raw), "compact_bytes":len(compact),
            "legacy_sha256":hashlib.sha256(raw).hexdigest(),
            "compact_sha256":hashlib.sha256(compact).hexdigest()}
