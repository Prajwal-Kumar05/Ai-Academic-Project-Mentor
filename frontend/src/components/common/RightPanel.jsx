import React from 'react';
import { Lightbulb, Users2, TrendingUp } from 'lucide-react';
import './RightPanel.css';

const BENEFITS = [
  { icon: Lightbulb, text: 'Personalized project guidance' },
  { icon: Users2, text: 'Ideas for real-world projects' },
  { icon: TrendingUp, text: 'Build skills and track progress' },
];

const PREVIEW_TAGS = ['Python', 'UI Design', 'Research'];

export default function RightPanel({ currentStep }) {
  // Don't render on dashboard
  if (currentStep === 'dashboard') return null;

  return (
    <aside className="acad-right-panel" aria-label="Academic mentoring overview">
      <div className="rp-top">
        <p className="rp-eyebrow">ACADEMIC PROJECTS, REAL IMPACT</p>
        <h2 className="rp-heading">Turn your ideas into meaningful projects.</h2>

        <ul className="rp-features-list" aria-label="Benefits">
          {BENEFITS.map(({ icon: Icon, text }) => (
            <li key={text} className="rp-feature">
              <div className="rp-feat-icon" aria-hidden="true">
                <Icon size={14} strokeWidth={2} />
              </div>
              <span className="rp-feat-text">{text}</span>
            </li>
          ))}
        </ul>
      </div>

      {/* Compact Project Dashboard Preview */}
      <div className="rp-preview-card" aria-label="Example project dashboard preview">
        <p className="rp-preview-label">YOUR PROJECT DASHBOARD · PREVIEW</p>
        <h3 className="rp-preview-title">Smart Campus Navigator</h3>
        <p className="rp-preview-sub">Suggested for your department</p>

        <div className="rp-preview-progress">
          <div className="rp-preview-progress-head">
            <span>Milestone 2 of 5</span>
            <strong>40%</strong>
          </div>
          <div className="rp-preview-bar" aria-hidden="true">
            <span className="rp-preview-bar-fill" />
          </div>
        </div>

        <div className="rp-preview-tags">
          {PREVIEW_TAGS.map((tag) => (
            <span key={tag} className="rp-preview-tag">
              {tag}
            </span>
          ))}
        </div>
      </div>
    </aside>
  );
}
