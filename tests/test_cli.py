import json
import tempfile
import unittest
from contextlib import redirect_stdout,redirect_stderr
from io import StringIO
from pathlib import Path

from requirements_trace.__main__ import main

V1=Path(__file__).resolve().parent.parent/"examples"/"catalog-v1.json"


class CliTests(unittest.TestCase):
    def test_workflow_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as temp:
            args=["--db",str(Path(temp)/"trace.sqlite3")]
            report=Path(temp)/"report.json"
            matrix=Path(temp)/"matrix.csv"
            output=StringIO()
            with redirect_stdout(output),redirect_stderr(StringIO()):
                self.assertEqual(0,main(args+["import",str(V1)]))
                self.assertEqual(0,main(args+["record","TC-002","--status","fail","--note","Synthetic demonstration"]))
                self.assertEqual(0,main(args+["matrix"]))
                self.assertEqual(0,main(args+["export",str(report)]))
                self.assertEqual(0,main(args+["export",str(matrix),"--format","csv"]))
                self.assertEqual(1,main(args+["export",str(report)]))
            self.assertIn("75.0",output.getvalue())
            self.assertEqual(1,json.loads(report.read_text())["summary"]["failed_requirements"])
            self.assertIn("uncovered",matrix.read_text())


if __name__=="__main__":
    unittest.main()
