from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

REPO_ROOT = Path(__file__).resolve().parents[1]


def load_compiler_module():
    spec = importlib.util.spec_from_file_location(
        "compile_community_reviews",
        REPO_ROOT / "scripts" / "compile_community_reviews.py",
    )
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def make_fixture_repo(tmp: Path) -> None:
    res = tmp / "results"
    res.mkdir(parents=True, exist_ok=True)
    (res / "summary.json").write_text(
        json.dumps({"snapshot_date": "2026-12-09"}),
        encoding="utf-8",
    )
    (res / "proved.jsonl").write_text(
        json.dumps(
            {
                "fault_id": "auslaw-proved-aaaaaaaaaaaa",
                "source_series_id": "C2004A00818",
                "source_act_title": "Corporations Act 2001",
                "kind": "repealed_target_act",
            }
        )
        + "\n",
        encoding="utf-8",
    )
    (res / "mechanical.jsonl").write_text("", encoding="utf-8")
    (res / "hazards.jsonl").write_text(
        json.dumps(
            {
                "hazard_id": "auslaw-hazard-bbbbbbbbbbbb",
                "source_series_id": "C2004A00275",
                "source_act_title": "Family Law Act 1975",
                "kind": "definition_binding_hazard",
            }
        )
        + "\n",
        encoding="utf-8",
    )


class CommunityReviewCompilerTests(unittest.TestCase):
    def test_issue_intake_gate_dedup_validation_and_xss_safety(self) -> None:
        mod = load_compiler_module()
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            make_fixture_repo(root)

            issues = [
                {
                    "number": 10,
                    "user": {"login": "alice"},
                    "created_at": "2026-12-14T01:00:00Z",
                    "updated_at": "2026-12-14T01:00:00Z",
                    "labels": [{"name": "community-review"}, {"name": "accepted-intake"}],
                    "body": (
                        "### Record ID\n\nauslaw-proved-aaaaaaaaaaaa\n\n"
                        "### Snapshot Date\n\n2026-12-09\n\n"
                        "### Dataset\n\nproved\n\n"
                        "### Verification Verdict\n\nconfirmed_fault\n\n"
                        "### False-Positive Category (optional)\n\nnone\n\n"
                        "### Source Compilation Verification\n\n- [X] I opened the linked compilation\n\n"
                        "### Brief Rationale / Citation Note (optional)\n\n<script>alert(1)</script> Checked text\n\n"
                        "### Public & Non-Authoritative Acknowledgement\n\n- [X] Agreed\n"
                    ),
                },
                {
                    "number": 11,
                    "user": {"login": "alice"},
                    "created_at": "2026-12-14T02:00:00Z",
                    "updated_at": "2026-12-14T02:00:00Z",
                    "labels": [{"name": "community-review"}, {"name": "accepted-intake"}],
                    "body": (
                        "### Record ID\n\nauslaw-proved-aaaaaaaaaaaa\n\n"
                        "### Snapshot Date\n\n2026-12-09\n\n"
                        "### Dataset\n\nproved\n\n"
                        "### Verification Verdict\n\nfalse_positive\n\n"
                        "### False-Positive Category (optional)\n\nheading_or_note_match\n\n"
                        "### Source Compilation Verification\n\n- [X] Checked\n\n"
                        "### Brief Rationale / Citation Note (optional)\n\nRe-checked: matched heading\n\n"
                        "### Public & Non-Authoritative Acknowledgement\n\n- [X] Agreed\n"
                    ),
                },
                {
                    "number": 12,
                    "user": {"login": "bob"},
                    "created_at": "2026-12-14T03:00:00Z",
                    "updated_at": "2026-12-14T03:00:00Z",
                    "labels": [{"name": "community-review"}],
                    "body": (
                        "### Record ID\n\nauslaw-proved-aaaaaaaaaaaa\n\n"
                        "### Snapshot Date\n\n2026-12-09\n\n"
                        "### Dataset\n\nproved\n\n"
                        "### Verification Verdict\n\nconfirmed_fault\n\n"
                        "### Public & Non-Authoritative Acknowledgement\n\n- [X] Agreed\n"
                    ),
                },
                {
                    "number": 13,
                    "user": {"login": "carol"},
                    "created_at": "2026-12-14T03:30:00Z",
                    "updated_at": "2026-12-14T03:30:00Z",
                    "labels": [
                        {"name": "community-review"},
                        {"name": "accepted-intake"},
                        {"name": "spam"},
                    ],
                    "body": (
                        "### Record ID\n\nauslaw-proved-aaaaaaaaaaaa\n\n"
                        "### Snapshot Date\n\n2026-12-09\n\n"
                        "### Dataset\n\nproved\n\n"
                        "### Verification Verdict\n\nconfirmed_fault\n\n"
                        "### Public & Non-Authoritative Acknowledgement\n\n- [X] Agreed\n"
                    ),
                },
                {
                    "number": 14,
                    "user": {"login": "dave"},
                    "created_at": "2026-12-14T04:00:00Z",
                    "updated_at": "2026-12-14T04:00:00Z",
                    "labels": [{"name": "community-review"}, {"name": "accepted-intake"}],
                    "body": (
                        "### Record ID\n\nauslaw-proved-aaaaaaaaaaaa\n\n"
                        "### Snapshot Date\n\n2026-12-09\n\n"
                        "### Dataset\n\nproved\n\n"
                        "### Verification Verdict\n\nconfirmed_fault\n\n"
                        "### Source Compilation Verification\n\n- [ ] Not checked\n\n"
                        "### Brief Rationale / Citation Note (optional)\n\nConfirmed on register\n\n"
                        "### Public & Non-Authoritative Acknowledgement\n\n- [X] Agreed\n"
                    ),
                },
            ]
            issues_path = root / "issues.json"
            issues_path.write_text(json.dumps(issues), encoding="utf-8")

            subs_dir = root / "community" / "submissions"
            subs_dir.mkdir(parents=True, exist_ok=True)
            (subs_dir / "batch_01.json").write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "snapshot_date": "2026-12-09",
                        "exported_at": "2026-12-14T05:00:00Z",
                        "submitter_note": "reviewer-eu",
                        "reviews": [
                            {
                                "record_id": "auslaw-hazard-bbbbbbbbbbbb",
                                "dataset": "hazards",
                                "verdict": "real_read_in",
                                "fp_reason": None,
                                "checked_register_source": True,
                                "rationale": "Part VIII extends marriage.",
                            },
                            {
                                "record_id": "auslaw-proved-aaaaaaaaaaaa",
                                "dataset": "proved",
                                "verdict": "real_lexical",
                                "fp_reason": None,
                                "checked_register_source": True,
                                "rationale": "Invalid verdict for proved fault.",
                            },
                            {
                                "record_id": "auslaw-proved-nonexistent99",
                                "dataset": "proved",
                                "verdict": "confirmed_fault",
                                "fp_reason": None,
                                "checked_register_source": True,
                                "rationale": "Unknown id.",
                            },
                        ],
                    }
                ),
                encoding="utf-8",
            )

            res1 = mod.compile_community(root, issues_json=issues_path, require_label="accepted-intake")
            pub_raw_1 = (root / "docs" / "data" / "community.json").read_text(encoding="utf-8")
            rev_raw_1 = (root / "community" / "reviews.jsonl").read_text(encoding="utf-8")

            self.assertEqual(res1["reviews"], 3)
            self.assertEqual(res1["rejected"], 2)
            self.assertNotIn("<script>", pub_raw_1)
            self.assertNotIn("Re-checked: matched heading", pub_raw_1)

            pub = json.loads(pub_raw_1)
            rec_a = pub["records"]["auslaw-proved-aaaaaaaaaaaa"]
            self.assertEqual(rec_a["n"], 2)
            self.assertEqual(rec_a["pos"], 1)
            self.assertEqual(rec_a["neg"], 1)
            self.assertTrue(rec_a["disputed"])
            self.assertEqual(rec_a["fp"], {"heading_or_note_match": 1})
            self.assertEqual(rec_a["refs"], ["issue#11", "issue#14"])

            rec_b = pub["records"]["auslaw-hazard-bbbbbbbbbbbb"]
            self.assertEqual(rec_b["n"], 1)
            self.assertEqual(rec_b["pos"], 1)
            self.assertFalse(rec_b["disputed"])

            triage_txt = (root / "community" / "triage_report.md").read_text(encoding="utf-8")
            self.assertIn("`heading_or_note_match` | 1", triage_txt)
            self.assertIn("auslaw-proved-aaaaaaaaaaaa", triage_txt)

            mod.compile_community(root, issues_json=issues_path, require_label="accepted-intake")
            self.assertEqual(pub_raw_1, (root / "docs" / "data" / "community.json").read_text(encoding="utf-8"))
            self.assertEqual(rev_raw_1, (root / "community" / "reviews.jsonl").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
