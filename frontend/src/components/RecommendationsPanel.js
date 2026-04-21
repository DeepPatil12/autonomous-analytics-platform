/**
 * RecommendationsPanel Component
 * Displays AI-generated business insights, recommendations, and strategic advice.
 */

import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import './RecommendationsPanel.css';

const PRIORITY_CONFIG = {
  HIGH:   { label: 'HIGH',   color: '#F43F5E', bg: 'rgba(244,63,94,0.1)' },
  MEDIUM: { label: 'MED',    color: '#F59E0B', bg: 'rgba(245,158,11,0.1)' },
  LOW:    { label: 'LOW',    color: '#10B981', bg: 'rgba(16,185,129,0.1)' },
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
    <motion.div 
      className={`rec-card ${expanded ? 'rec-card--expanded' : ''}`}
      layout
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3, delay: index * 0.05 }}
    >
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
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path strokeLinecap="round" strokeLinejoin="round" d="M19 9l-7 7-7-7" />
          </svg>
        </button>
      </div>

      <AnimatePresence>
        {expanded && (
          <motion.div 
            className="rec-card-body"
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: 'auto', opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.3, ease: 'easeInOut' }}
          >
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
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}

const formatBold = (text) => {
  if (typeof text !== 'string') return text;
  const parts = text.split(/\*\*(.*?)\*\*/g);
  return parts.map((part, i) => (i % 2 === 1 ? <strong key={i} style={{color: 'var(--text-main)', fontWeight: 800}}>{part}</strong> : part));
};

function InsightList({ items, color }) {
  if (!items?.length) return null;
  return (
    <motion.ul 
      className="insight-list"
      initial="hidden"
      animate="show"
      variants={{
        hidden: { opacity: 0 },
        show: { opacity: 1, transition: { staggerChildren: 0.05 } }
      }}
    >
      {items.map((item, i) => {
        let text = typeof item === 'string' 
          ? item 
          : `**${item.title || item.risk || item.area || 'Insight'}**: ${item.description}`;
        return (
          <motion.li 
            key={i} 
            className="insight-item"
            variants={{
              hidden: { opacity: 0, x: -10 },
              show: { opacity: 1, x: 0 }
            }}
          >
            <span className="insight-dot" style={{ background: color, boxShadow: `0 0 8px ${color}` }} />
            <span className="insight-text">{formatBold(text)}</span>
          </motion.li>
        );
      })}
    </motion.ul>
  );
}

export default function RecommendationsPanel({ recommendations, loading }) {
  const [activeSection, setActiveSection] = useState('insights');

  if (loading) {
    return (
      <div className="rec-panel">
        <div className="rec-loading">
          <div className="rec-loading-spinner" />
          <p>Analyzing context & generating insights…</p>
        </div>
      </div>
    );
  }

  if (!recommendations) {
    return (
      <motion.div 
        className="rec-panel rec-panel--empty"
        initial={{ opacity: 0, scale: 0.95 }}
        animate={{ opacity: 1, scale: 1 }}
        transition={{ duration: 0.4 }}
      >
        <svg className="rec-empty-icon" viewBox="0 0 24 24" fill="none" stroke="var(--accent-cyan)" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
          <path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41" />
          <circle cx="12" cy="12" r="4" />
        </svg>
        <p className="rec-empty-title">Awaiting AI Analysis</p>
        <p className="rec-empty-hint">Once processing is complete, actionable insights will drop here.</p>
      </motion.div>
    );
  }

  const {
    executive_summary,
    key_insights = [],
    opportunities = [],
    risks_and_concerns = [],
    action_plan = [],
  } = recommendations;

  const recs = action_plan?.length ? action_plan.map((item, i) => ({
    priority: i < 2 ? 'HIGH' : i < 4 ? 'MEDIUM' : 'LOW',
    action: item?.action || String(item),
    expected_impact: item?.expected_outcome || '',
  })) : (recommendations.recommendations || []);

  const next_steps = recommendations.next_steps?.length 
    ? recommendations.next_steps 
    : recs.slice(0, 2).map((r, i) => `**Step ${i + 1}**: ${r.action}`);

  const sections = [
    { id: 'insights',    label: 'Key Insights',    count: key_insights.length },
    { id: 'recs',        label: 'Action Plan',     count: recs.length },
    { id: 'opps',        label: 'Opportunities', count: opportunities.length },
    { id: 'risks',       label: 'Risk Factors',       count: risks_and_concerns.length },
  ].filter(s => s.count > 0);

  return (
    <div className="rec-panel">
      {/* Executive Summary */}
      {executive_summary && (
        <motion.div 
          className="exec-summary"
          initial={{ opacity: 0, y: -10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4 }}
        >
          <div className="exec-summary-header">
            <span className="exec-icon">⚡</span>
            <span className="exec-label">Strategic Summary</span>
          </div>
          <p className="exec-text">{executive_summary}</p>
        </motion.div>
      )}

      {/* Section Tabs */}
      {sections.length > 0 && (
        <motion.div 
          className="rec-tabs"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.2 }}
        >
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
        </motion.div>
      )}

      {/* Section Content */}
      <AnimatePresence mode="wait">
        <motion.div 
          key={activeSection}
          className="rec-section-content"
          initial={{ opacity: 0, x: 10 }}
          animate={{ opacity: 1, x: 0 }}
          exit={{ opacity: 0, x: -10 }}
          transition={{ duration: 0.2 }}
        >
          {activeSection === 'insights' && (
            <div className="rec-section">
              <InsightList items={key_insights} color="var(--accent-purple)" />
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
              <InsightList items={opportunities} color="var(--accent-cyan-soft)" />
            </div>
          )}

          {activeSection === 'risks' && (
            <div className="rec-section">
              <InsightList items={risks_and_concerns} color="var(--accent-rose)" />
            </div>
          )}
        </motion.div>
      </AnimatePresence>

      {/* Next Steps */}
      {next_steps?.length > 0 && (
        <motion.div 
          className="next-steps"
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.4 }}
        >
          <span className="next-steps-label">Immediate Next Steps</span>
          {next_steps.map((step, i) => (
            <div key={i} className="next-step-item">
              <span className="next-step-num">{i + 1}</span>
              <span className="next-step-text">{formatBold(step)}</span>
            </div>
          ))}
        </motion.div>
      )}
    </div>
  );
}
