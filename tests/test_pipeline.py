#!/usr/bin/env python3
import json
from pathlib import Path
import re
import tempfile
import unittest
import zipfile

from auslaw_pipeline.binding_hazards import analyze_act_binding_hazards
from auslaw_pipeline.citations import TitleIndex, extract_and_resolve_citations
from auslaw_pipeline.codegen import (
    _render_chunked_tree,
    generate_hazard_modules,
    generate_lean_corpus_and_candidates,
)
from auslaw_pipeline.export import export_verified_results
from auslaw_pipeline.fetch import compute_act_record_as_of, select_primary_documents
from auslaw_pipeline.mechanical import collect_mechanical_faults
from auslaw_pipeline.models import (
    ActStatus,
    CompilationDoc,
    CompilationRecord,
    ProvisionStatus,
    human_citation,
)
from auslaw_pipeline.opc_parser import parse_compilation_archives


def _build_synthetic_epub(dest: Path, xhtml_body: str) -> Path:
    xhtml = (
        '<?xml version="1.0" encoding="utf-8"?>'
        '<html xmlns="http://www.w3.org/1999/xhtml"><body>'
        f"{xhtml_body}"
        "</body></html>"
    )
    with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("OEBPS/document_1/document_1.html", xhtml.encode("utf-8"))
    return dest


class AusLawPipelineTests(unittest.TestCase):
    def test_point_in_time_title_status_and_name_history(self) -> None:
        raw_title = {
            "id": "C2004A01224",
            "name": "Legislation Act 2003",
            "makingDate": "2003-12-17T00:00:00",
            "collection": "Act",
            "seriesType": "Act",
            "isPrincipal": True,
            "status": "Repealed",
            "hasCommencedUnincorporatedAmendments": False,
            "nameHistory": [
                {"name": "Legislative Instruments Act 2003", "start": "2003-12-17T00:00:00"},
                {"name": "Legislation Act 2003", "start": "2016-03-05T00:00:00"},
            ],
            "statusHistory": [
                {"status": "InForce", "start": "2003-12-17T00:00:00", "reasons": []},
                {
                    "status": "Repealed",
                    "start": "2027-01-01T00:00:00",
                    "reasons": [{"affect": "Repeal", "markdown": "Future Repeal Act 2027"}],
                },
            ],
        }
        rec_2026 = compute_act_record_as_of(raw_title, "2026-12-09")
        self.assertIsNotNone(rec_2026)
        assert rec_2026 is not None
        self.assertEqual(rec_2026.status_as_of, ActStatus.IN_FORCE)
        self.assertEqual(rec_2026.name, "Legislation Act 2003")
        self.assertEqual(rec_2026.historical_names, ("Legislative Instruments Act 2003",))

        rec_2010 = compute_act_record_as_of(raw_title, "2010-06-01")
        assert rec_2010 is not None
        self.assertEqual(rec_2010.name, "Legislative Instruments Act 2003")

        rec_2027 = compute_act_record_as_of(raw_title, "2027-02-01")
        assert rec_2027 is not None
        self.assertEqual(rec_2027.status_as_of, ActStatus.REPEALED)
        self.assertIn("Future Repeal Act 2027", rec_2027.repeal_evidence)

    def test_document_selection_prefers_v0_combined_epub_over_split_word_volumes(self) -> None:
        docs = [
            {"Type": 0, "UniqueTypeNumber": 0, "VolumeNumber": 0, "Format": 3, "RectificationVersionNumber": 0},
            {"Type": 0, "UniqueTypeNumber": 0, "VolumeNumber": 1, "Format": 1, "RectificationVersionNumber": 0},
            {"Type": 0, "UniqueTypeNumber": 0, "VolumeNumber": 2, "Format": 1, "RectificationVersionNumber": 0},
        ]
        chosen = select_primary_documents(docs, "2026-12-09")
        self.assertEqual(len(chosen), 1)
        self.assertEqual(chosen[0]["VolumeNumber"], 0)
        self.assertEqual(chosen[0]["Format"], 3)

        split_only = [
            {"Type": 0, "UniqueTypeNumber": 0, "VolumeNumber": 1, "Format": 3, "RectificationVersionNumber": 0, "Rectified": "2024-01-01T00:00:00"},
            {"Type": 0, "UniqueTypeNumber": 0, "VolumeNumber": 1, "Format": 3, "RectificationVersionNumber": 1, "Rectified": "2025-05-01T00:00:00"},
            {"Type": 0, "UniqueTypeNumber": 0, "VolumeNumber": 2, "Format": 1, "RectificationVersionNumber": 0},
        ]
        chosen_split = select_primary_documents(split_only, "2026-12-09")
        self.assertEqual(len(chosen_split), 2)
        self.assertEqual(chosen_split[0]["RectificationVersionNumber"], 1)
        self.assertEqual(chosen_split[1]["Format"], 1)

    def test_constitution_trailing_dot_placita_and_docx_nobreakhyphen(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            const_epub = _build_synthetic_epub(
                root / "const.epub",
                """
                <p class="LongT">An Act to constitute the Commonwealth</p>
                <p class="ActHead1">Chapter I—The Parliament</p>
                <p class="ActHead5"><span class="CharSectno">51.</span> Legislative powers of the Parliament</p>
                <p class="subsection">The Parliament shall have power to make laws with respect to:</p>
                <p class="paragraph">(xxxi.) The acquisition of property on just terms;</p>
                """,
            )
            parsed_const = parse_compilation_archives(
                "C2004Q00685",
                "C2013Q00005",
                "Commonwealth of Australia Constitution Act",
                [const_epub],
            )
            self.assertIn("/s/51/p/xxxi", parsed_const.provisions)

            docx_path = root / "tax.docx"
            word_xml = (
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                "<w:body>"
                '<w:p><w:pPr><w:pStyle w:val="LongT"/></w:pPr><w:r><w:t>An Act about tax</w:t></w:r></w:p>'
                '<w:p><w:pPr><w:pStyle w:val="ActHead5"/></w:pPr>'
                '<w:r><w:rPr><w:rStyle w:val="CharSectno"/></w:rPr><w:t>353</w:t><w:noBreakHyphen/><w:t>1</w:t></w:r>'
                '<w:r><w:tab/><w:t>What this Division is about</w:t></w:r></w:p>'
                '<w:p><w:pPr><w:pStyle w:val="subsection"/></w:pPr>'
                '<w:r><w:t>See section 353</w:t><w:noBreakHyphen/><w:t>1.</w:t></w:r></w:p>'
                "</w:body></w:document>"
            )
            with zipfile.ZipFile(docx_path, "w") as zf:
                zf.writestr("word/document.xml", word_xml.encode("utf-8"))
            parsed_tax = parse_compilation_archives("C1953A00001", "C2026C00516", "Tax Act 1953", [docx_path])
            self.assertIn("/s/353-1", parsed_tax.provisions)
            self.assertIn("353-1", parsed_tax.provisions["/s/353-1"].text)

    def test_penalty_specials_and_non_backtracking_paragraph_regex(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            epub = _build_synthetic_epub(
                root / "reg.epub",
                """
                <p class="LongT">An Act regulating vehicles</p>
                <p class="ActHead5"><span class="CharSectno">43</span> Offence</p>
                <p class="subsection">(1) A person commits an offence if:</p>
                <p class="paragraph">(a) given a notice; and</p>
                <p class="paragraph">(b) fails to comply with paragraph 9(1)(a) of the GST Act.</p>
                <p class="Penalty">Penalty:</p>
                <p class="paragraph">(a) if body corporate—200 penalty units; or</p>
                <p class="paragraph">(b) otherwise—40 penalty units.</p>
                <p class="ActHead5"><span class="CharSectno">56</span> Secrecy</p>
                <p class="subsection">(1) In this section:</p>
                <p class="Definition"><span class="CharBoldItalic">protected document</span> means:</p>
                <p class="paragraph">(a) an entity document;</p>
                <p class="subsection2">other than:</p>
                <p class="paragraph">(da) a public document.</p>
                <p class="ActHead6">Schedule—Resumption</p>
                <p class="ActHead2">Part 1—Declarations</p>
                <p class="ActHead5">1 Pre-acquisition declarations</p>
                <p class="subsection">(1) First schedule clause.</p>
                <p class="ActHead2">Part 2—Compensation</p>
                <p class="ActHead5">1 Basis of compensation</p>
                <p class="subsection">(1) Second schedule clause.</p>
                """,
            )
            parsed = parse_compilation_archives("C2018A00163", "C2025C00016", "Vehicle Act 2018", [epub])
            self.assertEqual(parsed.provisions["/s/43/ss/1/p/a"].sibling_count, 1)
            self.assertIn("/s/56/ss/1/def/protected_document/p/da", parsed.provisions)
            self.assertNotIn("/s/56/ss/1/p/da", parsed.provisions)
            self.assertEqual(parsed.provisions["/sch/1/s/1/ss/1"].sibling_count, 1)
            self.assertEqual(parsed.provisions["/sch/1/pt/2/cl/1/scl/1"].sibling_count, 1)
            rec = compute_act_record_as_of(
                {
                    "id": "C2018A00163",
                    "name": "Vehicle Act 2018",
                    "makingDate": "2018-01-01T00:00:00",
                    "collection": "Act",
                    "seriesType": "Act",
                    "isPrincipal": True,
                    "status": "InForce",
                },
                "2026-12-09",
            )
            assert rec is not None
            cits = extract_and_resolve_citations({"C2018A00163": parsed}, TitleIndex([rec]))
            self.assertEqual(cits, [])

    def test_zero_backtracking_coordinated_lists_and_decimal_clauses(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            epub = _build_synthetic_epub(
                root / "zero_bt.epub",
                """
                <p class="LongT">An Act testing recursive-descent parsing</p>
                <p class="ActHead5"><span class="CharSectno">5</span> Cross-vesting</p>
                <p class="subsection">(2) A court must consider:</p>
                <p class="paragraph">(b) the following:</p>
                <p class="paragraphsub">(ii) matters including:</p>
                <p class="paragraphsub-sub">(A) the first criterion; and</p>
                <p class="paragraphsub-sub">(B) a law referred to in sub-subparagraph (A).</p>
                <p class="ActHead5"><span class="CharSectno">10</span> Coordinated external refs</p>
                <p class="subsection">(1) A practitioner appointed under section 453B of that Act or covered by section 98A or 100 of that Act or section 105 of the ART Act or section 64 of the Criminal Code Act 1913.</p>
                <p class="subsection">(3) Subject to paragraph 5(2)(b) or (2)(b), this applies.</p>
                <p class="subsection">(2) During the interim period, the other Act has effect as if subsection 24(1) had been substituted:</p>
                <p class="subsection">(1) Substituted text that must not collide with subsection (1).</p>
                <p class="ActHead6">Schedule 1—Privacy Principles</p>
                <p class="ActHead5"><span class="CharSectno">1</span> APP 1</p>
                <p class="subsection">1.1 An APP entity must take steps:</p>
                <p class="paragraph">(a) to ensure compliance; and</p>
                <p class="subsection">1.2 An APP entity must have a policy:</p>
                <p class="paragraph">(a) about personal information.</p>
                """,
            )
            parsed = parse_compilation_archives("C2022A00001", "C2026C00001", "Clean Act 2022", [epub])
            self.assertEqual(parsed.provisions["/s/10/ss/1"].sibling_count, 1)
            self.assertEqual(parsed.provisions["/sch/1/s/1/ss/1.1/p/a"].sibling_count, 1)
            self.assertEqual(parsed.provisions["/sch/1/s/1/ss/1.2/p/a"].sibling_count, 1)
            rec = compute_act_record_as_of(
                {
                    "id": "C2022A00001",
                    "name": "Clean Act 2022",
                    "makingDate": "2022-01-01T00:00:00",
                    "collection": "Act",
                    "seriesType": "Act",
                    "isPrincipal": True,
                    "status": "InForce",
                },
                "2026-12-09",
            )
            assert rec is not None
            cits = extract_and_resolve_citations({"C2022A00001": parsed}, TitleIndex([rec]))
            self.assertEqual(
                sorted(c.target_path for c in cits),
                ["/s/5/ss/2/p/b", "/s/5/ss/2/p/b", "/s/5/ss/2/p/b/sp/ii/ssp/A"],
            )

    def test_opc_parser_citations_and_endnote4_end_to_end(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            act_a_epub = _build_synthetic_epub(
                root / "act_a.epub",
                """
                <p class="TOC5">1 Short title</p>
                <p class="LongT">An Act relating to widgets</p>
                <p class="ActHead1">Chapter 1—Preliminary</p>
                <p class="ActHead2">Part 1—General</p>
                <p class="ActHead5"><span class="CharSectno">1</span> Short title</p>
                <p class="subsection">This Act may be cited as the Widget Act 2020.</p>
                <p class="ActHead5"><span class="CharSectno">4</span> The Dictionary</p>
                <p class="Definition"><span class="CharBoldItalic">widget</span> means:</p>
                <p class="paragraph">(a) a mechanical device; or</p>
                <p class="paragraph">(b) an electronic device.</p>
                <p class="Definition"><span class="CharBoldItalic">gadget</span> means:</p>
                <p class="paragraph">(a) a portable tool; or</p>
                <p class="paragraph">(b) a fixed tool.</p>
                """
                + "".join(
                    f'<p class="Definition"><span class="CharBoldItalic">term{i}</span> means item {i}.</p>'
                    for i in range(1, 10)
                )
                + """
                <p class="ActHead1">Chapter 2—Operations</p>
                <p class="ActHead2">Part 1—Licensing</p>
                <p class="ActHead5"><span class="CharSectno">10</span> Applications</p>
                <p class="subsection">(1) A person may apply for a *<span class="CharItalic">widget</span> licence or a *<span class="CharItalic">phantom gizmo</span> permit.</p>
                <p class="subsection">(2) Subject to subsection (9), the Minister must decide.</p>
                <p class="subsection">(3) See section 15 of this Act and section 99 of the Partner Act 2015.</p>
                <p class="subsection">(4) An officer acts under the National Widgets Board Act 1990.</p>
                <p class="subsection">(5) Despite the repeal of the National Widgets Board Act 1990, old licences continue.</p>
                <p class="subsection">(6) Notice must be given under section 5 of the Former Partner Title Act 2015.</p>
                <p class="ActHead5"><span class="CharSectno">34A</span> Duplicate first</p>
                <p class="subsection">First version inserted by Act 1.</p>
                <p class="ActHead5"><span class="CharSectno">34A</span> Duplicate second</p>
                <p class="subsection">Second version inserted by Act 2.</p>
                <p class="ActHead6">Schedule 2—Australian Widget Code</p>
                <p class="ActHead5"><span class="CharSectno">18</span> Misleading conduct</p>
                <p class="subsection">(1) A person must not breach subsection 19(1).</p>
                <p class="ENotesHeading1">Endnotes</p>
                <p class="ENotesHeading2">Endnote 4—Amendment history</p>
                <table>
                  <tr><th><p>Provision affected</p></th><th><p>How affected</p></th></tr>
                  <tr><td><p>s 15....................</p></td><td><p>ad No 1, 2021</p></td></tr>
                  <tr><td><p></p></td><td><p>rep No 5, 2024</p></td></tr>
                  <tr><td><p>s 10....................</p></td><td><p>ad No 1, 2020</p></td></tr>
                  <tr><td><p></p></td><td><p>am No 8, 2025 (md not incorp)</p></td></tr>
                </table>
                """,
            )
            act_b_epub = _build_synthetic_epub(
                root / "act_b.epub",
                """
                <p class="LongT">An Act partnering with widgets</p>
                <p class="ActHead5"><span class="CharSectno">5</span> Notices</p>
                <p class="subsection">(1) A notice must be in writing.</p>
                """,
            )

            parsed_a = parse_compilation_archives("C2020A00001", "C2026C00001", "Widget Act 2020", [act_a_epub])
            parsed_b = parse_compilation_archives("C2015A00002", "C2026C00002", "Partner Act 2015", [act_b_epub])

            self.assertEqual(parsed_a.provisions["/s/34A"].sibling_count, 2)
            self.assertEqual(parsed_a.provisions["/s/15"].status, ProvisionStatus.REPEALED)
            self.assertEqual(parsed_a.provisions["/ch/1/pt/1"].sibling_count, 1)
            self.assertEqual(parsed_a.provisions["/ch/2/pt/1"].sibling_count, 1)
            self.assertEqual(parsed_a.provisions["/s/4/def/widget/p/a"].sibling_count, 1)
            self.assertEqual(parsed_a.provisions["/s/4/def/gadget/p/a"].sibling_count, 1)

            series = [
                compute_act_record_as_of(
                    {
                        "id": "C2020A00001",
                        "name": "Widget Act 2020",
                        "makingDate": "2020-01-01T00:00:00",
                        "collection": "Act",
                        "seriesType": "Act",
                        "isPrincipal": True,
                        "status": "InForce",
                    },
                    "2026-12-09",
                ),
                compute_act_record_as_of(
                    {
                        "id": "C2015A00002",
                        "name": "Partner Act 2015",
                        "makingDate": "2015-01-01T00:00:00",
                        "collection": "Act",
                        "seriesType": "Act",
                        "isPrincipal": True,
                        "status": "InForce",
                        "nameHistory": [
                            {"name": "Former Partner Title Act 2015", "start": "2015-01-01T00:00:00"},
                            {"name": "Partner Act 2015", "start": "2022-01-01T00:00:00"},
                        ],
                    },
                    "2026-12-09",
                ),
                compute_act_record_as_of(
                    {
                        "id": "C1990A00009",
                        "name": "National Widgets Board Act 1990",
                        "makingDate": "1990-01-01T00:00:00",
                        "collection": "Act",
                        "seriesType": "Act",
                        "isPrincipal": True,
                        "status": "Repealed",
                        "statusHistory": [
                            {"status": "Repealed", "start": "2010-01-01T00:00:00", "reasons": []}
                        ],
                    },
                    "2026-12-09",
                ),
            ]
            clean_series = [s for s in series if s is not None]
            tindex = TitleIndex(clean_series)
            parsed_map = {"C2020A00001": parsed_a, "C2015A00002": parsed_b}
            cits = extract_and_resolve_citations(parsed_map, tindex)

            comps = {
                "C2020A00001": CompilationRecord(
                    series_id="C2020A00001",
                    compilation_id="C2026C00001",
                    compilation_number="3",
                    act_title="Widget Act 2020",
                    start_date="2026-01-01",
                    has_unincorporated_amendments=True,
                    documents=(
                        CompilationDoc(0, 0, 0, "Epub", ".epub", "2026-01-01", "2026-01-01", 100, "a.epub", "00"),
                    ),
                )
            }
            mech = collect_mechanical_faults("2026-12-09", comps, parsed_map, cits, tindex)
            mech_kinds = {m.kind for m in mech}
            self.assertIn("opc_misdescribed_amendment_unincorporated", mech_kinds)
            self.assertIn("missing_dictionary_term", mech_kinds)
            self.assertIn("outdated_short_title_ref", mech_kinds)
            self.assertIn("unincorporated_commenced_amendments", mech_kinds)

            proved, _ = generate_lean_corpus_and_candidates(
                root_dir=root,
                snapshot_date="2026-12-09",
                series_records=clean_series,
                parsed_acts=parsed_map,
                citations=cits,
                title_index=tindex,
            )
            proved_by_kind = {p.kind: p for p in proved}
            self.assertIn("duplicate_sibling_number", proved_by_kind)
            self.assertIn("dangling_internal_ref", proved_by_kind)
            self.assertIn("repealed_internal_ref", proved_by_kind)
            self.assertIn("dangling_external_ref", proved_by_kind)
            self.assertIn("repealed_target_act", proved_by_kind)

            rep_faults = [p for p in proved if p.kind == "repealed_target_act"]
            self.assertEqual(len(rep_faults), 1)
            self.assertEqual(rep_faults[0].source_path, "/s/10/ss/4")
            self.assertEqual(rep_faults[0].context, "operative")

            verified_json = root / "verified.json"
            verified_json.write_text(
                json.dumps(
                    {
                        "module": "AusLawGen",
                        "count": len(proved),
                        "verified_theorems": [p.lean_theorem for p in proved],
                    }
                ),
                encoding="utf-8",
            )
            summary = export_verified_results(
                root_dir=root,
                snapshot_date="2026-12-09",
                corpus_stats={"in_force_compilations_parsed": 2},
                proved_candidates=proved,
                mechanical_faults=mech,
                hazard_candidates=[],
                verified_theorems_json=verified_json,
            )
            self.assertEqual(summary["totals"]["proved"], len(proved))
            self.assertEqual(summary["totals"]["mechanical"], len(mech))

    def test_chunked_bst_preserves_every_key_in_strict_order(self) -> None:
        for n in (0, 1, 2, 15, 16, 17, 255, 256, 257, 258, 512, 513, 600):
            items = [f"{{ pathIdx := {i}, status := .active, siblingCount := 1 }}" for i in range(1, n + 1)]
            code = _render_chunked_tree("ProvTree", "provs", items, chunk_size=16)
            found = [int(x) for x in re.findall(r"pathIdx := ([0-9]+)", code)]
            self.assertEqual(len(found), n)
            self.assertEqual(sorted(found), list(range(1, n + 1)))

    def test_spot_check_five_bug_fixes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            act_epub = _build_synthetic_epub(
                root / "fixes.epub",
                """
                <p class="LongT">An Act testing spot-check fixes</p>
                <p class="ActHead5"><span class="CharSectno">4</span> Definitions</p>
                <p class="Definition"><span class="CharBoldItalic">investment</span> means, in relation to A:</p>
                <p class="paragraph">(a) shares; or</p>
                <p class="paragraph">(b) bonds;</p>
                <p class="subsection2">and, in relation to B:</p>
                <p class="paragraph">(a) units; or</p>
                <p class="paragraph">(b) options.</p>
                <p class="ActHead5"><span class="CharSectno">233BAA</span> First customs offence</p>
                <p class="subsection">(4) Fourth.</p>
                <p class="subsection">(5) Fifth.</p>
                <p class="ActHead5"><span class="CharSectno">233BABAD</span> Second customs offence</p>
                <p class="subsection">(1) First.</p>
                <p class="subsection">(2) Second.</p>
                <p class="subsection">(2A) Two A.</p>
                <p class="subsection">(2B) Two B.</p>
                <p class="ActHead5"><span class="CharSectno">210</span> Arrest powers</p>
                <p class="subsection">(1) An officer may arrest for:</p>
                <p class="paragraph">(a) an offence against subsection 233BAA(4) or (5), 233BABAD(1), (2), (2A) or (2B);</p>
                <p class="paragraphsub">(i) first subpara;</p>
                <p class="paragraphsub">(ii) second subpara referencing paragraphs (a)(i) and (ii) and subsection 143.229(3) of Schedule 2 to this Act;</p>
                <p class="paragraph">(b) an offence against any of the following provisions of the Migration Act 1958:</p>
                <p class="paragraphsub">(i) section 233A (people smuggling);</p>
                <p class="ActHead6">Schedule 2—Visa subclasses</p>
                <p class="ActHead5"><span class="CharSectno">143.229</span> Criteria</p>
                <p class="subsection">(3) Must satisfy balance of family test.</p>
                <p class="ActHead5"><span class="CharSectno">143.231</span> Dependent</p>
                <p class="paragraph">(a) is a person covered by subclause 143.229(3).</p>
                """,
            )
            li_epub = _build_synthetic_epub(
                root / "li_fixes.epub",
                """
                <p class="LongT">Regulations testing LI fixes</p>
                <p class="SectionHeading">2.9 Plan clause</p>
                <p class="SubSectionText">(1) Under these Regulations and subregulation (2), see paragraph (a).</p>
                <p class="paragraph">(a) valid paragraph;</p>
                <p class="SubSectionText">(2) Section 1013C requires disclosure, and paragraph 121.560(1)(a) of CASR applies.</p>
                <p class="acthead50"><span class="CharSectno">3.73C</span> Emission method</p>
                <p class="ss2a">(1) First method.</p>
                <p class="paragraph">(b) item one.</p>
                <p class="">(2) Second method:</p>
                <p class="paragraph">(b) item two.</p>
                <p class="Heading2">9 Assurances</p>
                <p class="subsection">(c) letter styled as subsection.</p>
                <p class="subsection">(1) Reference to clause 2.9 and section 15 of the Defence Regulations and regulation 6 of (and Schedule 1 to) the old safety standard.</p>
                <p class="subsection">(2) In Section 4.5.2, the words foo are replaced with the words bar; and see section 5 of the Aged Care Act 1997.</p>
                <table><tr><td><p class="">101.3 MHz SL10014</p></td><td><p class="">101.3 MHz SL10343</p></td></tr></table>
                """,
            )
            ord_epub = _build_synthetic_epub(
                root / "ord.epub",
                """
                <p class="LongT">Applied Laws Ordinance</p>
                <p class="ActHead6">Schedule 1—Modifications</p>
                <p class="ActHead5"><span class="CharSectno">1</span> Modification</p>
                <p class="subsection">1.1 After section 5, insert text.</p>
                """,
            )

            p_act = parse_compilation_archives("C2022A00100", "C2026C00100", "Customs Sample Act 2022", [act_epub])
            p_li = parse_compilation_archives("F2022L00200", "F2026C00200", "Sample Regulations 2022", [li_epub])
            p_ord = parse_compilation_archives(
                "F2006B00507", "F2024C00507", "Christmas Island Applied Laws Ordinance 1992", [ord_epub]
            )

            self.assertEqual(p_act.provisions["/s/4/def/investment/p/a"].sibling_count, 1)
            self.assertEqual(p_act.provisions["/s/4/def/investment/p/b"].sibling_count, 1)
            self.assertTrue(p_li.uses_regulation_style)
            self.assertIn("/s/2.9/ss/1", p_li.provisions)
            self.assertIn("/s/3.73C/ss/2/p/b", p_li.provisions)
            self.assertEqual(p_li.provisions["/s/3.73C/ss/1/p/b"].sibling_count, 1)
            self.assertEqual(p_li.provisions["/s/3.73C/ss/2/p/b"].sibling_count, 1)
            self.assertIn("/s/9/p/c", p_li.provisions)
            self.assertNotIn("/s/9/ss/c", p_li.provisions)
            self.assertNotIn("/s/9/ss/101.3", p_li.provisions)

            series = [
                compute_act_record_as_of(
                    {
                        "id": "C2022A00100",
                        "name": "Customs Sample Act 2022",
                        "makingDate": "2022-01-01T00:00:00",
                        "collection": "Act",
                        "seriesType": "Act",
                        "isPrincipal": True,
                        "status": "InForce",
                    },
                    "2026-12-09",
                ),
                compute_act_record_as_of(
                    {
                        "id": "F2022L00200",
                        "name": "Sample Regulations 2022",
                        "makingDate": "2022-01-01T00:00:00",
                        "collection": "LegislativeInstrument",
                        "seriesType": "LegislativeInstrument",
                        "isPrincipal": True,
                        "status": "InForce",
                    },
                    "2026-12-09",
                ),
                compute_act_record_as_of(
                    {
                        "id": "F2006B00507",
                        "name": "Christmas Island Applied Laws Ordinance 1992",
                        "makingDate": "1992-01-01T00:00:00",
                        "collection": "LegislativeInstrument",
                        "seriesType": "LegislativeInstrument",
                        "isPrincipal": True,
                        "status": "InForce",
                    },
                    "2026-12-09",
                ),
                compute_act_record_as_of(
                    {
                        "id": "C1907L00003",
                        "name": "Defence Regulations",
                        "makingDate": "1907-01-01T00:00:00",
                        "collection": "LegislativeInstrument",
                        "seriesType": "LegislativeInstrument",
                        "isPrincipal": True,
                        "status": "Repealed",
                        "statusHistory": [
                            {"status": "Repealed", "start": "1920-01-01T00:00:00", "reasons": []}
                        ],
                    },
                    "2026-12-09",
                ),
                compute_act_record_as_of(
                    {
                        "id": "C2004A05206",
                        "name": "Aged Care Act 1997",
                        "makingDate": "1997-01-01T00:00:00",
                        "collection": "Act",
                        "seriesType": "Act",
                        "isPrincipal": True,
                        "status": "Repealed",
                        "statusHistory": [
                            {"status": "Repealed", "start": "2025-11-01T00:00:00", "reasons": []}
                        ],
                    },
                    "2026-12-09",
                ),
            ]
            clean_series = [s for s in series if s is not None]
            tindex = TitleIndex(clean_series)
            parsed_map = {
                "C2022A00100": p_act,
                "F2022L00200": p_li,
                "F2006B00507": p_ord,
            }
            cits = extract_and_resolve_citations(parsed_map, tindex)
            proved, _ = generate_lean_corpus_and_candidates(
                root_dir=root,
                snapshot_date="2026-12-09",
                series_records=clean_series,
                parsed_acts=parsed_map,
                citations=cits,
                title_index=tindex,
            )
            self.assertEqual(len(proved), 1)
            self.assertEqual(proved[0].kind, "repealed_target_act")
            self.assertEqual(proved[0].target_series_id, "C2004A05206")

    def test_logic_contradiction_detectors(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            act1_epub = _build_synthetic_epub(
                root / "logic1.epub",
                """
                <p class="LongT">An Act testing logical contradictions</p>
                <p class="ActHead5"><span class="CharSectno">4</span> Definitions</p>
                <p class="Definition"><span class="CharBoldItalic">alpha</span> has the same meaning as in the Beta Act 2021.</p>
                <p class="Definition"><span class="CharBoldItalic">phantom widget</span> has the same meaning as in the Beta Act 2021.</p>
                <p class="Definition"><span class="CharBoldItalic">inline widget</span> has the same meaning as in the Beta Act 2021.</p>
                <p class="Definition"><span class="CharBoldItalic">aliased gamma</span> has the same meaning as gamma has in the Beta Act 2021.</p>
                <p class="Definition"><span class="CharBoldItalic">registered plan</span> has the same meaning as in the Beta Act 2021.</p>
                <p class="Definition"><span class="CharBoldItalic">g</span><span class="CharBoldItalic">amma</span> has the same meaning as that expression has in the Beta Act 2021.</p>
                <p class="Definition"><span class="CharBoldItalic">inline</span><span class="CharBoldItalic"> </span><span class="CharBoldItalic">widget</span> has the same meaning as in the Beta Act 2021.</p>
                <p class="Definition"><span class="CharBoldItalic">compound term</span> means something under the Beta Act 2021. For this purpose, gamma has the same meaning as in the Beta Act 2021.</p>
                <p class="Definition"><span class="CharBoldItalic">AQF</span> means gamma, which has the same meaning as in the Beta Act 2021.</p>
                <p class="Definition"><span class="CharBoldItalic">taxed amount</span> means the taxed amount.</p>
                <p class="Definition"><span class="CharBoldItalic">loop a</span> means loop b.</p>
                <p class="Definition"><span class="CharBoldItalic">loop b</span> means loop a.</p>
                <p class="ActHead5"><span class="CharSectno">10</span> Impossible window</p>
                <p class="subsection">(1) Notice must be given at least 21 days and not more than 14 days before hearing.</p>
                <p class="ActHead5"><span class="CharSectno">11</span> Boundary gap</p>
                <p class="subsection">(1) The fee is:</p>
                <p class="paragraph">(a) if the value is less than $10,000—$50;</p>
                <p class="paragraph">(b) if the value is more than $10,000—$200.</p>
                <p class="ActHead5"><span class="CharSectno">12</span> Boundary overlap</p>
                <p class="subsection">(1) The levy is:</p>
                <p class="paragraph">(a) if the amount is $5,000 or less—$10;</p>
                <p class="paragraph">(b) if the amount is $5,000 or more—$90.</p>
                <p class="ActHead5"><span class="CharSectno">13</span> Safe with fallback</p>
                <p class="subsection">(1) The fee is:</p>
                <p class="paragraph">(a) if the value is less than $10,000—$50;</p>
                <p class="paragraph">(b) if the value is more than $10,000—$200;</p>
                <p class="paragraph">(c) in any other case—$100.</p>
                <p class="ActHead5"><span class="CharSectno">14</span> Safe conjunctive bounds</p>
                <p class="subsection">(1) An applicant must be:</p>
                <p class="paragraph">(a) at least 18 years; and</p>
                <p class="paragraph">(b) at most 18 years.</p>
                """,
            )
            act2_epub = _build_synthetic_epub(
                root / "logic2.epub",
                """
                <p class="LongT">An Act partnering in definition cycles</p>
                <p class="ActHead5"><span class="CharSectno">4</span> Definitions</p>
                <p class="Definition"><span class="CharBoldItalic">alpha</span> has the same meaning as in the Alpha Act 2020.</p>
                <p class="Definition"><span class="CharBoldItalic">gamma</span> means a solid device.</p>
                <p class="Definition"><span class="CharBoldItalic">delta</span> means a liquid device.</p>
                <p class="ActHead5"><span class="CharSectno">9</span> Meaning of inline widget</p>
                <p class="subsection">(1) An inline widget means a widget defined outside a Definition block.</p>
                <p class="subsection">(6) A registered plan is a plan registered before 2003.</p>
                """,
            )
            p1 = parse_compilation_archives("C2020A00101", "C2026C00101", "Alpha Act 2020", [act1_epub])
            p2 = parse_compilation_archives("C2021A00102", "C2026C00102", "Beta Act 2021", [act2_epub])
            series = [
                compute_act_record_as_of(
                    {
                        "id": "C2020A00101",
                        "name": "Alpha Act 2020",
                        "makingDate": "2020-01-01T00:00:00",
                        "collection": "Act",
                        "seriesType": "Act",
                        "isPrincipal": True,
                        "status": "InForce",
                    },
                    "2026-12-09",
                ),
                compute_act_record_as_of(
                    {
                        "id": "C2021A00102",
                        "name": "Beta Act 2021",
                        "makingDate": "2021-01-01T00:00:00",
                        "collection": "Act",
                        "seriesType": "Act",
                        "isPrincipal": True,
                        "status": "InForce",
                    },
                    "2026-12-09",
                ),
            ]
            clean_series = [s for s in series if s is not None]
            tindex = TitleIndex(clean_series)
            parsed_map = {"C2020A00101": p1, "C2021A00102": p2}
            cits = extract_and_resolve_citations(parsed_map, tindex)
            proved, _ = generate_lean_corpus_and_candidates(
                root_dir=root,
                snapshot_date="2026-12-09",
                series_records=clean_series,
                parsed_acts=parsed_map,
                citations=cits,
                title_index=tindex,
            )
            logic_faults = [f for f in proved if f.family == "logic"]
            kinds = sorted(f.kind for f in logic_faults)
            self.assertEqual(
                kinds,
                [
                    "circular_definition",
                    "circular_definition",
                    "numeric_boundary_gap",
                    "numeric_boundary_overlap",
                    "phantom_imported_definition",
                    "unsatisfiable_numeric_interval",
                ],
            )
            self.assertTrue(all("inline widget" not in f.evidence for f in logic_faults))
            self.assertTrue(all(f.source_path != "/s/13/ss/1/p/a" for f in logic_faults))
            self.assertTrue(all(f.source_path != "/s/14/ss/1/p/a" for f in logic_faults))

    def test_binding_hazard_scope_usage_and_clause_selection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            epub = _build_synthetic_epub(
                root / "filters.epub",
                """
                <p class="LongT">An Act relating to rosters</p>
                <p class="ActHead2">Part 1—Preliminary</p>
                <p class="ActHead5"><span class="CharSectno">4</span> Definitions</p>
                <p class="subsection">In this Act:</p>
                <p class="Definition"><span class="CharBoldItalic">employee</span> means a person engaged under a contract of service.</p>
                <p class="Definition"><span class="CharBoldItalic">inspector</span> means an employee appointed to inspect.</p>
                <p class="Definition"><span class="CharBoldItalic">officer</span>, in Part 2, means an employee of rank.</p>
                <p class="Definition"><span class="CharBoldItalic">Part</span> means a part of the employee register.</p>
                <p class="ActHead5"><span class="CharSectno">5</span> Further definitions</p>
                <p class="subsection">In this Act:</p>
                <p class="Definition"><span class="CharBoldItalic">officer</span> includes an employee who commands others.</p>
                <p class="ActHead2">Part 3—Labour hire</p>
                <p class="ActHead5"><span class="CharSectno">30</span> Definitions</p>
                <p class="subsection">In this Part:</p>
                <p class="Definition"><span class="CharBoldItalic">employee</span> includes a person supplied by a labour hire agency.</p>
                <p class="ActHead5"><span class="CharSectno">31</span> Duties</p>
                <p class="subsection">(1) An officer must report each month.</p>
                <p class="subsection">(2) Records must be kept for 7 years. Note: An inspector may ask for records.</p>
                <p class="ActHead5"><span class="CharSectno">32</span> Levy</p>
                <p class="subsection">(1) The levy for a year is worked out using the formula: where:</p>
                <p class="Definition"><span class="CharBoldItalic">rate</span> means the amount fixed for an employee.</p>
                <p class="subsection">(2) The rate must be published.</p>
                """,
            )
            act = parse_compilation_archives("C2020A00202", "C2026C00202", "Roster Act 2020", [epub])
            analysis = analyze_act_binding_hazards(act)
            self.assertIsNotNone(analysis)
            self.assertEqual(
                [
                    (f.scope, f.inherited_scope, f.inherited_key, f.changed_key, f.inherited_path, f.usage_path)
                    for f in analysis.findings
                ],
                [("/pt/3", "/", "officer", "employee", "/s/5/def/officer", "/s/31/ss/1")],
            )
            self.assertNotIn("rate", {key for _, key in analysis.entries})

    def test_binding_hazard_context_and_subsection_limits(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            epub = _build_synthetic_epub(
                root / "limits.epub",
                """
                <p class="LongT">An Act relating to depots</p>
                <p class="ActHead2">Part 1—Preliminary</p>
                <p class="ActHead5"><span class="CharSectno">4</span> Definitions</p>
                <p class="subsection">In this Act:</p>
                <p class="Definition"><span class="CharBoldItalic">employee</span> means a person engaged under a contract of service.</p>
                <p class="Definition"><span class="CharBoldItalic">depot</span> means a building used for storage.</p>
                <p class="Definition"><span class="CharBoldItalic">steward</span> means a person who serves meals.</p>
                <p class="Definition"><span class="CharBoldItalic">master</span> means a person in charge.</p>
                <p class="Definition"><span class="CharBoldItalic">warden</span> means a person who guards a depot.</p>
                <p class="Definition"><span class="CharBoldItalic">clerk</span> means a person who keeps the records of a depot.</p>
                <p class="ActHead5"><span class="CharSectno">5</span> Further definitions</p>
                <p class="subsection">In this Act:</p>
                <p class="Definition"><span class="CharBoldItalic">steward</span>, in relation to a vessel, means an employee who serves on board.</p>
                <p class="Definition"><span class="CharBoldItalic">master</span>, in relation to a vessel, means an employee in command.</p>
                <p class="ActHead2">Part 3—Labour hire</p>
                <p class="ActHead5"><span class="CharSectno">30</span> Definitions</p>
                <p class="subsection">In this Part:</p>
                <p class="Definition"><span class="CharBoldItalic">employee</span> includes a person supplied by a labour hire agency.</p>
                <p class="ActHead5"><span class="CharSectno">31</span> Duties</p>
                <p class="subsection">(1) A master and a steward must attend each wharf.</p>
                <p class="subsection">(2) The master of a vessel must keep a log.</p>
                <p class="ActHead5"><span class="CharSectno">32</span> Yards</p>
                <p class="subsection">(1) A clerk must file returns.</p>
                <p class="subsection">(2) A warden must lock up at night.</p>
                <p class="subsection">(3) In subsection (2):</p>
                <p class="Definition"><span class="CharBoldItalic">depot</span> includes a yard.</p>
                <p class="ActHead5"><span class="CharSectno">33</span> Levy</p>
                <p class="subsection">(1) For a levy payable in the Scheme set out in the table, the amount is worked out using the formula: where:</p>
                <p class="Definition"><span class="CharBoldItalic">base</span> means the pay of an employee.</p>
                <p class="subsection">(2) The base must be published.</p>
                """,
            )
            act = parse_compilation_archives("C2020A00203", "C2026C00203", "Depot Act 2020", [epub])
            analysis = analyze_act_binding_hazards(act)
            self.assertIsNotNone(analysis)
            self.assertEqual(
                [
                    (f.scope, f.inherited_key, f.changed_key, f.inherited_path, f.usage_path)
                    for f in analysis.findings
                ],
                [
                    ("/pt/3", "master", "employee", "/s/5/def/master", "/s/31/ss/2"),
                    ("/pt/3|/s/32", "warden", "depot", "/s/4/def/warden", "/s/32/ss/2"),
                ],
            )
            self.assertNotIn("base", {key for _, key in analysis.entries})

    def test_binding_hazard_precision_filters(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            epub = _build_synthetic_epub(
                root / "precision.epub",
                """
                <p class="LongT">An Act relating to corporate administration and ballots</p>
                <p class="ActHead2">Part 1—Preliminary</p>
                <p class="ActHead5"><span class="CharSectno">4</span> Definitions</p>
                <p class="subsection">In this Act:</p>
                <p class="Definition"><span class="CharBoldItalic">property</span> means any legal or equitable estate or interest.</p>
                <p class="Definition"><span class="CharBoldItalic">well</span> means a borehole drilled for petroleum.</p>
                <p class="Definition"><span class="CharBoldItalic">warehouse</span> means a building licensed for storage.</p>
                <p class="Definition"><span class="CharBoldItalic">ballot</span> means a vote of members.</p>
                <p class="Definition"><span class="CharBoldItalic">service</span> means an activity performed for reward.</p>
                <p class="Definition"><span class="CharBoldItalic">State</span> means a State of the Commonwealth.</p>
                <p class="Definition"><span class="CharBoldItalic">State branch</span> means an office organized on the basis of a State.</p>
                <p class="Definition"><span class="CharBoldItalic">receiver</span> in Part 5.2 (receivers, and other controllers, of property)—has a meaning affected by section 416 [Part 5.7B — Recovering property or compensation].</p>
                <p class="Definition"><span class="CharBoldItalic">in force</span>, in relation to a well operations management plan: see section 73.</p>
                <p class="Definition"><span class="CharBoldItalic">insolvent under administration</span> means a person any of whose property is controlled by a trustee.</p>
                <p class="Definition"><span class="CharBoldItalic">contributory</span> means a person liable to contribute to the property of a company on winding up.</p>
                <p class="Definition"><span class="CharBoldItalic">warehoused goods</span> means goods received into a warehouse for storage.</p>
                <p class="Definition"><span class="CharBoldItalic">licensed operator</span> means the holder of a warehouse licence for a warehouse.</p>
                <p class="Definition"><span class="CharBoldItalic">prepaid envelope</span> means an envelope referred to in the definition of postal ballot in section 6 of Schedule 1 to the Act.</p>
                <p class="Definition"><span class="CharBoldItalic">dental offence</span> means providing a dental service (within the meaning of the Dental Benefits Act 2008) without registration.</p>
                <p class="Definition"><span class="CharBoldItalic">branch notice</span> means a notice given to State branches each year.</p>
                <p class="ActHead2">Part 2—Administration</p>
                <p class="ActHead5"><span class="CharSectno">20</span> Definitions</p>
                <p class="subsection">In this Part:</p>
                <p class="Definition"><span class="CharBoldItalic">property</span>, of a company, includes retention of title property.</p>
                <p class="Definition"><span class="CharBoldItalic">well</span> includes a suspended borehole.</p>
                <p class="Definition"><span class="CharBoldItalic">ballot</span> means a secret vote conducted by an officer.</p>
                <p class="Definition"><span class="CharBoldItalic">service</span> includes a clinical consultation.</p>
                <p class="Definition"><span class="CharBoldItalic">State</span> includes the Northern Territory.</p>
                <p class="ActHead5"><span class="CharSectno">21</span> Operations</p>
                <p class="subsection">(1) A receiver and an insolvent under administration must notify each contributory when a plan is in force.</p>
                <p class="subsection">(2) A prepaid envelope, a branch notice and any dental offence record must be kept.</p>
                <p class="ActHead2">Part 3—Licences</p>
                <p class="ActHead5"><span class="CharSectno">30</span> Definitions</p>
                <p class="subsection">In this Part, in relation to a warehouse licence:</p>
                <p class="Definition"><span class="CharBoldItalic">warehouse</span> means the premises covered by the licence.</p>
                <p class="ActHead5"><span class="CharSectno">31</span> Duties</p>
                <p class="subsection">(1) A licensed operator must account for all warehoused goods.</p>
                """,
            )
            act = parse_compilation_archives("C2020A00204", "C2026C00204", "Precision Act 2020", [epub])
            analysis = analyze_act_binding_hazards(act)
            self.assertIsNotNone(analysis)
            self.assertEqual(
                [(f.scope, f.inherited_key, f.changed_key) for f in analysis.findings],
                [
                    ("/pt/2", "contributory", "property"),
                    ("/pt/3", "licensed operator", "warehouse"),
                ],
            )

    def test_binding_hazard_detection_codegen_and_export(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            epub = _build_synthetic_epub(
                root / "hazard.epub",
                """
                <p class="LongT">An Act relating to workers</p>
                <p class="ActHead2">Part 1—Preliminary</p>
                <p class="ActHead5"><span class="CharSectno">4</span> Definitions</p>
                <p class="subsection">In this Act:</p>
                <p class="Definition"><span class="CharBoldItalic">employee</span> means a person engaged under a contract of service.</p>
                <p class="Definition"><span class="CharBoldItalic">worker</span> means an employee who performs work.</p>
                <p class="Definition"><span class="CharBoldItalic">supervisor</span> means an employee who directs others.</p>
                <p class="Definition"><span class="CharBoldItalic">inspector</span> means an employee appointed as an inspector.</p>
                <p class="ActHead2">Part 3—Labour hire</p>
                <p class="ActHead5"><span class="CharSectno">30</span> Definitions for this Part</p>
                <p class="subsection">In this Part:</p>
                <p class="Definition"><span class="CharBoldItalic">employee</span> includes a person supplied by a labour hire agency.</p>
                <p class="Definition"><span class="CharBoldItalic">supervisor</span> means a person appointed under section 31.</p>
                <p class="ActHead5"><span class="CharSectno">31</span> Duties</p>
                <p class="subsection">(1) A worker must follow reasonable directions.</p>
                <p class="subsection">(2) A supervisor must keep records.</p>
                """,
            )
            act = parse_compilation_archives("C2020A00201", "C2026C00201", "Worker Act 2020", [epub])
            analysis = analyze_act_binding_hazards(act)
            self.assertIsNotNone(analysis)
            self.assertEqual(
                [
                    (f.scope, f.inherited_scope, f.inherited_key, f.changed_key, f.changed_qualifier, f.usage_path)
                    for f in analysis.findings
                ],
                [("/pt/3", "/", "worker", "employee", "includes", "/s/31/ss/1")],
            )
            self.assertEqual(analysis.scope_parents, {"/": None, "/pt/3": "/"})
            self.assertEqual(analysis.entries[("/", "worker")], (True, ("employee",)))
            self.assertEqual(analysis.entries[("/pt/3", "employee")], (False, ()))
            self.assertEqual(analysis.entries[("/pt/3", "supervisor")], (True, ()))

            hazards, modules = generate_hazard_modules(root, "2026-12-09", {act.series_id: act})
            self.assertEqual(modules, ["AusLaw.Hazards.C2020A00201"])
            self.assertEqual(len(hazards), 1)
            hazard = hazards[0]
            self.assertEqual(hazard.scope_path, "/pt/3")
            self.assertEqual(hazard.inherited_definition_citation, "Worker Act 2020 (Cth) s 4 (def worker)")
            self.assertEqual(hazard.usage_citation, "Worker Act 2020 (Cth) s 31(1)")
            lean_src = (root / "AusLaw" / "Hazards" / "C2020A00201.lean").read_text(encoding="utf-8")
            self.assertIn(f"theorem {hazard.lean_theorem.rsplit('.', 1)[-1]} :", lean_src)
            self.assertIn(
                "isBindingHazard ScopeTable.scopes DefTable.scopedDefs 3\n"
                "      { definedAt := 1, redefinedAt := 2, term := 4, usedTerm := 1 } = true",
                lean_src,
            )
            self.assertIn("{ scopeIdx := 2, depth := 1, parent := some 1 }", lean_src)

            verified_json = root / "verified.json"
            verified_json.write_text(
                json.dumps({"module": "AusLawGen", "count": 1, "verified_theorems": [hazard.lean_theorem]}),
                encoding="utf-8",
            )
            summary = export_verified_results(
                root_dir=root,
                snapshot_date="2026-12-09",
                corpus_stats={"in_force_compilations_parsed": 1},
                proved_candidates=[],
                mechanical_faults=[],
                hazard_candidates=hazards,
                verified_theorems_json=verified_json,
            )
            self.assertEqual(summary["hazards"]["total"], 1)
            self.assertEqual(summary["hazards"]["by_changed_qualifier"], {"includes": 1})
            self.assertEqual(summary["totals"]["all_faults"], 0)
            rows = [
                json.loads(line)
                for line in (root / "results" / "hazards.jsonl").read_text(encoding="utf-8").splitlines()
            ]
            self.assertEqual([r["hazard_id"] for r in rows], [hazard.hazard_id])

            verified_json.write_text(
                json.dumps({"module": "AusLawGen", "count": 0, "verified_theorems": []}),
                encoding="utf-8",
            )
            with self.assertRaises(RuntimeError):
                export_verified_results(
                    root_dir=root,
                    snapshot_date="2026-12-09",
                    corpus_stats={"in_force_compilations_parsed": 1},
                    proved_candidates=[],
                    mechanical_faults=[],
                    hazard_candidates=hazards,
                    verified_theorems_json=verified_json,
                )

    def test_human_citation_formatting(self) -> None:
        self.assertEqual(
            human_citation("Corporations Act 2001", "/s/601ED/ss/5/p/a"),
            "Corporations Act 2001 (Cth) s 601ED(5)(a)",
        )
        self.assertEqual(
            human_citation("Competition and Consumer Act 2010", "/sch/2/s/18/ss/1"),
            "Competition and Consumer Act 2010 (Cth) sch 2 s 18(1)",
        )

    def test_zero_comments_or_docstrings_in_code(self) -> None:
        import ast
        import tokenize

        repo_root = Path(__file__).resolve().parents[1]
        for py_file in (
            list((repo_root / "python").rglob("*.py"))
            + list((repo_root / "tests").rglob("*.py"))
            + list((repo_root / "scripts").rglob("*.py"))
        ):
            with py_file.open("rb") as fh:
                for tok in tokenize.tokenize(fh.readline):
                    if tok.type == tokenize.COMMENT:
                        self.assertTrue(
                            tok.start[0] == 1 and tok.string.startswith("#!"),
                            f"Forbidden comment in {py_file}:{tok.start[0]}: {tok.string}",
                        )
            tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
            for node in ast.walk(tree):
                if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                    self.assertIsNone(
                        ast.get_docstring(node, clean=False),
                        f"Forbidden docstring in {py_file}",
                    )

        for sh_file in (repo_root / "scripts").rglob("*.sh"):
            for lineno, line in enumerate(sh_file.read_text(encoding="utf-8").splitlines(), start=1):
                stripped = line.lstrip()
                if stripped.startswith("#"):
                    self.assertTrue(
                        lineno == 1 and stripped.startswith("#!"),
                        f"Forbidden shell comment in {sh_file}:{lineno}",
                    )

        for lean_file in (repo_root / "AusLaw").rglob("*.lean"):
            txt = lean_file.read_text(encoding="utf-8")
            self.assertNotIn("/-", txt, f"Forbidden block comment in {lean_file}")
            for lineno, line in enumerate(txt.splitlines(), start=1):
                if "--" in line and '"--' not in line:
                    self.fail(f"Forbidden Lean comment in {lean_file}:{lineno}")


if __name__ == "__main__":
    unittest.main()
