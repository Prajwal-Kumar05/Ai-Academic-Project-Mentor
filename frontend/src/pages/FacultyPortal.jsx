import React, { useEffect, useState } from 'react';
import {
  Activity,
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  Bell,
  BookOpen,
  Bot,
  CalendarDays,
  CheckCircle2,
  ClipboardCheck,
  Cpu,
  FileText,
  FolderKanban,
  Gauge,
  History,
  LayoutDashboard,
  LoaderCircle,
  LogOut,
  MessageSquare,
  PanelLeftClose,
  PanelLeftOpen,
  RefreshCw,
  Search,
  Send,
  Settings,
  ShieldAlert,
  Sparkles,
  UserRound,
  UsersRound,
  X,
} from 'lucide-react';
import { NextstepMark } from '../components/common/NextstepLogo';
import { useOnboarding } from '../context/OnboardingContext';
import {
  generateFacultyProjectSummary,
  generateFacultySummary,
  getFacultyDashboard,
  getFacultyProjectDetail,
  getNotifications,
  markAllNotificationsRead,
  markNotificationRead,
  submitMilestoneReview,
  updateMilestoneReview,
} from '../services/api';
import './Workspace.css';

const REVIEW_STATUSES = ['Approved', 'Revision Required', 'Rejected', 'Under Review'];

function healthBadgeClass(status) {
  if (status === 'At risk') return 'at-risk';
  if (status === 'Needs attention') return 'needs-attention';
  return 'on-track';
}

function reviewBadgeClass(status) {
  if (status === 'Approved') return 'on-track';
  if (status === 'Rejected') return 'at-risk';
  if (status === 'Revision Required') return 'needs-attention';
  return 'under-review';
}

function formatDate(value) {
  if (!value) return 'Not scheduled';
  const parsed = new Date(value);
  return Number.isNaN(parsed.getTime())
    ? String(value)
    : parsed.toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' });
}

function formatDateTime(value) {
  if (!value) return '';
  const parsed = new Date(value);
  return Number.isNaN(parsed.getTime())
    ? String(value)
    : parsed.toLocaleString(undefined, { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' });
}

function parseFacultyRoute(path) {
  if (path === '/faculty/settings') return { view: 'settings', projectId: null };
  const match = path.match(/^\/faculty\/projects\/([^/]+)/);
  if (match) return { view: 'project', projectId: match[1] };
  return { view: 'overview', projectId: null };
}

export default function FacultyPortal() {
  const { currentUser, handleLogout } = useOnboarding();
  const [route, setRoute] = useState(() => window.location.pathname);
  const [darkMode, setDarkMode] = useState(() => localStorage.getItem('acad_theme') === 'dark');
  const [sidebarCollapsed, setSidebarCollapsed] = useState(() => window.innerWidth <= 760);
  const [dashboard, setDashboard] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [filters, setFilters] = useState({ search: '', department: '', health_status: '', sort_by: 'updated_desc' });
  const [portfolioSummary, setPortfolioSummary] = useState(null);
  const [summaryLoading, setSummaryLoading] = useState(false);

  const [detail, setDetail] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailTab, setDetailTab] = useState('milestones');
  const [projectBrief, setProjectBrief] = useState(null);
  const [projectBriefLoading, setProjectBriefLoading] = useState(false);

  // Review form state
  const [reviewWeek, setReviewWeek] = useState(1);
  const [reviewStatus, setReviewStatus] = useState('Under Review');
  const [reviewComments, setReviewComments] = useState('');
  const [reviewSuggestions, setReviewSuggestions] = useState('');
  const [reviewIssues, setReviewIssues] = useState('');
  const [editingReviewId, setEditingReviewId] = useState(null);
  const [submittingReview, setSubmittingReview] = useState(false);

  // Faculty notifications
  const [notifOpen, setNotifOpen] = useState(false);
  const [notifications, setNotifications] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);

  const { view, projectId } = parseFacultyRoute(route);

  const navigate = (path) => {
    if (window.location.pathname !== path) window.history.pushState(null, '', path);
    setRoute(path);
    setError('');
    setNotice('');
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  useEffect(() => {
    const onPop = () => setRoute(window.location.pathname);
    window.addEventListener('popstate', onPop);
    return () => window.removeEventListener('popstate', onPop);
  }, []);

  useEffect(() => {
    document.documentElement.dataset.theme = darkMode ? 'dark' : 'light';
    localStorage.setItem('acad_theme', darkMode ? 'dark' : 'light');
  }, [darkMode]);

  useEffect(() => {
    if (view === 'settings') {
      document.title = 'NEXTSTEP AI Faculty | Settings';
    } else if (projectId && detail?.project) {
      document.title = `NEXTSTEP AI Faculty | ${detail.project.project_title}`;
    } else {
      document.title = 'NEXTSTEP AI | Faculty Portal';
    }
  }, [view, projectId, detail?.project]);

  const fetchDashboard = async (activeFilters = filters) => {
    setLoading(true);
    try {
      const data = await getFacultyDashboard(activeFilters);
      setDashboard(data);
    } catch (err) {
      setError(err.message || 'Could not load faculty dashboard.');
    } finally {
      setLoading(false);
    }
  };

  const fetchNotifications = async () => {
    try {
      const res = await getNotifications();
      setNotifications(res.notifications || []);
      setUnreadCount(res.unread_count || 0);
    } catch {
      // keep silent in background polling
    }
  };

  useEffect(() => {
    let active = true;
    getFacultyDashboard(filters)
      .then((data) => { if (active) setDashboard(data); })
      .catch((err) => { if (active) setError(err.message || 'Could not load faculty dashboard.'); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [filters.department, filters.health_status, filters.sort_by]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    let active = true;
    getNotifications()
      .then((res) => {
        if (active) {
          setNotifications(res.notifications || []);
          setUnreadCount(res.unread_count || 0);
        }
      })
      .catch(() => {});
    const timer = setInterval(fetchNotifications, 12000);
    return () => { active = false; clearInterval(timer); };
  }, []);

  const loadProjectDetail = async (id) => {
    setDetailLoading(true);
    setProjectBrief(null);
    try {
      const data = await getFacultyProjectDetail(id);
      setDetail(data);
      const firstWeek = data?.weekly_milestones?.[0]?.week_number || 1;
      setReviewWeek(firstWeek);
      setEditingReviewId(null);
    } catch (err) {
      setError(err.message || 'Could not load assigned project details.');
    } finally {
      setDetailLoading(false);
    }
  };

  useEffect(() => {
    let active = true;
    if (!projectId) {
      return () => { active = false; };
    }
    getFacultyProjectDetail(projectId)
      .then((data) => {
        if (!active) return;
        setDetail(data);
        setProjectBrief(null);
        const firstWeek = data?.weekly_milestones?.[0]?.week_number || 1;
        setReviewWeek(firstWeek);
        setEditingReviewId(null);
      })
      .catch((err) => {
        if (active) setError(err.message || 'Could not load assigned project details.');
      })
      .finally(() => {
        if (active) setDetailLoading(false);
      });
    return () => { active = false; };
  }, [projectId]);

  const handleSelectMilestoneForReview = (milestone) => {
    setReviewWeek(milestone.week_number);
    const existing = milestone.faculty_review;
    if (existing) {
      setEditingReviewId(existing.id);
      setReviewStatus(existing.review_status);
      setReviewComments(existing.review_comments || '');
      setReviewSuggestions(existing.suggestions || '');
      setReviewIssues(existing.technical_issues || '');
    } else {
      setEditingReviewId(null);
      setReviewStatus('Under Review');
      setReviewComments('');
      setReviewSuggestions('');
      setReviewIssues('');
    }
    setDetailTab('milestones');
  };

  const handleSubmitReview = async (e) => {
    e.preventDefault();
    if (!projectId) return;
    if (!reviewComments.trim() || reviewComments.trim().length < 2) {
      setError('Please enter review comments before submitting.');
      return;
    }
    setSubmittingReview(true);
    setError('');
    setNotice('');
    try {
      if (editingReviewId) {
        await updateMilestoneReview(editingReviewId, {
          review_status: reviewStatus,
          review_comments: reviewComments.trim(),
          suggestions: reviewSuggestions.trim(),
          technical_issues: reviewIssues.trim(),
        });
        setNotice(`Updated review for Milestone ${reviewWeek} (${reviewStatus}) and notified the student.`);
      } else {
        await submitMilestoneReview(projectId, {
          week_number: Number(reviewWeek),
          review_status: reviewStatus,
          review_comments: reviewComments.trim(),
          suggestions: reviewSuggestions.trim(),
          technical_issues: reviewIssues.trim(),
        });
        setNotice(`Submitted review for Milestone ${reviewWeek} (${reviewStatus}) and notified the student.`);
      }
      await loadProjectDetail(projectId);
      await fetchDashboard(filters);
    } catch (err) {
      setError(err.message || 'Could not save milestone review.');
    } finally {
      setSubmittingReview(false);
    }
  };

  const handleGeneratePortfolioSummary = async () => {
    setSummaryLoading(true);
    setError('');
    try {
      const res = await generateFacultySummary(filters);
      setPortfolioSummary(res);
    } catch (err) {
      setError(err.message || 'Could not generate portfolio summary.');
    } finally {
      setSummaryLoading(false);
    }
  };

  const handleGenerateProjectBrief = async () => {
    if (!projectId) return;
    setProjectBriefLoading(true);
    setError('');
    try {
      const res = await generateFacultyProjectSummary(projectId);
      setProjectBrief(res);
    } catch (err) {
      setError(err.message || 'Could not generate project mentor brief.');
    } finally {
      setProjectBriefLoading(false);
    }
  };

  const overview = dashboard?.overview || {};
  const projects = dashboard?.projects || [];
  const recentUpdates = dashboard?.recent_updates || [];

  return (
    <div className={`ws-shell${sidebarCollapsed ? ' sidebar-collapsed' : ''}`}>
      <aside className="ws-sidebar" id="faculty-sidebar" aria-label="Faculty portal navigation">
        <button className="ws-brand" onClick={() => navigate('/faculty')} aria-label="Faculty Portal Home">
          <NextstepMark size={39} className="ws-brand-mark" />
          <span><strong>NEXTSTEP AI</strong><small>FACULTY SUPERVISION</small></span>
        </button>
        <button className="ws-sidebar-inline-toggle" type="button" onClick={() => setSidebarCollapsed(true)} aria-label="Close navigation">
          <X size={18} />
        </button>

        <div className="ws-nav-label">Faculty Portal</div>
        <nav className="ws-nav" aria-label="Faculty navigation">
          <button className={view === 'overview' ? 'active' : ''} onClick={() => navigate('/faculty')}>
            <LayoutDashboard size={18} /> Dashboard Overview
          </button>
          <button
            className={filters.health_status === 'At risk' ? 'active' : ''}
            onClick={() => {
              const next = { ...filters, health_status: filters.health_status === 'At risk' ? '' : 'At risk' };
              setFilters(next);
              navigate('/faculty');
            }}
          >
            <ShieldAlert size={18} /> Requiring Attention
          </button>
          <button
            onClick={() => {
              navigate('/faculty');
              handleGeneratePortfolioSummary();
            }}
          >
            <Bot size={18} /> AI Portfolio Summary <span className="ws-nav-new">AI</span>
          </button>
        </nav>

        {projects.length > 0 && (
          <>
            <div className="ws-nav-label ws-project-label">Assigned Projects ({projects.length})</div>
            <nav className="ws-nav ws-project-nav" aria-label="Assigned student projects">
              {projects.slice(0, 8).map((p) => (
                <button
                  key={p.project_id}
                  className={projectId === p.project_id ? 'active' : ''}
                  onClick={() => navigate(`/faculty/projects/${p.project_id}`)}
                  title={p.project_title}
                >
                  <span className="ws-project-dot" /> <span className="ws-nav-project-name">{p.project_title}</span>
                </button>
              ))}
            </nav>
          </>
        )}

        <div className="ws-sidebar-bottom">
          <button
            className={view === 'settings' ? 'active' : ''}
            onClick={() => navigate('/faculty/settings')}
            title="Settings"
            aria-label="Settings"
          >
            <Settings size={18} /> Settings
          </button>
          <div className="ws-user-card">
            <span className="ws-user-avatar">{(currentUser?.name || 'F').slice(0, 1).toUpperCase()}</span>
            <span className="ws-user-text">
              <strong>{currentUser?.name || 'Faculty Mentor'}</strong>
              <small>{currentUser?.department || 'Faculty Guide'}</small>
            </span>
            <button onClick={handleLogout} aria-label="Log out" title="Log out"><LogOut size={17} /></button>
          </div>
        </div>
      </aside>

      <main className="ws-main">
        <header className="ws-topbar">
          <div className="ws-topbar-leading">
            <button
              className="ws-sidebar-toggle"
              type="button"
              onClick={() => setSidebarCollapsed((v) => !v)}
              aria-label={sidebarCollapsed ? 'Expand navigation' : 'Collapse navigation'}
            >
              {sidebarCollapsed ? <PanelLeftOpen size={18} /> : <PanelLeftClose size={18} />}
            </button>
            <div className="ws-breadcrumb">
              <span>Faculty Portal</span>
              <ArrowRight size={14} />
              <strong>
                {view === 'settings'
                  ? 'Settings'
                  : projectId && detail?.project
                    ? detail.project.project_title
                    : 'Supervision Dashboard'}
              </strong>
            </div>
          </div>

          <div className="ws-top-actions" style={{ position: 'relative' }}>
            <button
              type="button"
              className="ws-icon-button ws-notif-trigger"
              aria-label="Faculty notifications"
              onClick={() => setNotifOpen((o) => !o)}
            >
              <Bell size={18} />
              {unreadCount > 0 && <span className="ws-notif-badge">{unreadCount}</span>}
            </button>
            <button className="ws-secondary-button" type="button" onClick={() => projectId ? loadProjectDetail(projectId) : fetchDashboard(filters)}>
              <RefreshCw size={16} /> Refresh
            </button>

            {notifOpen && (
              <div className="ws-notif-popover" role="dialog" aria-label="Notifications">
                <div className="ws-notif-popover-head">
                  <strong>Student Updates ({unreadCount} unread)</strong>
                  {unreadCount > 0 && (
                    <button
                      type="button"
                      className="ws-inline-link"
                      onClick={async () => {
                        await markAllNotificationsRead();
                        await fetchNotifications();
                      }}
                    >
                      Mark all read
                    </button>
                  )}
                </div>
                {notifications.length === 0 ? (
                  <p className="ws-muted-copy" style={{ padding: '12px 0' }}>No student revision notifications yet.</p>
                ) : (
                  <div className="ws-notif-list">
                    {notifications.map((n) => (
                      <button
                        key={n.id}
                        type="button"
                        className={`ws-notif-item ${n.is_read ? '' : 'unread'}`}
                        onClick={async () => {
                          if (!n.is_read) await markNotificationRead(n.id);
                          setNotifOpen(false);
                          await fetchNotifications();
                          navigate(`/faculty/projects/${n.project_id}`);
                        }}
                      >
                        <div className="ws-notif-item-top">
                          <strong>{n.project_title}</strong>
                          <small>{formatDateTime(n.created_at)}</small>
                        </div>
                        <p>{n.message}</p>
                      </button>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
        </header>

        <div className="ws-content">
          {error && (
            <div className="ws-alert ws-alert-error" role="alert">
              <AlertTriangle size={18} /> <span>{error}</span>
              <button onClick={() => setError('')} aria-label="Dismiss error"><X size={16} /></button>
            </div>
          )}
          {notice && (
            <div className="ws-alert ws-alert-success">
              <CheckCircle2 size={18} /> <span>{notice}</span>
              <button onClick={() => setNotice('')} aria-label="Dismiss notice" style={{ marginLeft: 'auto', background: 'none', border: 0, cursor: 'pointer' }}><X size={16} /></button>
            </div>
          )}

          {view === 'settings' ? (
            <div className="ws-page-stack">
              <div className="ws-page-heading">
                <div>
                  <span className="ws-eyebrow">PREFERENCES</span>
                  <h1>Settings</h1>
                  <p>Adjust your Faculty Portal appearance and supervision preferences.</p>
                </div>
              </div>
              <section className="ws-card">
                <div className="ws-card-heading">
                  <div>
                    <span className="ws-eyebrow">WORKSPACE</span>
                    <h2>Appearance</h2>
                  </div>
                </div>
                <div className="ws-setting-row">
                  <div className="ws-setting-icon"><Sparkles size={18} /></div>
                  <div className="ws-setting-copy">
                    <strong>Dark theme</strong>
                    <span>Use a low-light color palette for your faculty dashboard.</span>
                  </div>
                  <button
                    type="button"
                    role="switch"
                    aria-checked={darkMode}
                    aria-label="Toggle dark theme"
                    className={`ws-switch ${darkMode ? 'on' : ''}`}
                    onClick={() => setDarkMode((value) => !value)}
                  >
                    <span />
                  </button>
                </div>
              </section>
              <section className="ws-card">
                <div className="ws-card-heading">
                  <div>
                    <span className="ws-eyebrow">YOUR DATA</span>
                    <h2>Account &amp; supervision access</h2>
                  </div>
                </div>
                <p className="ws-prose">
                  Your Faculty Portal shows only student projects assigned to your faculty account ({currentUser?.email}). Milestone reviews, audit trails, and notifications are scoped to your assigned teams.
                </p>
              </section>
            </div>
          ) : projectId ? (
            detailLoading || !detail ? (
              <div className="ws-loading"><LoaderCircle className="ws-spin" size={24} /> Loading assigned project dossier…</div>
            ) : (
              <div className="ws-page-stack">
                <div className="ws-faculty-topbar">
                  <button className="ws-back-link" type="button" onClick={() => navigate('/faculty')}>
                    <ArrowLeft size={16} /> Back to Assigned Projects
                  </button>
                  <button
                    className="ws-primary-button"
                    type="button"
                    disabled={projectBriefLoading}
                    onClick={handleGenerateProjectBrief}
                  >
                    {projectBriefLoading ? <LoaderCircle className="ws-spin" size={16} /> : <Sparkles size={16} />}
                    {projectBriefLoading ? 'Generating AI summary…' : 'Generate AI Mentor Recommendations'}
                  </button>
                </div>

                <section className="ws-card ws-faculty-detail-hero">
                  <div className="ws-faculty-detail-head">
                    <div>
                      <span className="ws-eyebrow">ASSIGNED PROJECT SUPERVISION</span>
                      <h1>{detail.project.project_title}</h1>
                      <p className="ws-prose">{detail.project.description}</p>
                    </div>
                    <div className="ws-faculty-health-pill-group">
                      <span className={`ws-health-badge ${healthBadgeClass(detail.project.health_status)}`}>
                        {detail.project.health_status}
                      </span>
                      <span className="ws-health-score-chip">Health Score {detail.project.health_score}/100</span>
                    </div>
                  </div>
                  <div className="ws-info-grid">
                    <div className="ws-info-item"><span><UserRound size={16} /></span><div><small>Student / Lead</small><strong>{detail.student_profile?.name} ({detail.student_profile?.email})</strong></div></div>
                    <div className="ws-info-item"><span><UsersRound size={16} /></span><div><small>Team Size &amp; Dept</small><strong>{detail.project.team_size || 1} member(s) · {detail.project.department || detail.student_profile?.department || '—'}</strong></div></div>
                    <div className="ws-info-item"><span><Gauge size={16} /></span><div><small>Completion</small><strong>{detail.project.completion_percentage}% ({detail.project.completed_tasks}/{detail.project.total_tasks} milestones)</strong></div></div>
                    <div className="ws-info-item"><span><CalendarDays size={16} /></span><div><small>Created / Updated</small><strong>{formatDate(detail.project.created_at)} · {formatDate(detail.project.updated_at)}</strong></div></div>
                    <div className="ws-info-item"><span><Cpu size={16} /></span><div><small>Technology Stack</small><strong>{(detail.blueprint?.technology?.backend || []).concat(detail.blueprint?.technology?.frontend || []).slice(0, 4).join(', ') || 'See Blueprint'}</strong></div></div>
                    <div className="ws-info-item"><span><ClipboardCheck size={16} /></span><div><small>Pending Reviews</small><strong>{detail.project.pending_review_count} milestone(s)</strong></div></div>
                  </div>
                </section>

                {projectBrief && (
                  <section className="ws-card ws-faculty-summary-card">
                    <div className="ws-card-heading">
                      <div>
                        <span className="ws-eyebrow">AI MENTOR RECOMMENDATIONS · {projectBrief.summary_source === 'ai' ? 'AI GENERATED' : 'DETERMINISTIC'}</span>
                        <h2>Supervision Brief</h2>
                      </div>
                    </div>
                    <p className="ws-prose">{projectBrief.executive_summary}</p>
                    <div className="ws-form-two" style={{ marginTop: 14 }}>
                      <div>
                        <h3>Strengths</h3>
                        <ul className="ws-faculty-list">{(projectBrief.strengths || []).map((s, i) => <li key={i}><CheckCircle2 size={15} /> {s}</li>)}</ul>
                      </div>
                      <div>
                        <h3>Recommended Mentor Actions</h3>
                        <ul className="ws-faculty-list">{(projectBrief.recommended_mentor_actions || []).map((a, i) => <li key={i}><ArrowRight size={15} /> {a}</li>)}</ul>
                      </div>
                    </div>
                  </section>
                )}

                <nav className="ws-project-tabs" aria-label="Supervision tabs">
                  <button className={detailTab === 'milestones' ? 'selected' : ''} onClick={() => setDetailTab('milestones')}>
                    <ClipboardCheck size={16} /> Milestones &amp; Reviews ({detail.reviews?.length || 0})
                  </button>
                  <button className={detailTab === 'blueprint' ? 'selected' : ''} onClick={() => setDetailTab('blueprint')}>
                    <BookOpen size={16} /> Blueprint &amp; Risks
                  </button>
                  <button className={detailTab === 'progress' ? 'selected' : ''} onClick={() => setDetailTab('progress')}>
                    <Activity size={16} /> Student Updates &amp; Check-ins
                  </button>
                </nav>

                {detailTab === 'milestones' && (
                  <div className="ws-dashboard-grid">
                    <section className="ws-card">
                      <div className="ws-card-heading">
                        <div>
                          <span className="ws-eyebrow">WEEK-WISE MILESTONE PLAN</span>
                          <h2>Milestones ({detail.weekly_milestones?.length || 0})</h2>
                        </div>
                      </div>
                      <div className="ws-faculty-milestone-list">
                        {(detail.weekly_milestones || []).map((m) => {
                          const rev = m.faculty_review;
                          return (
                            <div className={`ws-faculty-milestone-row status-${m.status || 'pending'}`} key={m.week_number}>
                              <span className="ws-faculty-week-tag">W{String(m.week_number).padStart(2, '0')}</span>
                              <div>
                                <strong>{m.milestone_title}</strong>
                                <small>
                                  Student status: {m.status || 'pending'} · Target: {formatDate(m.expected_completion_date)}
                                </small>
                                {rev && (
                                  <div style={{ marginTop: 6, display: 'flex', flexWrap: 'wrap', gap: 6, alignItems: 'center' }}>
                                    <span className={`ws-health-badge ${reviewBadgeClass(rev.review_status)}`}>
                                      {rev.review_status}
                                    </span>
                                    {rev.needs_faculty_rereview && (
                                      <span className="ws-health-badge needs-attention">Student updated — needs re-review</span>
                                    )}
                                  </div>
                                )}
                              </div>
                              <button
                                type="button"
                                className="ws-secondary-button"
                                onClick={() => handleSelectMilestoneForReview(m)}
                              >
                                {rev ? 'Update Review' : 'Review'}
                              </button>
                            </div>
                          );
                        })}
                      </div>
                    </section>

                    <div className="ws-page-stack">
                      <section className="ws-card">
                        <div className="ws-card-heading">
                          <div>
                            <span className="ws-eyebrow">FACULTY REVIEW &amp; FEEDBACK FORM</span>
                            <h2>{editingReviewId ? `Update Review · Milestone ${reviewWeek}` : `Submit Review · Milestone ${reviewWeek}`}</h2>
                          </div>
                        </div>
                        <form onSubmit={handleSubmitReview} className="ws-page-stack" style={{ gap: 12 }}>
                          <div className="ws-form-two">
                            <label className="ws-field">
                              <span>Milestone <b>*</b></span>
                              <select
                                value={reviewWeek}
                                onChange={(e) => {
                                  const w = Number(e.target.value);
                                  const m = (detail.weekly_milestones || []).find((x) => x.week_number === w);
                                  if (m) handleSelectMilestoneForReview(m);
                                  else setReviewWeek(w);
                                }}
                                disabled={Boolean(editingReviewId)}
                              >
                                {(detail.weekly_milestones || []).map((m) => (
                                  <option key={m.week_number} value={m.week_number}>
                                    Week {m.week_number}: {m.milestone_title}
                                  </option>
                                ))}
                              </select>
                            </label>
                            <label className="ws-field">
                              <span>Review status <b>*</b></span>
                              <select value={reviewStatus} onChange={(e) => setReviewStatus(e.target.value)}>
                                {REVIEW_STATUSES.map((st) => <option key={st} value={st}>{st}</option>)}
                              </select>
                            </label>
                          </div>

                          <label className="ws-field">
                            <span>Review comments <b>*</b></span>
                            <textarea
                              className="ws-textarea"
                              rows="3"
                              required
                              value={reviewComments}
                              onChange={(e) => setReviewComments(e.target.value)}
                              placeholder="Evaluate student progress, deliverables, and completeness..."
                            />
                          </label>
                          <label className="ws-field">
                            <span>Suggestions for improvement</span>
                            <textarea
                              className="ws-textarea"
                              rows="2"
                              value={reviewSuggestions}
                              onChange={(e) => setReviewSuggestions(e.target.value)}
                              placeholder="Actionable next steps or architectural guidance..."
                            />
                          </label>
                          <label className="ws-field">
                            <span>Technical issues identified</span>
                            <textarea
                              className="ws-textarea"
                              rows="2"
                              value={reviewIssues}
                              onChange={(e) => setReviewIssues(e.target.value)}
                              placeholder="Bugs, model accuracy gaps, missing tests, or security concerns..."
                            />
                          </label>

                          <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'center', gap: 10 }}>
                            <small className="ws-muted-copy">Reviewer: {currentUser?.name} · Auto-notifies student</small>
                            <div style={{ display: 'flex', gap: 8 }}>
                              {editingReviewId && (
                                <button
                                  type="button"
                                  className="ws-secondary-button"
                                  onClick={() => {
                                    setEditingReviewId(null);
                                    setReviewComments('');
                                    setReviewSuggestions('');
                                    setReviewIssues('');
                                  }}
                                >
                                  Cancel edit
                                </button>
                              )}
                              <button className="ws-primary-button" type="submit" disabled={submittingReview}>
                                {submittingReview ? <LoaderCircle className="ws-spin" size={16} /> : <Send size={16} />}
                                {submittingReview ? 'Saving review…' : editingReviewId ? 'Save Updated Review' : 'Submit Faculty Review'}
                              </button>
                            </div>
                          </div>
                        </form>
                      </section>

                      <section className="ws-card">
                        <div className="ws-card-heading">
                          <div>
                            <span className="ws-eyebrow">TWO-WAY FEEDBACK &amp; AUDIT TRAIL</span>
                            <h2>Review History &amp; Student Responses</h2>
                          </div>
                        </div>

                        {(detail.review_messages || []).length > 0 ? (
                          <div className="ws-page-stack" style={{ gap: 10 }}>
                            {detail.review_messages.map((msg) => (
                              <div className="ws-result-panel" key={msg.id} style={{ marginTop: 0 }}>
                                <div className="ws-faculty-checkin-head">
                                  <strong>
                                    <MessageSquare size={14} style={{ verticalAlign: 'middle', marginRight: 6 }} />
                                    Week {msg.week_number} · {msg.sender_name} ({msg.sender_role === 'faculty' ? 'Faculty' : 'Student'})
                                  </strong>
                                  <small className="ws-muted-copy">{formatDateTime(msg.created_at)}</small>
                                </div>
                                <p className="ws-prose" style={{ marginTop: 6, whiteSpace: 'pre-wrap' }}>{msg.message}</p>
                                {msg.revised_work_notes && (
                                  <p className="ws-muted-copy" style={{ marginTop: 6 }}>
                                    <strong>Revised work submitted:</strong> {msg.revised_work_notes}
                                  </p>
                                )}
                              </div>
                            ))}
                          </div>
                        ) : (
                          <p className="ws-muted-copy">No reviews or student feedback messages recorded yet.</p>
                        )}

                        {(detail.reviews || []).some((r) => (r.audit_logs || []).length > 1) && (
                          <div style={{ marginTop: 18 }}>
                            <h3><History size={15} style={{ verticalAlign: 'middle', marginRight: 6 }} /> Audit Trail</h3>
                            {(detail.reviews || []).map((rev) => (
                              (rev.audit_logs || []).map((log) => (
                                <p className="ws-muted-copy" key={log.id} style={{ marginTop: 6 }}>
                                  Week {rev.week_number} ({log.action}) by {log.changed_by_name}: {log.previous_status ? `${log.previous_status} -> ` : ''}{log.new_status} · {formatDateTime(log.changed_at)}
                                </p>
                              ))
                            ))}
                          </div>
                        )}
                      </section>
                    </div>
                  </div>
                )}

                {detailTab === 'blueprint' && (
                  <div className="ws-page-stack">
                    <div className="ws-dashboard-grid">
                      <section className="ws-card">
                        <div className="ws-card-heading"><div><span className="ws-eyebrow">SCOPE &amp; OBJECTIVES</span><h2>Project Blueprint</h2></div></div>
                        <p className="ws-prose"><strong>Problem Statement:</strong> {detail.blueprint?.feasibility?.problem_statement || '—'}</p>
                        <p className="ws-prose" style={{ marginTop: 10 }}><strong>Objective:</strong> {detail.blueprint?.scope?.project_objective || '—'}</p>
                        <p className="ws-prose" style={{ marginTop: 10 }}><strong>Feasibility:</strong> {detail.blueprint?.feasibility?.feasibility || '—'} ({detail.blueprint?.feasibility?.complexity || '—'})</p>
                        <p className="ws-prose" style={{ marginTop: 8 }}>{detail.blueprint?.feasibility?.reasoning}</p>
                      </section>
                      <section className="ws-card">
                        <div className="ws-card-heading"><div><span className="ws-eyebrow">TECHNOLOGY STACK</span><h2>Architecture &amp; Rationale</h2></div></div>
                        <p className="ws-prose">{detail.blueprint?.technology?.rationale || detail.blueprint?.technology?.reasoning || '—'}</p>
                        <ul className="ws-faculty-list" style={{ marginTop: 10 }}>
                          <li><Cpu size={15} /> <strong>Frontend:</strong> {(detail.blueprint?.technology?.frontend || []).join(', ') || '—'}</li>
                          <li><Cpu size={15} /> <strong>Backend:</strong> {(detail.blueprint?.technology?.backend || []).join(', ') || '—'}</li>
                          <li><Cpu size={15} /> <strong>Database:</strong> {(detail.blueprint?.technology?.database || []).join(', ') || '—'}</li>
                          <li><Cpu size={15} /> <strong>AI / ML:</strong> {(detail.blueprint?.technology?.ai_ml || []).join(', ') || '—'}</li>
                        </ul>
                      </section>
                    </div>
                    <section className="ws-card">
                      <div className="ws-card-heading"><div><span className="ws-eyebrow">RISK ASSESSMENT</span><h2>Identified Risks &amp; Mitigations</h2></div></div>
                      {(detail.blueprint?.risk?.risks || []).length ? (
                        <div className="ws-faculty-attention-grid">
                          {detail.blueprint.risk.risks.map((r, idx) => (
                            <div className="ws-result-panel" key={idx} style={{ marginTop: 0 }}>
                              <div className="ws-faculty-checkin-head">
                                <strong>{r.risk}</strong>
                                <span className={`ws-severity ${String(r.impact || 'medium').toLowerCase()}`}>{r.impact} impact</span>
                              </div>
                              <p className="ws-muted-copy" style={{ marginTop: 6 }}><strong>Mitigation:</strong> {r.mitigation}</p>
                              <p className="ws-muted-copy"><strong>Contingency:</strong> {r.contingency_plan}</p>
                            </div>
                          ))}
                        </div>
                      ) : <p className="ws-muted-copy">No risks recorded.</p>}
                    </section>
                  </div>
                )}

                {detailTab === 'progress' && (
                  <div className="ws-dashboard-grid">
                    <section className="ws-card">
                      <div className="ws-card-heading"><div><span className="ws-eyebrow">STUDENT CHECK-INS</span><h2>Weekly Check-in History</h2></div></div>
                      {(detail.weekly_checkins || []).length ? (
                        [...detail.weekly_checkins].reverse().map((entry, idx) => (
                          <div className="ws-result-panel" key={idx} style={{ marginTop: idx ? 12 : 0 }}>
                            <div className="ws-faculty-checkin-head">
                              <strong>{formatDate(entry.submitted_at)}</strong>
                              <span className={`ws-health-badge ${entry.confidence <= 2 ? 'at-risk' : entry.confidence === 3 ? 'needs-attention' : 'on-track'}`}>
                                Confidence: {entry.confidence}/5
                              </span>
                            </div>
                            <p className="ws-muted-copy" style={{ marginTop: 6 }}><strong>Completed:</strong> {(entry.completed_this_week || []).join('; ') || 'None'}</p>
                            <p className="ws-muted-copy"><strong>Blockers:</strong> {(entry.reported_blockers || []).join('; ') || 'None'}</p>
                          </div>
                        ))
                      ) : <p className="ws-muted-copy">No weekly check-ins submitted yet.</p>}
                    </section>

                    <section className="ws-card">
                      <div className="ws-card-heading"><div><span className="ws-eyebrow">PROGRESS &amp; DOCUMENTS</span><h2>Progress Reports</h2></div></div>
                      {detail.latest_progress_analysis ? (
                        <div className="ws-result-panel" style={{ marginTop: 0 }}>
                          <strong>Latest Progress Analysis</strong>
                          <p className="ws-prose" style={{ marginTop: 6 }}>{detail.latest_progress_analysis.summary}</p>
                        </div>
                      ) : <p className="ws-muted-copy">No progress analysis recorded yet.</p>}
                      <h3 style={{ marginTop: 16 }}>Generated Documents ({detail.generated_documents?.length || 0})</h3>
                      {(detail.generated_documents || []).length ? (
                        <ul className="ws-faculty-list">
                          {detail.generated_documents.map((doc, idx) => (
                            <li key={idx}><FileText size={15} /> {doc.title || doc.document_type} ({doc.document_type}) · {formatDate(doc.generated_at)}</li>
                          ))}
                        </ul>
                      ) : <p className="ws-muted-copy">No academic documents generated yet.</p>}
                    </section>
                  </div>
                )}
              </div>
            )
          ) : (
            <div className="ws-page-stack">
              <section className="ws-card ws-faculty-hero">
                <div className="ws-faculty-hero-copy">
                  <span className="ws-eyebrow">FACULTY SUPERVISION DASHBOARD</span>
                  <h1>Welcome, {currentUser?.name || 'Faculty Mentor'}</h1>
                  <p>
                    Monitor your assigned student projects, review milestone submissions, send structured revision feedback, and view AI-generated portfolio summaries.
                  </p>
                </div>
                <div className="ws-faculty-hero-actions">
                  <button
                    className="ws-primary-button"
                    type="button"
                    onClick={handleGeneratePortfolioSummary}
                    disabled={summaryLoading || projects.length === 0}
                  >
                    {summaryLoading ? <LoaderCircle className="ws-spin" size={16} /> : <Bot size={16} />}
                    {summaryLoading ? 'Generating summary…' : 'Generate AI Mentor Summary'}
                  </button>
                </div>
              </section>

              <div className="ws-stats-grid">
                <article className="ws-stat-card">
                  <div className="ws-stat-icon"><FolderKanban size={19} /></div>
                  <div className="ws-stat-label">Assigned projects</div>
                  <div className="ws-stat-value">{overview.total_assigned_projects ?? 0}</div>
                  <div className="ws-stat-note">{overview.total_student_teams ?? 0} student team(s)</div>
                </article>
                <article className="ws-stat-card">
                  <div className="ws-stat-icon blue"><Activity size={19} /></div>
                  <div className="ws-stat-label">In progress</div>
                  <div className="ws-stat-value">{overview.projects_in_progress ?? 0}</div>
                  <div className="ws-stat-note">{overview.projects_completed ?? 0} completed</div>
                </article>
                <article className="ws-stat-card">
                  <div className="ws-stat-icon orange"><ShieldAlert size={19} /></div>
                  <div className="ws-stat-label">Requiring attention</div>
                  <div className="ws-stat-value">{overview.projects_requiring_attention ?? 0}</div>
                  <div className="ws-stat-note">{overview.at_risk_count ?? 0} at risk</div>
                </article>
                <article className="ws-stat-card">
                  <div className="ws-stat-icon violet"><ClipboardCheck size={19} /></div>
                  <div className="ws-stat-label">Pending reviews</div>
                  <div className="ws-stat-value">{overview.pending_milestone_reviews ?? 0}</div>
                  <div className="ws-stat-note">Milestones awaiting feedback</div>
                </article>
                <article className="ws-stat-card">
                  <div className="ws-stat-icon"><MessageSquare size={19} /></div>
                  <div className="ws-stat-label">Recent student updates</div>
                  <div className="ws-stat-value">{overview.recent_student_updates ?? 0}</div>
                  <div className="ws-stat-note">Replies &amp; revised work</div>
                </article>
                <article className="ws-stat-card">
                  <div className="ws-stat-icon"><Gauge size={19} /></div>
                  <div className="ws-stat-label">Average completion</div>
                  <div className="ws-stat-value">{overview.average_completion ?? 0}%</div>
                  <div className="ws-stat-note">{overview.total_overdue_milestones ?? 0} overdue milestone(s)</div>
                </article>
              </div>

              {portfolioSummary && (
                <section className="ws-card ws-faculty-summary-card">
                  <div className="ws-card-heading">
                    <div>
                      <span className="ws-eyebrow">AUTO-GENERATED PORTFOLIO SUMMARY · {portfolioSummary.summary_source === 'ai' ? 'AI GENERATED' : 'DETERMINISTIC FALLBACK'}</span>
                      <h2>Faculty Mentor Digest</h2>
                    </div>
                  </div>
                  <p className="ws-prose">{portfolioSummary.portfolio_summary}</p>
                  {(portfolioSummary.attention_required || []).length > 0 && (
                    <div className="ws-faculty-attention-grid" style={{ marginTop: 14 }}>
                      {portfolioSummary.attention_required.map((item, idx) => (
                        <article className="ws-result-panel" key={idx} style={{ marginTop: 0 }}>
                          <strong>{item.project_title}</strong>
                          <p className="ws-muted-copy" style={{ marginTop: 6 }}>{item.reason}</p>
                          <p className="ws-prose" style={{ marginTop: 6 }}><strong>Follow-up:</strong> {item.suggested_follow_up}</p>
                          {item.project_id && (
                            <button className="ws-inline-link" type="button" onClick={() => navigate(`/faculty/projects/${item.project_id}`)}>
                              Open supervision page <ArrowRight size={14} />
                            </button>
                          )}
                        </article>
                      ))}
                    </div>
                  )}
                </section>
              )}

              <section className="ws-card">
                <div className="ws-card-heading">
                  <div>
                    <span className="ws-eyebrow">ASSIGNED STUDENT TEAMS</span>
                    <h2>Assigned Projects</h2>
                  </div>
                </div>
                <div className="ws-faculty-filter-bar ws-faculty-filter-bar-4">
                  <form
                    className="ws-faculty-search"
                    onSubmit={(e) => { e.preventDefault(); fetchDashboard(filters); }}
                  >
                    <Search size={16} />
                    <input
                      aria-label="Search assigned projects"
                      placeholder="Search by project title, student, or domain…"
                      value={filters.search}
                      onChange={(e) => setFilters((p) => ({ ...p, search: e.target.value }))}
                    />
                    <button className="ws-secondary-button" type="submit">Search</button>
                  </form>
                  <select
                    aria-label="Filter by health status"
                    value={filters.health_status}
                    onChange={(e) => setFilters((p) => ({ ...p, health_status: e.target.value }))}
                  >
                    <option value="">All health statuses</option>
                    <option value="On track">On track</option>
                    <option value="Needs attention">Needs attention</option>
                    <option value="At risk">At risk</option>
                  </select>
                  <select
                    aria-label="Filter by department"
                    value={filters.department}
                    onChange={(e) => setFilters((p) => ({ ...p, department: e.target.value }))}
                  >
                    <option value="">All departments</option>
                    {(dashboard?.available_departments || []).map((dept) => <option key={dept} value={dept}>{dept}</option>)}
                  </select>
                  <select
                    aria-label="Sort projects"
                    value={filters.sort_by}
                    onChange={(e) => setFilters((p) => ({ ...p, sort_by: e.target.value }))}
                  >
                    <option value="updated_desc">Last updated</option>
                    <option value="completion_asc">Lowest completion</option>
                    <option value="completion_desc">Highest completion</option>
                    <option value="health_score_asc">Needs attention first</option>
                    <option value="created_desc">Newest created</option>
                  </select>
                </div>

                {loading ? (
                  <div className="ws-loading"><LoaderCircle className="ws-spin" size={22} /> Loading assigned projects…</div>
                ) : projects.length === 0 ? (
                  <div className="ws-empty" style={{ minHeight: 220, marginTop: 16 }}>
                    <div className="ws-empty-icon"><FolderKanban size={22} /></div>
                    <h2>No projects assigned yet</h2>
                    <p>When students select you as their Project Guide during project creation, their projects will appear here automatically.</p>
                  </div>
                ) : (
                  <div className="ws-faculty-project-list">
                    {projects.map((item) => (
                      <article className="ws-faculty-project-card" key={item.project_id}>
                        <div className="ws-faculty-project-main">
                          <div className="ws-faculty-project-title-row">
                            <h3>{item.project_title}</h3>
                            <span className={`ws-health-badge ${healthBadgeClass(item.health_status)}`}>{item.health_status}</span>
                            {item.pending_review_count > 0 && (
                              <span className="ws-health-score-chip">{item.pending_review_count} review pending</span>
                            )}
                          </div>
                          <p className="ws-prose" style={{ margin: '4px 0 6px' }}>{item.description}</p>
                          <p className="ws-muted-copy">
                            Student: <strong>{item.student_name || 'Student'}</strong> ({item.team_size || 1} member(s)) · Created {formatDate(item.created_at)} · Updated {formatDate(item.updated_at)}
                          </p>
                          <p className="ws-muted-copy">
                            Current milestone: <strong>{item.next_milestone || 'All milestones complete'}</strong>
                          </p>
                        </div>

                        <div className="ws-faculty-project-metrics">
                          <div>
                            <small>Completion</small>
                            <strong>{item.completion_percentage}%</strong>
                            <span className="ws-mini-track" style={{ width: '100%' }}><i style={{ width: `${item.completion_percentage}%` }} /></span>
                          </div>
                          <div>
                            <small>Milestones</small>
                            <strong>{item.completed_tasks}/{item.total_tasks}</strong>
                            <span className="ws-muted-copy">{item.overdue_tasks} overdue</span>
                          </div>
                          <div>
                            <small>Review Status</small>
                            <strong>{item.latest_review_status || 'Unreviewed'}</strong>
                            <span className="ws-muted-copy">Score {item.health_score}/100</span>
                          </div>
                          <button
                            className="ws-primary-button"
                            type="button"
                            onClick={() => navigate(`/faculty/projects/${item.project_id}`)}
                          >
                            Supervise <ArrowRight size={15} />
                          </button>
                        </div>
                      </article>
                    ))}
                  </div>
                )}
              </section>

              {recentUpdates.length > 0 && (
                <section className="ws-card">
                  <div className="ws-card-heading"><div><span className="ws-eyebrow">ACTIVITY STREAM</span><h2>Recently Submitted Student Updates</h2></div></div>
                  <div className="ws-faculty-milestone-list">
                    {recentUpdates.map((upd) => (
                      <div className="ws-faculty-milestone-row" key={upd.id}>
                        <span className="ws-faculty-week-tag">W{String(upd.week_number).padStart(2, '0')}</span>
                        <div>
                          <strong>{upd.student_name} · {upd.project_title}</strong>
                          <small>{upd.message} ({formatDateTime(upd.created_at)})</small>
                        </div>
                        <button className="ws-secondary-button" type="button" onClick={() => navigate(`/faculty/projects/${upd.project_id}`)}>
                          Review
                        </button>
                      </div>
                    ))}
                  </div>
                </section>
              )}
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
