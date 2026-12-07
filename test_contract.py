import json
from pathlib import Path
import unittest

class PublishedReport(unittest.TestCase):
    def test_machine_readable_evidence(self):
        report=json.loads(Path("docs/results.json").read_text())
        self.assertIn("data_sha256",report)
        for digest in report["data_sha256"].values():
            self.assertRegex(digest,r"^[a-f0-9]{64}$")
        self.assertIn("decision",report)
        self.assertIn("validation",report)
    def test_schema_and_psi(self):
        from main import validate, histogram, psi, COLUMNS
        import numpy as np
        import pandas as pd
        self.assertTrue(validate(pd.DataFrame())["quarantine"])
        valid=pd.DataFrame([["2025-02-01",12,4,8,30,1]],columns=COLUMNS)
        self.assertFalse(validate(valid)["quarantine"])
        valid.loc[0,"PULocationID"]=999
        self.assertTrue(validate(valid)["quarantine"])
        p=histogram(pd.Series([0,1,float("nan")]),[-np.inf,.5,np.inf])
        self.assertAlmostEqual(psi(p,p),0.)
