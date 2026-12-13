# Batch Review Submissions (`community/submissions/`)

Place schema-validated JSON review packs exported from the [Interactive Statutory Explorer](https://l0cka.github.io/lean-aus-law/) (**Review Queue → Download JSON Review Pack**) in this directory via Pull Request.

See [`../SCHEMA.md`](../SCHEMA.md) for the exact `schema_version = 1` envelope, verdict codes, and non-authoritative terms. Merged files are compiled automatically by `scripts/compile_community_reviews.py` into `community/reviews.jsonl`, `community/triage_report.md`, and `docs/data/community.json`.
