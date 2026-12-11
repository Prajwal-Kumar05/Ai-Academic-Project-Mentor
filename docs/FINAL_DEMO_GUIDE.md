# NEXTSTEP AI — Final Demonstration Guide

This guide walks evaluators through a complete end-to-end demonstration of **NEXTSTEP AI** across all four milestones and five evaluation criteria.

---

## 1. Automated CLI End-to-End Demo

Run the full-lifecycle demonstration script from the project root:

```powershell
$env:PYTHONPATH = (Get-Location).Path
.\.venv\Scripts\python.exe examples\final_demo.py
```

This script executes and prints all stages using `ai_engine.service`, saving a full JSON artifact to `output/final_demo_report.json`:
1. **Skill-fit Assessment** (`assess_skill_fit`)
2. **Multi-Agent Blueprint Pipeline** (`generate_blueprint` across Feasibility, Scope, Technology, Planning, Risk, and Quality Validator)
3. **Local Knowledge Retrieval & Conversational Mentor** (`LocalKnowledgeBase` + `chat_with_mentor`)
4. **Weekly Check-in & Progress Tracking + Plan Proposal** (`review_weekly_checkin`, `analyse_progress`, `propose_plan_adjustment`)
5. **On-Demand Academic Document Generation** (`generate_document` for `progress_report`)
6. **Faculty Monitoring Health & Portfolio Summary** (`calculate_project_health`, `summarize_faculty_portfolio`, `summarize_single_project_for_faculty`)

---

## 2. Live Web Application Walkthrough

Ensure both servers are running:
- **Frontend UI:** http://127.0.0.1:5173/
- **Backend API & Swagger Docs:** http://127.0.0.1:8000/docs

### Part A — Faculty Mentor Registration (Separate Faculty Portal)
1. Open **http://127.0.0.1:5173/faculty/signup** (or click **Sign in via Faculty Portal → Register faculty account** from the login screen).
2. Register a faculty guide (e.g., `Dr. Meera Nair`, `meera@college.edu`, department `Computer Science & Engineering (CSE)`).
3. You land directly on the **Faculty Supervision Portal** (`/faculty`), completely separate from the Student Portal.

### Part B — Student Lifecycle & Guide Selection (Milestones 1–3 + Guide Assignment)
1. Open **http://127.0.0.1:5173/signup** and register a Student account (e.g., `student@college.edu`).
2. Complete **Onboarding** (Profile -> Skills & Interests -> Review) and enter the **Student Workspace**.
3. Click **Create project**, fill in project details, and in Step 4 (**Duration & Guide**), select your **Project Guide** from the mandatory dropdown of registered faculty members.
4. View the assigned faculty guide details (name, department, email) in **Overview**, mark Week 1 milestone as **Completed**, explore Blueprint tabs, and use **Progress & reports** for weekly check-ins & document generation.

### Part C — Faculty Supervision, Reviews, Notifications & Two-Way Interaction (Milestone 4)
1. Sign in to the **Faculty Portal** (`/faculty/login`) as `meera@college.edu`.
2. View **Dashboard Overview** KPIs (Assigned projects, Student teams, In progress, Completed, Requiring attention, Pending milestone reviews, Recent student updates) and filter/sort assigned projects.
3. Click **Supervise** on the assigned student project -> open **Milestones & Reviews**, select Milestone 1, set status to **Revision Required**, add review comments/suggestions/technical issues, and click **Submit Faculty Review**.
4. Switch back to the **Student Portal** (`/login`) -> notice the **Notification Bell** in the topbar shows an unread alert (`"Your faculty guide has requested revisions for Milestone 1..."`). Clicking it opens the milestone directly.
5. On the milestone card, read the faculty review, submit a **Response / Revised Work**, and ask **NEXTSTEP AI Assistant** (`/ai-monitor`) what to fix next (it incorporates the faculty feedback automatically).
6. Return to the **Faculty Portal**, view the student's revised response notification, and update the review status to **Approved** (preserving the complete audit trail).

---

## 3. Evaluation Criteria Checklist

| Evaluation Criterion | Where Demonstrated |
|---|---|
| 1. Automated blueprint from single student input | Project creation wizard -> `/api/projects` -> `generate_blueprint` |
| 2. Effectiveness of all 5 individual agents | Blueprint tabs: Feasibility, Scope, Technology (with reasoning), Milestones, Risk |
| 3. Conversational mentoring & progress guidance | `NEXTSTEP AI Assistant` (`/ai-monitor`) + `Progress & reports` check-ins & proposals |
| 4. Auto-generated documentation & faculty dashboard | Document generator (`synopsis`/`methodology`/`progress_report`) + `/faculty` dashboard |
| 5. Implementation completeness, testing & docs | `tests/` (84 passed), `backend/tests/` (37 passed), `docs/`, `examples/final_demo.py` |
