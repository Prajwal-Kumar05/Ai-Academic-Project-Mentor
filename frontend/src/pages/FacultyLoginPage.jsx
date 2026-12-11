import React, { useState } from 'react';
import { ArrowRight, Eye, EyeOff, GraduationCap, Lock, Mail, ShieldCheck } from 'lucide-react';
import { useOnboarding } from '../context/OnboardingContext';
import { loginFaculty } from '../services/auth';
import Input from '../components/common/Input';
import Button from '../components/common/Button';
import Alert from '../components/common/Alert';
import AuthVisual from '../components/common/AuthVisual';
import NextstepLogo from '../components/common/NextstepLogo';

export default function FacultyLoginPage() {
  const { goToLogin, goToFacultyLogin, goToFacultySignup, handleFacultyAuthSuccess } = useOnboarding();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [fieldErrors, setFieldErrors] = useState({});
  const [apiError, setApiError] = useState(null);
  const [isLoading, setIsLoading] = useState(false);

  const validateForm = () => {
    const errors = {};
    const trimmedEmail = email.trim();
    if (!trimmedEmail) {
      errors.email = 'Institutional email address is required.';
    } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(trimmedEmail)) {
      errors.email = 'Please enter a valid institutional email address.';
    }
    if (!password) {
      errors.password = 'Password is required.';
    }
    setFieldErrors(errors);
    return Object.keys(errors).length === 0;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setApiError(null);
    if (!validateForm()) return;
    setIsLoading(true);
    try {
      const response = await loginFaculty(email, password);
      handleFacultyAuthSuccess(response, false);
    } catch (err) {
      setApiError(err.message || 'Faculty login failed. Please check your credentials.');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="login-viewport">
      <header className="acad-header login-header" role="banner">
        <a
          href="#faculty-login-card"
          onClick={(e) => { e.preventDefault(); goToFacultyLogin(); }}
          className="acad-header-brand"
          aria-label="NEXTSTEP AI Faculty Portal"
        >
          <NextstepLogo />
        </a>
        <div className="acad-header-spacer" />
        <div className="acad-header-actions">
          <button
            type="button"
            className="acad-header-login-btn"
            onClick={goToLogin}
            style={{ marginRight: 8 }}
          >
            Student Portal
          </button>
          <button
            type="button"
            className="acad-header-login-btn"
            onClick={goToFacultySignup}
          >
            Faculty Sign up
          </button>
        </div>
      </header>

      <main className="login-main" id="faculty-login-card">
        <AuthVisual />
        <div className="login-card-container">
          <div className="ob-form-card login-card">
            <div className="login-card-header">
              <div style={{ display: 'inline-flex', alignItems: 'center', gap: 6, padding: '4px 10px', borderRadius: 999, background: '#eef2ff', color: '#4338ca', fontSize: 11, fontWeight: 700, marginBottom: 10 }}>
                <GraduationCap size={14} /> FACULTY SUPERVISION PORTAL
              </div>
              <h1 className="login-title">Faculty Mentor Sign In</h1>
              <p className="login-subtitle">
                Access your assigned student projects, milestone reviews, and project health insights.
              </p>
            </div>

            {apiError && (
              <Alert type="error" onDismiss={() => setApiError(null)} className="login-alert-banner">
                {apiError}
              </Alert>
            )}

            <form onSubmit={handleSubmit} noValidate className="login-form">
              <Input
                id="faculty-login-email"
                label="Institutional email"
                type="email"
                placeholder="faculty@college.edu"
                value={email}
                onChange={(e) => {
                  setEmail(e.target.value);
                  if (fieldErrors.email) setFieldErrors((p) => ({ ...p, email: undefined }));
                  if (apiError) setApiError(null);
                }}
                required
                icon={Mail}
                error={fieldErrors.email}
                autoComplete="email"
                disabled={isLoading}
              />

              <div className="login-password-group">
                <div className="login-password-header">
                  <label htmlFor="faculty-login-password" className="form-label">
                    <span>Password <span className="required-star" aria-hidden="true">*</span></span>
                  </label>
                </div>
                <div className="input-wrapper">
                  <span className="input-icon-left"><Lock size={18} aria-hidden="true" /></span>
                  <input
                    id="faculty-login-password"
                    type={showPassword ? 'text' : 'password'}
                    value={password}
                    onChange={(e) => {
                      setPassword(e.target.value);
                      if (fieldErrors.password) setFieldErrors((p) => ({ ...p, password: undefined }));
                      if (apiError) setApiError(null);
                    }}
                    placeholder="Enter your faculty password"
                    disabled={isLoading}
                    autoComplete="current-password"
                    className={`form-input has-icon-left has-right-element ${fieldErrors.password ? 'has-error' : ''}`.trim()}
                  />
                  <div className="input-element-right">
                    <button
                      type="button"
                      className="password-toggle-btn"
                      onClick={() => setShowPassword((prev) => !prev)}
                      aria-label={showPassword ? 'Hide password' : 'Show password'}
                    >
                      {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                    </button>
                  </div>
                </div>
                {fieldErrors.password && (
                  <div className="form-error-msg" role="alert"><span>{fieldErrors.password}</span></div>
                )}
              </div>

              <Button
                type="submit"
                variant="primary"
                size="lg"
                loading={isLoading}
                className="login-submit-btn"
                icon={ArrowRight}
                iconPosition="right"
              >
                Sign in to Faculty Portal
              </Button>

              <div className="login-card-footer">
                <span className="login-footer-text">New faculty guide?</span>{' '}
                <button type="button" onClick={goToFacultySignup} className="login-signup-link">
                  Register faculty account
                </button>
              </div>
              <div className="login-card-footer" style={{ marginTop: 8 }}>
                <span className="login-footer-text">Are you a student?</span>{' '}
                <button type="button" onClick={goToLogin} className="login-signup-link">
                  Go to Student Portal
                </button>
              </div>
            </form>
          </div>

          <div className="login-security-badge" aria-hidden="true">
            <ShieldCheck size={14} strokeWidth={2} />
            <span>NEXTSTEP AI · Role-protected Faculty Supervision Portal</span>
          </div>
        </div>
      </main>
    </div>
  );
}
