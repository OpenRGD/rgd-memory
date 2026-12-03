"""01D.4 bounded progressive/reflective laboratory; trusted synthetic objects.

No actual clocks, media, access authority, learning, deletion, or History IO.
Local answer functions do not receive the full source constraint tables.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json

from . import mem_chr_01d2 as dep
from . import mem_chr_01d3 as val

TIERS = frozenset({"HOT", "COLD", "ABSENT"})


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=True).encode("ascii")).hexdigest()


@dataclass(frozen=True)
class Context:
    scope: str
    source_digest: str
    worlds: int
    queries: tuple[val.Query, ...]
    # Own factor ref plus full closure; root refs are not factor refs.
    requirements: tuple[tuple[str, frozenset[str]], ...]

    @property
    def refs(self):
        return frozenset().union(*(roots for _, roots in self.requirements))


def context_for(source):
    val.validate_catalog(source)
    n = source.world_count
    require(n & (n-1) == 0, "block codec needs power-of-two universe")
    return Context(source.scope, digest({
        "scope": source.scope, "worlds": n,
        "queries": [(q.id, q.truth) for q in source.queries],
        "factors": [(f.ref, f.allowed, sorted(f.requirements)) for f in source.factors]}),
        n, source.queries, tuple((f.ref, f.requirements) for f in source.factors))


@dataclass(frozen=True)
class Slot:
    ref: str
    tier: str
    width: int | None = None
    mask: int | None = None


@dataclass(frozen=True)
class Frame:
    context: Context
    slots: tuple[Slot, ...]


def validate_frame(frame):
    require(type(frame) is Frame and type(frame.context) is Context, "frame type")
    c = frame.context
    val.bounded_int(c.worlds, 1, dep.MAX_WORLDS, "world count")
    require(c.worlds & (c.worlds-1) == 0, "world partition")
    require(type(frame.slots) is tuple and len(frame.slots) <= dep.MAX_REFS, "slot budget")
    refs = set()
    factors = dict(c.requirements)
    for slot in frame.slots:
        require(type(slot) is Slot and slot.tier in TIERS, "slot/tier")
        dep.token(slot.ref)
        require(slot.ref not in refs and slot.ref in c.refs, "slot reference")
        refs.add(slot.ref)
        if slot.tier == "ABSENT" or slot.ref not in factors:
            require(slot.width is None and slot.mask is None, "absent/root slot has no factor payload")
        else:
            require(type(slot.width) is int and 1 <= slot.width <= c.worlds
                    and slot.width & (slot.width-1) == 0, "block width")
            require(type(slot.mask) is int and 0 <= slot.mask < (1 << (c.worlds // slot.width)),
                    "block mask")
    require(refs == c.refs, "incomplete slots")


def exact_frame(source):
    c = context_for(source)
    factors = {f.ref: f.allowed for f in source.factors}
    frame = Frame(c, tuple(Slot(r, "HOT", 1, factors[r]) if r in factors else Slot(r, "HOT")
                           for r in sorted(c.refs)))
    validate_frame(frame)
    return frame


def unpack(slot, worlds):
    """Decode union of selected blocks. Caller supplies a validated factor slot."""
    require(slot.mask is not None and slot.width is not None, "no retained factor")
    block = (1 << slot.width) - 1
    return sum(block << (i * slot.width) for i in range(worlds // slot.width)
               if slot.mask & (1 << i))


def get_slot(frame, ref):
    validate_frame(frame)
    require(type(ref) is str and ref in frame.context.refs, "unknown slot")
    return next(s for s in frame.slots if s.ref == ref)


def replace_slot(frame, slot):
    result = Frame(frame.context, tuple(slot if s.ref == slot.ref else s for s in frame.slots))
    validate_frame(result)
    return result


def coarsen(frame, ref, width):
    old = get_slot(frame, ref)
    require(old.width is not None and old.mask is not None, "no factor to coarsen")
    require(type(width) is int and old.width < width <= frame.context.worlds
            and width & (width-1) == 0, "not progressive coarsening")
    ratio = width // old.width
    mask = sum(1 << i for i in range(frame.context.worlds // width)
               if old.mask & (((1 << ratio)-1) << (i*ratio)))
    return replace_slot(frame, Slot(ref, old.tier, width, mask))


def move(frame, ref, tier):
    old = get_slot(frame, ref)
    require(old.tier in {"HOT", "COLD"} and tier in {"HOT", "COLD"}
            and old.tier != tier, "lossless tier move requires retained slot")
    return replace_slot(frame, Slot(ref, tier, old.width, old.mask))


def evict(frame, ref, mandatory=frozenset()):
    old = get_slot(frame, ref)
    require(type(mandatory) is frozenset and mandatory <= frame.context.refs, "mandatory scope")
    protected = set(mandatory)
    for factor, roots in frame.context.requirements:
        if factor in mandatory:
            protected.update(roots)
    require(ref not in protected and old.tier != "ABSENT", "local eviction forbidden or already absent")
    return replace_slot(frame, Slot(ref, "ABSENT"))


def match_source(source, frame):
    validate_frame(frame)
    require(context_for(source) == frame.context, "exact qualified catalog mismatch")
    original = {f.ref: f.allowed for f in source.factors}
    # Each retained mask must be the actual block encoding of its exact
    # source, not a caller-declared precision label or arbitrary superset.
    for slot in frame.slots:
        if slot.width is not None:
            block = (1 << slot.width) - 1
            expected = sum(1 << i for i in range(source.world_count // slot.width)
                           if original[slot.ref] & (block << (i * slot.width)))
            require(slot.mask == expected, "retained representation does not match source")


def restore(source, frame, ref, recoverable):
    """Explicit synthetic source recovery; never infer permission from a digest."""
    match_source(source, frame)
    old = get_slot(frame, ref)
    val.ref_set(source, recoverable)
    factor = next((f for f in source.factors if f.ref == ref), None)
    needed = factor.requirements if factor is not None else frozenset({ref})
    require(needed <= recoverable, "source recovery not permitted in fixture")
    require(old.tier == "ABSENT" or (factor is not None and old.width != 1),
            "already exact retained; warm instead")
    slot = Slot(ref, "HOT", 1, factor.allowed) if factor is not None else Slot(ref, "HOT")
    return replace_slot(frame, slot)


def local_worlds(frame):
    validate_frame(frame)
    slots = {s.ref: s for s in frame.slots}
    hot = {r for r, s in slots.items() if s.tier == "HOT"}
    allowed = (1 << frame.context.worlds) - 1
    for ref, roots in frame.context.requirements:
        if roots <= hot:
            allowed &= unpack(slots[ref], frame.context.worlds)
    return allowed


def answer(frame, qid):
    """No full source masks, no inaccessible query metadata."""
    validate_frame(frame)
    query = next((q for q in frame.context.queries if q.id == qid), None)
    if query is None:
        return "ACCESS_DENIED"
    return dep.classify(local_worlds(frame), query.truth)


def payload_bits(frame):
    """Modeled retained factor payload only; not root/metadata/storage bytes."""
    validate_frame(frame)
    return sum(frame.context.worlds // s.width for s in frame.slots if s.width is not None)


def exact_readable(frame):
    """Conservative local full-detail review context, including shared roots."""
    validate_frame(frame)
    slots = {s.ref: s for s in frame.slots}
    factors = dict(frame.context.requirements)
    hot = frozenset(r for r, s in slots.items() if s.tier == "HOT")
    roots = hot - set(factors)
    exact = {r for r, required in factors.items() if required <= hot and slots[r].width == 1}
    return frozenset(roots | exact)


def assess(source, frame, demand):
    """Separate full-reference harness; only consistent comparable scopes."""
    match_source(source, frame)
    val.validate_demand(source, demand)
    require(demand.dependencies <= exact_readable(frame),
            "held demand must be revalidated or use explicit initial fallback")
    full = (1 << source.world_count) - 1
    for f in source.factors:
        full &= f.allowed
    require(full != 0, "inconsistent reference; recompute")
    local = local_worlds(frame)
    require(full & ~local == 0, "unsound local relaxation")
    weights = dict(demand.weights)
    reference = tuple((q.id, dep.classify(full, q.truth)) for q in source.queries)
    online = tuple((q.id, answer(frame, q.id)) for q in source.queries)
    lost = tuple(q for (q, before), (_, after) in zip(reference, online)
                 if before in dep.CERTAIN and after == "UNKNOWN")
    unknown = tuple(q for q, before in reference if before == "UNKNOWN")
    require(all(before == after or (before in dep.CERTAIN and after == "UNKNOWN")
                for (_, before), (_, after) in zip(reference, online)), "invalid answer change")
    return {"reference": dict(reference), "online": dict(online), "lost": list(lost),
            "unknown_full": list(unknown), "weighted_loss": sum(weights[q] for q in lost),
            "payload_bits": payload_bits(frame)}


def requalify(source, frame, new_scope, permitted, allowed_queries):
    """New supplied fixture scope; no old derivatives or demand automatically migrate."""
    match_source(source, frame)
    dep.token(new_scope)
    require(new_scope != source.scope, "new scope required")
    val.ref_set(source, permitted)
    require(type(allowed_queries) is frozenset
            and allowed_queries <= {q.id for q in source.queries}, "query scope")
    queries = tuple(q for q in source.queries if q.id in allowed_queries)
    if not queries:
        return None, None
    new = val.Catalog(new_scope, source.world_count,
                      tuple(f for f in source.factors if f.requirements <= permitted), queries)
    c = context_for(new)
    result = Frame(c, tuple(s for s in frame.slots if s.ref in c.refs))
    validate_frame(result)
    return new, result


def append_review(source, frame, journal, review):
    match_source(source, frame)
    return val.append_review(source, journal, review, exact_readable(frame))


def adopt_review(source, frame, demand, journal, decision):
    match_source(source, frame)
    return val.adopt_demand(source, demand, journal, decision, exact_readable(frame))


def effective_demand(source, frame, baseline, adopted):
    """Conservative local policy choice; does not release held review artifacts."""
    match_source(source, frame)
    val.validate_demand(source, baseline)
    val.validate_demand(source, adopted)
    require(not baseline.adopted and not baseline.dependencies, "explicit initial fallback required")
    if not adopted.dependencies <= exact_readable(frame):
        return baseline, "HOLD_REVALIDATION"
    return adopted, "CURRENT_LOCAL_CANDIDATE" if adopted.adopted else "INITIAL"


@dataclass(frozen=True)
class Observation:
    prior_context: Context
    ordinal: int
    factor: dep.Factor


@dataclass(frozen=True)
class Validation:
    query: str
    proposed: bool
    review_ref: str
    observation_ref: str
    prior_scope: str
    new_scope: str
    outcome: str
    observation_status: str
    combined_status: str
    physical_verified: bool = False
    history_committed: bool = False


def validate_with_observation(source, frame, journal, query_id, proposed, observation, new_scope):
    """Separate constructed observation channel, not actual external admission.

    Every new factor must have a new ref and supplied nonoverlapping required
    roots. This is structural independence in the fixture, not statistical proof.
    """
    match_source(source, frame)
    val.validate_journal(source, journal)
    require(bool(journal.reviews), "no review")
    tip = journal.reviews[-1]
    require(tip.outcome == "REVIEW_COMPLETED"
            and any(a.query == query_id and a.kind in {"HYPOTHESIS", "LESSON_CANDIDATE"}
                    for a in tip.artifacts), "no completed lesson/hypothesis")
    require(val.journal_requirements(journal) <= exact_readable(frame), "review context no longer locally exact")
    require(type(proposed) is bool, "explicit candidate meaning")
    query = next(q for q in source.queries if q.id == query_id)
    require(type(observation) is Observation and observation.prior_context == frame.context,
            "observation context mismatch")
    val.bounded_int(observation.ordinal, tip.step+1, val.MAX_STEP, "observation must be later")
    dep.token(new_scope)
    require(new_scope != source.scope, "new observation needs new scope")
    f = observation.factor
    require(type(f) is dep.Factor and bool(f.dependencies)
            and f.requirements.isdisjoint(source.refs), "observation lacks distinct supplied roots")
    new = val.Catalog(new_scope, source.world_count, source.factors + (f,), source.queries)
    c = context_for(new)
    # Reuse old representations unchanged; do not silently hydrate them.
    fresh = exact_frame(new)
    old_refs = frame.context.refs
    result = Frame(c, tuple(frame.slots) + tuple(s for s in fresh.slots if s.ref not in old_refs))
    validate_frame(result)
    alone = dep.exact_status(dep.Problem(new.scope, new.world_count, query.truth, (f,)))
    combined = dep.exact_status(new.problem(query))
    if combined == "INCONSISTENT_INPUT":
        disposition = "CONFLICT_RECOMPUTE"
    elif alone not in dep.CERTAIN:
        disposition = "UNRESOLVED"
    elif alone == ("PROVED_TRUE" if proposed else "PROVED_FALSE"):
        disposition = "SUPPORTED_IN_FIXTURE"
    else:
        disposition = "REFUTED_IN_FIXTURE"
    return new, result, Validation(query_id, proposed, tip.ref, f.ref, source.scope,
                                   new_scope, disposition, alone, combined)
