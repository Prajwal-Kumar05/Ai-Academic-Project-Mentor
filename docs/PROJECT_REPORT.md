# Project Report: AI Academic Project Mentor (NEXTSTEP AI)

## 1. Abstract

Academic capstone and semester projects frequently underperform not due to lack of student technical potential, but because of vague problem scoping, unrealistic schedules, misaligned technology stacks, and limited faculty bandwidth for personalized weekly mentorship. **NEXTSTEP AI** addresses these gaps through an end-to-end agentic platform combining a **LangGraph multi-agent planning pipeline**, **project-aware conversational mentoring**, **evidence-grounded academic documentation**, and a **Faculty Monitoring Dashboard** with deterministic health indicators and auto-generated mentor summaries.

---

## 2. Problem Statement & Objectives

### Problem Statement
Students struggle to translate rough 2–3 line project ideas into structured engineering plans, assess technical/economic/operational feasibility, identify risks early, and produce accurate academic documentation. Meanwhile, faculty guides supervise multiple teams simultaneously and lack real-time visibility into milestone slippage, low student confidence, and recurring blockers.

### Objectives
1. Automate transformation of a brief student project idea into a complete, validated project blueprint (`Feasibility -> Scope -> Technology -> Planning -> Risk -> Quality`).
2. Provide ongoing conversational AI mentoring grounded in project blueprints, student skill profiles, and uploaded knowledge snippets.
3. Track weekly check-ins and task progress deterministically, proposing non-destructive plan adjustments requiring human approval.
4. Generate academic deliverables (`synopsis`, `methodology`, `progress_report`) without fabricated citations or unverified metrics.
5. Equip faculty mentors with a passive monitoring dashboard displaying project health indicators, drill-down dossiers, and auto-generated mentor follow-up summaries.

---

## 3. System Modules Implemented

| # | Module | Key Implementation |
|---|---|---|
| 1 | Student Profile & Skill Assessment | Onboarding UI (`StudentOnboardingPage`, `SkillAssessmentPage`, `CompletionPage`), `/api/students/*`, `ai_engine/skill_assessment.py` |
| 2 | Idea Submission & Feasibility Agent | 5-step project creation wizard (`Workspace.jsx`), `feasibility_agent.py` (technical, economic, operational ratings) |
| 3 | Scope & Technology Recommendation Agents | `scope_agent.py` (MVP, functional/NFRs, out-of-scope), `technology_agent.py` (layered stack + trade-off reasoning) |
| 4 | Milestone & Timeline Planning Agent | `planning_agent.py` (1–52 week phases & unique weekly milestones with due dates) |
| 5 | Risk Assessment & Mitigation Agent | `risk_agent.py` (likelihood/impact calibration, mitigations, contingency plans) |
| 6 | Conversational Mentor Interaction | `chat_service.py`, `checkin_service.py`, `progress_analyzer.py`, `plan_adjustment.py`, `retriever.py` |
| 7 | Documentation & Report Generation | `document_generator.py` (`synopsis`, `methodology`, `progress_report` with `[TODO]` evidence markers) |
| 8 | Faculty Monitoring Dashboard | `faculty_summaries.py`, `/api/faculty/*`, `FacultyDashboard.jsx` (health KPIs, filters, AI/deterministic summaries, passive inspection) |

---

## 4. Milestone-by-Milestone Summary

- **Milestone 1 (Weeks 1–2):** Studied agentic AI workflows; designed multi-agent roles and relational/JSON data models; implemented JWT/Argon2 auth, student onboarding, skill/interest capture, and project submission trigger.
- **Milestone 2 (Weeks 3–4):** Built Feasibility, Scope, Technology (with reasoning output), and Planning agents orchestrated via LangGraph; added deterministic quality checks and validated multi-domain sample ideas.
- **Milestone 3 (Weeks 5–6):** Implemented Risk Assessment agent, weekly check-in coaching, evidence-based progress analysis with non-destructive plan adjustment proposals, and on-demand academic document generation.
- **Milestone 4 (Weeks 7–8):**
  1. **Faculty Monitoring Dashboard:** Implemented backend `/api/faculty/*` APIs (`dashboard`, `summary`, `projects/{id}`, `projects/{id}/summary`), faculty account registration role, and `FacultyDashboard.jsx` with health KPIs (`On track`, `Needs attention`, `At risk`), search/department/status filters, portfolio & single-project mentor summaries, and passive drill-down inspection.
  2. **End-to-End Testing:** Added `tests/test_milestone4_e2e.py` and `backend/tests/test_milestone4_e2e_api.py` covering the full lifecycle across all 8 modules and authorization boundaries.
  3. **Prompt & Reliability Optimization:** Added trailing-comma JSON repair and schema-validation feedback retry in `ai_engine/agents/common.py`, upgraded domain-specific risk directives in `risk_agent.py`, added milestone completeness & quality scoring in `quality_checks.py`, and added deterministic fallback summaries in `faculty_summaries.py`.
  4. **Documentation & Final Demo:** Prepared technical documentation, project report, demonstration guide, and runnable `examples/final_demo.py`.

---

## 5. Verification & Test Results

All automated test suites and frontend checks were executed after Milestone 4 implementation:
- **AI Engine Unit & E2E Suite (`pytest -v tests`):** **84 passed** (covering input validation, JSON parsing/repair, schema repair retry, `LocalKnowledgeBase`, all 5 blueprint agents across 1–52 weeks, quality checks, progress metrics, Milestone 3 workflows, faculty health & portfolio summaries, and full-lifecycle E2E).
- **Backend API Unit & E2E Suite (`pytest -v` in `backend/`):** **37 passed** (covering registration/login/JWT, student isolation, dynamic 1–52 week blueprint persistence, milestone updates, mentor chat, check-ins, progress tracking, document generation, and full student-to-faculty monitoring E2E APIs).
- **Frontend Static Check & Production Build (`npm run lint && npm run build`):** **0 lint errors**, Vite production bundle built cleanly (`dist/`).

---

## 6. Key Engineering Safeguards & Limitations

- **Human-in-the-Loop Governance:** Plan adjustment proposals (`applied=False`) and weekly check-ins never mutate the student's approved baseline plan automatically.
- **Evidence Grounding:** Document generation and faculty summaries explicitly report `missing_information` / `limitations` and mark missing empirical metrics as `[TODO: information needed]` rather than fabricating experimental results or citations.
- **Graceful Degradation:** When a live Gemini API key is absent or rate-limited, blueprint generation and faculty monitoring summaries fall back deterministically without crashing user workflows.
- **Limitations:** `LocalKnowledgeBase` uses in-memory lexical BM25 matching rather than a persistent vector database; scanned image-only PDFs require OCR before ingestion; live LLM quality depends on user-supplied `GEMINI_API_KEY` quota.

---

## 7. Future Enhancements

- Integrate a persistent vector store (e.g., pgvector) for cross-session literature retrieval.
- Add mentor-approved one-click plan revision application and PDF/DOCX export endpoints for generated documents.
- Add institutional SSO / OAuth2 and automated weekly email/Slack digests for faculty advisors.
