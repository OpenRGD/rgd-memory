# C.4C — Active Statistical Control

**Candidate / synthetic development only / offline / non-normative.**
Exact C.4B parent `0b0f9de4532d0cc8212d7e7de9e7fcc819f39b2d` (#19).
No original evidence, MC1/ML1, budget or policy changed.

## Shared statistical base SC1

C.3 identified 45 same-length unary/parity weight classes with distinct
uniquely maximal failure topics. M3 must explicitly retain pair
distinctions. M2/M3/M4 receive exactly the same new common base,
conditional on their own actually retained observations. M0/M1 remain
static. No new semantic lesson for M3. M4 intervention deferred.

SC1 = ["SC1", ML1-array, observed-code-string]. Each absolute cycle has
one of 12 cells (3 pair topics x 2 outcomes x 2 legal operational
queries) represented by 1..c, or 0 for an explicitly forgotten cycle.
Trailing zeroes omitted. At most 12 symbols; Life, arm, scope and
ordinal already in ML1/MC1. Input is a projection of exactly one
validated current public packet: cycle, scope, episode, topic,
outcome, operational query. No source refs, factor content, scenario
label, hidden query or future evidence. Trusted fixture boundary,
not authenticated transport. Same Life/arm/world count and next cycle;
no prefix replay or backfilling forgotten signals. Historical codes
are retained separately by ordinal, never influence active priorities.
Same-scope stats persist up to six cycles. Explicit discard may remove
all/part; zero gaps do not count as data or consecutive failures.
Interior zeroes may not save space; allocator choice/tariffs C.4E.

Derived features (no persistent cache): exact 12-cell counts,
per-topic occurrence and failure counts, per-query counts/failures,
recent failures within last three absolute cycles, last seen,
longest same-topic consecutive-cycle failure streak. No causal inference.
Pair weight = 1 + 12*f + min(11, n + recent_failures + longest_streak
+ floor(4*(f+1)/(n+2))) for observed topics, else 1.
Unique largest failure count strictly dominates the secondary term.
Query weights extend the previous shared unary/parity formula to the
actually retained current-scope signals, plus recent operational
query failure counts. Counts/smoothing are not truth probabilities.
Coefficients are candidate design choices, not fit to study outcomes.

Candidate common local objective:
3 * sum(query weights for determinate local unary/parity queries)
+ sum(pair weight * (4 - number of possible joint truth assignments)).
Pair term values correlations even when each unary is undetermined.
Fixed-weight weakening of consistent local world set cannot increase
objective. Factor 3 scales complete pair and unary contributions
equally at unit weight; correlated terms can overlap and are not
independent information. This is not the confirmatory endpoint.
C.4E must use fixed preallocation weights when comparing evictions,
count telemetry costs and reconcile M2 reflection boosts against
common base, not silently use legacy absolute overrides. C.4D must
share base. No policy consumes SC1 or objective here.

## Acceptance

- 15 mechanism methods: cell bijection, C.3 witness, shared base, controls,
  scope separation, time/missing data, discard, input rejection,
  bounded bytes, explicit joint information and monotonicity.
- Reproduce 22,620 original ordered windows / 13,938 unique nonzero
  cues / 793 classes / 45 alias classes. Show new pair priority
  retains each unique maximal failure topic. All one-world expansion
  edges at n=8 under two fixed vectors (local arithmetic, not scoring).
- Reuse pinned B.4B, C.1, C.3, C.4A and C.4B reports. Shadow all
  12,480 primary states, preserve exact MC1 and ML1 bytes/digests,
  observe current public packet once per cycle. Reconcile scoped
  last-four unique cue agreement at scheduled M3 cuts against C.3.
  Full-scope six-cycle statistics separate. Match base across
  M2/M3/M4. Retain all exact row hashes, codes and weights, report
  entire envelope bytes. Shadow retention under no new allocation
  pressure; historic policies lacked persistent telemetry. Agreement
  measures reconstruction of past signals, not future accuracy,
  fairness, knowledge, or learning efficacy.
- Durable retention of original report and exact digests.

No new policy trajectory, comparative score, test cohort, source
access, runtime adoption, merge or capacity freeze. Old caps only
size references. C.4D redesigns negative control, C.4E instruments
and integrates all common costs, C.4F recalibrates and measures
actual exposure/feasibility. Independent review, protected custody
and protocol freeze remain HOLD.
