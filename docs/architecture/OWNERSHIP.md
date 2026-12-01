# MEM-FOUNDATION-01A — Ownership and boundaries

Status: candidate architecture / no normative or deployment change.

## Memory is not History

L0: volatile perception and working traces (source/runtime owners).
L1: authorized evidence and availability (RI / Vault).
L2: one logical canonical Chronon history (RGD-Physics / History).
L3: derived cognitive memories and indexes (Memory).
L4: derived autobiographical views of Life (Memory, subject to verified identity and history).

These are logical responsibilities, not five databases. Preserve capture coverage, gaps, original evidence references and retention scope; neither a missing record nor a missing payload proves absence. Event-triggered, periodic and burst capture are candidate policies of acquisition/history owners, not Memory-issued Chronons.

| Component | Owns | Memory boundary |
|---|---|---|
| Core-C / external Identity | Life, Agent, binding, activation, current role/fence | Consume exact verified association, never issue identity or restore grants. |
| Chronograf | qualified clocks, mapping validity, uncertainty and opaque anchors | Consume qualified relations and revisions, never allocate anchors or reinterpret a handle as time. |
| Physics / History | Chronon/Aion semantics, canonical append, authorized writer, receipts and watermark | Read only through negotiated authorized interface. Commit proposals require independent effect/role gate. |
| RI / Evidence Vault | source observation, original payloads, access and availability | Reference exact owner artifacts; no new acquisition, no proof from hash alone. |
| Core-B / COG / Work / Imagination | admission, goals, cognitive use, synthetic review and effects | Memory returns context, does not admit Work or execute effects. |
| EVOL / CAL | exact as-built, inventory/mutation, calibration revisions and applicability | Preserve original scope and later revision links; no silent cross-model carry-over. |
| Module Manager / Console | software lifecycle and workspace presentation | Future consumer integration; no implied grant or additional database authority. |

Memory owns L3/L4 derivation, eight memory classes, retrieval, dependency and index lifecycle, reconstruction, and invalidation of its own derived data. Privacy and erasure policy are external owner/governance requirements, not certified by an index purge.

## Initial implementation boundary

No services, sockets, model invocation, raw sensor collection, physical effects or canonical writes in the foundation. The package is a small offline metadata-checking scaffold. The next research lab uses explicitly synthetic records, not fabricated Chronon IDs or anchor receipts. Reference-only consumer types are negotiated before any new shared ABI. An in-process library is sufficient initially; a service/IPC boundary needs a separate design, capacity and isolation review.

## Long-lived continuity

Life is not the model, boot, software agent, model artifact or body. Keep independent owner-issued identity/association, exact source root, accepted as-built/CAL revision and boot/session context. Migration/restore requires current authority, not a historical role or checkpoint; a fork is distinct. A checkpoint is a derived recovery hint. An expired/revoked access grant remains expired/revoked after recovery.

No safety loop waits for memory. Unknown/stale/revoked evidence must not authorize action.
