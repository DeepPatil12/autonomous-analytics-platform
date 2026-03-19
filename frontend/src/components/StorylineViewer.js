/**
 * StorylineViewer Component
 * Renders the full AI-generated storyline with animated nodes,
 * headline, intro, and outro. No heavy dependencies — pure CSS animation.
 */

import React, { useState } from 'react';
import StoryNode from './StoryNode';
import { generateStoryline } from '../api';
import './StorylineViewer.css';

export default function StorylineViewer({ sessionId, hasFile }) {
    const [storyline, setStoryline] = useState(null);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState('');

    const handleGenerate = async () => {
        if (!sessionId || loading) return;
        setLoading(true);
        setError('');
        setStoryline(null);

        try {
            const data = await generateStoryline(sessionId);
            setStoryline(data.storyline);
        } catch (err) {
            setError(err.message || 'Failed to generate storyline. Please try again.');
        } finally {
            setLoading(false);
        }
    };

    // ── Empty / No file ────────────────────────────────────────────────────────
    if (!hasFile) {
        return (
            <div className="storyline-empty">
                <div className="storyline-empty-icon">📖</div>
                <h3>No Data Yet</h3>
                <p>Upload and analyze a CSV or Excel file to generate an AI-powered business storyline.</p>
            </div>
        );
    }

    // ── Initial / Generate button ──────────────────────────────────────────────
    if (!storyline && !loading) {
        return (
            <div className="storyline-prompt">
                <div className="storyline-prompt-icon">✨</div>
                <h3 className="storyline-prompt-title">AI Business Storyline</h3>
                <p className="storyline-prompt-subtitle">
                    Convert your analysis into a structured, narrated business story — sequenced by importance.
                </p>
                {error && <div className="storyline-error">⚠️ {error}</div>}
                <button className="storyline-generate-btn" onClick={handleGenerate}>
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
                        <path strokeLinecap="round" strokeLinejoin="round"
                            d="M9.813 15.904L9 18.75l-.813-2.846a4.5 4.5 0 00-3.09-3.09L2.25 12l2.846-.813a4.5 4.5 0 003.09-3.09L9 5.25l.813 2.846a4.5 4.5 0 003.09 3.09L15.75 12l-2.846.813a4.5 4.5 0 00-3.09 3.09z" />
                    </svg>
                    Generate Storyline
                </button>
            </div>
        );
    }

    // ── Loading ────────────────────────────────────────────────────────────────
    if (loading) {
        return (
            <div className="storyline-loading">
                <div className="storyline-loading-ring" />
                <p className="storyline-loading-text">Crafting your business narrative…</p>
                <p className="storyline-loading-hint">AI is sequencing and narrating insights</p>
            </div>
        );
    }

    // ── Storyline Rendered ─────────────────────────────────────────────────────
    const { headline, narrative_intro, nodes = [], narrative_outro, filename, total_nodes } = storyline;

    return (
        <div className="storyline-viewer">
            {/* Header */}
            <div className="storyline-header animate-fade-in">
                <div className="storyline-meta">
                    <span className="storyline-label">AI STORYLINE</span>
                    <span className="storyline-count">{total_nodes} insights</span>
                </div>
                <h2 className="storyline-headline">{headline}</h2>
                <p className="storyline-source">📁 {filename}</p>
            </div>

            {/* Narrative Intro */}
            {narrative_intro && (
                <div className="storyline-narrative storyline-narrative--intro animate-fade-in">
                    <span className="narrative-tag">OPENING</span>
                    <p>{narrative_intro}</p>
                </div>
            )}

            {/* Node Thread */}
            <div className="storyline-thread">
                {nodes.map((node, i) => (
                    <StoryNode
                        key={node.position}
                        node={node}
                        isLast={i === nodes.length - 1}
                    />
                ))}
            </div>

            {/* Narrative Outro */}
            {narrative_outro && (
                <div className="storyline-narrative storyline-narrative--outro animate-fade-in">
                    <span className="narrative-tag">CONCLUSION</span>
                    <p>{narrative_outro}</p>
                </div>
            )}

            {/* Regenerate */}
            <button className="storyline-regen-btn" onClick={handleGenerate}>
                ↺ Regenerate Storyline
            </button>
        </div>
    );
}
