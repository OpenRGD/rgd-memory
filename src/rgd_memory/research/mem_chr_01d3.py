"""01D.3 finite information-value and reflective-demand lab.

All inputs are trusted synthetic fixture objects, not owner receipts or an ABI.
No real clock, evidence retrieval, learning, policy enforcement or deletion.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

from . import mem_chr_01d2 as dep

MAX_QUERIES = 16
MAX_WEIGHT = 100
MAX_REVIEWS = 16
MAX_ARTIFACTS = 12
MAX_TEXT = 512
MAX_STEP = 4096
MAX_SCENARIOS = 16
MAX_COST = 10000
KINDS = frozenset({"TAG", "REMINDER", "HYPOTHESIS", "LESSON_CANDIDATE",
                   "RETROSPECTIVE_INTERPRETATION"})
OUTCOMES = frozenset({"REVIEW_COMPLETED", "REVIEW_ABORTED", "REVIEW_INCONCLUSIVE"})


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def bounded_int(value, lo, hi, name):
    require(type(value) is int and lo <= value <= hi, name)


def text(value):
    require(type(value) is str and 0 < len(value) <= MAX_TEXT, "invalid inert text")


@dataclass(frozen=True)
class Query:
    id: str
    truth: int


@dataclass(frozen=True)
class Catalog:
    scope: str
    world_count: int
    factors: tuple[dep.Factor, ...]
    queries: tuple[Query, ...]

    @property
    def refs(self):
        return frozenset().union(*(f.requirements for f in self.factors))

    def problem(self, q):
        return dep.Problem(self.scope, self.world_count, q.truth, self.factors)


def validate_catalog(c):
    require(type(c) is Catalog, "catalog type")
    dep.token(c.scope)
    require(type(c.queries) is tuple and 1 <= len(c.queries) <= MAX_QUERIES, "query budget")
    ids = []
    for q in c.queries:
        require(type(q) is Query, "query type")
        dep.token(q.id)
        ids.append(q.id)
        dep.validate(c.problem(q))
    require(len(ids) == len(set(ids)), "duplicate query ID")


@dataclass(frozen=True)
class Demand:
    catalog: Catalog
    # Complete bounded absolute weights, not evidence/confidence.
    weights: tuple[tuple[str, int], ...]
    # Ordered exact local review refs and ordinals of accepted decisions.
    adopted: tuple[tuple[str, int], ...] = ()
    # Conservative union of requirements behind adopted demand. Not a grant.
    dependencies: frozenset[str] = frozenset()


def weight_map(c, pairs, complete):
    require(type(pairs) is tuple and len(pairs) <= MAX_QUERIES, "weight list")
    result = {}
    ids = {q.id for q in c.queries}
    for pair in pairs:
        require(type(pair) is tuple and len(pair) == 2, "weight pair")
        q, w = pair
        require(type(q) is str and q in ids and q not in result, "query weight scope")
        bounded_int(w, 0, MAX_WEIGHT, "weight bound")
        result[q] = w
    require(not complete or set(result) == ids, "incomplete demand")
    return result


def validate_demand(c, d):
    require(type(d) is Demand and d.catalog == c, "demand catalog mismatch")
    weight_map(c, d.weights, True)
    require_closed_refs(c, d.dependencies)
    require(bool(d.adopted) or not d.dependencies, "initial demand has no adopted dependencies")
    require(type(d.adopted) is tuple and len(d.adopted) <= MAX_REVIEWS, "adoption budget")
    seen, last = set(), -1
    for row in d.adopted:
        require(type(row) is tuple and len(row) == 2, "adoption row")
        ref, step = row
        dep.token(ref)
        bounded_int(step, 0, MAX_STEP, "adoption ordinal")
        require(ref not in seen and step > last, "adoption replay or order")
        seen.add(ref)
        last = step


def initial_demand(c, weights):
    validate_catalog(c)
    d = Demand(c, tuple(sorted(weight_map(c, weights, True).items())))
    validate_demand(c, d)
    return d


def ref_set(c, refs):
    require(type(refs) is frozenset and all(type(r) is str for r in refs), "immutable refs required")
    require(refs <= c.refs, "refs outside exact catalog")


def require_closed_refs(c, refs):
    ref_set(c, refs)
    for factor in c.factors:
        if factor.ref in refs:
            require(factor.requirements <= refs, "missing required dependency")


@dataclass(frozen=True)
class Loss:
    weighted: int
    lost: tuple[str, ...]
    unknown_full: tuple[str, ...]
    statuses: tuple[tuple[str, str], ...]


class ValueModel:
    """Computes complete witness families once from exact fixture inputs."""
    def __init__(self, c):
        validate_catalog(c)
        self.catalog = c
        self._reports = tuple((q.id, dep.analyze(c.problem(q))) for q in c.queries)

    def loss(self, demand, absent=frozenset()):
        c = self.catalog
        validate_demand(c, demand)
        ref_set(c, absent)
        weights = weight_map(c, demand.weights, True)
        lost, unknown, statuses = [], [], []
        for qid, report in self._reports:
            require(report.status != "INCONSISTENT_INPUT", "inconsistent model; recompute, no loss score")
            status = dep.after_withdrawal(report.problem, report, absent)
            statuses.append((qid, status))
            if report.status == "UNKNOWN":
                unknown.append(qid)
            elif status == "UNKNOWN":
                lost.append(qid)
        return Loss(sum(weights[q] for q in lost), tuple(lost), tuple(unknown), tuple(statuses))

    def marginal(self, demand, absent, ref):
        ref_set(self.catalog, absent)
        require(type(ref) is str and ref in self.catalog.refs - absent, "ref not currently modeled present")
        return self.loss(demand, absent | frozenset({ref})).weighted - self.loss(demand, absent).weighted


@dataclass(frozen=True)
class Scenario:
    recovered: frozenset[str]
    probability: Fraction


@dataclass(frozen=True)
class RetrievalValue:
    current_loss: int
    expected_residual_loss: Fraction
    expected_gain: Fraction
    cost: int
    net: Fraction
    scenario_gains: tuple[tuple[frozenset[str], int], ...]


def expected_retrieval(model, demand, absent, recoverable, outcomes, cost):
    """Pure modeled restoration, no actual retrieval or permission."""
    c = model.catalog
    ref_set(c, absent)
    ref_set(c, recoverable)
    require(recoverable <= absent, "recoverable must be modeled absent")
    bounded_int(cost, 0, MAX_COST, "attempt cost")
    require(type(outcomes) is tuple and 1 <= len(outcomes) <= MAX_SCENARIOS, "scenario count")
    current = model.loss(demand, absent).weighted
    prob, residual, seen, gains = Fraction(0), Fraction(0), set(), []
    for s in outcomes:
        require(type(s) is Scenario, "scenario type")
        ref_set(c, s.recovered)
        require(s.recovered <= recoverable and s.recovered not in seen, "ineligible or duplicate recovery")
        require(type(s.probability) is Fraction and 0 < s.probability <= 1
                and s.probability.denominator <= 1000000, "scenario probability")
        seen.add(s.recovered)
        prob += s.probability
        after = model.loss(demand, absent - s.recovered).weighted
        require(0 <= after <= current, "restoration must not increase modeled loss")
        residual += s.probability * after
        gains.append((s.recovered, current - after))
    require(prob == 1, "probabilities must sum to one")
    gain = current - residual
    return RetrievalValue(current, residual, gain, cost, gain - cost, tuple(gains))


@dataclass(frozen=True)
class RetentionIndex:
    ref: str
    marginal_loss: int
    age_steps: int
    decayed_salience: Fraction
    index: Fraction
    mandatory_preservation: bool


def retention_index(model, demand, absent, ref, *, captured_step, now_step,
                    half_life_steps, initial_salience, mandatory=frozenset()):
    """Advisory index only. No deletion, permission, TTL or physical clock."""
    ref_set(model.catalog, mandatory)
    ref_set(model.catalog, absent)
    require(mandatory.isdisjoint(absent), "mandatory dependency cannot be modeled absent in this plan")
    bounded_int(captured_step, 0, MAX_STEP, "capture ordinal")
    bounded_int(now_step, captured_step, MAX_STEP, "current ordinal")
    bounded_int(half_life_steps, 1, MAX_STEP, "half-life")
    bounded_int(initial_salience, 0, MAX_WEIGHT, "initial salience")
    age = now_step - captured_step
    salience = Fraction(initial_salience, 1 << (age // half_life_steps))
    marginal = model.marginal(demand, absent, ref)
    return RetentionIndex(ref, marginal, age, salience, marginal + salience, ref in mandatory)


@dataclass(frozen=True)
class Episode:
    ref: str
    capture_step: int
    trace_refs: tuple[str, ...]
    action: str
    observed_outcome: str
    recorded_reason: str | None


@dataclass(frozen=True)
class Artifact:
    kind: str
    text: str
    query: str


@dataclass(frozen=True)
class Review:
    ref: str
    subject: str
    step: int
    predecessor: str | None
    outcome: str
    evidence: tuple[str, ...]
    artifacts: tuple[Artifact, ...]
    suggestions: tuple[tuple[str, int], ...]


@dataclass(frozen=True)
class Journal:
    catalog: Catalog
    episode: Episode
    reviews: tuple[Review, ...] = ()


def validate_episode(c, episode):
    require(type(episode) is Episode, "episode type")
    dep.token(episode.ref)
    bounded_int(episode.capture_step, 0, MAX_STEP, "event ordinal")
    require(type(episode.trace_refs) is tuple and len(episode.trace_refs) <= dep.MAX_REFS,
            "trace references")
    require_closed_refs(c, frozenset(episode.trace_refs))
    require(len(episode.trace_refs) == len(set(episode.trace_refs)), "duplicate trace ref")
    text(episode.action)
    text(episode.observed_outcome)
    if episode.recorded_reason is not None:
        text(episode.recorded_reason)
        require(bool(episode.trace_refs), "recorded reason requires trace reference")


def new_journal(c, episode):
    validate_catalog(c)
    validate_episode(c, episode)
    return Journal(c, episode)


def validate_review(c, episode, review, prior):
    require(type(review) is Review, "review type")
    dep.token(review.ref)
    require(review.subject == episode.ref and review.ref != episode.ref, "review subject mismatch")
    bounded_int(review.step, episode.capture_step + 1, MAX_STEP, "review must be later")
    require(review.predecessor == (prior[-1].ref if prior else None), "review lineage mismatch")
    require(not prior or review.step > prior[-1].step, "review order")
    require(all(r.ref != review.ref for r in prior), "review replay")
    require(type(review.outcome) is str and review.outcome in OUTCOMES, "review outcome")
    require(type(review.evidence) is tuple and len(review.evidence) <= dep.MAX_REFS, "review evidence")
    refs = frozenset(review.evidence)
    require_closed_refs(c, refs)
    require(len(refs) == len(review.evidence), "duplicate evidence")
    require(type(review.artifacts) is tuple and len(review.artifacts) <= MAX_ARTIFACTS, "artifact budget")
    ids = {q.id for q in c.queries}
    for artifact in review.artifacts:
        require(type(artifact) is Artifact and type(artifact.kind) is str and artifact.kind in KINDS,
                "artifact kind")
        text(artifact.text)
        require(type(artifact.query) is str and artifact.query in ids, "artifact query scope")
    proposed = weight_map(c, review.suggestions, False)
    require(set(proposed) <= {a.query for a in review.artifacts}, "suggestion lacks artifact")
    if review.artifacts or review.suggestions:
        require(bool(refs.intersection(episode.trace_refs)), "review must reference original trace")
    if review.outcome != "REVIEW_COMPLETED":
        require(not review.suggestions, "noncompleted review cannot propose demand revision")


def validate_journal(c, journal):
    require(type(journal) is Journal and journal.catalog == c, "journal catalog mismatch")
    validate_episode(c, journal.episode)
    require(type(journal.reviews) is tuple and len(journal.reviews) <= MAX_REVIEWS, "review budget")
    for i, review in enumerate(journal.reviews):
        validate_review(c, journal.episode, review, journal.reviews[:i])


def journal_requirements(journal):
    return frozenset(journal.episode.trace_refs).union(*(frozenset(r.evidence) for r in journal.reviews))


def append_review(c, journal, review, readable):
    """Append supplied synthetic metadata, not generated reflection or a commit."""
    validate_catalog(c)
    validate_journal(c, journal)
    ref_set(c, readable)
    require(len(journal.reviews) < MAX_REVIEWS, "review budget")
    validate_review(c, journal.episode, review, journal.reviews)
    require(journal_requirements(journal) | frozenset(review.evidence) <= readable,
            "episode/review dependency not supplied as readable")
    return Journal(c, journal.episode, journal.reviews + (review,))


@dataclass(frozen=True)
class Decision:
    prior: Demand
    review: Review
    step: int
    approved: tuple[tuple[str, int], ...]


def adopt_demand(c, demand, journal, decision, readable):
    """Explicit fixture policy decision, not an operational authorization."""
    validate_catalog(c)
    validate_demand(c, demand)
    validate_journal(c, journal)
    ref_set(c, readable)
    require(type(decision) is Decision and decision.prior == demand, "stale demand decision")
    require(bool(journal.reviews) and decision.review == journal.reviews[-1], "review not exact current tip")
    review = decision.review
    require(review.outcome == "REVIEW_COMPLETED", "review not completed")
    bounded_int(decision.step, review.step, MAX_STEP, "decision before review")
    require(len(demand.adopted) < MAX_REVIEWS, "adoption budget")
    require(all(ref != review.ref for ref, _ in demand.adopted), "review already adopted")
    require(not demand.adopted or review.step > demand.adopted[-1][1], "stale review ordinal")
    dependencies = demand.dependencies | journal_requirements(journal)
    require(dependencies <= readable, "review or prior demand dependency no longer supplied")
    approved = weight_map(c, decision.approved, False)
    proposed = weight_map(c, review.suggestions, False)
    require(bool(approved) and all(proposed.get(q) == w for q, w in approved.items()),
            "decision must select exact proposed weights")
    weights = weight_map(c, demand.weights, True)
    weights.update(approved)  # replacement, not accumulation or evidence update
    result = Demand(c, tuple(sorted(weights.items())), demand.adopted + ((review.ref, decision.step),),
                    dependencies)
    validate_demand(c, result)
    return result
