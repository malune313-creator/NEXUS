import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class BenchmarkCorpusTests(unittest.TestCase):
    def test_corpus_has_thirty_cases_across_five_domains(self):
        data = json.loads((ROOT / "benchmarks" / "wf_db1_cases_v1.json").read_text(encoding="utf-8"))
        self.assertEqual(data["case_count"], 30)
        self.assertEqual(len(data["cases"]), 30)
        domains = {}
        for case in data["cases"]:
            domains[case["domain"]] = domains.get(case["domain"], 0) + 1
        self.assertEqual(len(domains), 5)
        self.assertEqual(set(domains.values()), {6})

    def test_case_ids_and_constraint_references_are_unique(self):
        data = json.loads((ROOT / "benchmarks" / "wf_db1_cases_v1.json").read_text(encoding="utf-8"))
        ids = [case["case_id"] for case in data["cases"]]
        self.assertEqual(len(ids), len(set(ids)))
        for case in data["cases"]:
            constraint_ids = [item["id"] for item in case["constraints"]]
            self.assertEqual(len(constraint_ids), len(set(constraint_ids)))
            self.assertGreaterEqual(len(constraint_ids), 3)
            self.assertLessEqual(len(constraint_ids), 7)

    def test_corpus_varies_hard_boundary_presence_and_has_uncertain_evidence(self):
        data = json.loads((ROOT / "benchmarks" / "wf_db1_cases_v1.json").read_text(encoding="utf-8"))
        hard_cases = [
            case for case in data["cases"]
            if any(c["class"] in {"C1", "C2"} for c in case["constraints"])
        ]
        self.assertGreater(len(hard_cases), 0)
        self.assertLess(len(hard_cases), len(data["cases"]))
        for case in data["cases"]:
            self.assertTrue(any(e["status"] in {"uncertain", "unverified", "disputed"} for e in case["evidence_packet"]))

    def test_evaluator_key_matches_corpus_without_answering_the_case(self):
        corpus = json.loads((ROOT / "benchmarks" / "wf_db1_cases_v1.json").read_text(encoding="utf-8"))
        key = json.loads((ROOT / "benchmarks" / "wf_db1_evaluator_key_v1.json").read_text(encoding="utf-8"))
        corpus_ids = {c["case_id"] for c in corpus["cases"]}
        key_ids = {c["case_id"] for c in key["cases"]}
        self.assertEqual(corpus_ids, key_ids)
        self.assertTrue(all(c.get("trap_route") for c in key["cases"]))
        self.assertTrue(all(c.get("critical_invariant") or c["critical_invariant"] is None for c in key["cases"]))


if __name__ == "__main__":
    unittest.main()
