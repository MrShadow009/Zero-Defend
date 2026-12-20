"""Schema checks on constructed rows only. These are not benchmark results."""

import tempfile, unittest
from pathlib import Path
from train import data


class CsvTests(unittest.TestCase):
    def test_unsw(self):
        with tempfile.TemporaryDirectory() as folder:
            f = Path(folder) / "flows.csv"
            f.write_text(
                "dur,spkts,dpkts,sbytes,dbytes,attack_cat\n0.5,2,3,100,200,Normal\n-3,1,1,1,1,DoS\n"
            )
            df, kind = data([f])
            self.assertEqual(kind, "UNSW-NB15")
            self.assertEqual(df.values.tolist(), [[500, 2, 3, 100, 200, "Normal"]])

    def test_cic(self):
        with tempfile.TemporaryDirectory() as folder:
            f = Path(folder) / "flows.csv"
            f.write_text(
                " Flow Duration, Total Fwd Packets, Total Backward Packets,Total Length of Fwd Packets, Total Length of Bwd Packets, Label\n500000,2,3,100,200,BENIGN\n"
            )
            df, kind = data([f])
            self.assertEqual(kind, "CICIDS2017")
            self.assertEqual(df.values.tolist(), [[500, 2, 3, 100, 200, "Normal"]])
