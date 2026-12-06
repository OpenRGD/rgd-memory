"""Candidate modeled tariffs v2; no measured CPU or RAM equivalence."""
MODEL = {
  "mc.integer": {
    "fixed_scalar": 4,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "mc.sequence": {
    "fixed_scalar": 8,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "mc.context": {
    "fixed_scalar": 48,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "mc.ref_code": {
    "fixed_scalar": 24,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "mc.ref_value": {
    "fixed_scalar": 12,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "mc.episode_value": {
    "fixed_scalar": 12,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "mc.episode_code": {
    "fixed_scalar": 32,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "mc.check_state": {
    "fixed_scalar": 48,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "mc.pack": {
    "fixed_scalar": 384,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "mc.unpack": {
    "fixed_scalar": 384,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "mc.encode": {
    "fixed_scalar": 24,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "mc.decode": {
    "fixed_scalar": 24,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "mc.measure": {
    "fixed_scalar": 16,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "ml.hex_digest": {
    "fixed_scalar": 72,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "ml.state": {
    "fixed_scalar": 12,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "ml.origin_scope": {
    "fixed_scalar": 8,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "ml.refs_for": {
    "fixed_scalar": 96,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "ml.episodes_for": {
    "fixed_scalar": 48,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "ml.support": {
    "fixed_scalar": 256,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "ml.evidence_status": {
    "fixed_scalar": 48,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "ml.validate_batches": {
    "fixed_scalar": 384,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "ml.seal": {
    "fixed_scalar": 32,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "ml.open_envelope": {
    "fixed_scalar": 144,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "ml.begin": {
    "fixed_scalar": 16,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "ml.admission": {
    "fixed_scalar": 256,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "ml.advance": {
    "fixed_scalar": 384,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "ml.inspect": {
    "fixed_scalar": 256,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "sc.signal": {
    "fixed_scalar": 16,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "sc.check_codes": {
    "fixed_scalar": 32,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "sc.seal": {
    "fixed_scalar": 24,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "sc.open_envelope": {
    "fixed_scalar": 24,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "sc.begin": {
    "fixed_scalar": 12,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "sc.advance": {
    "fixed_scalar": 64,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "sc.forget": {
    "fixed_scalar": 48,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "sc.events": {
    "fixed_scalar": 128,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "sc.features": {
    "fixed_scalar": 256,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "sc.priorities": {
    "fixed_scalar": 128,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "sc.pair_information": {
    "fixed_scalar": 128,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "sc.joint_objective": {
    "fixed_scalar": 64,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "sc.inspect": {
    "fixed_scalar": 32,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "nc.increment": {
    "fixed_scalar": 8,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "nc.maps": {
    "fixed_scalar": 96,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "nc.add": {
    "fixed_scalar": 64,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "nc.plan": {
    "fixed_scalar": 384,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "legacy.validate_header": {
    "fixed_scalar": 64,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "legacy.validate_state": {
    "fixed_scalar": 512,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "legacy.validate_packet": {
    "fixed_scalar": 384,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "legacy.ingest": {
    "fixed_scalar": 256,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "legacy.local_worlds": {
    "fixed_scalar": 64,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "legacy.exact_refs": {
    "fixed_scalar": 64,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "legacy.make_review": {
    "fixed_scalar": 128,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "legacy.adopt_review": {
    "fixed_scalar": 192,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "legacy.review_valid": {
    "fixed_scalar": 128,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "legacy.mask_for": {
    "fixed_scalar": 16,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "up.pack": {
    "fixed_scalar": 16,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "up.unpack": {
    "fixed_scalar": 48,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "up.common_proposal": {
    "fixed_scalar": 16,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "up.common_gate": {
    "fixed_scalar": 16,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "size.node": {
    "fixed_scalar": 4,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "size.string": {
    "fixed_scalar": 2,
    "unit_scalar": 1,
    "unit_read": 0,
    "unit_write": 0
  },
  "size.sort": {
    "fixed_scalar": 0,
    "unit_scalar": 1,
    "unit_read": 0,
    "unit_write": 0
  },
  "parse.bytes": {
    "fixed_scalar": 16,
    "unit_scalar": 1,
    "unit_read": 1,
    "unit_write": 0
  },
  "emit.bytes": {
    "fixed_scalar": 16,
    "unit_scalar": 1,
    "unit_read": 0,
    "unit_write": 1
  },
  "hash.bytes": {
    "fixed_scalar": 32,
    "unit_scalar": 1,
    "unit_read": 1,
    "unit_write": 0
  },
  "cache.lookup": {
    "fixed_scalar": 16,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "cache.scan": {
    "fixed_scalar": 4,
    "unit_scalar": 0,
    "unit_read": 0,
    "unit_write": 0
  },
  "cache.compare": {
    "fixed_scalar": 8,
    "unit_scalar": 1,
    "unit_read": 1,
    "unit_write": 0
  },
  "cache.hit": {
    "fixed_scalar": 8,
    "unit_scalar": 0,
    "unit_read": 1,
    "unit_write": 0
  },
  "cache.insert": {
    "fixed_scalar": 16,
    "unit_scalar": 1,
    "unit_read": 0,
    "unit_write": 1
  }
}
