"""Finite mathematical reference helpers for 01D.1, not a runtime ABI.

No clock, source, permission or storage operations. Callers must already have
a finite synthetic universe and a permitted comparable query scope.
"""
from itertools import combinations, product


def subsets(items):
    items = tuple(items)
    for n in range(len(items) + 1):
        for row in combinations(items, n):
            yield frozenset(row)


def image_set(worlds, true_worlds):
    """Boolean predicate specified by its true-set in a fixed universe."""
    return frozenset(w in true_worlds for w in worlds)


def signature(worlds, queries):
    return tuple(image_set(worlds, q) for q in queries)


def label(answer):
    if answer == frozenset():
        return "INCONSISTENT_INPUT"
    if answer == frozenset({True}):
        return "PROVED_TRUE"
    if answer == frozenset({False}):
        return "PROVED_FALSE"
    if answer == frozenset({False, True}):
        return "UNKNOWN"
    raise ValueError("not a Boolean image")


def width_loss(reference, relaxed):
    """A nonnegative difference on consistent, sound image sets only."""
    if not reference or not relaxed or not reference <= relaxed:
        raise ValueError("inconsistent or non-nested image")
    return len(relaxed) - len(reference)


def marginal_key(worlds):
    """Coordinate marginals; empty worlds explicitly distinguished."""
    if not worlds:
        return None
    n = len(next(iter(worlds)))
    if any(len(w) != n for w in worlds):
        raise ValueError("mixed arity")
    return tuple(frozenset(w[i] for w in worlds) for i in range(n))


def marginal_relaxation(worlds):
    key = marginal_key(worlds)
    return frozenset() if key is None else frozenset(product(*map(sorted, key)))


def fiber_conflicts(states, encode, queries):
    """Return pairs of equal answer-bearing encodings with differing signatures."""
    seen, conflicts = {}, []
    queries = tuple(queries)
    for w in states:
        key, sig = encode(w), signature(w, queries)
        if key in seen:
            prior, prior_sig = seen[key]
            if prior_sig != sig:
                conflicts.append((prior, w))
        else:
            seen[key] = (w, sig)
    return conflicts


def signature_bound(states, queries):
    """Combinatorial fixed-length bits, ignoring external data and metadata."""
    queries = tuple(queries)
    m = len({signature(w, queries) for w in states})
    if not m:
        raise ValueError("empty input collection")
    return m, (m - 1).bit_length()


def eligible_worlds(universe, constraints):
    """Set intersection only; constraints are already qualified synthetic inputs."""
    result = frozenset(universe)
    for constraint in constraints:
        result = result.intersection(constraint)
    return result
