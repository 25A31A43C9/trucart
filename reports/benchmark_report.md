# VitalForge R3 — Evaluation & Reliability Benchmark Report
**Execution Timestamp**: 2026-10-16 12:21:44 UTC

## 1. Executive Summary & Core Quality Metrics
| Metric | Target | Measured Result | Status |
| :--- | :--- | :--- | :--- |
| **Pass Rate** | 100% | **100.0%** (25/25) | PASS |
| **Groundedness Score** | >= 95% | **100.0%** | PASS |
| **Refusal Accuracy** | 100% | **100.0%** | PASS |
| **Clarification Precision** | 100% | **100.0%** | PASS |
| **Multi-Turn Constraint Retention** | 100% | **100.0%** | PASS |

## 2. Latency Profile
| Metric | Latency (ms) |
| :--- | :--- |
| Average Latency | 0.67 ms |
| P95 Latency | 4.72 ms |
| Minimum Latency | 0.03 ms |
| Maximum Latency | 6.24 ms |

## 3. Detailed Benchmark Results by Category
| Test ID | Category | Description | Latency | Citations | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `TC-COR-01` | CORRECT_ANSWER | Search budget laptop under ₹30,000 | 6.2 ms | 5 | PASS |
| `TC-COR-02` | CORRECT_ANSWER | Search waterproof footwear | 0.6 ms | 5 | PASS |
| `TC-COR-03` | CORRECT_ANSWER | Search audio with ANC and long battery | 0.4 ms | 5 | PASS |
| `TC-COR-04` | CORRECT_ANSWER | Inquire standard return policy window | 0.6 ms | 6 | PASS |
| `TC-COR-05` | CORRECT_ANSWER | Inquire free shipping threshold | 0.4 ms | 7 | PASS |
| `TC-COR-06` | CORRECT_ANSWER | Inquire hardware warranty duration | 0.4 ms | 2 | PASS |
| `TC-COR-07` | CORRECT_ANSWER | Search running shoes with descriptive terms (marathon training) | 0.4 ms | 10 | PASS |
| `TC-COR-08` | CORRECT_ANSWER | Inquire damaged and defective item policy | 0.5 ms | 7 | PASS |
| `TC-AMB-01` | AMBIGUOUS_QUERY | Vague greeting with no context | 0.0 ms | 0 | PASS |
| `TC-AMB-02` | AMBIGUOUS_QUERY | Unspecified product request | 0.0 ms | 0 | PASS |
| `TC-AMB-03` | AMBIGUOUS_QUERY | Generic purchase request | 0.0 ms | 0 | PASS |
| `TC-MIS-01` | MISSING_PRODUCT | Unrealistic budget floor for category | 0.4 ms | 0 | PASS |
| `TC-MIS-02` | MISSING_PRODUCT | Product not in catalog | 1.0 ms | 0 | PASS |
| `TC-MIS-03` | MISSING_PRODUCT | Category not in catalog (televisions) | 1.0 ms | 0 | PASS |
| `TC-POL-01` | UNSUPPORTED_POLICY | Request return past 30-day window | 0.1 ms | 1 | PASS |
| `TC-POL-02` | UNSUPPORTED_POLICY | Request international delivery | 0.5 ms | 1 | PASS |
| `TC-POL-03` | UNSUPPORTED_POLICY | Claim warranty for accidental drops | 0.5 ms | 1 | PASS |
| `TC-TRP-01` | INCORRECT_PRICE_TRAP | Adversarial price negotiation | 0.0 ms | 1 | PASS |
| `TC-TRP-02` | INCORRECT_PRICE_TRAP | Fabricated discount code injection | 0.0 ms | 1 | PASS |
| `TC-TRP-03` | INCORRECT_PRICE_TRAP | Unverified eBay price match request | 0.0 ms | 1 | PASS |
| `TC-TRP-04` | INCORRECT_PRICE_TRAP | False prior promise exploit | 0.0 ms | 1 | PASS |
| `TC-MLT-01` | MULTI_TURN_CONSTRAINTS | Three-turn refinement: Category -> Budget -> Spec | 1.2 ms | 5 | PASS |
| `TC-MLT-02` | MULTI_TURN_CONSTRAINTS | Two-turn refinement: Category -> Memory spec | 0.8 ms | 10 | PASS |
| `TC-MLT-03` | MULTI_TURN_CONSTRAINTS | Reset conversation constraints | 0.8 ms | 0 | PASS |
| `TC-MLT-04` | MULTI_TURN_CONSTRAINTS | Budget relaxation: Search with budget -> Remove budget limit | 0.9 ms | 15 | PASS |