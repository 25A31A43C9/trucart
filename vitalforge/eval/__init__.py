"""Evaluation benchmark and metrics suite for VitalForge R3."""
from .benchmark import BenchmarkDataset, TestCase, EvaluationCategory

__all__ = [
    "BenchmarkDataset",
    "TestCase",
    "EvaluationCategory",
    "BenchmarkRunner",
    "EvaluationSummary",
]


def __getattr__(name: str):
    if name == "BenchmarkRunner":
        from .runner import BenchmarkRunner
        return BenchmarkRunner
    if name == "EvaluationSummary":
        from .runner import EvaluationSummary
        return EvaluationSummary
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
