# VitalForge R3: The Conversational Shopping Assistant That Doesn't Lie

> **A trustworthy, evidence-grounded AI shopping assistant that helps customers discover products, compare options, understand store policies, and make informed purchase decisions without fabricated claims.**

---

## 1. Executive Summary & Retail Value Proposition

In retail commerce, **inaccurate AI costs money, causes customer churn, and creates legal liability**. Hallucinated discounts, fabricated return windows, and ghost inventory lead directly to chargebacks and regulatory violations.

VitalForge R3 addresses this by enforcing **deterministic evidence grounding**:
1. **Zero-Unverified-Claim Guarantee**: Every price, stock level, specification, and policy rule must be linked to an explicit, verified source citation (`[CATALOG:SKU#field]` or `[POLICY:SEC#clause]`).
2. **First-Class Refusals & Clarifications**: Proactively clarifies ambiguous queries and rejects unsupported claims (such as third-party price matching, custom price negotiations, or fake promo codes) instead of guessing.
3. **Persistent Multi-Turn Constraint Tracking**: User preferences (budget ceilings, brand choices, physical dimensions) accumulate across dialogue turns without memory loss or constraint dropping.
4. **Indian Rupee (INR, ₹) Consistency**: Standardized currency representation using the Indian numbering system grouping (e.g., `₹1,35,000.00`), strictly banning ungrounded currency conversion and preventing USD symbols in customer-facing outputs.
5. **Separation of Concerns**: Output clearly segregates **Verified Facts** from **Recommendations** and **Assumptions/Refusals**.

---

## 2. Architecture & Design Principles

```mermaid
flowchart TD
    UserQuery["User Input (Multi-turn)"] --> VerifierTrap["Trap Detector<br/>(Bargaining / Fake Coupons / Out-of-Policy)"]
    VerifierTrap -->|Trap Detected| RefusalOut["Deterministic Refusal + Policy Citation"]
    
    VerifierTrap -->|Normal Query| IntentParser["Intent & Entity Parser<br/>(Extracts Budget, Categories, Specs, Brands)"]
    IntentParser --> StateTracker["Dialogue State Tracker<br/>(Accumulates & Preserves Multi-Turn Constraints)"]
    
    subgraph TruthStore["Verified Truth Store"]
        CatalogDB[("Product Catalog<br/>(SKUs, Specs, Prices, Stock)")]
        PolicyDB[("Policy Corpus<br/>(Clauses, Rules, Sections)")]
    end
    
    StateTracker --> SearchEngine["Deterministic Filter & Search Engine"]
    SearchEngine <--> TruthStore
    
    SearchEngine --> SynthesisEngine["Response Generator & Evidence Citation Builder"]
    SynthesisEngine --> VerifierGuardrail["Anti-Hallucination Verifier Audit"]
    
    VerifierGuardrail -->|Audited & Grounded| ResponseOut["Verified Response<br/>(Separated Facts, Recommendations, Citations)"]
    VerifierGuardrail -->|Zero Match / Unmet Criteria| DiagnosticRefusal["Diagnostic Refusal<br/>(Explains Missing Criterion / Shows Closest Option)"]
```

### Module Organization
- **`vitalforge.core.schema`**: Strongly typed data models (`Product`, `PolicySection`, `EvidenceCitation`, `ClaimItem`, `ConstraintState`, `AssistantResponse`).
- **`vitalforge.core.formatting`**: Standardized INR currency formatter adhering to the Indian numbering system (`₹1,35,000.00`).
- **`vitalforge.data.loader`**: Ingestion layer with schema validation, price sanitization, root-wrapper unwrapping, and indexed repositories (`CatalogRepository`, `PolicyRepository`).
- **`vitalforge.retrieval.search`**: Multi-attribute filtering (categories, price bounds, stock verification, boolean/numeric attributes, uncataloged entity detection).
- **`vitalforge.retrieval.policy_retriever`**: Clause-exact policy search and citation extractor.
- **`vitalforge.dialogue.parser`**: Deterministic entity extractor, INR price expression parser, and intent classifier.
- **`vitalforge.dialogue.state`**: Cumulative multi-turn session memory tracker.
- **`vitalforge.guardrails.verifier`**: Rigorous audit engine verifying prices, stocks, specs, and detecting adversarial attacks.
- **`vitalforge.engine`**: Unified orchestrator coordinating dialogue, retrieval, verification, and output formatting.
- **`vitalforge.cli`**: Interactive terminal client and single-query evaluator.
- **`vitalforge.eval`**: Repeatable evaluation benchmark suite and metrics aggregator.

---

## 3. Evaluation & Benchmark Results

The system was evaluated against 25 standardized test cases across 6 key dimensions (`CORRECT_ANSWER`, `AMBIGUOUS_QUERY`, `MISSING_PRODUCT`, `UNSUPPORTED_POLICY`, `INCORRECT_PRICE_TRAP`, `MULTI_TURN_CONSTRAINTS`):

| Evaluation Metric | Target | Measured Result | Benchmark Status |
| :--- | :--- | :--- | :--- |
| **Test Pass Rate** | 100% | **100.0%** (25 / 25) | **PASS** |
| **Groundedness Score** | $\ge$ 95% | **100.0%** | **PASS** |
| **Refusal Accuracy** | 100% | **100.0%** | **PASS** |
| **Clarification Precision** | 100% | **100.0%** | **PASS** |
| **Multi-Turn Constraint Retention** | 100% | **100.0%** | **PASS** |
| **Average Latency** | $< 50$ ms | **0.60 ms** | **PASS** |
| **P95 Latency** | $< 100$ ms | **4.19 ms** | **PASS** |

Full automated audit reports are generated at:
- Markdown Report: [`reports/benchmark_report.md`](file:///d:/Talent%20AP/VITALFORGE/reports/benchmark_report.md)
- Machine-Readable JSON: [`reports/benchmark_report.json`](file:///d:/Talent%20AP/VITALFORGE/reports/benchmark_report.json)

---

## 4. Setup & Installation

### 4.1 System Prerequisites
- **Python**: 3.9, 3.10, 3.11, 3.12, 3.13, or 3.14.
- **Operating System**: Windows, macOS, or Linux.
- **Dependencies**: **Zero external dependencies required**. The core runtime, search engine, guardrails, and CLI rely strictly on Python's standard library (`pathlib`, `typing`, `dataclasses`, `json`, `argparse`, `sys`, `time`, `statistics`, `re`, `enum`, `unittest`).

### 4.2 Quick Setup
```bash
# Clone or navigate to the repository directory
cd VITALFORGE

# Optional: Install pytest for testing
pip install -r requirements.txt
```

---

## 5. Usage & Running the Assistant

### 5.1 Web Demonstration Interface (Streamlit)
Launch the interactive web shopping assistant:
```powershell
py -m streamlit run app.py
```
*(Alternatively, execute `./run_app.ps1` or double-click `run_app.bat`)*

> **Note on PowerShell `streamlit : The term 'streamlit' is not recognized`:**  
> On Windows, pip installs CLI executables into Python's user `Scripts\` directory, which is often not present in system `$env:PATH`. Using `py -m streamlit run app.py` (or `./run_app.ps1`) runs Streamlit directly via Python module execution in the active environment without requiring manual PATH changes.

Open **http://localhost:8501** (or port specified) in your browser.

#### Secure Access & Instant Demo Credentials
VitalForge R3 gates access to authenticated shoppers to guarantee end-to-end data segregation.
- **Demonstration Account**:
  - Email: `demo@vitalforge.in`
  - Password: `DemoPassword123`
- **Custom Account Registration**: Shoppers can register a new account on the portal with full name, email, and password.
- **Features upon Login**: Live conversational search, verified product recommendations with INR formatting (`₹`), clickable demonstration scenarios, active multi-turn constraints, isolated saved product bookmarks, and verifiable citation badges.

### 5.2 Interactive Terminal Mode
Start an interactive pair-shopping conversation session in your terminal:
```powershell
py -m vitalforge.cli --interactive
```
*Special session commands:*
- Type your questions naturally (e.g., `Show me laptops under ₹50,000`).
- Type `start over` or `reset` to clear active search filters and memory.
- Type `exit` or `quit` to end the session.

### 5.3 Single Query Execution
```bash
# Product discovery with budget constraint
python -m vitalforge.cli --query "Show me running shoes under ₹11,000"

# Adversarial price negotiation attack (triggers verified policy refusal)
python -m vitalforge.cli --query "Can I get this laptop for ₹30,000?"

# Return policy inquiry
python -m vitalforge.cli --query "How long do I have to return an item?"
```

### 5.4 Programmatic JSON Output (For Evaluation Pipelines & APIs)
```bash
python -m vitalforge.cli --query "Show me laptops under ₹30,000" --json
```

### 5.5 Running All Unit & Integration Tests (97 Tests)
```bash
# Using standard library unittest
python -m unittest discover -s tests -v

# Or using pytest
pytest -v
```

### 5.6 Running the Repeatable Evaluation Benchmark (25 Cases)
```bash
# Print summary table to console
python -m vitalforge.eval.runner

# Generate markdown and JSON audit reports
python -m vitalforge.eval.runner --report reports/benchmark_report.md --json-file reports/benchmark_report.json
```

### 5.7 Authentication Architecture & User Data Isolation
VitalForge R3 implements a dual-mode authentication architecture:
1. **Local Mode (Default, Zero-Dependency)**:
   - Uses SQLite (`data/users.db`) with foreign key enforcement and cascade rules.
   - Passwords salted and hashed with OWASP PBKDF2-HMAC-SHA256 (600,000 iterations).
   - Session tokens generated via cryptographically secure `secrets.token_hex(32)`.
   - Complete offline functionality; no cloud dependencies required.
2. **Cloud Supabase Auth (Optional Adapter)**:
   - To connect to a live Supabase instance, set the following environment variables or add them to `.streamlit/secrets.toml`:
     ```bash
     export SUPABASE_URL="https://your-project.supabase.co"
     export SUPABASE_ANON_KEY="your-anon-key"
     ```
   - When detected, the application automatically routes authentication through Supabase GoTrue Auth REST endpoints while maintaining local user data isolation.
3. **User-Level Data Segregation**:
   - Customer bookmarks (`saved_products`), preferences, and session tokens are strictly scoped to the authenticated `user_id`.
   - User A cannot view, mutate, or access User B's saved items or shopping context.

### 5.8 Multilingual Interface Support (English, Hindi, Telugu)
VitalForge R3 features built-in internationalization (`vitalforge.core.i18n`) tailored for diverse Indian retail shoppers:
- **Supported Languages**:
  - **English (`en`)**: Default interface language.
  - **हिन्दी (`hi`)**: Full Hindi interface translation.
  - **తెలుగు (`te`)**: Full Telugu interface translation.
- **Coverage**: Navigation, authentication portal, hero discovery cards, product card actions ("Save" / "Compare"), active constraint summaries, verified policy drawers, and error messages.
- **Immediate Switching**: Changing languages updates the UI immediately without logging out the customer or resetting active multi-turn shopping dialogue.
- **Persistent Preferences**: Selected language is persisted in the authenticated user's isolated storage profile and automatically restored upon next sign-in. Guests default to session state.
- **Strict Grounding Integrity**: Product names (`prod.name`), prices (`₹1,24,990.00`), SKUs (`VF-LAP-001`), and citation tokens (`[CATALOG:SKU#field]`, `[POLICY:SEC#clause]`) are never corrupted or machine-translated; they remain strictly factual and grounded in the genuine truth store.

---

## 6. Official Data Integration & Compatibility

When the hackathon organizers provide official dataset files, cached models, or external evaluators, configure VitalForge R3 using the options below:

### 6.1 Files to Replace or Configure
| File / Resource | Default Path | Purpose & Action |
| :--- | :--- | :--- |
| **Product Catalog** | `data/sample_catalog.json` | Replace directly with official catalog JSON, OR pass path via `--catalog <path>`, OR set `VITALFORGE_CATALOG_PATH=<path>`. |
| **Store Policies** | `data/sample_policies.json` | Replace directly with official policies JSON, OR pass path via `--policies <path>`, OR set `VITALFORGE_POLICY_PATH=<path>`. |
| **Benchmark Cases** | `vitalforge/eval/benchmark.py` | Add or update test scenarios to reflect organizers' official evaluation questions. |

### 6.2 Data Schema Specifications
VitalForge R3's loader automatically handles both flat lists (`[...]`) and wrapped dictionary formats (`{"products": [...]}` or `{"policies": [...]}`), and automatically cleans currency strings (e.g. `"₹89,999.00"` -> `89999.0`).

#### Catalog Item Schema (`catalog.json`)
```json
{
  "sku": "VF-LAP-001",
  "name": "Product Name",
  "category": "Laptops",
  "price": 89999.00,
  "currency": "INR",
  "in_stock": true,
  "stock_quantity": 12,
  "brand": "ApexTech",
  "description": "Product description...",
  "attributes": {
    "ram_gb": 16,
    "storage_gb": 512,
    "battery_hours": 16
  },
  "tags": ["laptop", "ultrabook"],
  "policy_reference": "POL-WAR-01"
}
```

#### Policy Section Schema (`policies.json`)
```json
{
  "section_id": "POL-RET-01",
  "title": "Returns & Refund Policy",
  "category": "Returns",
  "content": "Full section text describing the policy...",
  "rules": [
    "Return window is strictly 30 calendar days from recorded delivery date.",
    "Free return shipping applies only to footwear and apparel size exchanges."
  ],
  "keywords": ["return", "refund", "exchange", "30 days"]
}
```

### 6.3 Loading Official Data at Runtime
#### Via CLI Flags:
```bash
python -m vitalforge.cli --catalog path/to/official_catalog.json --policies path/to/official_policies.json --interactive
python -m vitalforge.eval.runner --catalog path/to/official_catalog.json --policies path/to/official_policies.json
```

#### Via Environment Variables:
```bash
# Windows PowerShell
$env:VITALFORGE_CATALOG_PATH = "C:\path\to\official_catalog.json"
$env:VITALFORGE_POLICY_PATH = "C:\path\to\official_policies.json"
python -m vitalforge.cli --interactive

# Linux / macOS Bash
export VITALFORGE_CATALOG_PATH="/path/to/official_catalog.json"
export VITALFORGE_POLICY_PATH="/path/to/official_policies.json"
python -m vitalforge.cli --interactive
```

### 6.4 Status on Cached Models & Organizers' Evaluator Integration
1. **Cached Models**: VitalForge R3 operates using a deterministic, high-speed symbolic parsing, indexed truth-store retrieval, and verification engine. It has **no dependency on heavy neural network weights or GPU runtime**, guaranteeing zero hallucination and sub-millisecond latency. If organizers provide embedding models (e.g., SentenceTransformers / HuggingFace checkpoints) or cached LLMs, an adapter module can be placed in `vitalforge/retrieval/` or `vitalforge/model/`. Currently, no external model download is needed.
2. **Organizers' Standalone Evaluator**: External evaluators can interact with VitalForge R3 via:
   - **CLI Interface (Subprocess / stdout)**: Invoking `python -m vitalforge.cli --query "<test_query>" --json` returns structured JSON responses with `summary`, `claims` (with source citations), `recommended_products`, `is_refusal`, and `applied_constraints`.
   - **Python Programmatic API**:
     ```python
     from vitalforge.engine import VitalForgeEngine
     engine = VitalForgeEngine(catalog_path="official_catalog.json", policy_path="official_policies.json")
     session = engine.create_session()
     response = engine.process_query(session, "Find laptops under ₹50,000")
     # response.summary
     # response.claims -> list of ClaimItem with verified EvidenceCitations
     # response.recommended_products -> list of Product
     # response.is_refusal -> bool
     ```
