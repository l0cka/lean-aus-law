# Community Verification Dataset Schema (`community/`)

This directory stores **strictly non-authoritative, crowdsourced verification signals** contributed through the [Interactive Statutory Explorer](https://l0cka.github.io/lean-aus-law/) and public GitHub Issue Forms.

> **Epistemic boundary:** Community submissions **never** modify `results/proved.*`, `results/mechanical.*`, `results/hazards.*`, `results/summary.json`, or any Lean 4 theorem in `AusLawGen`. Community signals do not constitute legal advice or authoritative statutory interpretation; they exist solely to help surface parser edge cases, track independent source checks, and prioritise detector improvements for future corpus snapshots.

## Files

| File | Description |
| :--- | :--- |
| `community/submissions/*.json` | Validated batch review packs submitted via Pull Request (exported from the explorer's Review Queue). |
| `community/maintainer_audits.jsonl` | Optional maintainer-curated hand-audit records (rendered distinctly from ad-hoc community input). |
| `community/reviews.jsonl` | Deterministic, deduplicated log compiled by `scripts/compile_community_reviews.py` from maintainer-accepted GitHub Issues (`community-review` + `accepted-intake` labels) and `community/submissions/*.json`. |
| `community/triage_report.md` | Generated maintainer summary ranking reported false-positive classes (`fp_reason`), affected instruments, and disputed rows for future parser hardening. |
| `docs/data/community.json` | Compact aggregate verdict counts published to the static Interactive Explorer. Publishes **structured counts and public issue/batch references only** — never arbitrary user prose or HTML. |

## Record Schema (`schema_version = 1`)

Each line in `community/reviews.jsonl` (and each entry inside `reviews[]` of a `community/submissions/*.json` batch file) has the following fields:

| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `schema_version` | `integer` | Yes | Must be `1`. |
| `snapshot_date` | `string` | Yes | Must match `results/summary.json` (`"2026-12-09"`). |
| `record_id` | `string` | Yes | Exact `fault_id` or `hazard_id` present in `results/*.jsonl`. |
| `dataset` | `string` | Yes | `"proved"`, `"mechanical"`, or `"hazards"` (must match the dataset owning `record_id`). |
| `verdict` | `string` | Yes | Canonical verdict code allowed for `dataset` (see tables below). |
| `fp_reason` | `string \| null` | No | Optional structured false-positive diagnostic code (only valid when `verdict` is `"false_positive"` or `"not_real"`). |
| `checked_register_source` | `boolean` | Yes | `true` if the submitter opened and checked the pinned `legislation.gov.au` compilation. |
| `rationale` | `string` | No | Optional brief public explanation (max 1,000 chars; kept in `community/reviews.jsonl` and GitHub Issues, never rendered as raw prose in `docs/data/community.json`). |
| `submitter` | `string` | Yes | Attribution key (e.g. `"github:<login>"`). |
| `source_ref` | `string` | Yes | Provenance pointer (e.g. `"issue#42"` or `"batch:submissions/2026-12-15-handle.json"`). |
| `submitted_at` | `string` | Yes | ISO-8601 UTC timestamp (`YYYY-MM-DDTHH:MM:SSZ`). |

### Batch Submission File Envelope (`community/submissions/*.json`)

```json
{
  "schema_version": 1,
  "snapshot_date": "2026-12-09",
  "exported_at": "2026-12-14T00:00:00Z",
  "submitter_note": "Optional public handle or affiliation",
  "reviews": [
    {
      "record_id": "auslaw-hazard-db379104aad4",
      "dataset": "hazards",
      "verdict": "real_read_in",
      "fp_reason": null,
      "checked_register_source": true,
      "rationale": "Part VIII s 71 extends 'marriage' to void marriages for s 79A orders."
    }
  ]
}
```

## Canonical Verdict Codes

### Faults (`dataset` in `{"proved", "mechanical"}`)

| Code | Polarity | Meaning |
| :--- | :--- | :--- |
| `confirmed_fault` | Positive | Real statutory or Register defect verified against the pinned compilation. |
| `false_positive` | Negative | Extraction, parser, or classification artefact rather than a real statutory defect. |
| `benign_contextual` | Neutral | Matches literal text, but legally harmless, transitional, or intended. |
| `unsure` | Neutral | Ambiguous or requires further Register / legal verification. |

Allowed `fp_reason` values when `verdict == "false_positive"`:
`non_opc_formatting`, `heading_or_note_match`, `wrong_target_resolution`, `amendment_already_in_force`, `transitional_misclassified`, `other`.

### Binding Hazards (`dataset == "hazards"`)

| Code | Polarity | Meaning |
| :--- | :--- | :--- |
| `real_lexical` | Positive | Real binding hazard; lexical reading is right. |
| `real_read_in` | Positive | Real binding hazard; read-in reading is right. |
| `real_nothing_turns` | Positive | Real binding hazard; nothing turns on the choice. |
| `not_real` | Negative | False positive (not a genuine binding hazard). |
| `unsure` | Neutral | Needs full-text statutory construction review. |

Allowed `fp_reason` values when `verdict == "not_real"`:
`ordinary_sense`, `longer_term_substring`, `wrong_scope_limit`, `anaphoric_shorthand`, `heading_match`, `other`.

## Moderation & Deduplication Rules

1. **Maintainer-triaged intake**: GitHub Issues are only ingested by `scripts/compile_community_reviews.py` when they carry **both** `community-review` and `accepted-intake` labels (excluding any issue labelled `spam` or `invalid`). Batch JSON files are only ingested after being merged into `community/submissions/` via Pull Request.
2. **One latest vote per `(submitter, record_id)`**: If the same submitter submits multiple reviews for the same `record_id`, only the newest timestamped record is retained in `community/reviews.jsonl` and `docs/data/community.json`.
3. **Disputed flag**: A record is marked `disputed: true` in `docs/data/community.json` whenever it has at least one Positive verdict and at least one Negative verdict.
