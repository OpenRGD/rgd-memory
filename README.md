# RGD-Memory

**Experimental / non-normative / non-actuating.** Memory Projection & Retrieval for [OpenRGD](https://github.com/OpenRGD/openrgd).

RGD-Memory is a consumer and derived-view component for long-lived cognitive memory. It does not own the robot's canonical life history. Chronons belong to RGD-Physics / History; memory projections, indexes and autobiographical views may be rebuilt from lawful retained evidence. Historical records do not automatically establish truth, authority or completeness.

## Scope of this foundation

MEM-FOUNDATION-01A establishes ownership, public source pins, unresolved contract questions, a research plan and offline consistency checks. It is not a projection database, vector service, real History reader/writer, Life issuer, anchor resolver or deployed module. No private research assets, real robot observations or existing upstream schemas are copied into this repository.

- [Architecture and ownership](docs/architecture/OWNERSHIP.md)
- [Contract reconciliation](docs/architecture/CONTRACT_RECONCILIATION.md)
- [Public source register](docs/architecture/SOURCE_PINS.json)
- [Query-sufficiency research plan](docs/research/MEM_CHR_01B_PLAN.md)
- [Cross-owner review requests](docs/handoffs/MEM_FOUNDATION_01A.md)
- [Roadmap](ROADMAP.md) · [Maturity](STATUS.json)

## Offline foundation checks

Python 3.10+; standard library only. From a clean checkout:

```sh
PYTHONPATH=src python3 -m rgd_memory.foundation
PYTHONPATH=src python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 -O -m unittest discover -s tests -v
```

These checks validate local foundation metadata and exact-byte Git blob references supplied by a caller. They do not authenticate a remote source, validate upstream runtime behavior or assert that Memory is operational.

The first research implementation will be fixture-only. A later SQLite/FTS5 baseline, temporal/relational retrieval and multimodal indexes require separate experimental review. No database or embedding model has been selected as a production standard.

## License

MIT for this repository's original contributions; upstream artifacts remain under their respective licenses. See [LICENSE](LICENSE).
