import React from 'react';
import './App.css';
import { OnboardingProvider, useOnboarding } from './context/OnboardingContext';
import { getStoredSession, isTokenValid } from './services/auth';
import AcadHeader from './components/common/AcadHeader';
import AcadSidebar from './components/common/AcadSidebar';
import RightPanel from './components/common/RightPanel';
import Alert from './components/common/Alert';
import StudentOnboardingPage from './pages/StudentOnboardingPage';
import SkillAssessmentPage from './pages/SkillAssessmentPage';
import CompletionPage from './pages/CompletionPage';
import Workspace from './pages/Workspace';
import LoginPage from './pages/LoginPage';
import SignupPage from './pages/SignupPage';
import ForgotPasswordPage from './pages/ForgotPasswordPage';
import FacultyLoginPage from './pages/FacultyLoginPage';
import FacultySignupPage from './pages/FacultySignupPage';
import FacultyPortal from './pages/FacultyPortal';
import LandingPage from './pages/LandingPage';

function OnboardingContent() {
  const { currentStep, currentUser, statusMessage, setStatusMessage } = useOnboarding();

  // Public Landing Page ('/')
  if (currentStep === 'landing') {
    return <LandingPage />;
  }

  // Separate Faculty Portal authentication and supervision workspace (RBAC guarded)
  if (currentStep === 'faculty-login') {
    return <FacultyLoginPage />;
  }

  if (currentStep === 'faculty-signup') {
    return <FacultySignupPage />;
  }

  if (currentStep === 'faculty-portal') {
    if (currentUser?.role !== 'faculty') {
      return <FacultyLoginPage />;
    }
    return <FacultyPortal />;
  }

  // Login view has its own centered auth shell
  if (currentStep === 'login') {
    return <LoginPage />;
  }

  // Signup view has its own centered auth shell
  if (currentStep === 'signup') {
    return <SignupPage />;
  }

  // Forgot-password view — same auth shell
  if (currentStep === 'forgot-password') {
    return <ForgotPasswordPage />;
  }

  // Student Workspace — require valid authenticated session and prevent faculty accounts from entering student-only shell
  if (currentStep === 'dashboard') {
    const { token } = getStoredSession();
    if (!currentUser || !isTokenValid(token)) {
      return <LoginPage />;
    }
    if (currentUser?.role === 'faculty') {
      return <FacultyPortal />;
    }
    return <Workspace />;
  }

  return (
    <div className="acad-viewport">
      <AcadHeader />

      <div className="acad-body">
        {/* Left step-progress sidebar */}
        <AcadSidebar />

        {/* Main scrollable content */}
        <main className="acad-main" id="main-content">
          <div className="acad-content-inner">
            {/* Global feedback alert */}
            {statusMessage && (
              <Alert
                type={statusMessage.type}
                onDismiss={() => setStatusMessage(null)}
                className="acad-alert-banner"
              >
                {statusMessage.text}
              </Alert>
            )}

            {/* Step views */}
            {currentStep === 1 && <StudentOnboardingPage />}
            {currentStep === 2 && <SkillAssessmentPage />}
            {currentStep === 3 && <CompletionPage />}
          </div>
        </main>

        {/* Right decorative/info panel */}
        <RightPanel currentStep={currentStep} />
      </div>
    </div>
  );
}

export default function App() {
  return (
    <OnboardingProvider>
      <OnboardingContent />
    </OnboardingProvider>
  );
}
