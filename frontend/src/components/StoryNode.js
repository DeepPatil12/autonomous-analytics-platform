/**
 * StoryNode — Single node in the storyline thread.
 * Receives position, type, title, value, detail, narration, severity.
 * Animates in with a CSS delay based on position.
 */

import React, { useState } from 'react';

const TYPE_CONFIG = {
    overview: { icon: '📊', accent: '#3B82F6' },
    metric: { icon: '💰', accent: '#10B981' },
    trend: { icon: '📈', accent: '#06B6D4' },
    anomaly: { icon: '⚠️', accent: '#F43F5E' },
    correlation: { icon: '🔗', accent: '#8B5CF6' },
    category: { icon: '🏷️', accent: '#F59E0B' },
    distribution: { icon: '📉', accent: '#EC4899' },
    data_quality: { icon: '🔍', accent: '#94A3B8' },
};

const SEVERITY_COLOR = {
    critical: '#F43F5E',
    high: '#F97316',
    medium: '#F59E0B',
    low: '#10B981',
};

export default function StoryNode({ node, isLast }) {
    const [expanded, setExpanded] = useState(false);
    const cfg = TYPE_CONFIG[node.type] || { icon: '💡', accent: '#3B82F6' };
    const sevColor = SEVERITY_COLOR[node.severity] || '#94A3B8';
    const delay = `${(node.position - 1) * 120}ms`;

    return (
        <div
            className="story-node-wrapper"
            style={{ animationDelay: delay }}
        >
            {/* ── Connector line above (except first) ── */}
            {node.position > 1 && (
                <div className="story-connector">
                    <div className="story-connector-line" style={{ borderColor: cfg.accent + '40' }} />
                </div>
            )}

            <div
                className={`story-node ${expanded ? 'story-node--expanded' : ''}`}
                style={{ '--node-accent': cfg.accent }}
            >
                {/* Left accent bar */}
                <div className="story-node-bar" style={{ background: cfg.accent }} />

                {/* Position badge */}
                <div className="story-node-pos" style={{ background: cfg.accent + '20', color: cfg.accent }}>
                    {String(node.position).padStart(2, '0')}
                </div>

                {/* Icon */}
                <div className="story-node-icon">{cfg.icon}</div>

                {/* Content */}
                <div className="story-node-body">
                    <div className="story-node-header">
                        <span className="story-node-type">{node.type.replace('_', ' ')}</span>
                        <span className="story-node-severity" style={{ color: sevColor, background: sevColor + '15' }}>
                            {node.severity}
                        </span>
                    </div>
                    <h4 className="story-node-title">{node.title}</h4>
                    <p className="story-node-value" style={{ color: cfg.accent }}>{node.value}</p>

                    {/* Narration */}
                    <p className="story-node-narration">{node.narration}</p>

                    {/* Expandable detail */}
                    {node.detail && (
                        <button
                            className="story-node-expand"
                            onClick={() => setExpanded(!expanded)}
                        >
                            {expanded ? '▲ Less detail' : '▼ More detail'}
                        </button>
                    )}
                    {expanded && (
                        <p className="story-node-detail animate-fade-in">{node.detail}</p>
                    )}
                </div>
            </div>

            {/* ── Connector line below (except last) ── */}
            {!isLast && (
                <div className="story-connector">
                    <div className="story-connector-line" style={{ borderColor: cfg.accent + '40' }} />
                </div>
            )}
        </div>
    );
}
