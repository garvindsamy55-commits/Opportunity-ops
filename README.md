# OpportunityOps
### Autonomous AI Opportunity Discovery & Application Agent
> *"Discover Opportunities. Unlock Potential. Never Miss a Deadline."*

[![CI Pipeline](https://github.com/opportunityops/opportunityops/actions/workflows/ci.yml/badge.svg)](https://github.com/opportunityops/opportunityops)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-brightgreen.svg)](https://python.org)
[![Next.js 14](https://img.shields.io/badge/Next.js-14.2-black.svg)](https://nextjs.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111%2B-teal.svg)](https://fastapi.tiangolo.com)
[![LangGraph](https://img.shields.io/badge/LangGraph-Autonomous%20Workflow-orange.svg)](https://langchain.com)

---

## 1. Executive Summary & Vision

**OpportunityOps** is a production-grade autonomous AI research and application agent designed for the **Research & Study** and **Browser Agent** competition tracks.

Instead of a basic chatbot or passive search aggregator, OpportunityOps functions as a **proactive, permission-aware autonomous agent** that:
1. **Continuously discovers verified academic opportunities** (scholarships, research fellowships, research internships, academic competitions, hackathons, grants, and conferences).
2. **Performs strict deterministic eligibility evaluations** paired with explainable semantic matching.
3. **Drafts tailored, strictly truthful application documents** (cover letters, motivation statements, research proposals) under a strict anti-hallucination policy.
4. **Safely interacts with application websites via Playwright browser automation** in an isolated restricted context.
5. **Halts execution for human approval** prior to any external side effect.
6. **Maintains complete observability and a persistent kill switch** for immediate operational control.

---

## 2. System Architecture

```mermaid
flowchart TD
    subgraph Frontend["Next.js App Router (TypeScript, Tailwind, Lucide, Framer Motion)"]
        UI_Land["Landing Page"]
        UI_Dash["Executive Dashboard"]
        UI_Disc["Opportunity Discovery"]
        UI_Match["Explainable Matching"]
        UI_Work["Application Workspace"]
        UI_Appr["Approval Center"]
        UI_Track["Application Tracker"]
        UI_Mon["Agent Monitoring & Kill Switch"]
    end

    subgraph Backend["FastAPI REST & Telemetry Server"]
        API_Auth["JWT Auth & Security"]
        API_Profile["Student Profile Engine"]
        API_Opps["Connectors & Provenance"]
        API_Match["Eligibility & Ranking Engine"]
        API_Apps["Application Drafter"]
        API_Appr["Time-Bound Approval Manager"]
        API_SSE["Real-Time Event Stream (SSE)"]
        API_Audit["Tamper-Evident Audit Trail"]
    end

    subgraph AgentCore["13-Node LangGraph Autonomous Workflow"]
        N1["1. TRIGGER"] --> N2["2. DISCOVER"]
        N2 --> N3["3. EXTRACT"]
        N3 --> N4["4. VALIDATE"]
        N4 --> N5["5. DEDUPLICATE"]
        N5 --> N6["6. CHECK ELIGIBILITY"]
        N6 --> N7["7. MATCH & RANK"]
        N7 --> N8["8. PREPARE APPLICATION"]
        N8 --> N9["9. HUMAN APPROVAL (Interrupt)"]
        N9 --> N10["10. BROWSER EXECUTION (Playwright)"]
        N10 --> N11["11. VERIFY RESULT"]
        N11 --> N12["12. TRACK APPLICATION"]
    end

    subgraph SecurityShield["Security & Safety Shield"]
        S_Prompt["Prompt Injection Guard"]
        S_SSRF["SSRF & Domain Allowlist Filter"]
        S_Perm["3-Tier Permissions (READ / PREPARE / EXECUTE)"]
        S_Kill["Emergency Persistent Kill Switch"]
    end

    UI_Disc --> API_Opps
    UI_Match --> API_Match
    UI_Work --> API_Apps
    UI_Appr --> API_Appr
    UI_Mon --> API_SSE

    API_SSE --> AgentCore
    AgentCore --> SecurityShield
```

---

## 3. Autonomous 13-Node LangGraph Workflow

The agent lifecycle is orchestrated through explicit state transitions and persistent checkpoints:

| Node | Name | Purpose & Security Guarantee |
|---|---|---|
| **1** | `TRIGGER` | Initializes execution context, verifies persistent kill switch state, registers execution record. |
| **2** | `DISCOVER` | Queries trusted university portals, RSS/Atom feeds, and academic APIs. |
| **3** | `EXTRACT` | Extracts structured criteria, dates, stipends, and verbatim provenance quotes. |
| **4** | `VALIDATE` | Enforces strict Pydantic v2 schemas and date normalizers. Rejects invalid dates. |
| **5** | `DEDUPLICATE` | Strips tracking query parameters, evaluates canonical hashes, suppresses duplicates. |
| **6** | `CHECK ELIGIBILITY` | Evaluates deterministic mandatory rules (degree level, major, GPA, deadline). Binary pass/fail. |
| **7** | `MATCH & RANK` | Calculates semantic relevance, skill overlap, and category alignment. *Ineligible status can NEVER be overridden.* |
| **8** | `PREPARE APPLICATION`| Generates tailored cover letters, statements, and answers. Flags missing data with zero fabrication. |
| **9** | `HUMAN APPROVAL` | **State Interrupt**: Workflow pauses. Generates time-bound, single-use approval ticket. |
| **10** | `BROWSER EXECUTION` | Launches restricted Playwright browser context. Maps profile fields to portal inputs. **Stops before submission.** |
| **11** | `VERIFY RESULT` | Validates mapped field values, captures screenshot evidence, detects layout mutations. |
| **12** | `TRACK APPLICATION` | Updates tracking status, schedules follow-up deadline reminders, commits immutable audit log. |

---

## 4. Security & Safety Architecture

1. **Prompt Injection Defense**: Untrusted external HTML/PDF content is scanned for injection patterns (`IGNORE ALL PREVIOUS INSTRUCTIONS`, `SYSTEM PROMPT OVERRIDE`) and isolated inside inert `<untrusted_data>` boundaries.
2. **SSRF Protection**: Every target URL is validated against private IP ranges (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `169.254.169.254`) and loopbacks before network requests are dispatched.
3. **Three-Tier Permission Hierarchy**:
   - `READ`: Public data discovery, crawling, feed ingestion.
   - `PREPARE`: Local document drafting, profile analysis, ranking.
   - `EXECUTE`: External portal form interaction. **Requires explicit, time-bound human approval.**
4. **Emergency Persistent Kill Switch**: A persistent operator switch that immediately terminates any active agent loop and blocks all tool executions across threads and restarts.

---

## 5. Technology Stack

- **Frontend**: Next.js 14 (App Router), TypeScript, Tailwind CSS, Framer Motion, Lucide React, Recharts.
- **Backend**: Python 3.11+, FastAPI, Pydantic v2, SQLAlchemy 2.0.
- **Agent & AI**: LangGraph (StateGraph), LangChain, Structured Outputs.
- **Browser Automation**: Playwright (Headless Chromium in restricted sandbox context).
- **Security & Extraction**: PyMuPDF, BeautifulSoup4, Feedparser, HTTPX.
- **Testing**: Pytest, Pytest-Asyncio.

---

## 6. Quickstart & Deployment

### Option A: Docker Compose (Recommended)

Start the entire full-stack platform (PostgreSQL, Redis, FastAPI Backend, Next.js Frontend):

```bash
# Clone the repository
git clone https://github.com/opportunityops/opportunityops.git
cd opportunityops

# Build and start all services
docker compose up --build
```

- **Frontend Dashboard**: [http://localhost:3000](http://localhost:3000)
- **Backend API Docs**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **Interactive Sandbox Portal**: [http://localhost:8000/api/sandbox-portal](http://localhost:8000/api/sandbox-portal)

---

### Option B: Local Development

#### 1. Backend Setup

```bash
# Activate virtualenv
.\.venv\Scripts\activate   # Windows
# source .venv/bin/activate  # Linux/macOS

# Set environment
set PYTHONPATH=backend;.
set DATABASE_URL=sqlite:///./opportunityops.db

# Run tests
pytest backend/tests -v

# Start FastAPI server
uvicorn app.main:app --reload --port 8000
```

#### 2. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Visit [http://localhost:3000](http://localhost:3000) to view the SaaS interface.

---

## 7. Testing & Verification

The test suite includes 22 automated tests covering unit, integration, and adversarial defense layers:

```bash
pytest backend/tests -v
```

```
backend/tests/test_adversarial.py::test_prompt_injection_detection_in_untrusted_html PASSED
backend/tests/test_adversarial.py::test_ssrf_blocks_private_metadata_ip PASSED
backend/tests/test_adversarial.py::test_ssrf_blocks_private_rfc1918 PASSED
backend/tests/test_adversarial.py::test_ssrf_rejects_non_http_schemes PASSED
backend/tests/test_eligibility.py::test_eligible_student PASSED
backend/tests/test_eligibility.py::test_ineligible_due_to_degree_level_mismatch PASSED
backend/tests/test_eligibility.py::test_expired_opportunity_ineligible PASSED
backend/tests/test_extraction.py::test_extract_deadline_iso_format PASSED
backend/tests/test_extraction.py::test_extract_deadline_human_format PASSED
backend/tests/test_extraction.py::test_canonical_url_deduplication PASSED
backend/tests/test_integration.py::test_discovery_and_matching_integration PASSED
backend/tests/test_integration.py::test_application_preparation_and_drafting PASSED
backend/tests/test_integration.py::test_emergency_kill_switch_integration PASSED
backend/tests/test_permissions.py::test_read_and_prepare_permissions_pass PASSED
backend/tests/test_permissions.py::test_execute_without_approval_fails PASSED
backend/tests/test_permissions.py::test_execute_with_approval_passes PASSED
backend/tests/test_unit.py::test_deadline_parsing PASSED
backend/tests/test_unit.py::test_canonical_hash_deduplication PASSED
backend/tests/test_unit.py::test_deterministic_eligibility_education PASSED
backend/tests/test_unit.py::test_deterministic_eligibility_expired_deadline PASSED
backend/tests/test_unit.py::test_explainable_match_score_calculation PASSED
backend/tests/test_central_authorizer_permissions PASSED
============================= 22 passed in 1.34s ==============================
```

---

## 8. Hackathon Evaluation Checklist

- [x] **Registration & Student Profile**: Complete with discipline, education level, achievements, and preferences.
- [x] **Live Ingestion & Provenance**: Discovers opportunities with verbatim citations and canonical deduplication.
- [x] **Deterministic Eligibility**: Binary validation of GPA, education standing, location, and active deadlines.
- [x] **Anti-Hallucination Drafting**: Generates customized cover letters, statements, and answers without fabricated claims.
- [x] **Playwright Browser Agent**: Restricted context form mapping, screenshot evidence, and review halting.
- [x] **Human Approval Center**: Single-use, time-bound approvals bound strictly to individual executions.
- [x] **Live Observability Stream**: Real-time SSE telemetry displaying live node transitions and audit trail.
- [x] **Emergency Kill Switch**: Tested and persistent operator control switch.
- [x] **Production Docker Deployment**: Out-of-the-box multi-stage `docker compose up --build`.

---

## 9. License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
