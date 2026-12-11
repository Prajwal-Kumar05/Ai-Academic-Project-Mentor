import React, { useCallback, useEffect, useRef, useState } from 'react';
import {
  ArrowRight,
  ChevronDown,
  FileCheck2,
  FileText,
  FolderKanban,
  GraduationCap,
  LayoutDashboard,
  ListChecks,
  MessageSquare,
  ShieldAlert,
  Sparkles,
  TrendingUp,
  User,
  Users,
  X
} from 'lucide-react';
import { useOnboarding } from '../context/OnboardingContext';
import { clearSession, getStoredSession, isTokenValid } from '../services/auth';
import NextstepLogo from '../components/common/NextstepLogo';
import './LandingPage.css';

const EXAMPLE_IDEAS = [
  {
    label: 'Smart Campus Energy Monitor',
    text: 'A web dashboard that tracks classroom electricity usage with IoT sensors and flags idle lab equipment to reduce campus energy waste.'
  },
  {
    label: 'AI Exam Prep Assistant',
    text: 'An academic study companion that turns lecture notes into structured revision schedules, topic quizzes, and weak-area summaries.'
  },
  {
    label: 'Automated Attendance Tracker',
    text: 'A department portal for logging lab attendance via QR check-in, generating weekly shortage alerts, and exporting faculty reports.'
  }
];

const PIPELINE_STEPS = [
  {
    id: 'feasibility',
    num: '1',
    title: 'Feasibility',
    summary: 'Verdict, skill fit, and effort estimate',
    badge: 'Example Output · Feasibility',
    metrics: [
      { label: 'Verdict', value: 'High Fit (88%)' },
      { label: 'Estimated Effort', value: '8 Weeks · 2–3 hrs/day' },
      { label: 'Skill Alignment', value: 'Strong match for React & Python' }
    ],
    body: 'Your idea is well-scoped for an academic capstone cycle. Core sensor ingestion and dashboard reporting can be built cleanly without specialized hardware bottlenecks.'
  },
  {
    id: 'scope',
    num: '2',
    title: 'Scope',
    summary: 'Core requirements and project boundaries',
    badge: 'Example Output · Scope',
    metrics: [
      { label: 'In Scope', value: 'Auth, Blueprint Engine, Milestone Tracker' },
      { label: 'Out of Scope', value: 'Native mobile app, billing gateway' },
      { label: 'Primary Deliverable', value: 'Working web app + project report' }
    ],
    body: 'Keeps the team focused on a demonstrable MVP for faculty review while deferring non-essential integrations to post-capstone iterations.'
  },
  {
    id: 'tech',
    num: '3',
    title: 'Tech Stack',
    summary: 'Recommended technologies per layer',
    badge: 'Example Output · Tech Stack',
    metrics: [
      { label: 'Frontend', value: 'React + Vite' },
      { label: 'Backend API', value: 'FastAPI (Python)' },
      { label: 'Database', value: 'PostgreSQL / SQLite' }
    ],
    body: 'Selected for rapid prototyping, typed API validation, and straightforward deployment during final-year evaluations.'
  },
  {
    id: 'timeline',
    num: '4',
    title: 'Timeline',
    summary: 'Eight-week illustrative roadmap',
    badge: 'Example Output · Timeline',
    metrics: [
      { label: 'Weeks 1–2', value: 'Requirements, schema & UI shell' },
      { label: 'Weeks 3–5', value: 'Core APIs, AI workflow & integration' },
      { label: 'Weeks 6–8', value: 'Testing, review fixes & documentation' }
    ],
    body: 'Each milestone maps to weekly check-ins so students and faculty mentors share a clear view of execution pace.'
  },
  {
    id: 'risks',
    num: '5',
    title: 'Risks',
    summary: 'Potential blockers and mitigation steps',
    badge: 'Example Output · Risks',
    metrics: [
      { label: 'Primary Risk', value: 'External API latency or scope creep' },
      { label: 'Severity', value: 'Moderate (Monitor in Week 4)' },
      { label: 'Mitigation', value: 'Lock MVP scope & add fallback states' }
    ],
    body: 'Flags schedule and integration risks early with concrete preventive actions before milestone deadlines slip.'
  }
];

const STUDENT_SAMPLE_PROJECTS = [
  { name: 'Smart Campus Energy', progress: 78, status: 'In Progress', tone: 'indigo' },
  { name: 'AI Study Planner', progress: 92, status: 'On Track', tone: 'green' },
  { name: 'Lab Inventory App', progress: 34, status: 'Planning', tone: 'muted' }
];

const FACULTY_SAMPLE_TEAMS = [
  { name: 'Team Alpha · CSE', progress: 84, status: 'On Track', tone: 'green' },
  { name: 'Team Nova · IT', progress: 48, status: 'Needs Attention', tone: 'amber' },
  { name: 'Team Orbit · ECE', progress: 76, status: 'On Track', tone: 'green' }
];

const FEATURES = [
  {
    icon: Sparkles,
    title: 'AI Project Blueprints',
    description: 'Turn a rough idea into a structured feasibility, scope, and tech plan.'
  },
  {
    icon: TrendingUp,
    title: 'Progress Tracking',
    description: 'Update weekly milestones and keep your execution schedule on track.'
  },
  {
    icon: ShieldAlert,
    title: 'Risk Analysis',
    description: 'Surface potential technical blockers early with practical mitigations.'
  },
  {
    icon: FileText,
    title: 'Smart Documentation',
    description: 'Generate structured synopses, methodologies, and progress reports.'
  }
];

const FAQS = [
  {
    q: 'How does AI project mentoring work?',
    a: 'After you submit your project details (title, description, domain, department, tech stack, and duration), NEXTSTEP AI generates a structured blueprint with feasibility, scope, tech stack, risks, and weekly milestones, and provides a project-scoped AI mentor chat.'
  },
  {
    q: 'How can faculty members access their accounts?',
    a: 'Faculty mentors can register or sign in through the dedicated Faculty Portal (/faculty/login or /faculty/signup) to view assigned student projects, monitor progress, and submit milestone reviews.'
  },
  {
    q: 'Can I track my project milestones?',
    a: 'Yes. Each project includes a week-wise milestone roadmap where you can update milestone statuses (pending, in progress, or completed), track overall completion, and read faculty review feedback.'
  },
  {
    q: 'Who can see my project information?',
    a: 'Your projects are scoped to your authenticated student account. When you assign a registered faculty guide to your project, that assigned mentor can view the project details and submit milestone reviews.'
  },
  {
    q: 'Is my project data secure?',
    a: 'Passwords are hashed using Argon2, API sessions are authenticated with signed JWT bearer tokens, and backend endpoints enforce user-ownership and role-based access checks.'
  }
];

const prefersReducedMotion = () =>
  typeof window !== 'undefined' &&
  Boolean(window.matchMedia?.('(prefers-reduced-motion: reduce)').matches);

function useRevealOnce(threshold = 0.14) {
  const ref = useRef(null);
  const [visible, setVisible] = useState(() => {
    if (typeof window === 'undefined') return true;
    return prefersReducedMotion() || !('IntersectionObserver' in window);
  });

  useEffect(() => {
    if (visible) return undefined;
    const node = ref.current;
    if (!node || !('IntersectionObserver' in window)) {
      setVisible(true);
      return undefined;
    }
    const observer = new IntersectionObserver(
      (entries) => {
        if (entries[0]?.isIntersecting) {
          setVisible(true);
          observer.disconnect();
        }
      },
      { threshold }
    );
    observer.observe(node);
    return () => observer.disconnect();
  }, [visible, threshold]);

  return [ref, visible];
}

export default function LandingPage() {
  const {
    currentUser,
    goToLanding,
    goToLogin,
    goToSignup,
    goToDashboard,
    goToFacultyLogin,
    goToFacultySignup
  } = useOnboarding();

  const [ideaInput, setIdeaInput] = useState(() => {
    if (typeof window === 'undefined') return '';
    try {
      return sessionStorage.getItem('acad_pending_idea') || '';
    } catch {
      return '';
    }
  });
  const [activeStepIndex, setActiveStepIndex] = useState(0);
  const [openFaqIndex, setOpenFaqIndex] = useState(0);
  const [activeSection, setActiveSection] = useState(null);
  const [isNavScrolled, setIsNavScrolled] = useState(() =>
    typeof window !== 'undefined' ? window.scrollY > 24 : false
  );

  const [activeModal, setActiveModal] = useState(null); // 'login' | 'signup' | 'blueprint-auth' | null
  const [isLoginClosing, setIsLoginClosing] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const loginCloseTimerRef = useRef(null);
  const navWrapRef = useRef(null);
  const mobileToggleRef = useRef(null);

  const [stripRef, stripVisible] = useRevealOnce(0.2);
  const [howRef, howVisible] = useRevealOnce(0.14);
  const [dashRef, dashVisible] = useRevealOnce(0.14);
  const [featRef, featVisible] = useRevealOnce(0.14);
  const [faqRef, faqVisible] = useRevealOnce(0.14);
  const [ctaRef, ctaVisible] = useRevealOnce(0.16);

  const clearLoginCloseTimer = useCallback(() => {
    if (loginCloseTimerRef.current) {
      clearTimeout(loginCloseTimerRef.current);
      loginCloseTimerRef.current = null;
    }
  }, []);

  const closeLoginModal = useCallback(() => {
    if (activeModal !== 'login' || isLoginClosing) return;
    if (prefersReducedMotion()) {
      setActiveModal(null);
      setIsLoginClosing(false);
      return;
    }
    setIsLoginClosing(true);
    clearLoginCloseTimer();
    loginCloseTimerRef.current = setTimeout(() => {
      setActiveModal(null);
      setIsLoginClosing(false);
      loginCloseTimerRef.current = null;
    }, 180);
  }, [activeModal, isLoginClosing, clearLoginCloseTimer]);

  useEffect(() => clearLoginCloseTimer, [clearLoginCloseTimer]);

  // Compact floating pill navbar on scroll
  useEffect(() => {
    const onScroll = () => {
      setIsNavScrolled(window.scrollY > 24);
    };
    onScroll();
    window.addEventListener('scroll', onScroll, { passive: true });
    return () => window.removeEventListener('scroll', onScroll);
  }, []);

  // Highlight active section in navbar
  useEffect(() => {
    if (typeof window === 'undefined' || !('IntersectionObserver' in window)) return undefined;
    const sectionIds = ['how', 'dash', 'feat', 'faq'];
    const elements = sectionIds.map((id) => document.getElementById(id)).filter(Boolean);
    if (elements.length === 0) return undefined;

    const observer = new IntersectionObserver(
      (entries) => {
        const visibleEntry = entries
          .filter((entry) => entry.isIntersecting)
          .sort((a, b) => b.intersectionRatio - a.intersectionRatio)[0];
        if (visibleEntry) {
          setActiveSection(visibleEntry.target.id);
        }
      },
      { rootMargin: '-25% 0px -55% 0px', threshold: [0.1, 0.35] }
    );

    elements.forEach((el) => observer.observe(el));
    return () => observer.disconnect();
  }, []);

  // Prevent background scrolling while login or blueprint-auth modal is open
  useEffect(() => {
    if (activeModal !== 'login' && activeModal !== 'blueprint-auth') return undefined;
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    return () => {
      document.body.style.overflow = previousOverflow;
    };
  }, [activeModal]);

  // Close active modal or mobile menu on Escape key press
  useEffect(() => {
    if (!activeModal && !mobileMenuOpen) return undefined;
    const handleKeyDown = (event) => {
      if (event.key === 'Escape') {
        if (activeModal === 'login') {
          closeLoginModal();
        } else if (activeModal) {
          setActiveModal(null);
        } else if (mobileMenuOpen) {
          setMobileMenuOpen(false);
          mobileToggleRef.current?.focus();
        }
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [activeModal, mobileMenuOpen, closeLoginModal]);

  // Close mobile menu when clicking outside or resizing to desktop
  useEffect(() => {
    if (!mobileMenuOpen) return undefined;
    const handleOutside = (event) => {
      if (navWrapRef.current && !navWrapRef.current.contains(event.target)) {
        setMobileMenuOpen(false);
      }
    };
    const handleResize = () => {
      if (window.innerWidth >= 768) {
        setMobileMenuOpen(false);
      }
    };
    document.addEventListener('mousedown', handleOutside);
    document.addEventListener('touchstart', handleOutside, { passive: true });
    window.addEventListener('resize', handleResize);
    return () => {
      document.removeEventListener('mousedown', handleOutside);
      document.removeEventListener('touchstart', handleOutside);
      window.removeEventListener('resize', handleResize);
    };
  }, [mobileMenuOpen]);

  const openLoginModal = () => {
    setMobileMenuOpen(false);
    clearLoginCloseTimer();
    setIsLoginClosing(false);
    setActiveModal('login');
  };

  const openSignupModal = () => {
    setMobileMenuOpen(false);
    clearLoginCloseTimer();
    setIsLoginClosing(false);
    setActiveModal('signup');
  };

  const closeModal = () => {
    setActiveModal(null);
  };

  const scrollToSection = (event, id) => {
    event.preventDefault();
    setMobileMenuOpen(false);
    const target = document.getElementById(id);
    if (target) {
      setActiveSection(id);
      target.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  };

  const handleHeroBlueprintSubmit = (event) => {
    event.preventDefault();
    const trimmed = ideaInput.trim();
    try {
      if (trimmed) {
        sessionStorage.setItem('acad_pending_idea', trimmed);
      } else {
        sessionStorage.removeItem('acad_pending_idea');
      }
    } catch {
      // ignore storage errors
    }

    const { token, user } = getStoredSession();
    const hasValidSession = Boolean(currentUser && user && isTokenValid(token));

    if (hasValidSession && currentUser.role !== 'faculty') {
      if (typeof window !== 'undefined' && window.location.pathname !== '/projects/new') {
        window.history?.pushState?.(null, '', '/projects/new');
      }
      goToDashboard();
      return;
    }

    if (!hasValidSession && (token || user)) {
      clearSession();
    }

    clearLoginCloseTimer();
    setIsLoginClosing(false);
    setActiveModal('blueprint-auth');
  };

  const activeStep = PIPELINE_STEPS[activeStepIndex];

  return (
    <div className="lp-root">
      {/* Floating Pill Navbar */}
      <nav
        ref={navWrapRef}
        className={`lp-nav-wrap${isNavScrolled ? ' is-scrolled' : ''}${mobileMenuOpen ? ' is-menu-open' : ''}`}
        aria-label="Primary navigation"
      >
        <div className="lp-nav">
          <button
            type="button"
            className="lp-logo-btn"
            onClick={() => {
              setMobileMenuOpen(false);
              setActiveSection(null);
              goToLanding();
            }}
            aria-label="NEXTSTEP AI home"
          >
            <NextstepLogo size={32} />
          </button>

          <div className="lp-links">
            <a
              href="#how"
              className={activeSection === 'how' ? 'is-active' : undefined}
              onClick={(e) => scrollToSection(e, 'how')}
            >
              How it works
            </a>
            <a
              href="#dash"
              className={activeSection === 'dash' ? 'is-active' : undefined}
              onClick={(e) => scrollToSection(e, 'dash')}
            >
              Workspaces
            </a>
            <a
              href="#feat"
              className={activeSection === 'feat' ? 'is-active' : undefined}
              onClick={(e) => scrollToSection(e, 'feat')}
            >
              Features
            </a>
            <a
              href="#faq"
              className={activeSection === 'faq' ? 'is-active' : undefined}
              onClick={(e) => scrollToSection(e, 'faq')}
            >
              FAQ
            </a>
          </div>

          <div className="lp-acts">
            <button type="button" className="lp-btn" onClick={openLoginModal}>
              Log in
            </button>
            <button type="button" className="lp-btn p" onClick={openSignupModal}>
              Sign up
            </button>
          </div>

          <button
            ref={mobileToggleRef}
            type="button"
            className={`lp-nav-toggle${mobileMenuOpen ? ' is-open' : ''}`}
            aria-label={mobileMenuOpen ? 'Close navigation menu' : 'Open navigation menu'}
            aria-expanded={mobileMenuOpen}
            aria-controls="lp-mobile-nav-menu"
            onClick={() => setMobileMenuOpen((prev) => !prev)}
          >
            <span className="lp-burger" aria-hidden="true">
              <i />
              <i />
              <i />
            </span>
          </button>
        </div>

        {mobileMenuOpen && (
          <div id="lp-mobile-nav-menu" className="lp-mobile-menu">
            <div className="lp-mobile-links">
              <a
                href="#how"
                className={activeSection === 'how' ? 'is-active' : undefined}
                onClick={(e) => scrollToSection(e, 'how')}
              >
                How it works
              </a>
              <a
                href="#dash"
                className={activeSection === 'dash' ? 'is-active' : undefined}
                onClick={(e) => scrollToSection(e, 'dash')}
              >
                Workspaces
              </a>
              <a
                href="#feat"
                className={activeSection === 'feat' ? 'is-active' : undefined}
                onClick={(e) => scrollToSection(e, 'feat')}
              >
                Features
              </a>
              <a
                href="#faq"
                className={activeSection === 'faq' ? 'is-active' : undefined}
                onClick={(e) => scrollToSection(e, 'faq')}
              >
                FAQ
              </a>
            </div>
            <div className="lp-mobile-acts">
              <button type="button" className="lp-btn" onClick={openLoginModal}>
                Log in
              </button>
              <button type="button" className="lp-btn p" onClick={openSignupModal}>
                Sign up
              </button>
            </div>
          </div>
        )}
      </nav>

      {/* Hero Section */}
      <section className="lp-hero-band">
        <header className="lp-hero">
          <div className="lp-hero-copy">
            <span className="lp-eyebrow-pill lp-hero-stagger lp-hs-1">
              AI-POWERED ACADEMIC PROJECT MENTOR
            </span>
            <h1 className="lp-hero-title lp-hero-stagger lp-hs-2">
              Turn Your Ideas Into Impactful Projects.
            </h1>
            <p className="lp-lead lp-hero-stagger lp-hs-3">
              Describe your project concept in a few lines. NEXTSTEP AI generates a structured
              blueprint—feasibility, scope, tech stack, milestones, and risks—and guides you
              through execution.
            </p>

            <form
              className="lp-idea-box lp-hero-stagger lp-hs-4"
              onSubmit={handleHeroBlueprintSubmit}
            >
              <label htmlFor="lp-idea-input" className="lp-sr-only">
                Describe your project idea
              </label>
              <textarea
                id="lp-idea-input"
                rows={3}
                value={ideaInput}
                onChange={(e) => setIdeaInput(e.target.value)}
                placeholder="Describe your project idea in 2–3 lines..."
              />

              <div className="lp-idea-chips" aria-label="Example project ideas">
                {EXAMPLE_IDEAS.map((example) => (
                  <button
                    key={example.label}
                    type="button"
                    className="lp-idea-chip"
                    onClick={() => setIdeaInput(example.text)}
                  >
                    {example.label}
                  </button>
                ))}
              </div>

              <div className="lp-idea-actions">
                <button type="submit" className="lp-btn lp-btn-hero-primary">
                  Get My Blueprint →
                </button>
              </div>
            </form>
          </div>

          {/* Right Side: Refined AI Blueprint Interface Preview */}
          <div className="lp-bp-shell lp-hero-stagger lp-hs-3" aria-label="Sample blueprint preview">
            <div className="lp-bp-topbar">
              <span className="lp-bp-title">AI Blueprint Preview</span>
              <span className="lp-bp-tag">Example Output</span>
            </div>

            <div className="lp-bp-grid">
              <div className="lp-bp-card">
                <span className="lp-bp-label">Feasibility</span>
                <div className="lp-bp-value">88% fit</div>
                <div className="lp-meter" aria-hidden="true">
                  <i />
                </div>
                <span className="lp-bp-status ok">High feasibility</span>
              </div>

              <div className="lp-bp-card">
                <span className="lp-bp-label">Tech Stack</span>
                <div className="lp-chips">
                  <span className="lp-chip">React</span>
                  <span className="lp-chip">FastAPI</span>
                  <span className="lp-chip">PostgreSQL</span>
                </div>
              </div>

              <div className="lp-bp-card">
                <span className="lp-bp-label">Timeline</span>
                <div className="lp-tl">
                  <div className="d">
                    <span>Wk 1–2</span>
                    <em>Completed</em>
                  </div>
                  <div className="n">
                    <span>Wk 3–5</span>
                    <em>In Progress</em>
                  </div>
                  <div>
                    <span>Wk 6–8</span>
                    <em>Planned</em>
                  </div>
                </div>
              </div>

              <div className="lp-bp-card warn">
                <span className="lp-bp-label">Key Risks</span>
                <p className="lp-bp-risk-copy">
                  External API integration may slip schedule. Phased adapter suggested.
                </p>
              </div>
            </div>
          </div>
        </header>
      </section>

      {/* Product Capability Strip */}
      <section className="lp-strip-band" aria-label="Core capabilities">
        <div ref={stripRef} className={`lp-strip${stripVisible ? ' is-visible' : ''}`}>
          <div className="lp-strip-item">
            <Sparkles size={16} aria-hidden="true" />
            <span>AI-Powered Project Mentoring</span>
          </div>
          <span className="lp-strip-div" aria-hidden="true" />
          <div className="lp-strip-item">
            <ListChecks size={16} aria-hidden="true" />
            <span>Structured Project Roadmaps</span>
          </div>
          <span className="lp-strip-div" aria-hidden="true" />
          <div className="lp-strip-item">
            <FileCheck2 size={16} aria-hidden="true" />
            <span>Mentor-Ready Summaries</span>
          </div>
        </div>
      </section>

      {/* How It Works – Interactive Stepper */}
      <section className="lp-band lp-band-lavender" id="how">
        <div ref={howRef} className={`lp-w lp-reveal${howVisible ? ' is-visible' : ''}`}>
          <div className="lp-sec-head">
            <p className="lp-eb">How it works</p>
            <h2>From rough idea to structured execution.</h2>
            <p className="lp-sub">
              Select a stage below to inspect the structured output generated for your project.
            </p>
          </div>

          <div className="lp-stepper" role="tablist" aria-label="Blueprint pipeline steps">
            {PIPELINE_STEPS.map((step, index) => {
              const isActive = index === activeStepIndex;
              return (
                <button
                  key={step.id}
                  type="button"
                  role="tab"
                  aria-selected={isActive}
                  aria-controls={`lp-step-panel-${step.id}`}
                  className={`lp-stepper-tab${isActive ? ' is-active' : ''}`}
                  style={{ '--lp-stagger': `${index * 65}ms` }}
                  onClick={() => setActiveStepIndex(index)}
                >
                  <span className="lp-stepper-num">{step.num}</span>
                  <span className="lp-stepper-title">{step.title}</span>
                </button>
              );
            })}
          </div>

          <div
            key={activeStep.id}
            id={`lp-step-panel-${activeStep.id}`}
            role="tabpanel"
            className="lp-step-panel"
          >
            <div className="lp-step-panel-head">
              <div>
                <span className="lp-example-badge">{activeStep.badge}</span>
                <h3>{activeStep.title}</h3>
                <p className="lp-step-summary">{activeStep.summary}</p>
              </div>
            </div>

            <div className="lp-step-metrics">
              {activeStep.metrics.map((metric) => (
                <div key={metric.label} className="lp-step-metric">
                  <span>{metric.label}</span>
                  <strong>{metric.value}</strong>
                </div>
              ))}
            </div>

            <p className="lp-step-body">{activeStep.body}</p>
          </div>
        </div>
      </section>

      {/* Student and Faculty Workspace Previews */}
      <section className="lp-band lp-band-white" id="dash">
        <div ref={dashRef} className={`lp-w lp-reveal${dashVisible ? ' is-visible' : ''}`}>
          <div className="lp-sec-head">
            <p className="lp-eb">Workspaces</p>
            <h2>Focused interfaces for students and faculty.</h2>
            <p className="lp-sub">
              Students build with milestone clarity. Faculty supervise team health without chasing status updates.
            </p>
          </div>

          <div className="lp-ws-grid">
            {/* Student Workspace Preview */}
            <div className="lp-ws-card">
              <div className="lp-ws-card-head">
                <div>
                  <span className="lp-example-badge">Sample Preview</span>
                  <h3>Student Workspace</h3>
                </div>
                <button type="button" className="lp-link-btn" onClick={goToLogin}>
                  Student Login <ArrowRight size={14} />
                </button>
              </div>

              <div className="lp-app-frame" aria-label="Sample student workspace interface">
                <aside className="lp-app-sidebar">
                  <span className="lp-app-nav active">
                    <LayoutDashboard size={13} /> Overview
                  </span>
                  <span className="lp-app-nav">
                    <FolderKanban size={13} /> Milestones
                  </span>
                  <span className="lp-app-nav">
                    <MessageSquare size={13} /> AI Mentor
                  </span>
                  <span className="lp-app-nav">
                    <FileText size={13} /> Docs
                  </span>
                </aside>

                <div className="lp-app-main">
                  <div className="lp-app-main-head">
                    <span>My Projects (Sample)</span>
                    <span>Progress</span>
                  </div>
                  {STUDENT_SAMPLE_PROJECTS.map((proj) => (
                    <div key={proj.name} className="lp-app-row">
                      <div className="lp-app-row-info">
                        <strong>{proj.name}</strong>
                        <span className={`lp-app-status ${proj.tone}`}>{proj.status}</span>
                      </div>
                      <div className="lp-app-progress">
                        <div className="lp-app-bar">
                          <span style={{ width: `${proj.progress}%` }} />
                        </div>
                        <small>{proj.progress}%</small>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>

            {/* Faculty Workspace Preview */}
            <div className="lp-ws-card">
              <div className="lp-ws-card-head">
                <div>
                  <span className="lp-example-badge">Sample Preview</span>
                  <h3>Faculty Workspace</h3>
                </div>
                <button type="button" className="lp-link-btn" onClick={goToFacultyLogin}>
                  Faculty Login <ArrowRight size={14} />
                </button>
              </div>

              <div className="lp-app-frame" aria-label="Sample faculty workspace interface">
                <aside className="lp-app-sidebar">
                  <span className="lp-app-nav active">
                    <LayoutDashboard size={13} /> Overview
                  </span>
                  <span className="lp-app-nav">
                    <Users size={13} /> Teams
                  </span>
                  <span className="lp-app-nav">
                    <ListChecks size={13} /> Reviews
                  </span>
                  <span className="lp-app-nav">
                    <FileCheck2 size={13} /> Summaries
                  </span>
                </aside>

                <div className="lp-app-main">
                  <div className="lp-app-main-head">
                    <span>Supervised Teams (Sample)</span>
                    <span>Health</span>
                  </div>
                  {FACULTY_SAMPLE_TEAMS.map((team) => (
                    <div key={team.name} className="lp-app-row">
                      <div className="lp-app-row-info">
                        <strong>{team.name}</strong>
                        <span className={`lp-app-status ${team.tone}`}>{team.status}</span>
                      </div>
                      <div className="lp-app-progress">
                        <div className="lp-app-bar">
                          <span style={{ width: `${team.progress}%` }} />
                        </div>
                        <small>{team.progress}%</small>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section className="lp-band lp-band-soft-lavender" id="feat">
        <div ref={featRef} className={`lp-w lp-reveal${featVisible ? ' is-visible' : ''}`}>
          <div className="lp-sec-head">
            <p className="lp-eb">Features</p>
            <h2>Built for structured project delivery.</h2>
          </div>

          <div className="lp-feat-grid">
            {FEATURES.map((feature, index) => {
              const Icon = feature.icon;
              return (
                <div
                  key={feature.title}
                  className="lp-fc"
                  style={{ '--lp-stagger': `${index * 80}ms` }}
                >
                  <i className="lp-fc-icon" aria-hidden="true">
                    <Icon size={18} />
                  </i>
                  <h3>{feature.title}</h3>
                  <p>{feature.description}</p>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* Minimal FAQ Section */}
      <section className="lp-band lp-band-white" id="faq">
        <div ref={faqRef} className={`lp-w lp-reveal${faqVisible ? ' is-visible' : ''}`}>
          <div className="lp-sec-head">
            <p className="lp-eb">FAQ</p>
            <h2>Common questions.</h2>
          </div>

          <div className="lp-faq-list">
            {FAQS.map((item, index) => {
              const isOpen = openFaqIndex === index;
              return (
                <div key={item.q} className={`lp-faq-item${isOpen ? ' is-open' : ''}`}>
                  <button
                    type="button"
                    className="lp-faq-trigger"
                    aria-expanded={isOpen}
                    onClick={() => setOpenFaqIndex(isOpen ? null : index)}
                  >
                    <span>{item.q}</span>
                    <ChevronDown size={18} className="lp-faq-chevron" aria-hidden="true" />
                  </button>
                  {isOpen && (
                    <div className="lp-faq-answer">
                      <p>{item.a}</p>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* Final CTA Section */}
      <section className="lp-cta-band">
        <div ref={ctaRef} className={`lp-w lp-reveal${ctaVisible ? ' is-visible' : ''}`}>
          <div className="lp-cta">
            <div>
              <h2>Ready to Bring Your Project Idea to Life?</h2>
              <p>Start your journey with NEXTSTEP AI.</p>
            </div>
            <div className="lp-cta-actions">
              <button type="button" className="lp-btn lp-btn-cta-primary" onClick={goToSignup}>
                Get Started
              </button>
              <button type="button" className="lp-btn g" onClick={openLoginModal}>
                Log In
              </button>
            </div>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="lp-footer">
        <div className="lp-w lp-footer-inner">
          <span>NEXTSTEP AI · Academic Project Workspace</span>
          <span className="lp-footer-links">
            <a href="#how" onClick={(e) => scrollToSection(e, 'how')}>How it works</a>
            <a href="#dash" onClick={(e) => scrollToSection(e, 'dash')}>Workspaces</a>
            <a href="#feat" onClick={(e) => scrollToSection(e, 'feat')}>Features</a>
            <a href="#faq" onClick={(e) => scrollToSection(e, 'faq')}>FAQ</a>
          </span>
        </div>
      </footer>

      {/* Blueprint Student Authentication Choice Modal */}
      {activeModal === 'blueprint-auth' && (
        <div
          className="lp-login-backdrop"
          onClick={closeModal}
          role="presentation"
        >
          <div
            className="lp-login-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="lp-blueprint-auth-title"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="lp-login-accent" aria-hidden="true" />
            <div className="lp-login-body">
              <div className="lp-login-header">
                <div>
                  <h3 id="lp-blueprint-auth-title" className="lp-login-title">
                    Continue to Your Blueprint
                  </h3>
                  <p className="lp-login-sub">
                    {ideaInput.trim()
                      ? 'Your project idea is saved. Sign in or create a student account to generate your blueprint.'
                      : 'Sign in or create a student account to generate your project blueprint.'}
                  </p>
                </div>
                <button
                  type="button"
                  className="lp-login-close"
                  onClick={closeModal}
                  aria-label="Close authentication choice modal"
                >
                  <X size={18} />
                </button>
              </div>

              <div className="lp-login-options">
                <button
                  type="button"
                  className="lp-login-row lp-login-row-student"
                  onClick={() => {
                    closeModal();
                    goToLogin();
                  }}
                >
                  <span className="lp-login-row-icon" aria-hidden="true">
                    <User size={20} />
                  </span>
                  <span className="lp-login-row-copy">
                    <strong>Student Login</strong>
                    <span>Sign in to an existing student account.</span>
                  </span>
                  <span className="lp-login-row-arrow" aria-hidden="true">
                    <ArrowRight size={18} />
                  </span>
                </button>

                <button
                  type="button"
                  className="lp-login-row lp-login-row-faculty"
                  onClick={() => {
                    closeModal();
                    goToSignup();
                  }}
                >
                  <span className="lp-login-row-icon" aria-hidden="true">
                    <Sparkles size={20} />
                  </span>
                  <span className="lp-login-row-copy">
                    <strong>Student Sign Up</strong>
                    <span>Create a new student account and build your blueprint.</span>
                  </span>
                  <span className="lp-login-row-arrow" aria-hidden="true">
                    <ArrowRight size={18} />
                  </span>
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Login Role Selection Modal */}
      {activeModal === 'login' && (
        <div
          className={`lp-login-backdrop${isLoginClosing ? ' is-closing' : ''}`}
          onClick={closeLoginModal}
          role="presentation"
        >
          <div
            className={`lp-login-modal${isLoginClosing ? ' is-closing' : ''}`}
            role="dialog"
            aria-modal="true"
            aria-labelledby="lp-login-modal-title"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="lp-login-accent" aria-hidden="true" />
            <div className="lp-login-body">
              <div className="lp-login-header">
                <div>
                  <h3 id="lp-login-modal-title" className="lp-login-title">Welcome Back</h3>
                  <p className="lp-login-sub">Choose how you want to continue.</p>
                </div>
                <button
                  type="button"
                  className="lp-login-close"
                  onClick={closeLoginModal}
                  aria-label="Close login modal"
                >
                  <X size={18} />
                </button>
              </div>

              <div className="lp-login-options">
                <button
                  type="button"
                  className="lp-login-row lp-login-row-student"
                  onClick={() => {
                    clearLoginCloseTimer();
                    setIsLoginClosing(false);
                    setActiveModal(null);
                    goToLogin();
                  }}
                >
                  <span className="lp-login-row-icon" aria-hidden="true">
                    <User size={20} />
                  </span>
                  <span className="lp-login-row-copy">
                    <strong>Student Login</strong>
                    <span>Continue to your student workspace.</span>
                  </span>
                  <span className="lp-login-row-arrow" aria-hidden="true">
                    <ArrowRight size={18} />
                  </span>
                </button>

                <button
                  type="button"
                  className="lp-login-row lp-login-row-faculty"
                  onClick={() => {
                    clearLoginCloseTimer();
                    setIsLoginClosing(false);
                    setActiveModal(null);
                    goToFacultyLogin();
                  }}
                >
                  <span className="lp-login-row-icon" aria-hidden="true">
                    <GraduationCap size={20} />
                  </span>
                  <span className="lp-login-row-copy">
                    <strong>Faculty Login</strong>
                    <span>Access your faculty account.</span>
                  </span>
                  <span className="lp-login-row-arrow" aria-hidden="true">
                    <ArrowRight size={18} />
                  </span>
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Signup Role Selection Modal */}
      {activeModal === 'signup' && (
        <div
          className="lp-modal-backdrop"
          onClick={closeModal}
          role="presentation"
        >
          <div
            className="lp-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="lp-signup-modal-title"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="lp-modal-header">
              <div>
                <h3 id="lp-signup-modal-title" className="lp-modal-title">Create Your Account</h3>
                <p className="lp-modal-sub">Choose how you want to use NEXTSTEP AI.</p>
              </div>
              <button
                type="button"
                className="lp-modal-close"
                onClick={closeModal}
                aria-label="Close signup modal"
              >
                <X size={18} />
              </button>
            </div>

            <div className="lp-role-grid">
              <button
                type="button"
                className="lp-role-card"
                onClick={() => {
                  closeModal();
                  goToSignup();
                }}
              >
                <span className="lp-role-icon" aria-hidden="true">
                  <User size={20} />
                </span>
                <h4>Student Account</h4>
                <p>Create your student account to generate blueprints and track your project.</p>
                <span className="lp-role-cta">
                  Create student account <ArrowRight size={14} />
                </span>
              </button>

              <button
                type="button"
                className="lp-role-card"
                onClick={() => {
                  closeModal();
                  goToFacultySignup();
                }}
              >
                <span className="lp-role-icon" aria-hidden="true">
                  <GraduationCap size={20} />
                </span>
                <h4>Faculty Account</h4>
                <p>Register your faculty mentor account to supervise student project teams.</p>
                <span className="lp-role-cta">
                  Create faculty account <ArrowRight size={14} />
                </span>
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
