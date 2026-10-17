"""Anti-hallucination verification and guardrail engines."""
from .verifier import EvidenceVerifier, VerificationResult, ViolationType

__all__ = ["EvidenceVerifier", "VerificationResult", "ViolationType"]
