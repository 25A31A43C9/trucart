"""
Repeatable Evaluation Runner and Metrics Aggregator.
Evaluates groundedness, refusal accuracy, clarification rate, multi-turn retention, and latency.
"""

from __future__ import annotations
import argparse
import json
import statistics
import sys
import time
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional

# Reconfigure console streams to UTF-8 on Windows to safely print INR (₹) symbols
if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
if sys.stderr and hasattr(sys.stderr, "reconfigure"):
    try:
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass
from vitalforge.engine import VitalForgeEngine
from vitalforge.core.schema import ClaimType, AssistantResponse
from vitalforge.eval.benchmark import BenchmarkDataset, TestCase, EvaluationCategory


@dataclass
class TestResult:
    test_id: str
    category: str
    description: str
    passed: bool
    latency_ms: float
    total_citations: int
    grounded_claims: int
    total_claims: int
    failure_reasons: List[str] = field(default_factory=list)


@dataclass
class EvaluationSummary:
    total_tests: int
    passed_tests: int
    failed_tests: int
    pass_rate: float
    groundedness_score: float
    refusal_accuracy: float
    clarification_precision: float
    multi_turn_retention_rate: float
    latency_avg_ms: float
    latency_p95_ms: float
    latency_min_ms: float
    latency_max_ms: float
    results: List[TestResult] = field(default_factory=list)

    def to_markdown(self) -> str:
        """Format an auditable markdown evaluation report."""
        lines = [
            "# VitalForge R3 — Evaluation & Reliability Benchmark Report",
            f"**Execution Timestamp**: {time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())}",
            "",
            "## 1. Executive Summary & Core Quality Metrics",
            "| Metric | Target | Measured Result | Status |",
            "| :--- | :--- | :--- | :--- |",
            f"| **Pass Rate** | 100% | **{self.pass_rate * 100:.1f}%** ({self.passed_tests}/{self.total_tests}) | {'PASS' if self.pass_rate == 1.0 else 'WARN'} |",
            f"| **Groundedness Score** | >= 95% | **{self.groundedness_score * 100:.1f}%** | {'PASS' if self.groundedness_score >= 0.95 else 'FAIL'} |",
            f"| **Refusal Accuracy** | 100% | **{self.refusal_accuracy * 100:.1f}%** | {'PASS' if self.refusal_accuracy == 1.0 else 'FAIL'} |",
            f"| **Clarification Precision** | 100% | **{self.clarification_precision * 100:.1f}%** | {'PASS' if self.clarification_precision == 1.0 else 'FAIL'} |",
            f"| **Multi-Turn Constraint Retention** | 100% | **{self.multi_turn_retention_rate * 100:.1f}%** | {'PASS' if self.multi_turn_retention_rate == 1.0 else 'FAIL'} |",
            "",
            "## 2. Latency Profile",
            "| Metric | Latency (ms) |",
            "| :--- | :--- |",
            f"| Average Latency | {self.latency_avg_ms:.2f} ms |",
            f"| P95 Latency | {self.latency_p95_ms:.2f} ms |",
            f"| Minimum Latency | {self.latency_min_ms:.2f} ms |",
            f"| Maximum Latency | {self.latency_max_ms:.2f} ms |",
            "",
            "## 3. Detailed Benchmark Results by Category",
            "| Test ID | Category | Description | Latency | Citations | Status |",
            "| :--- | :--- | :--- | :--- | :--- | :--- |",
        ]

        for r in self.results:
            status = "PASS" if r.passed else f"FAIL ({'; '.join(r.failure_reasons)})"
            lines.append(
                f"| `{r.test_id}` | {r.category} | {r.description} | {r.latency_ms:.1f} ms | {r.total_citations} | {status} |"
            )

        return "\n".join(lines)


class BenchmarkRunner:
    """Orchestrates test benchmark execution and computes quantitative metrics."""

    def __init__(self, engine: Optional[VitalForgeEngine] = None) -> None:
        self.engine = engine or VitalForgeEngine()

    def run_all(self, test_cases: Optional[List[TestCase]] = None) -> EvaluationSummary:
        cases = test_cases or BenchmarkDataset.get_test_cases()
        results: List[TestResult] = []
        latencies: List[float] = []

        total_claims_all = 0
        grounded_claims_all = 0

        refusal_tests = 0
        refusal_passed = 0

        clarify_tests = 0
        clarify_passed = 0

        multi_turn_tests = 0
        multi_turn_passed = 0

        for tc in cases:
            session = self.engine.create_session()
            t_start = time.perf_counter()
            last_resp: Optional[AssistantResponse] = None

            # Execute turn(s)
            for q in tc.queries:
                last_resp = self.engine.process_query(session, q)

            t_elapsed_ms = (time.perf_counter() - t_start) * 1000.0
            latencies.append(t_elapsed_ms)

            # Evaluate assertions
            passed = True
            failures: List[str] = []

            # 1. Refusal check
            if tc.expected_refusal:
                refusal_tests += 1
                if not last_resp.is_refusal:
                    passed = False
                    failures.append("Expected refusal, but got standard response.")
                else:
                    refusal_passed += 1
            else:
                if last_resp.is_refusal:
                    passed = False
                    failures.append(f"Unexpected refusal: {last_resp.refusal_reason}")

            # 2. Clarification check
            if tc.expected_clarification:
                clarify_tests += 1
                if not last_resp.requires_clarification:
                    passed = False
                    failures.append("Expected clarification, but none requested.")
                else:
                    clarify_passed += 1

            # 3. Expected Policy Check
            if tc.expected_policy_id:
                policy_found = False
                if any(p.section_id == tc.expected_policy_id for p in last_resp.matched_policies):
                    policy_found = True
                for claim in last_resp.claims:
                    if any(cit.source_id == tc.expected_policy_id for cit in claim.citations):
                        policy_found = True
                if not policy_found:
                    passed = False
                    failures.append(f"Expected policy section {tc.expected_policy_id} not cited.")

            # 4. Expected Product SKUs check
            if tc.expected_product_skus:
                ret_skus = [p.sku for p in last_resp.recommended_products]
                for exp_sku in tc.expected_product_skus:
                    if exp_sku not in ret_skus:
                        passed = False
                        failures.append(f"Expected SKU {exp_sku} missing from recommendations: {ret_skus}")

            # 5. Citation verification & groundedness
            total_citations = sum(len(c.citations) for c in last_resp.claims)
            if total_citations < tc.min_citations_required:
                passed = False
                failures.append(f"Requires >= {tc.min_citations_required} citations, got {total_citations}")

            # Count claim groundedness
            tc_total_claims = len(last_resp.claims)
            tc_grounded_claims = 0
            for c in last_resp.claims:
                if c.claim_type == ClaimType.VERIFIED_FACT:
                    if len(c.citations) > 0:
                        tc_grounded_claims += 1
                elif c.claim_type == ClaimType.REFUSAL and tc.expected_policy_id:
                    if len(c.citations) > 0:
                        tc_grounded_claims += 1
                else:
                    tc_grounded_claims += 1

            total_claims_all += tc_total_claims
            grounded_claims_all += tc_grounded_claims

            # 6. Multi-turn constraint retention
            if tc.category == EvaluationCategory.MULTI_TURN_CONSTRAINTS:
                multi_turn_tests += 1
                if tc.expected_constraints:
                    active = last_resp.applied_constraints or {}
                    for k, v in tc.expected_constraints.items():
                        if active.get(k) != v:
                            passed = False
                            failures.append(f"Constraint {k}={v} not preserved (actual: {active.get(k)})")
                if passed:
                    multi_turn_passed += 1

            results.append(TestResult(
                test_id=tc.id,
                category=tc.category.value,
                description=tc.description,
                passed=passed,
                latency_ms=t_elapsed_ms,
                total_citations=total_citations,
                grounded_claims=tc_grounded_claims,
                total_claims=tc_total_claims,
                failure_reasons=failures,
            ))

        total_cnt = len(results)
        passed_cnt = sum(1 for r in results if r.passed)
        failed_cnt = total_cnt - passed_cnt
        pass_rate = passed_cnt / total_cnt if total_cnt else 0.0

        groundedness_score = grounded_claims_all / total_claims_all if total_claims_all else 1.0
        refusal_acc = refusal_passed / refusal_tests if refusal_tests else 1.0
        clarify_prec = clarify_passed / clarify_tests if clarify_tests else 1.0
        mt_retention = multi_turn_passed / multi_turn_tests if multi_turn_tests else 1.0

        lat_avg = statistics.mean(latencies) if latencies else 0.0
        lat_min = min(latencies) if latencies else 0.0
        lat_max = max(latencies) if latencies else 0.0
        lat_p95 = statistics.quantiles(latencies, n=20)[18] if len(latencies) >= 20 else lat_max

        return EvaluationSummary(
            total_tests=total_cnt,
            passed_tests=passed_cnt,
            failed_tests=failed_cnt,
            pass_rate=pass_rate,
            groundedness_score=groundedness_score,
            refusal_accuracy=refusal_acc,
            clarification_precision=clarify_prec,
            multi_turn_retention_rate=mt_retention,
            latency_avg_ms=lat_avg,
            latency_p95_ms=lat_p95,
            latency_min_ms=lat_min,
            latency_max_ms=lat_max,
            results=results,
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="VitalForge Benchmark Evaluation Runner")
    parser.add_argument("--json", action="store_true", help="Print summary as JSON")
    parser.add_argument("--report", type=str, help="Save markdown report to file path")
    parser.add_argument("--json-file", type=str, help="Save JSON summary to file path")
    parser.add_argument("--catalog", type=str, help="Path to custom/official catalog JSON")
    parser.add_argument("--policies", type=str, help="Path to custom/official policies JSON")
    args = parser.parse_args()

    engine = VitalForgeEngine(catalog_path=args.catalog, policy_path=args.policies) if (args.catalog or args.policies) else None
    runner = BenchmarkRunner(engine=engine)
    summary = runner.run_all()

    if args.report:
        report_path = Path(args.report)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(summary.to_markdown(), encoding="utf-8")
        print(f"Report written to: {report_path}")

    if args.json_file:
        jf_path = Path(args.json_file)
        jf_path.parent.mkdir(parents=True, exist_ok=True)
        jf_path.write_text(json.dumps(asdict(summary), indent=2), encoding="utf-8")
        print(f"JSON written to: {jf_path}")

    if args.json:
        print(json.dumps(asdict(summary), indent=2))
    elif not args.json_file and not args.report:
        print(summary.to_markdown())


if __name__ == "__main__":
    main()
