"""E2 facade over retained legacy behavior; no historical source edits."""
from . import mem_chr_01d5b4a2_policy as source
from .mem_chr_01d5b4a2_policy import (Hold, MAX_STATE, MAX_PACKET, QIDS, PROFILE, REFLECTIVE)
from .mem_chr_01d5b4c4e2_meter import current, metered, need


def shared(m):
    need(m is current(), "E2 separate legacy meter")


@metered("legacy.validate_header")
def validate_header(h,m):
    shared(m)
    return source.validate_header(h,m)


@metered("legacy.validate_state")
def validate_state(s,m):
    shared(m)
    return source.validate_state(s,m)


@metered("legacy.validate_packet")
def validate_packet(s,p,m):
    shared(m)
    return source.validate_packet(s,p,m)


@metered("legacy.ingest")
def ingest(s,p,eligible,m):
    shared(m)
    return source.ingest(s,p,eligible,m)


@metered("legacy.local_worlds")
def local_worlds(s,m):
    shared(m)
    return source.local_worlds(s,m)


@metered("legacy.exact_refs")
def exact_refs(s,m):
    shared(m)
    return source.exact_refs(s,m)


@metered("legacy.review_valid")
def review_valid(s,m):
    shared(m)
    return source.review_valid(s,m)


@metered("legacy.make_review")
def make_review(s,m):
    shared(m)
    need(s["arm"]=="M2","E2 unshuffled producer")
    return source.make_review(s,m)


@metered("legacy.adopt_review")
def adopt_review(s,proposal,m):
    shared(m)
    need(s["arm"]=="M2","E2 unshuffled gate")
    return source.adopt_review(s,proposal,m)


@metered("legacy.mask_for")
def mask_for(n,q):
    need(type(n) is int and n in (8,16,32),"world count")
    current().charge(world_predicate_test=n)
    return source.mask_for(n,q)
