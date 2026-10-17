"""
Unit tests for Evaluation Benchmark and Runner.
"""

import unittest
from vitalforge.eval.runner import BenchmarkRunner


class TestEvaluationBenchmark(unittest.TestCase):
    def setUp(self):
        self.runner = BenchmarkRunner()

    def test_benchmark_suite_execution(self):
        summary = self.runner.run_all()
        # Verify 100% pass rate across all benchmark cases
        self.assertEqual(summary.failed_tests, 0)
        self.assertEqual(summary.pass_rate, 1.0)
        self.assertGreaterEqual(summary.groundedness_score, 0.95)
        self.assertEqual(summary.refusal_accuracy, 1.0)
        self.assertEqual(summary.clarification_precision, 1.0)
        self.assertEqual(summary.multi_turn_retention_rate, 1.0)
        # Latency should be sub-50ms in-memory
        self.assertLess(summary.latency_avg_ms, 50.0)


if __name__ == "__main__":
    unittest.main()
