# NEXTSTEP AI — Technical Documentation

## 1. System Overview

**NEXTSTEP AI** is an AI-guided academic project planning, progress tracking, documentation, and mentorship platform. It transforms a short student project idea into a structured, week-wise blueprint using a multi-agent LangGraph pipeline, supports ongoing conversational mentoring and weekly check-ins, generates evidence-grounded academic documents, and provides a Faculty Monitoring Dashboard for passive oversight across student teams.

### Core Technology Stack
- **Frontend:** React 19, Vite 8, Lucide React icons, custom CSS design tokens (`frontend/src/pages/Workspace.css`).
- **Backend:** FastAPI, SQLAlchemy 2.0 ORM, Alembic migrations, Pydantic v2, PyJWT, Argon2 password hashing (`argon2-cffi`), Uvicorn.
- **Database:** PostgreSQL / Supabase in production (`DATABASE_URL`), with automatic local SQLite (`sqlite:///mentor.db`) fallback for development.
- **AI Engine:** LangGraph (`langgraph`), Google GenAI SDK (`google-genai`), Pydantic strict schema validation, lexical BM25-style retrieval (`LocalKnowledgeBase` supporting `.txt`, `.md`, `.csv`, `.json`, `.py`, `.pdf`, `.docx`), and domain-aware heuristic fallbacks.

---

## 2. Repository Architecture

```text
AI-Academic-Project-Mentor-main/
├── ai_engine/
│   ├── llm_client.py               # Gemini client with bounded retries & key redaction
│   ├── schemas.py                  # Strict Pydantic v2 schemas for all blueprint agents
│   ├── service.py                  # Stable Python facade for backend integration
│   ├── skill_assessment.py         # Student skill-gap & learning sequence analysis
│   ├── agents/
│   │   ├── common.py               # JSON extraction, trailing-comma repair & schema repair retry
│   │   ├── feasibility_agent.py    # Technical, economic, and operational feasibility agent
│   │   ├── scope_agent.py          # Bounded scope, MVP, and non-functional requirements agent
│   │   ├── technology_agent.py     # Stack recommendation + architectural trade-off reasoning
│   │   ├── planning_agent.py       # Phase & week-by-week milestone planner (1–52 weeks)
│   │   ├── risk_agent.py           # Domain-grounded risk, mitigation & contingency agent
│   │   └── heuristic_fallback.py   # Offline / resilient domain-aware blueprint generator
│   ├── workflows/
│   │   ├── blueprint_graph.py      # LangGraph sequential state machine + quality gate
│   │   ├── plan_adjustment.py      # Non-destructive plan revision proposals
│   │   └── quality_checks.py       # Deterministic consistency checks & quality scoring
│   ├── mentor/
│   │   ├── chat_service.py         # Project-aware conversational mentor with history & RAG
│   │   ├── checkin_service.py      # Weekly check-in coach (confidence, blockers, priorities)
│   │   ├── progress_analyzer.py    # Deterministic metrics + AI schedule recommendations
│   │   └── faculty_summaries.py    # Project health indicators & portfolio/single mentor briefs
│   ├── knowledge/
│   │   └── retriever.py            # LocalKnowledgeBase chunking & BM25 lexical search
│   └── documents/
│       └── document_generator.py   # Evidence-grounded synopsis, methodology, progress report
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI entrypoint, CORS, lifespan init_db(), routers
│   │   ├── api/                    # auth, students, projects, faculty REST routers
│   │   ├── core/                   # Settings, Argon2/JWT security, auth dependencies
│   │   ├── database/               # SQLAlchemy engine & session management
│   │   ├── models/                 # User, StudentProfile/Skill/Interest, Project, ProjectBlueprint
│   │   ├── repositories/           # Data access layer
│   │   ├── schemas/                # Request/response Pydantic contracts
│   │   └── services/               # Business logic for auth, projects, and faculty monitoring
│   ├── migrations/                 # Alembic schema revisions
│   └── tests/                      # API unit & E2E tests
├── frontend/
│   └── src/
│       ├── context/OnboardingContext.jsx
│       ├── pages/                  # Auth, Onboarding, Workspace, FacultyDashboard
│       └── services/               # auth.js, api.js
├── examples/                       # CLI runners & final_demo.py
├── tests/                          # AI engine unit & E2E tests
└── docs/                           # Technical documentation, project report, demo guide
```

---

## 3. Multi-Agent Pipeline & Reliability Architecture

### 3.1 LangGraph Blueprint Orchestration (`ai_engine/workflows/blueprint_graph.py`)
A single student submission triggers a 6-node sequential `StateGraph`:
1. `feasibility` -> evaluates technical, economic, and operational feasibility plus complexity, resources, and domain challenges.
2. `scope` -> defines project objective, proposed solution, target users, concrete functional/non-functional requirements, MVP features, and out-of-scope boundaries.
3. `technology` -> recommends frontend, backend, database, AI/ML, deployment, and dev tools with architectural trade-off reasoning.
4. `planning` -> generates bounded phases and sequential `weekly_milestones` covering every week `1..duration_weeks` without duplicated tasks.
5. `risk` -> identifies domain-specific risks with `likelihood`, `impact`, `mitigation`, and `contingency_plan`.
6. `quality` -> runs `validate_blueprint_consistency` to verify section presence, duration alignment, phase week bounds, milestone week coverage, risk mitigations, and computes `quality_score` (0–100).

### 3.2 Prompt Optimization & Reliability Mechanisms
- **Strict Pydantic Contracts (`StrictSchema`)**: `extra="forbid"` rejects hallucinated keys.
- **Resilient JSON Extraction (`extract_json`)**: Strips Markdown fences, extracts outer JSON objects from surrounding prose, repairs trailing commas, and rejects non-object JSON.
- **Validation-Feedback Repair Retry (`generate_structured`)**: When an LLM response fails JSON parsing or Pydantic validation, `generate_structured` issues a targeted repair prompt containing the exact validation error before falling back.
- **Bounded Transient Retries (`llm_client.py`)**: Retries HTTP `408/429/500/502/503/504` and availability errors with exponential backoff (`[2, 4, 8, 16, 30]s`) and redacts API keys/Bearer tokens from logs.
- **Domain-Aware Heuristic Fallbacks**: Blueprint agents and faculty summaries degrade gracefully when live Gemini credentials are unavailable, ensuring uninterrupted testing and UI reliability.

---

## 4. Database Schema & Authentication

### 4.1 Models
- **`users`**: `id` (UUID), `name`, `email` (unique), `password_hash` (Argon2), `role` (`"student"` or `"faculty"`, default `"student"`), `department`, `created_at`.
- **`student_profiles`**, **`student_skills`**, **`student_interests`**: Linked by `user_id`.
- **`projects`**: `id`, `student_id` (FK `users.id`), `faculty_id` (FK `users.id`, nullable), `title`, `description`, `domain`, `department`, `technology_stack`, `duration_weeks` (1–52), `team_size`, `guide_name`, `status`, `created_at`, `updated_at`.
- **`project_blueprints`**: `id`, `project_id` (unique FK `projects.id`), JSON columns `feasibility`, `scope`, `technology`, `planning` (also stores `weekly_checkins`, `reported_tasks`, `progress_history`, `latest_progress_analysis`, `latest_plan_adjustment_proposal`, `generated_documents`), `risk`, `quality_report`, timestamps.
- **`milestone_reviews`**: `id`, `project_id`, `week_number`, `milestone_title`, `faculty_id`, `faculty_name`, `review_status` (`Approved` | `Revision Required` | `Rejected` | `Under Review`), `review_comments`, `suggestions`, `technical_issues`, `needs_faculty_rereview`, `submission_snapshot`, timestamps.
- **`review_audit_logs`**: Preserves every create/update delta (`previous_status` -> `new_status`, comments, suggestions, technical issues, `changed_by_id`, `changed_at`).
- **`review_messages`**: Chronological two-way student-faculty conversation & revised work submission messages per project milestone.
- **`notifications`**: Persistent backend notifications (`user_id`, `project_id`, `milestone_week`, `review_id`, `actor_name`, `project_title`, `notification_type`, `message`, `dedup_key` unique, `is_read`, `created_at`).

### 4.2 Role-Based Access Control
- **Authentication**: Bearer JWT (`HS256`) issued by `/api/auth/register`, `/api/auth/login`, `/api/auth/faculty/register`, and `/api/auth/faculty/login`.
- **Student Portal vs Faculty Portal**: Separate login & registration flows (`/login` + `/signup` vs `/faculty/login` + `/faculty/signup`). Student accounts cannot log into the Faculty Portal (`403 Forbidden`) or call faculty-only APIs (`require_faculty` -> `403 Forbidden`).
- **Project Ownership & Guide Isolation**: Students can only view/edit their own projects and cannot reassign `faculty_id` after project creation (`PATCH /api/projects/{id}/guide` -> `403 Forbidden`). Faculty members can ONLY access and review projects assigned to them (`Project.faculty_id == current_user.id`).
- **AI Mentor Context Integration**: Student AI mentor chat, check-ins, and documents automatically include `faculty_feedback` retrieved from `milestone_reviews` and `review_messages`, guiding students to address faculty feedback without overriding faculty review decisions.

---

## 5. REST API Reference

| Group | Method & Path | Purpose |
|---|---|---|
| Health | `GET /health` | Service health probe (`{"status":"ok"}`) |
| Auth | `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/faculty/register`, `POST /api/auth/faculty/login` | Separate Student & Faculty registration/login with role enforcement |
| Auth | `GET /api/auth/me` | Return authenticated user |
| Student | `GET /api/students/me`, `POST /api/students/profile`, `POST /api/students/skills` | Manage academic profile, skills, and interests |
| Projects | `POST /api/projects`, `GET /api/projects` | Create project with assigned `faculty_id` + auto-generate blueprint; list owned projects |
| Blueprint | `GET /api/projects/{id}/blueprint`, `POST /api/projects/{id}/blueprint`, `POST /api/projects/blueprint/preview` | Retrieve, regenerate, or preview blueprint |
| Milestones | `PATCH /api/projects/{id}/milestones/{week}`, `GET /api/projects/{id}/reviews`, `POST /api/projects/{id}/milestones/{week}/response` | Update milestone status, read faculty reviews, and submit two-way student responses/revisions |
| Mentor | `POST /api/projects/{id}/chat` | Project-aware conversational mentor (includes `faculty_feedback` context) |
| Milestone 3 | `POST /api/projects/{id}/checkins`, `POST /api/projects/{id}/progress`, `POST /api/projects/{id}/documents` | Weekly check-in, progress metrics/proposals, and document generation |
| Notifications | `GET /api/notifications`, `PATCH /api/notifications/{id}/read`, `POST /api/notifications/read-all`, `GET /api/notifications/stream` | Real-time (SSE + polling) DB-backed notifications |
| Guides | `GET /api/faculty/guides` | List registered faculty guides (`id`, `name`, `email`, `department`) for project creation dropdown |
| Faculty (M4) | `GET /api/faculty/dashboard`, `POST /api/faculty/summary` | Faculty-only (`require_faculty`) dashboard overview, assigned projects, filters/sort, and AI portfolio summary |
| Faculty (M4) | `GET /api/faculty/projects/{id}`, `POST /api/faculty/projects/{id}/summary` | Assigned project supervision dossier & AI mentor recommendations |
| Faculty (M4) | `POST /api/faculty/projects/{id}/reviews`, `PUT /api/faculty/reviews/{review_id}` | Submit or update milestone reviews (`Approved`, `Revision Required`, `Rejected`, `Under Review`) with audit log & student notification |

---

## 6. Deterministic Project Health Rules (`calculate_project_health`)

Each project is evaluated deterministically before any LLM summarization:
- **At risk**: `overdue_tasks > 0`, OR `risk_level` is `"high"` / `"critical"`, OR latest check-in `confidence <= 2`.
- **Needs attention**: `completion_percentage < 40%` (when `total_tasks > 0`), OR `high_risk_count >= 2` while completion `< 50%`.
- **On track**: Otherwise healthy progress with `0` overdue items.
- **Health Score (5–100)**: Computed from completion percentage minus bounded penalties for overdue milestones, elevated risk level, and low student confidence.

---

## 7. Setup, Build, and Test Commands

```powershell
# Python virtual environment (from project root)
uv venv .venv
uv pip install --python .venv\Scripts\python.exe -r requirements.txt -r backend\requirements.txt

# Run AI engine unit & E2E tests
.\.venv\Scripts\python.exe -m pytest -v tests

# Run backend API unit & E2E tests
Set-Location backend
..\.venv\Scripts\python.exe -m pytest -v

# Start backend server
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# Install, lint, build, and run frontend (from frontend/)
npm install
npm run lint
npm run build
npm run dev -- --host 127.0.0.1 --port 5173
```
