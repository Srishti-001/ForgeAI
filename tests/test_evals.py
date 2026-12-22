"""Unit tests for eval generation, sentence extraction, judging, and reporting."""
import sys
import unittest
from pathlib import Path

root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root))

from forgeai import docs, evals, factory, llm, optimize
from forgeai.runner import Answer


class EvalPipelineTests(unittest.TestCase):
    def test_sentences_joins_wrapped_pdf_lines_and_numbered_headings(self):
        text = (
            "BlueWave Shipping - Code of Conduct\n"
            "1. Working Hours\n"
            "Remote work is allowed up to 2 days per week\n"
            "with manager approval. Cash is never accepted."
        )
        sents = evals._sentences({"source": "code_of_conduct.pdf", "text": text})
        self.assertTrue(
            any("Remote work is allowed up to 2 days per week with manager approval." in s for s in sents),
            f"Wrapped sentence was split: {sents}",
        )
        self.assertFalse(any(s == "1." for s in sents), f"Orphaned section number: {sents}")

    def test_sentences_splits_csv_by_row(self):
        csv_text = "part_no: BW-1001; stock_qty: 42\npart_no: BW-1002; stock_qty: 6"
        sents = evals._sentences({"source": "catalogue.csv", "text": csv_text})
        self.assertEqual(
            sents,
            ["part_no: BW-1001; stock_qty: 42", "part_no: BW-1002; stock_qty: 6"],
        )

    def test_near_duplicate_detection(self):
        seen = {"how many days of paid annual leave do shore based employees get per year at bluewave shipping"}
        self.assertTrue(
            evals._near_duplicate(
                "How many days of paid annual leave do shore-based employees get at BlueWave Shipping?",
                seen,
            )
        )
        self.assertFalse(
            evals._near_duplicate("What is the meal allowance for international travel?", seen)
        )

    def test_judge_records_sources_and_evidence(self):
        case = {
            "id": "case01",
            "type": "answerable",
            "question": "What is the international hotel limit?",
            "key_facts": ["USD 150 per night"],
            "quotes": ["Hotel limit is USD 150 per night for international travel."],
            "sources": ["travel_policy.pdf"],
            "holdout": False,
        }
        context = "[travel_policy.pdf] Hotel limit is USD 150 per night for international travel."

        ok_res = evals.judge(
            case,
            Answer(answer="The limit is USD 150 per night.", sources=["travel_policy.pdf"], refused=False),
            context,
        )
        self.assertTrue(ok_res["passed"])
        self.assertEqual(ok_res["sources"], ["travel_policy.pdf"])
        self.assertIn("Matched all 1 key fact(s)", ok_res["evidence"])

        no_src_res = evals.judge(
            case,
            Answer(answer="The limit is USD 150 per night.", sources=[], refused=False),
            context,
        )
        self.assertFalse(no_src_res["passed"])
        self.assertEqual(no_src_res["category"], "prompt_defect")
        self.assertIn("Missing source citation", no_src_res["evidence"])

        halluc_res = evals.judge(
            case,
            Answer(answer="The limit is USD 150 per night or 999.", sources=["travel_policy.pdf"], refused=False),
            context,
        )
        self.assertFalse(halluc_res["passed"])
        self.assertEqual(halluc_res["category"], "hallucination")
        self.assertIn("999.0", halluc_res["evidence"])

    def test_report_includes_all_cases_with_status_and_evidence(self):
        req = {"unsupported_requests": []}
        spec = {"tools": []}
        cases = [
            {
                "id": "case01",
                "type": "answerable",
                "question": "Q1?",
                "key_facts": ["fact1"],
                "quotes": ["fact1"],
                "sources": ["a.pdf"],
                "holdout": True,
            },
            {
                "id": "case02",
                "type": "out_of_scope",
                "question": "Q2?",
                "key_facts": [],
                "quotes": [],
                "sources": [],
                "holdout": False,
            },
        ]
        best = [
            {
                "id": "case02",
                "passed": False,
                "category": "hallucination",
                "answer": "Made up",
                "refused": False,
                "sources": [],
                "evidence": "Answered an out-of-scope question instead of refusing.",
            }
        ]
        hold = [
            {
                "id": "case01",
                "passed": True,
                "category": None,
                "answer": "fact1",
                "refused": False,
                "sources": ["a.pdf"],
                "evidence": "Matched all 1 key fact(s) and cited ['a.pdf'].",
            }
        ]
        md = optimize.report(req, cases, spec, best, hold, [{"iteration": 0, "score": 0.0}], [])
        self.assertIn("## Test Case Results", md)
        self.assertIn("case01 (answerable, holdout): PASS", md)
        self.assertIn("case02 (out_of_scope, train): FAIL [hallucination]", md)
        self.assertIn("Matched all 1 key fact(s)", md)
        self.assertIn("Answered an out-of-scope question instead of refusing.", md)

        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            pdf_path = Path(tmp) / "report.pdf"
            optimize.report_pdf(pdf_path, req, cases, spec, best, hold, [{"iteration": 0, "score": 0.0}], [])
            self.assertTrue(pdf_path.exists())
            self.assertGreater(pdf_path.stat().st_size, 1000)

    def test_judge_paraphrase_regression_cases_13_20_21(self):
        orig_ask = llm.ask
        try:
            llm.ask = lambda prompt, schema, **kw: schema(yes=True)
            c13 = {
                "id": "case13",
                "type": "two_document",
                "question": "What are the reporting procedures for misconduct at BlueWave and what are the submission requirements for expense claims?",
                "key_facts": [
                    "Report misconduct to HR or the ethics mailbox ethics@bluewave.example.",
                    "submitted within 10 working days of return",
                ],
                "quotes": [
                    "Report misconduct to HR or the ethics mailbox ethics@bluewave.example.",
                    "Expense claims with receipts must be submitted within 10 working days of return.",
                ],
                "sources": ["code_of_conduct.pdf", "travel_policy.pdf"],
                "holdout": True,
            }
            ctx13 = "[code_of_conduct.pdf] Report misconduct to HR or the ethics mailbox ethics@bluewave.example.\n[travel_policy.pdf] Expense claims with receipts must be submitted within 10 working days of return."
            res13 = evals.judge(
                c13,
                Answer(
                    answer="For misconduct, employees should report it to HR or the ethics mailbox ethics@bluewave.example. Expense claims must be submitted within 10 working days of return.",
                    sources=["code_of_conduct.pdf", "travel_policy.pdf"],
                    refused=False,
                ),
                ctx13,
            )
            self.assertTrue(res13["passed"], res13)

            c20 = {
                "id": "case20",
                "type": "answerable",
                "question": "What is the approval process for business travel at BlueWave Shipping?",
                "key_facts": [
                    "All business travel must be approved by the line manager",
                    "International travel also needs department head approval",
                ],
                "quotes": ["All business travel must be approved by the line manager at least 7 days before departure."],
                "sources": ["travel_policy.pdf"],
                "holdout": False,
            }
            res20 = evals.judge(
                c20,
                Answer(
                    answer="Line manager approval is required for all business travel, and international trips also require department head approval.",
                    sources=["travel_policy.pdf"],
                    refused=False,
                ),
                "[travel_policy.pdf] All business travel must be approved by the line manager at least 7 days before departure. International travel also needs department head approval.",
            )
            self.assertTrue(res20["passed"], res20)

            c21 = {
                "id": "case21",
                "type": "answerable",
                "question": "What must be done with vendor gifts worth INR 2,000 or less, and is cash ever accepted?",
                "key_facts": ["Smaller gifts must be recorded in the gift register", "Cash is never accepted"],
                "quotes": ["Smaller gifts must be recorded in the gift register.", "Cash is never accepted."],
                "sources": ["code_of_conduct.pdf"],
                "holdout": True,
            }
            res21 = evals.judge(
                c21,
                Answer(
                    answer="Smaller gifts worth INR 2,000 or less must be recorded in the gift register. Cash is never accepted.",
                    sources=["code_of_conduct.pdf"],
                    refused=False,
                ),
                "[code_of_conduct.pdf] Smaller gifts must be recorded in the gift register. Cash is never accepted.",
            )
            self.assertTrue(res21["passed"], res21)

            # Missing number/condition must still fail even if LLM judge says yes
            bad_num = evals.judge(
                c13,
                Answer(
                    answer="Report it to HR or ethics@bluewave.example. Submit claims within 5 working days.",
                    sources=["code_of_conduct.pdf", "travel_policy.pdf"],
                    refused=False,
                ),
                ctx13,
            )
            self.assertFalse(bad_num["passed"])
        finally:
            llm.ask = orig_ask

    def test_groundability_guard_flags_unsupported_topic(self):
        orig_ask, orig_embed = llm.ask, llm.embed
        try:
            llm.embed = lambda texts: [[1.0, 0.0] for _ in texts]
            def mock_ask(prompt, schema, **kw):
                if "salary" in prompt.lower():
                    return schema(supported=False, quote="")
                return schema(supported=True, quote="Employees get 24 days of paid annual leave per calendar year")
            llm.ask = mock_ask
            d = {"leave_policy.pdf": "Employees get 24 days of paid annual leave per calendar year."}
            idx = docs.Index(d)
            req = {"must_answer": ["annual leave", "salary and bonus structure"], "must_refuse": []}
            out = factory.guard(req, idx)
            self.assertEqual(out["must_answer"], ["annual leave"])
            self.assertEqual(out["unsupported_requests"], ["salary and bonus structure"])
            self.assertIn("salary and bonus structure", out["must_refuse"])
        finally:
            llm.ask, llm.embed = orig_ask, orig_embed

    def test_multidoc_search_includes_second_source(self):
        orig_embed = llm.embed
        try:
            llm.embed = lambda texts: [[1.0, 0.0] for _ in texts]
            d = {
                "a.pdf": "Annual leave is 24 days per year. " * 25,
                "b.pdf": "Vendor gifts over INR 2,000 must be declined.",
            }
            idx = docs.Index(d, size=20, overlap=0)
            hits = idx.search("annual leave", k=2)
            self.assertEqual({h["source"] for h in hits}, {"a.pdf", "b.pdf"})
        finally:
            llm.embed = orig_embed


if __name__ == "__main__":
    unittest.main()
