"""MEM-CHR-01D.2: bounded exact logical witnesses, not a trusted ABI."""
from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations
import re

MAX_WORLDS = 256
MAX_FACTORS = 10
MAX_REFS = 12
TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:/@-]{0,255}")
CERTAIN = frozenset({"PROVED_TRUE", "PROVED_FALSE"})


def require(ok, message):
    if not ok:
        raise ValueError(message)


def token(value):
    require(type(value) is str and TOKEN.fullmatch(value) is not None, "invalid reference")


def subsets(items):
    items = tuple(sorted(items))
    for n in range(len(items) + 1):
        for row in combinations(items, n):
            yield frozenset(row)


def antichain(sets):
    """Deterministic inclusion-minimal family, including possible empty set."""
    candidates = sorted(set(sets), key=lambda s: (len(s), tuple(sorted(s))))
    out = []
    for s in candidates:
        if not any(t <= s for t in out):
            out.append(s)
    return tuple(out)


@dataclass(frozen=True)
class Factor:
    ref: str
    allowed: int
    # Extra, already closed conjunctive requirements. Own ref is implicit.
    dependencies: tuple[str, ...] = ()

    @property
    def requirements(self):
        return frozenset((self.ref, *self.dependencies))


@dataclass(frozen=True)
class Problem:
    """Trusted-by-fixture eligible input. No current authority asserted."""
    scope: str
    world_count: int
    truth: int
    factors: tuple[Factor, ...]

    @property
    def universe(self):
        return (1 << self.world_count) - 1

    @property
    def refs(self):
        return frozenset().union(*(f.requirements for f in self.factors))


@dataclass(frozen=True)
class Analysis:
    """Internal complete result; not serialized credentials or a proof API."""
    problem: Problem
    status: str
    factor_witnesses: tuple[frozenset[str], ...]
    dependency_witnesses: tuple[frozenset[str], ...]
    loss_cuts: tuple[frozenset[str], ...]
    conflict_cores: tuple[frozenset[str], ...]


def validate(p):
    require(type(p) is Problem, "problem type")
    token(p.scope)
    require(type(p.world_count) is int and 1 <= p.world_count <= MAX_WORLDS, "world budget")
    require(type(p.truth) is int and 0 <= p.truth <= p.universe, "truth mask")
    require(type(p.factors) is tuple and len(p.factors) <= MAX_FACTORS, "factor budget")
    refs = []
    extra = set()
    for f in p.factors:
        require(type(f) is Factor, "factor type")
        token(f.ref)
        refs.append(f.ref)
        require(type(f.allowed) is int and 0 <= f.allowed <= p.universe, "factor mask")
        require(type(f.dependencies) is tuple and len(f.dependencies) <= MAX_REFS, "requirements")
        for d in f.dependencies:
            token(d)
        require(len(f.dependencies) == len(set(f.dependencies)), "duplicate requirements")
        extra.update(f.dependencies)
    require(len(refs) == len(set(refs)), "duplicate factor reference")
    # Keep root slots distinct from factor refs; no implicit recursive resolution.
    require(not set(refs) & extra, "root and factor namespaces overlap")
    require(len(set(refs) | extra) <= MAX_REFS, "dependency budget")


def classify(worlds, truth):
    if not worlds:
        return "INCONSISTENT_INPUT"
    if not worlds & truth:
        return "PROVED_FALSE"
    if not worlds & ~truth:
        return "PROVED_TRUE"
    return "UNKNOWN"


def exact_status(p, removed=frozenset()):
    validate(p)
    validate_removed(p, removed)
    worlds = p.universe
    for f in p.factors:
        if f.requirements.isdisjoint(removed):
            worlds &= f.allowed
    return classify(worlds, p.truth)


def validate_removed(p, removed):
    require(type(removed) is frozenset and all(type(r) is str for r in removed),
            "withdrawal must be immutable exact refs")
    require(removed <= p.refs, "withdrawal outside analyzed scope")


def minimal_covers(p, target):
    """All inclusion-minimal factor subsets excluding every target world."""
    factors = {f.ref: f for f in p.factors}
    out = []
    for s in subsets(factors):
        if any(m <= s for m in out):
            continue
        remaining = target
        for ref in s:
            remaining &= factors[ref].allowed
        if not remaining:
            out.append(s)
    return tuple(out)


def minimal_cuts(refs, family):
    """All minimal hitting sets of a nonempty family of sufficient bundles."""
    require(bool(family), "no certainty witness family")
    if frozenset() in family:
        return ()
    out = []
    for cut in subsets(refs):
        if any(old <= cut for old in out):
            continue
        if all(cut & witness for witness in family):
            out.append(cut)
    return tuple(out)


def analyze(p):
    validate(p)
    status = exact_status(p)
    if status == "INCONSISTENT_INPUT":
        return Analysis(p, status, (), (), (), minimal_covers(p, p.universe))
    if status == "UNKNOWN":
        return Analysis(p, status, (), (), (), ())
    bad = p.universe ^ p.truth if status == "PROVED_TRUE" else p.truth
    witnesses = minimal_covers(p, bad)
    factors = {f.ref: f for f in p.factors}
    bundles = antichain(frozenset().union(*(factors[r].requirements for r in w))
                        for w in witnesses)
    require(bool(bundles), "internal error: missing certain support")
    cuts = minimal_cuts(p.refs, bundles)
    return Analysis(p, status, witnesses, bundles, cuts, ())


def after_withdrawal(p, report, removed):
    """Exact pure-withdrawal consequence of a complete internal analysis.

    No certificate authentication, current authorization, arbitrary scope
    substitution, evidence additions, or semantics changes are modeled.
    """
    validate(p)
    validate_removed(p, removed)
    require(type(report) is Analysis and report.problem == p, "analyzed scope mismatch")
    if report.status == "INCONSISTENT_INPUT":
        return "RECOMPUTE_REQUIRED"
    if report.status == "UNKNOWN":
        return "UNKNOWN"
    require(report.status in CERTAIN and bool(report.dependency_witnesses),
            "missing certainty analysis")
    if any(w.isdisjoint(removed) for w in report.dependency_witnesses):
        return report.status
    return "UNKNOWN"
