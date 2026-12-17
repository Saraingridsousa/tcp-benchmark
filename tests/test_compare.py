import csv
import json
import tempfile
import unittest
from pathlib import Path

from compare_runs import read_run
from run_experiment import lab_ip


class ComparisonTests(unittest.TestCase):
    def test_only_lab_ip(self):
        self.assertEqual(lab_ip("192.168.1.20"), "192.168.1.20")
        from argparse import ArgumentTypeError
        for invalid in ("example.com", "8.8.8.8", "0.0.0.0"):
            with self.subTest(invalid=invalid), self.assertRaises(ArgumentTypeError):
                lab_ip(invalid)

    def test_requires_complete_scenario(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "rodada.json").write_text(json.dumps({
                "versao": 1, "estado": "concluida", "modo": "local",
                "carga": {"clients": [5], "requests": 2, "repeats": 2},
            }), encoding="utf-8")
            summary = folder / "summary.csv"
            fields = ["clients", "successful_requests", "errors",
                      "p95_latency_ms", "mean_throughput_req_s"]
            for count in (19, 20):
                with summary.open("w", newline="", encoding="utf-8") as file:
                    writer = csv.writer(file)
                    writer.writerow(fields)
                    writer.writerow([5, count, 0, 1.25, 500])
                if count == 19:
                    with self.assertRaisesRegex(ValueError, "incompleto"):
                        read_run(folder, "local")
                else:
                    _, values = read_run(folder, "local")
                    self.assertEqual(values, {5: (1.25, 500.0)})
                    with self.assertRaisesRegex(ValueError, "remoto"):
                        read_run(folder, "remoto")
