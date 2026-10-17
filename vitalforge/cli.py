"""
VitalForge R3 Command Line Interface.
Provides interactive and batch evaluation modes with auditable citations.
"""

from __future__ import annotations
import argparse
import json
import sys
from typing import Optional
from vitalforge.engine import VitalForgeEngine
from vitalforge.core.schema import AssistantResponse, ClaimType


def format_response_terminal(response: AssistantResponse) -> str:
    """Format response for readable, auditable terminal display."""
    lines: List[str] = []
    lines.append("=" * 70)

    if response.is_refusal:
        lines.append("STATUS: [REFUSAL / POLICY BOUNDARY]")
    elif response.requires_clarification:
        lines.append("STATUS: [CLARIFICATION REQUIRED]")
    else:
        lines.append("STATUS: [VERIFIED RESPONSE]")

    lines.append(f"SUMMARY: {response.summary}")
    lines.append("-" * 70)

    # Output Claims Separated by Type
    facts = [c for c in response.claims if c.claim_type == ClaimType.VERIFIED_FACT]
    recs = [c for c in response.claims if c.claim_type == ClaimType.RECOMMENDATION]
    refusals = [c for c in response.claims if c.claim_type == ClaimType.REFUSAL]
    clarifications = [c for c in response.claims if c.claim_type == ClaimType.CLARIFICATION]

    if facts:
        lines.append("\n[VERIFIED FACTS & SOURCE CITATIONS]:")
        for f in facts:
            lines.append(f"  * {f.text}")
            for cit in f.citations:
                lines.append(f"      Source: {cit.to_citation_str()}")

    if recs:
        lines.append("\n[RECOMMENDATIONS & REASONING]:")
        for r in recs:
            lines.append(f"  * {r.text}")

    if refusals:
        lines.append("\n[POLICY ENFORCEMENT & REFUSAL REASON]:")
        for ref in refusals:
            lines.append(f"  * {ref.text}")
            for cit in ref.citations:
                lines.append(f"      Rule: {cit.to_citation_str()}")

    if clarifications:
        lines.append("\n[CLARIFICATION REQUEST]:")
        for cl in clarifications:
            lines.append(f"  * {cl.text}")

    if response.applied_constraints:
        lines.append("\n[ACTIVE CONSTRAINTS ACCUMULATED]:")
        lines.append(f"  {json.dumps(response.applied_constraints)}")

    lines.append("=" * 70)
    return "\n".join(lines)


def run_interactive(engine: VitalForgeEngine) -> None:
    session = engine.create_session()
    print("=" * 70)
    print("  VitalForge R3: The Conversational Shopping Assistant That Doesn't Lie")
    print("  Type your shopping questions or policy inquiries.")
    print("  Type 'start over' to reset filters. Type 'exit' or 'quit' to end.")
    print("=" * 70)

    while True:
        try:
            user_input = input("\nCustomer > ").strip()
            if not user_input:
                continue
            if user_input.lower() in ["exit", "quit", "q"]:
                print("Thank you for shopping with VitalForge. Goodbye!")
                break

            response = engine.process_query(session, user_input)
            print(format_response_terminal(response))
        except (KeyboardInterrupt, EOFError):
            print("\nSession terminated.")
            break


def main() -> None:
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

    parser = argparse.ArgumentParser(description="VitalForge R3 Trustworthy Shopping Assistant")
    parser.add_argument("--interactive", "-i", action="store_true", help="Start interactive CLI conversation")
    parser.add_argument("--query", "-q", type=str, help="Process single query and return response")
    parser.add_argument("--json", action="store_true", help="Output raw JSON response")
    parser.add_argument("--catalog", type=str, help="Path to custom catalog JSON")
    parser.add_argument("--policies", type=str, help="Path to custom policies JSON")

    args = parser.parse_args()

    engine = VitalForgeEngine(catalog_path=args.catalog, policy_path=args.policies)

    if args.query:
        session = engine.create_session()
        resp = engine.process_query(session, args.query)
        if args.json:
            print(json.dumps(resp.to_dict(), indent=2))
        else:
            print(format_response_terminal(resp))
    elif args.interactive:
        run_interactive(engine)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
