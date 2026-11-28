# OpportunityOps Architecture Documentation
## Autonomous AI Opportunity Discovery & Application Agent

OpportunityOps is an autonomous AI agent system purpose-built for students and researchers to discover academic opportunities (scholarships, research fellowships, internships, hackathons, conferences, grants), evaluate eligibility with transparent explainability, draft personalized application materials without hallucination, and safely interact with application portals under strict human-in-the-loop controls.

---

## 1. System Architecture Overview

```mermaid
flowchart TD
    subgraph Frontend["Next.js App Router (TypeScript, Tailwind, shadcn)"]
        UI_Landing["Landing Page"]
        UI_Dash["Dashboard & Discovery"]
        UI_Match["Explainable Matching"]
        UI_Work["Application Workspace"]
        UI_Appr["Approval Center"]
        UI_Track["Application Tracker"]
        UI_Agent["Live Monitoring & Kill Switch"]
    end

    subgraph Backend["FastAPI Core (Python 3.11+, Pydantic v2, SQLAlchemy 2)"]
        API_Auth["Auth & JWT"]
        API_Profile["Student Profile"]
        API_Opp["Discovery & Ingestion"]
        API_Match["Eligibility & Matching Engine"]
        API_App["Application Drafter"]
        API_Appr["Approval Management"]
        API_Agent["Agent Orchestrator (SSE/WS)"]
        API_Audit["Audit & Security Logging"]
    end

    subgraph AgentCore["LangGraph Autonomous Agent Workflow"]
        N_Trig["1. Trigger"] --> N_Disc["2. Discover"]
        N_Disc --> N_Extr["3. Extract"]
        N_Extr --> N_Val["4. Validate"]
        N_Val --> N_Dedup["5. Deduplicate"]
        N_Dedup --> N_Elig["6. Eligibility Eval"]
        N_Elig --> N_Match["7. Semantic Match & Rank"]
        N_Match --> N_Prep["8. Application Prep"]
        N_Prep --> N_Appr["9. Human Approval Interrupt"]
        N_Appr --> N_Browser["10. Browser Execution (Playwright)"]
        N_Browser --> N_Verify["11. Verify Result"]
        N_Verify --> N_Track["12. Track Application"]
    end

    subgraph Security["Security & Safety System"]
        Sec_Prompt["Prompt Injection Guard"]
        Sec_SSRF["Domain Allowlist & SSRF Filter"]
        Sec_Perm["Permission Policy (READ, PREPARE, EXECUTE)"]
        Sec_Kill["Emergency Persistent Kill Switch"]
    end

    subgraph Connectors["Source Connectors"]
        C_RSS["RSS/Atom Feeds"]
        C_API["Academic APIs"]
        C_Portal["Web Scraper (BS4+HTTPX)"]
        C_Manual["Verified Manual URL Import"]
    end

    subgraph BrowserEngine["Browser Automation Engine"]
        PW["Playwright Headless Browser"]
        PW_Context["Restricted Sandbox Context"]
        PW_Screenshots["Verification Screenshots"]
    end

    UI_Landing --> API_Auth
    UI_Dash --> API_Opp
    UI_Match --> API_Match
    UI_Work --> API_App
    UI_Appr --> API_Appr
    UI_Track --> API_Opp
    UI_Agent --> API_Agent

    API_Opp --> Connectors
    API_Agent --> AgentCore
    AgentCore --> Security
    AgentCore --> BrowserEngine
```

---

## 2. Core Modules and Responsibilities

### A. Data Layer (`backend/app/models/` and `schemas/`)
- Strict Pydantic v2 validation ensuring no unknown or fabricated values.
- Comprehensive relational model: Users, StudentProfiles, Opportunities, OpportunitySources, MatchEvaluations, Applications, ApplicationDocuments, ApprovalRequests, AgentExecutions, AuditLogs.
- Provenance and evidence tracking on all extracted claims (e.g. quotes from source, verification timestamps).

### B. Connectors (`backend/app/connectors/`)
- Standardized `BaseConnector` interface with `fetch`, `parse`, `normalize`, `validate`, `deduplicate`, and `record_provenance`.
- RSS/Atom parser for research opportunity feeds.
- HTTPX + BeautifulSoup scraper for university portals and scholarship repositories.
- Manual URL importer with strict SSRF filtering and domain verification.

### C. Matching & Eligibility Engine (`backend/app/agent/nodes/eligibility.py`)
- Two-tier evaluation:
  1. **Deterministic Rules**: Mandatory binary checks (GPA, degree level, nationality, location, deadline validity). An ineligible flag here can NEVER be overridden by high semantic similarity.
  2. **AI Semantic Matching**: Evaluates research interest alignment, skill coverage, and qualitative fit.
- Four explicit states: `Eligible`, `Ineligible`, `Uncertain`, `Needs manual verification`.
- Transparent explanation breakdown: Matched criteria, missing requirements, confidence score.

### D. Application Workspace (`backend/app/api/applications.py`)
- Anti-Hallucination Policy: Uses only verified profile facts. Flags missing achievements or qualifications instead of fabricating them.
- Generates cover letters, motivation statements, research proposals, and tailored resume bullet points.
- Stores immutable version history for drafts.

### E. Human-in-the-Loop Approval Center (`backend/app/agent/nodes/approval.py`)
- LangGraph persistent state checkpoint with interrupt mechanism.
- Actions requiring approval: external form field population, final submission, document uploads.
- Non-reusable, time-bound approvals bound strictly to an exact execution ID.

### F. Browser Automation (`backend/app/browser/`)
- Isolated Playwright context.
- Form inspection: detects inputs, selects, textareas, and matches with student profile fields.
- Screenshot evidence saved at each step.
- Halts before final form submission unless explicitly approved.

### G. Security & Safety (`backend/app/security/`)
- Defense-in-depth:
  - 3-tier permissions: `READ` (open discovery), `PREPARE` (drafting locally), `EXECUTE` (external browser actions).
  - Prompt injection defense: treats all external content as untrusted data, quotes/sanitizes before LLM context injection.
  - SSRF protection: resolves hostnames, blocks RFC 1918 private ranges, AWS metadata endpoints (169.254.169.254), and loopbacks.
  - Emergency Kill Switch: immediately halts ongoing agent loops and cancels tool calls.
