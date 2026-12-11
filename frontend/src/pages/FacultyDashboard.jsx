import React, { useCallback, useEffect, useState } from 'react';
import {
  Activity,
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  Bot,
  CalendarDays,
  CheckCircle2,
  ClipboardCheck,
  Clock3,
  FileText,
  FolderKanban,
  Gauge,
  GraduationCap,
  LoaderCircle,
  RefreshCw,
  Search,
  ShieldAlert,
  Sparkles,
  UserRound,
} from 'lucide-react';
import {
  generateFacultyProjectSummary,
  generateFacultySummary,
  getFacultyDashboard,
  getFacultyProjectDetail,
} from '../services/api';

function healthBadgeClass(status) {
  if (status === 'At risk') return 'at-risk';
  if (status === 'Needs attention') return 'needs-attention';
  return 'on-track';
}

function formatDate(value) {
  if (!value) return 'Not scheduled';
  const parsed = new Date(value);
  return Number.isNaN(parsed.getTime())
    ? String(value)
    : parsed.toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' });
}

export default function FacultyDashboard({ currentUser, selectedProjectId, navigate, onError }) {
  const [dashboard, setDashboard] = useState(null);
  const [loading, setLoading] = useState(true);
  const [summaryLoading, setSummaryLoading] = useState(false);
  const [portfolioSummary, setPortfolioSummary] = useState(null);
  const [filters, setFilters] = useState({ search: '', department: '', health_status: '' });

  const [detail, setDetail] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [projectBrief, setProjectBrief] = useState(null);
  const [projectBriefLoading, setProjectBriefLoading] = useState(false);

  const loadDashboard = useCallback(async (activeFilters = filters) => {
    setLoading(true);
    try {
      const data = await getFacultyDashboard(activeFilters);
      setDashboard(data);
    } catch (err) {
      onError?.(err.message || 'Could not load faculty monitoring dashboard.');
    } finally {
      setLoading(false);
    }
  }, [filters, onError]);

  useEffect(() => {
    let active = true;
    getFacultyDashboard({
      search: filters.search,
      department: filters.department,
      health_status: filters.health_status,
    })
      .then((data) => {
        if (active) setDashboard(data);
      })
      .catch((err) => {
        if (active) onError?.(err.message || 'Could not load faculty monitoring dashboard.');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => { active = false; };
  }, [filters.department, filters.health_status]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    let active = true;
    async function loadDetail() {
      if (!selectedProjectId) {
        setDetail(null);
        setProjectBrief(null);
        return;
      }
      setDetailLoading(true);
      setProjectBrief(null);
      try {
        const res = await getFacultyProjectDetail(selectedProjectId);
        if (active) setDetail(res);
      } catch (err) {
        if (active) onError?.(err.message || 'Could not load project monitoring details.');
      } finally {
        if (active) setDetailLoading(false);
      }
    }
    loadDetail();
    return () => { active = false; };
  }, [selectedProjectId, onError]);

  const handleGeneratePortfolioSummary = async () => {
    setSummaryLoading(true);
    try {
      const res = await generateFacultySummary(filters);
      setPortfolioSummary(res);
    } catch (err) {
      onError?.(err.message || 'Unable to generate mentor summary.');
    } finally {
      setSummaryLoading(false);
    }
  };

  const handleGenerateProjectBrief = async (projectId) => {
    setProjectBriefLoading(true);
    try {
      const res = await generateFacultyProjectSummary(projectId);
      setProjectBrief(res);
    } catch (err) {
      onError?.(err.message || 'Unable to generate project mentor brief.');
    } finally {
      setProjectBriefLoading(false);
    }
  };

  if (selectedProjectId) {
    if (detailLoading || !detail) {
      return (
        <div className="ws-loading">
          <LoaderCircle className="ws-spin" size={24} /> Loading project monitoring dossier…
        </div>
      );
    }

    const { project, student_profile, blueprint, weekly_milestones, weekly_checkins, latest_progress_analysis, latest_plan_adjustment_proposal, generated_documents } = detail;

    return (
      <div className="ws-page-stack">
        <div className="ws-faculty-topbar">
          <button className="ws-back-link" type="button" onClick={() => navigate('/faculty')}>
            <ArrowLeft size={16} /> Back to Faculty Monitor
          </button>
          <button
            className="ws-primary-button"
            type="button"
            disabled={projectBriefLoading}
            onClick={() => handleGenerateProjectBrief(project.project_id)}
          >
            {projectBriefLoading ? <LoaderCircle className="ws-spin" size={16} /> : <Sparkles size={16} />}
            {projectBriefLoading ? 'Generating mentor brief…' : 'Generate AI Mentor Brief'}
          </button>
        </div>

        <section className="ws-card ws-faculty-detail-hero">
          <div className="ws-faculty-detail-head">
            <div>
              <span className="ws-eyebrow">PASSIVE PROJECT INSPECTION</span>
              <h1>{project.project_title}</h1>
              <p className="ws-prose">{project.description}</p>
            </div>
            <div className="ws-faculty-health-pill-group">
              <span className={`ws-health-badge ${healthBadgeClass(project.health_status)}`}>
                {project.health_status}
              </span>
              <span className="ws-health-score-chip">Health Score: {project.health_score}/100</span>
            </div>
          </div>

          <div className="ws-info-grid">
            <div className="ws-info-item"><span><UserRound size={16} /></span><div><small>Student</small><strong>{student_profile?.name || 'Unknown'} ({student_profile?.email || '—'})</strong></div></div>
            <div className="ws-info-item"><span><GraduationCap size={16} /></span><div><small>Department</small><strong>{project.department || student_profile?.department || 'Not specified'}</strong></div></div>
            <div className="ws-info-item"><span><ClipboardCheck size={16} /></span><div><small>Faculty Guide</small><strong>{project.guide_name || 'Unassigned'}</strong></div></div>
            <div className="ws-info-item"><span><Gauge size={16} /></span><div><small>Completion</small><strong>{project.completion_percentage}% ({project.completed_tasks}/{project.total_tasks})</strong></div></div>
            <div className="ws-info-item"><span><Clock3 size={16} /></span><div><small>Overdue Milestones</small><strong>{project.overdue_tasks}</strong></div></div>
            <div className="ws-info-item"><span><ShieldAlert size={16} /></span><div><small>Risk / Confidence</small><strong>{String(project.risk_level || 'unknown').toUpperCase()} · {project.latest_confidence ? `${project.latest_confidence}/5` : 'No check-in'}</strong></div></div>
          </div>
        </section>

        {projectBrief && (
          <section className="ws-card ws-faculty-summary-card">
            <div className="ws-card-heading">
              <div>
                <span className="ws-eyebrow">AUTO-GENERATED MENTOR BRIEF · {projectBrief.summary_source === 'ai' ? 'AI GENERATED' : 'DETERMINISTIC SUMMARY'}</span>
                <h2>Mentor Assessment</h2>
              </div>
            </div>
            <p className="ws-prose">{projectBrief.executive_summary}</p>
            <div className="ws-form-two" style={{ marginTop: 14 }}>
              <div>
                <h3>Observed Strengths</h3>
                <ul className="ws-faculty-list">
                  {(projectBrief.strengths || []).map((item, idx) => <li key={idx}><CheckCircle2 size={15} /> {item}</li>)}
                </ul>
              </div>
              <div>
                <h3>Recommended Mentor Actions</h3>
                <ul className="ws-faculty-list">
                  {(projectBrief.recommended_mentor_actions || []).map((item, idx) => <li key={idx}><ArrowRight size={15} /> {item}</li>)}
                </ul>
              </div>
            </div>
            {(projectBrief.concerns || []).length > 0 && (
              <div style={{ marginTop: 14 }}>
                <h3>Concerns &amp; Blockers</h3>
                <ul className="ws-faculty-list">
                  {projectBrief.concerns.map((item, idx) => <li key={idx}><AlertTriangle size={15} /> {item}</li>)}
                </ul>
              </div>
            )}
          </section>
        )}

        <div className="ws-dashboard-grid">
          <section className="ws-card">
            <div className="ws-card-heading"><div><span className="ws-eyebrow">WEEKLY EXECUTION</span><h2>Milestones ({weekly_milestones.length})</h2></div></div>
            {weekly_milestones.length ? (
              <div className="ws-faculty-milestone-list">
                {weekly_milestones.map((m) => (
                  <div className={`ws-faculty-milestone-row status-${m.status || 'pending'}`} key={m.week_number}>
                    <span className="ws-faculty-week-tag">W{String(m.week_number).padStart(2, '0')}</span>
                    <div>
                      <strong>{m.milestone_title}</strong>
                      <small>Target: {formatDate(m.expected_completion_date)}</small>
                    </div>
                    <span className={`ws-status-pill ${m.status === 'completed' ? 'complete' : 'active'}`}>
                      {m.status === 'completed' ? 'Completed' : m.status === 'in_progress' ? 'In progress' : 'Pending'}
                    </span>
                  </div>
                ))}
              </div>
            ) : <p className="ws-muted-copy">No blueprint milestones generated yet.</p>}
          </section>

          <section className="ws-card">
            <div className="ws-card-heading"><div><span className="ws-eyebrow">CHECK-INS &amp; BLOCKERS</span><h2>Weekly Check-in Log ({weekly_checkins.length})</h2></div></div>
            {weekly_checkins.length ? (
              <div className="ws-faculty-checkin-list">
                {[...weekly_checkins].reverse().map((entry, idx) => (
                  <div className="ws-result-panel" key={idx} style={{ marginTop: idx ? 12 : 0 }}>
                    <div className="ws-faculty-checkin-head">
                      <strong>{formatDate(entry.submitted_at)}</strong>
                      <span className={`ws-health-badge ${entry.confidence <= 2 ? 'at-risk' : entry.confidence === 3 ? 'needs-attention' : 'on-track'}`}>
                        Confidence: {entry.confidence}/5
                      </span>
                    </div>
                    <p className="ws-muted-copy" style={{ marginTop: 6 }}>
                      <strong>Completed:</strong> {(entry.completed_this_week || []).join('; ') || 'None reported'}
                    </p>
                    <p className="ws-muted-copy">
                      <strong>Blockers:</strong> {(entry.reported_blockers || []).join('; ') || 'None'}
                    </p>
                    {entry.review?.reflection && (
                      <p className="ws-prose" style={{ marginTop: 6 }}><em>AI Coach:</em> {entry.review.reflection}</p>
                    )}
                  </div>
                ))}
              </div>
            ) : <p className="ws-muted-copy">Student has not submitted weekly check-ins yet.</p>}
          </section>
        </div>

        <div className="ws-dashboard-grid">
          <section className="ws-card">
            <div className="ws-card-heading"><div><span className="ws-eyebrow">RISK MATRIX</span><h2>Identified Execution Risks</h2></div></div>
            {(blueprint?.risk?.risks || []).length ? (
              <div className="ws-faculty-risk-list">
                {blueprint.risk.risks.map((r, idx) => (
                  <div className="ws-result-panel" key={idx} style={{ marginTop: idx ? 10 : 0 }}>
                    <div className="ws-faculty-checkin-head">
                      <strong>{r.risk}</strong>
                      <span className={`ws-severity ${String(r.impact || 'medium').toLowerCase()}`}>{r.impact} impact</span>
                    </div>
                    <p className="ws-muted-copy" style={{ marginTop: 6 }}><strong>Mitigation:</strong> {r.mitigation}</p>
                  </div>
                ))}
              </div>
            ) : <p className="ws-muted-copy">No risk matrix available.</p>}
          </section>

          <section className="ws-card">
            <div className="ws-card-heading"><div><span className="ws-eyebrow">EVIDENCE &amp; REPORTS</span><h2>Progress Analysis &amp; Documents</h2></div></div>
            {latest_progress_analysis ? (
              <div className="ws-result-panel" style={{ marginTop: 0 }}>
                <strong>Latest Progress Summary</strong>
                <p className="ws-prose" style={{ marginTop: 6 }}>{latest_progress_analysis.summary}</p>
                {latest_plan_adjustment_proposal && (
                  <p className="ws-muted-copy" style={{ marginTop: 8 }}>
                    Pending plan adjustment proposals: {(latest_plan_adjustment_proposal.changes || []).length} (awaiting approval)
                  </p>
                )}
              </div>
            ) : <p className="ws-muted-copy">No progress analysis submissions recorded yet.</p>}
            <h3 style={{ marginTop: 16 }}>Generated Academic Documents ({generated_documents.length})</h3>
            {generated_documents.length ? (
              <ul className="ws-faculty-list">
                {generated_documents.map((doc, idx) => (
                  <li key={idx}><FileText size={15} /> {doc.title || doc.document_type} ({doc.document_type}) · {formatDate(doc.generated_at)}</li>
                ))}
              </ul>
            ) : <p className="ws-muted-copy">No documents generated yet.</p>}
          </section>
        </div>
      </div>
    );
  }

  const overview = dashboard?.overview || {};
  const items = dashboard?.projects || [];
  const isFacultyRole = dashboard?.view_scope === 'faculty_portfolio' || currentUser?.role === 'faculty';

  return (
    <div className="ws-page-stack">
      <section className="ws-card ws-faculty-hero">
        <div className="ws-faculty-hero-copy">
          <span className="ws-eyebrow">
            {isFacultyRole ? 'FACULTY MONITORING DASHBOARD' : 'PROJECT HEALTH MONITOR'}
          </span>
          <h1>Passive Project Health &amp; Mentor Summaries</h1>
          <p>
            {isFacultyRole
              ? 'Monitor all student project teams in real time — track milestone health indicators, overdue risks, weekly check-in confidence, and auto-generated AI mentor summaries.'
              : 'Previewing project health indicators and auto-generated mentor summaries for your workspace projects. Sign up as a Faculty Mentor to monitor all student teams across the platform.'}
          </p>
        </div>
        <div className="ws-faculty-hero-actions">
          <button
            className="ws-secondary-button"
            type="button"
            onClick={() => loadDashboard(filters)}
            disabled={loading}
          >
            <RefreshCw size={16} className={loading ? 'ws-spin' : ''} /> Refresh
          </button>
          <button
            className="ws-primary-button"
            type="button"
            onClick={handleGeneratePortfolioSummary}
            disabled={summaryLoading || items.length === 0}
          >
            {summaryLoading ? <LoaderCircle className="ws-spin" size={16} /> : <Bot size={16} />}
            {summaryLoading ? 'Generating summary…' : 'Generate AI Mentor Summary'}
          </button>
        </div>
      </section>

      <div className="ws-stats-grid">
        <article className="ws-stat-card">
          <div className="ws-stat-icon"><FolderKanban size={19} /></div>
          <div className="ws-stat-label">Monitored projects</div>
          <div className="ws-stat-value">{overview.total_projects ?? 0}</div>
          <div className="ws-stat-note">{isFacultyRole ? 'Across all student teams' : 'In your account'}</div>
        </article>
        <article className="ws-stat-card">
          <div className="ws-stat-icon"><CheckCircle2 size={19} /></div>
          <div className="ws-stat-label">On track</div>
          <div className="ws-stat-value">{overview.on_track_count ?? 0}</div>
          <div className="ws-stat-note">Healthy milestone pace</div>
        </article>
        <article className="ws-stat-card">
          <div className="ws-stat-icon blue"><Activity size={19} /></div>
          <div className="ws-stat-label">Needs attention</div>
          <div className="ws-stat-value">{overview.needs_attention_count ?? 0}</div>
          <div className="ws-stat-note">Low progress or moderate risk</div>
        </article>
        <article className="ws-stat-card">
          <div className="ws-stat-icon orange"><ShieldAlert size={19} /></div>
          <div className="ws-stat-label">At risk</div>
          <div className="ws-stat-value">{overview.at_risk_count ?? 0}</div>
          <div className="ws-stat-note">Overdue, high risk, or low confidence</div>
        </article>
        <article className="ws-stat-card">
          <div className="ws-stat-icon violet"><Gauge size={19} /></div>
          <div className="ws-stat-label">Average completion</div>
          <div className="ws-stat-value">{overview.average_completion ?? 0}%</div>
          <div className="ws-stat-note">Portfolio milestone progress</div>
        </article>
        <article className="ws-stat-card">
          <div className="ws-stat-icon orange"><CalendarDays size={19} /></div>
          <div className="ws-stat-label">Overdue milestones</div>
          <div className="ws-stat-value">{overview.total_overdue_milestones ?? 0}</div>
          <div className="ws-stat-note">{overview.low_confidence_count ?? 0} team(s) low confidence</div>
        </article>
      </div>

      {portfolioSummary && (
        <section className="ws-card ws-faculty-summary-card">
          <div className="ws-card-heading">
            <div>
              <span className="ws-eyebrow">
                AUTO-GENERATED PORTFOLIO SUMMARY · {portfolioSummary.summary_source === 'ai' ? 'AI GENERATED' : 'DETERMINISTIC FALLBACK'}
              </span>
              <h2>Faculty Mentor Digest</h2>
            </div>
          </div>
          <p className="ws-prose">{portfolioSummary.portfolio_summary}</p>

          {(portfolioSummary.attention_required || []).length > 0 && (
            <div style={{ marginTop: 18 }}>
              <h3>Projects Requiring Mentor Follow-Up</h3>
              <div className="ws-faculty-attention-grid">
                {portfolioSummary.attention_required.map((item, idx) => (
                  <article className="ws-result-panel" key={`${item.project_id}-${idx}`} style={{ marginTop: 0 }}>
                    <strong>{item.project_title || `Project ${item.project_id}`}</strong>
                    <p className="ws-muted-copy" style={{ marginTop: 6 }}><strong>Why:</strong> {item.reason}</p>
                    <p className="ws-prose" style={{ marginTop: 6 }}><strong>Suggested follow-up:</strong> {item.suggested_follow_up}</p>
                    {item.project_id && (
                      <button
                        className="ws-inline-link"
                        type="button"
                        onClick={() => navigate(`/faculty/projects/${item.project_id}`)}
                      >
                        Inspect project <ArrowRight size={14} />
                      </button>
                    )}
                  </article>
                ))}
              </div>
            </div>
          )}

          {(portfolioSummary.project_summaries || []).length > 0 && (
            <div style={{ marginTop: 18 }}>
              <h3>Per-Project Mentor Briefs</h3>
              <ul className="ws-faculty-list">
                {portfolioSummary.project_summaries.map((brief, idx) => (
                  <li key={`${brief.project_id}-${idx}`}>
                    <Bot size={15} /> <span><strong>{brief.project_title}:</strong> {brief.mentor_brief}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {(portfolioSummary.limitations || []).length > 0 && (
            <p className="ws-muted-copy" style={{ marginTop: 14 }}>
              <strong>Notes &amp; limitations:</strong> {portfolioSummary.limitations.join(' ')}
            </p>
          )}
        </section>
      )}

      <section className="ws-card">
        <div className="ws-faculty-filter-bar">
          <form
            className="ws-faculty-search"
            onSubmit={(e) => {
              e.preventDefault();
              loadDashboard(filters);
            }}
          >
            <Search size={16} />
            <input
              aria-label="Search monitored projects"
              placeholder="Search by project title, student, domain, or guide…"
              value={filters.search}
              onChange={(e) => setFilters((prev) => ({ ...prev, search: e.target.value }))}
            />
            <button className="ws-secondary-button" type="submit">Filter</button>
          </form>
          <select
            aria-label="Filter by health status"
            value={filters.health_status}
            onChange={(e) => setFilters((prev) => ({ ...prev, health_status: e.target.value }))}
          >
            <option value="">All health statuses</option>
            <option value="On track">On track</option>
            <option value="Needs attention">Needs attention</option>
            <option value="At risk">At risk</option>
          </select>
          <select
            aria-label="Filter by department"
            value={filters.department}
            onChange={(e) => setFilters((prev) => ({ ...prev, department: e.target.value }))}
          >
            <option value="">All departments</option>
            {(dashboard?.available_departments || []).map((dept) => (
              <option key={dept} value={dept}>{dept}</option>
            ))}
          </select>
        </div>

        {loading ? (
          <div className="ws-loading"><LoaderCircle className="ws-spin" size={22} /> Loading project health indicators…</div>
        ) : items.length === 0 ? (
          <div className="ws-empty" style={{ minHeight: 220, marginTop: 16 }}>
            <div className="ws-empty-icon"><FolderKanban size={22} /></div>
            <h2>No matching projects found</h2>
            <p>Adjust your search filters or wait for student teams to create project blueprints.</p>
          </div>
        ) : (
          <div className="ws-faculty-project-list">
            {items.map((item) => (
              <article className="ws-faculty-project-card" key={item.project_id}>
                <div className="ws-faculty-project-main">
                  <div className="ws-faculty-project-title-row">
                    <h3>{item.project_title}</h3>
                    <span className={`ws-health-badge ${healthBadgeClass(item.health_status)}`}>
                      {item.health_status}
                    </span>
                    <span className="ws-health-score-chip">Score {item.health_score}/100</span>
                  </div>
                  <p className="ws-muted-copy">
                    {item.student_name || 'Student'} · {item.department || 'Department not set'}
                    {item.guide_name ? ` · Guide: ${item.guide_name}` : ''}
                    {item.domain ? ` · ${item.domain}` : ''}
                  </p>
                  {(item.health_reasons || []).length > 0 && (
                    <p className="ws-faculty-reasons">{item.health_reasons.join(' · ')}</p>
                  )}
                </div>

                <div className="ws-faculty-project-metrics">
                  <div>
                    <small>Progress</small>
                    <strong>{item.completion_percentage}%</strong>
                    <span className="ws-mini-track" style={{ width: '100%' }}>
                      <i style={{ width: `${item.completion_percentage}%` }} />
                    </span>
                  </div>
                  <div>
                    <small>Milestones</small>
                    <strong>{item.completed_tasks}/{item.total_tasks}</strong>
                    <span className="ws-muted-copy">{item.overdue_tasks} overdue</span>
                  </div>
                  <div>
                    <small>Risk / Confidence</small>
                    <strong>{String(item.risk_level || 'unknown').toUpperCase()}</strong>
                    <span className="ws-muted-copy">
                      {item.latest_confidence ? `Conf ${item.latest_confidence}/5` : 'No check-in'}
                    </span>
                  </div>
                  <button
                    className="ws-secondary-button"
                    type="button"
                    onClick={() => navigate(`/faculty/projects/${item.project_id}`)}
                  >
                    Inspect <ArrowRight size={15} />
                  </button>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
