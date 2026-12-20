import csv
import io
import json
import tempfile
import unittest
from pathlib import Path

from requirements_trace.core import Store, read_spec

ROOT=Path(__file__).resolve().parent.parent
V1=ROOT/"examples"/"catalog-v1.json"
V2=ROOT/"examples"/"catalog-v2.json"


class TraceTests(unittest.TestCase):
    def setUp(self):
        self.store=Store(":memory:")
        self.temp=tempfile.TemporaryDirectory()

    def tearDown(self):
        self.store.db.close()
        self.temp.cleanup()

    def write(self,catalog):
        path=Path(self.temp.name)/"catalog.json"
        path.write_text(json.dumps(catalog),encoding="utf-8")
        return path

    def fixture(self):
        return json.loads(V1.read_text())

    def test_idempotent_import(self):
        self.assertEqual({"requirement_versions_added":3,"test_cases_added":3,"unchanged":0},self.store.import_spec(V1))
        self.assertEqual({"requirement_versions_added":0,"test_cases_added":0,"unchanged":6},self.store.import_spec(V1))

    def test_coverage_flags_and_results(self):
        self.store.import_spec(V1)
        self.store.record("TC-001","pass","Synthetic pass")
        self.store.record("TC-002","fail","Synthetic fail")
        report=self.store.report()
        self.assertEqual(["failed","uncovered","pending"],[r["status"] for r in report["requirements"]])
        self.assertEqual(75,report["summary"]["link_coverage_percent"])
        self.assertEqual(1,report["summary"]["failed_requirements"])
        self.assertEqual(1,report["summary"]["requirements_with_gaps"])

    def test_latest_result_keeps_history(self):
        self.store.import_spec(V1)
        self.store.record("TC-001","blocked","Missing synthetic fixture")
        self.store.record("TC-001","pass","Synthetic fixture available")
        self.store.record("TC-002","pass","Synthetic validation passes")
        report=self.store.report()
        self.assertEqual("passed",report["requirements"][0]["status"])
        self.assertEqual(3,len(report["result_history"]))
        self.assertEqual("blocked",report["result_history"][0]["status"])

    def test_revision_not_inheriting_old_results(self):
        self.store.import_spec(V1)
        self.store.record("TC-001","pass","Synthetic pass")
        self.store.record("TC-002","pass","Synthetic pass")
        self.store.import_spec(V2)
        current=self.store.report()
        self.assertEqual(2,current["requirements"][0]["version"])
        self.assertEqual("uncovered",current["requirements"][0]["status"])
        self.assertEqual([],current["result_history"])
        all_versions=self.store.report(True)
        self.assertEqual([1,2],[r["version"] for r in all_versions["requirements"] if r["id"]=="REQ-001"])
        self.assertEqual("passed",all_versions["requirements"][0]["status"])
        self.assertEqual(2,len(all_versions["result_history"]))

    def test_missing_version_rejected(self):
        with self.assertRaisesRegex(ValueError,"sequential"):
            self.store.import_spec(V2)
        self.assertEqual(0,self.store.report()["summary"]["requirements"])

    def test_mutation_of_old_version_rejected(self):
        self.store.import_spec(V1)
        changed=self.fixture()
        changed["requirements"][0]["title"]="Changed old version"
        with self.assertRaisesRegex(ValueError,"new version"):
            self.store.import_spec(self.write(changed))

    def test_duplicate_ids_rejected(self):
        fixture=self.fixture()
        fixture["test_cases"].append(dict(fixture["test_cases"][0]))
        with self.assertRaisesRegex(ValueError,"Duplicate"):
            self.store.import_spec(self.write(fixture))
        self.assertEqual(0,self.store.report()["summary"]["requirements"])

    def test_dangling_case_link_rolls_back(self):
        fixture=self.fixture()
        fixture["test_cases"][0]["criterion_id"]="AC-999"
        with self.assertRaisesRegex(ValueError,"missing"):
            self.store.import_spec(self.write(fixture))
        self.assertEqual(0,self.store.report()["summary"]["requirements"])

    def test_missing_given_when_then(self):
        fixture=self.fixture()
        del fixture["requirements"][0]["criteria"][0]["then"]
        with self.assertRaises(ValueError):
            self.store.import_spec(self.write(fixture))

    def test_csv_formula_safety_and_uncovered_rows(self):
        fixture=self.fixture()
        fixture["requirements"][0]["criteria"][0]["given"]="=UNSAFE()"
        self.store.import_spec(self.write(fixture))
        rows=list(csv.DictReader(io.StringIO(self.store.matrix_csv())))
        self.assertEqual(4,len(rows))
        self.assertEqual("'=UNSAFE()",rows[0]["given"])
        self.assertEqual("",rows[2]["test_case"])

    def test_bad_result_rejected(self):
        self.store.import_spec(V1)
        with self.assertRaises(ValueError):
            self.store.record("TC-999","pass","Not found")
        for status in ("unknown", ["pass"], {"status": "pass"}, None):
            with self.subTest(status=status), self.assertRaises(ValueError):
                self.store.record("TC-001", status, "Bad")
        self.assertEqual([],self.store.report()["result_history"])

    def test_persistence(self):
        path=str(Path(self.temp.name)/"trace.sqlite3")
        with Store(path) as db:
            db.import_spec(V1)
            db.record("TC-001","pass","Synthetic result")
        with Store(path) as db:
            self.assertEqual(1,len(db.report()["result_history"]))


if __name__=="__main__":
    unittest.main()
