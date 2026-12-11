import React, { useState } from 'react';
import { ArrowRight, Building2, Eye, EyeOff, GraduationCap, Lock, Mail, ShieldCheck, User } from 'lucide-react';
import { useOnboarding } from '../context/OnboardingContext';
import { registerFaculty } from '../services/auth';
import { DEPARTMENTS } from '../services/api';
import Input from '../components/common/Input';
import Button from '../components/common/Button';
import Alert from '../components/common/Alert';
import AuthVisual from '../components/common/AuthVisual';
import NextstepLogo from '../components/common/NextstepLogo';

export default function FacultySignupPage() {
  const { goToLogin, goToFacultyLogin, handleFacultyAuthSuccess } = useOnboarding();
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [department, setDepartment] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [fieldErrors, setFieldErrors] = useState({});
  const [apiError, setApiError] = useState(null);
  const [isLoading, setIsLoading] = useState(false);

  const validateForm = () => {
    const errors = {};
    if (!name.trim() || name.trim().length < 2) errors.name = 'Full name (min. 2 characters) is required.';
    if (!email.trim() || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) errors.email = 'Valid institutional email is required.';
    if (!department.trim()) errors.department = 'Please select your department.';
    if (!password || password.length < 8) errors.password = 'Password must be at least 8 characters.';
    if (confirmPassword !== password) errors.confirmPassword = 'Passwords do not match.';
    setFieldErrors(errors);
    return Object.keys(errors).length === 0;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setApiError(null);
    if (!validateForm()) return;
    setIsLoading(true);
    try {
      const response = await registerFaculty(name, email, password, department);
      handleFacultyAuthSuccess(response, true);
    } catch (err) {
      setApiError(err.message || 'Faculty registration failed.');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="login-viewport">
      <header className="acad-header login-header" role="banner">
        <a
          href="#faculty-signup-card"
          onClick={(e) => { e.preventDefault(); goToFacultyLogin(); }}
          className="acad-header-brand"
          aria-label="NEXTSTEP AI Faculty Portal"
        >
          <NextstepLogo />
        </a>
        <div className="acad-header-spacer" />
        <div className="acad-header-actions">
          <button type="button" className="acad-header-login-btn" onClick={goToLogin} style={{ marginRight: 8 }}>
            Student Portal
          </button>
          <button type="button" className="acad-header-login-btn" onClick={goToFacultyLogin}>
            Faculty Log in
          </button>
        </div>
      </header>

      <main className="login-main" id="faculty-signup-card">
        <AuthVisual />
        <div className="login-card-container">
          <div className="ob-form-card login-card">
            <div className="login-card-header">
              <div style={{ display: 'inline-flex', alignItems: 'center', gap: 6, padding: '4px 10px', borderRadius: 999, background: '#eef2ff', color: '#4338ca', fontSize: 11, fontWeight: 700, marginBottom: 10 }}>
                <GraduationCap size={14} /> FACULTY REGISTRATION
              </div>
              <h1 className="login-title">Register Faculty Account</h1>
              <p className="login-subtitle">
                Create your faculty mentor account so student teams can select you as their project guide.
              </p>
            </div>

            {apiError && (
              <Alert type="error" onDismiss={() => setApiError(null)} className="login-alert-banner">
                {apiError}
              </Alert>
            )}

            <form onSubmit={handleSubmit} noValidate className="login-form">
              <Input
                id="faculty-signup-name"
                label="Faculty full name"
                type="text"
                placeholder="e.g. Dr. Meera Nair"
                value={name}
                onChange={(e) => {
                  setName(e.target.value);
                  if (fieldErrors.name) setFieldErrors((p) => ({ ...p, name: undefined }));
                }}
                required
                icon={User}
                error={fieldErrors.name}
                disabled={isLoading}
              />

              <Input
                id="faculty-signup-email"
                label="Institutional email"
                type="email"
                placeholder="meera@college.edu"
                value={email}
                onChange={(e) => {
                  setEmail(e.target.value);
                  if (fieldErrors.email) setFieldErrors((p) => ({ ...p, email: undefined }));
                }}
                required
                icon={Mail}
                error={fieldErrors.email}
                disabled={isLoading}
              />

              <div className="form-group">
                <label htmlFor="faculty-signup-department" className="form-label">
                  <span>Department <span className="required-star" aria-hidden="true">*</span></span>
                </label>
                <div className="input-wrapper">
                  <span className="input-icon-left"><Building2 size={18} aria-hidden="true" /></span>
                  <select
                    id="faculty-signup-department"
                    value={department}
                    onChange={(e) => {
                      setDepartment(e.target.value);
                      if (fieldErrors.department) setFieldErrors((p) => ({ ...p, department: undefined }));
                    }}
                    disabled={isLoading}
                    className={`form-input has-icon-left ${fieldErrors.department ? 'has-error' : ''}`.trim()}
                  >
                    <option value="" disabled>Select department</option>
                    {DEPARTMENTS.map((dept) => <option key={dept} value={dept}>{dept}</option>)}
                  </select>
                </div>
                {fieldErrors.department && (
                  <div className="form-error-msg" role="alert"><span>{fieldErrors.department}</span></div>
                )}
              </div>

              <div className="login-password-group">
                <label htmlFor="faculty-signup-password" className="form-label">
                  <span>Password <span className="required-star" aria-hidden="true">*</span></span>
                </label>
                <div className="input-wrapper">
                  <span className="input-icon-left"><Lock size={18} aria-hidden="true" /></span>
                  <input
                    id="faculty-signup-password"
                    type={showPassword ? 'text' : 'password'}
                    value={password}
                    onChange={(e) => {
                      setPassword(e.target.value);
                      if (fieldErrors.password) setFieldErrors((p) => ({ ...p, password: undefined }));
                    }}
                    placeholder="Minimum 8 characters"
                    disabled={isLoading}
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

              <div className="login-password-group">
                <label htmlFor="faculty-signup-confirm" className="form-label">
                  <span>Confirm password <span className="required-star" aria-hidden="true">*</span></span>
                </label>
                <div className="input-wrapper">
                  <span className="input-icon-left"><Lock size={18} aria-hidden="true" /></span>
                  <input
                    id="faculty-signup-confirm"
                    type={showPassword ? 'text' : 'password'}
                    value={confirmPassword}
                    onChange={(e) => {
                      setConfirmPassword(e.target.value);
                      if (fieldErrors.confirmPassword) setFieldErrors((p) => ({ ...p, confirmPassword: undefined }));
                    }}
                    placeholder="Re-enter your password"
                    disabled={isLoading}
                    className={`form-input has-icon-left ${fieldErrors.confirmPassword ? 'has-error' : ''}`.trim()}
                  />
                </div>
                {fieldErrors.confirmPassword && (
                  <div className="form-error-msg" role="alert"><span>{fieldErrors.confirmPassword}</span></div>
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
                Create Faculty Account
              </Button>

              <div className="login-card-footer">
                <span className="login-footer-text">Already registered as faculty?</span>{' '}
                <button type="button" onClick={goToFacultyLogin} className="login-signup-link">
                  Faculty Log in
                </button>
              </div>
            </form>
          </div>

          <div className="login-security-badge" aria-hidden="true">
            <ShieldCheck size={14} strokeWidth={2} />
            <span>NEXTSTEP AI · Verified Faculty Mentor Account</span>
          </div>
        </div>
      </main>
    </div>
  );
}
