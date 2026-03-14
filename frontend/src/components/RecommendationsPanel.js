/**
 * RecommendationsPanel Component
 * Displays AI-generated business insights, recommendations, and strategic advice.
 */

import React, { useState } from 'react';
import './RecommendationsPanel.css';

const PRIORITY_CONFIG = {
  HIGH:   { label: 'HIGH',   color: '#F43F5E', bg: 'rgba(244,63,94,0.1)',   icon: '🔴' },
  MEDIUM: { label: 'MED',    color: '#F59E0B', bg: 'rgba(245,158,11,0.1)',  icon: '🟡' },
  LOW:    { label: 'LOW',    color: '#10B981', bg: 'rgba(16,185,129,0.1)',  icon: '🟢' },
};

function PriorityBadge({ priority }) {
  const cfg = PRIORITY_CONFIG[priority?.toUpperCase()] || PRIORITY_CONFIG.MEDIUM;
  return (
    <span
      className="priority-badge"
      style={{ color: cfg.color, background: cfg.bg, borderColor: cfg.color + '40' }}
    >
      {cfg.label}
    </span>
  );
}

function RecommendationCard({ rec, index }) {
  const [expanded, setExpanded] = useState(false);
  return (
    <div className={`rec-card ${expanded ? 'rec-card--expanded' : ''}`}>
      <div className="rec-card-header" onClick={() => setExpanded(!expanded)}>
        <div className="rec-card-left">
          <span className="rec-number">{String(index + 1).padStart(2, '0')}</span>
          <div className="rec-card-content">
            <div className="rec-card-top">
              <PriorityBadge priority={rec.priority} />
              <span className="rec-action">{rec.action}</span>
            </div>
          </div>
        </div>
        <button className="rec-expand-btn">
          <svg
            viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"
            style={{ transform: expanded ? 'rotate(180deg)' : 'none', transition: 'transform 0.2s' }}
          >
            <path strokeLinecap="round" strokeLinejoin="round" d="M19 9l-7 7-7-7" />
          </svg>
        </button>
      </div>

      {expanded && (
        <div className="rec-card-body animate-fade-in">
          {rec.rationale && (
            <div className="rec-detail">
              <span className="rec-detail-label">📋 Rationale</span>
              <p className="rec-detail-text">{rec.rationale}</p>
            </div>
          )}
          {rec.expected_impact && (
            <div className="rec-detail">
              <span className="rec-detail-label">🎯 Expected Impact</span>
              <p className="rec-detail-text">{rec.expected_impact}</p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function InsightList({ items, icon, color }) {
  if (!items?.length) return null;
  return (
    <ul className="insight-list">
      {items.map((item, i) => (
        <li key={i} className="insight-item">
          <span className="insight-dot" style={{ background: color }} />
          <span className="insight-text">{item}</span>
        </li>
      ))}
    </ul>
  );
}

export default function RecommendationsPanel({ recommendations, loading }) {
  const [activeSection, setActiveSection] = useState('insights');

  if (loading) {
    return (
      <div className="rec-panel">
        <div className="rec-loading">
          <div className="rec-loading-spinner" />
          <p>Generating AI recommendations…</p>
        </div>
      </div>
    );
  }

  if (!recommendations) {
    return (
      <div className="rec-panel rec-panel--empty">
        <div className="rec-empty-icon">💡</div>
        <p className="rec-empty-title">No recommendations yet</p>
        <p className="rec-empty-hint">Upload a file to receive AI-powered business insights</p>
      </div>
    );
  }

  const {
    executive_summary,
    key_insights = [],
    opportunities = [],
    risks_and_concerns = [],
    recommendations: recs = [],
    next_steps = [],
  } = recommendations;

  const sections = [
    { id: 'insights',    label: 'Insights',    count: key_insights.length },
    { id: 'recs',        label: 'Actions',     count: recs.length },
    { id: 'opps',        label: 'Opportunities', count: opportunities.length },
    { id: 'risks',       label: 'Risks',       count: risks_and_concerns.length },
  ].filter(s => s.count > 0);

  return (
    <div className="rec-panel">
      {/* Executive Summary */}
      {executive_summary && (
        <div className="exec-summary">
          <div className="exec-summary-header">
            <span className="exec-icon">⚡</span>
            <span className="exec-label">Executive Summary</span>
          </div>
          <p className="exec-text">{executive_summary}</p>
        </div>
      )}

      {/* Section Tabs */}
      {sections.length > 0 && (
        <div className="rec-tabs">
          {sections.map((s) => (
            <button
              key={s.id}
              className={`rec-tab ${activeSection === s.id ? 'rec-tab--active' : ''}`}
              onClick={() => setActiveSection(s.id)}
            >
              {s.label}
              <span className="rec-tab-count">{s.count}</span>
            </button>
          ))}
        </div>
      )}

      {/* Section Content */}
      <div className="rec-section-content animate-fade-in">

        {activeSection === 'insights' && (
          <div className="rec-section">
            <InsightList items={key_insights} color="var(--accent-blue)" />
          </div>
        )}

        {activeSection === 'recs' && (
          <div className="rec-section">
            {recs.map((rec, i) => (
              <RecommendationCard key={i} rec={rec} index={i} />
            ))}
          </div>
        )}

        {activeSection === 'opps' && (
          <div className="rec-section">
            <InsightList items={opportunities} color="var(--accent-green)" />
          </div>
        )}

        {activeSection === 'risks' && (
          <div className="rec-section">
            <InsightList items={risks_and_concerns} color="var(--accent-rose)" />
          </div>
        )}
      </div>

      {/* Next Steps */}
      {next_steps?.length > 0 && (
        <div className="next-steps">
          <p className="next-steps-label">🚀 Next Steps</p>
          {next_steps.map((step, i) => (
            <div key={i} className="next-step-item">
              <span className="next-step-num">{i + 1}</span>
              <span className="next-step-text">{step}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
