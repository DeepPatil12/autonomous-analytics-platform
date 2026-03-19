/**
 * Dashboard Page — Premium SaaS Redesign
 */

import React, { useState, useCallback, useEffect } from 'react';
import { v4 as uuidv4 } from 'uuid';
import { motion } from 'framer-motion';
import FileUploader from '../components/FileUploader';
import ChatInterface from '../components/ChatInterface';
import ChartViewer from '../components/ChartViewer';
import RecommendationsPanel from '../components/RecommendationsPanel';
import StorylineViewer from '../components/StorylineViewer';
import { uploadFile, sendQuery, getChatHistory, generatePresentation } from '../api';
import './Dashboard.css';

const SESSION_STORAGE_KEY = 'analytics_session_id';

function getOrCreateSessionId() {
  let sid = localStorage.getItem(SESSION_STORAGE_KEY);
  if (!sid) {
    sid = uuidv4();
    localStorage.setItem(SESSION_STORAGE_KEY, sid);
  }
  return sid;
}

function StatsBadge({ analysis }) {
  if (!analysis?.summary) return null;
  const { total_rows, total_columns } = analysis.summary;
  if (!total_rows) return null;
  return (
    <div className="stats-badge">
      <span className="stats-item">
        <span className="stats-val">{total_rows?.toLocaleString()}</span>
        <span className="stats-lbl">rows</span>
      </span>
      <span className="stats-sep" />
      <span className="stats-item">
        <span className="stats-val">{total_columns}</span>
        <span className="stats-lbl">cols</span>
      </span>
    </div>
  );
}

export default function Dashboard() {
  const [sessionId] = useState(getOrCreateSessionId);
  const [activeTab, setActiveTab] = useState('dashboard'); // 'dashboard' | 'reports'
  const [rightPanel, setRightPanel] = useState('chat');    // 'chat' | 'charts' | 'insights'

  // File & upload state
  const [currentFile, setCurrentFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [uploadError, setUploadError] = useState('');

  // Analysis state
  const [analysis, setAnalysis] = useState(null);
  const [charts, setCharts] = useState([]);
  const [recommendations, setRecommendations] = useState(null);
  const [queryCharts, setQueryCharts] = useState([]);
  const [pptLoading, setPptLoading] = useState(false);

  // Chat state
  const [messages, setMessages] = useState([]);
  const [querying, setQuerying] = useState(false);
  const [, setQueryError] = useState('');

  // Load history on mount
  useEffect(() => {
    getChatHistory(sessionId)
      .then((data) => {
        if (data.messages?.length) {
          setMessages(data.messages);
        }
      })
      .catch(() => { }); // silent
  }, [sessionId]);

  // ── Upload Handler ─────────────────────────────────────────────────────
  const handleUpload = useCallback(async (file) => {
    setUploadError('');
    setUploading(true);
    setUploadProgress(0);
    setCurrentFile(file);
    setCharts([]);
    setQueryCharts([]);
    setAnalysis(null);
    setRecommendations(null);
    setActiveTab('dashboard');

    try {
      const result = await uploadFile(file, sessionId, (pct) => {
        setUploadProgress(pct);
      });

      const r = result.result || result;
      setAnalysis(r);
      setCharts(r.charts || []);
      setRecommendations(r.recommendations || null);

      const welcomeMsg = {
        role: 'assistant',
        content: buildWelcomeMessage(file.name, r),
        timestamp: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, welcomeMsg]);
      setRightPanel('chat');

    } catch (err) {
      setUploadError(err.message || 'Upload failed. Please try again.');
      setCurrentFile(null);
    } finally {
      setUploading(false);
      setUploadProgress(0);
    }
  }, [sessionId]);

  // ── Query Handler ──────────────────────────────────────────────────────
  const handleSendMessage = useCallback(async (query) => {
    if (!query.trim() || querying) return;
    setQueryError('');

    const userMsg = { role: 'user', content: query, timestamp: new Date().toISOString() };
    setMessages((prev) => [...prev, userMsg]);
    setQuerying(true);
    setQueryCharts([]);

    try {
      const result = await sendQuery(query, sessionId);

      const assistantMsg = {
        role: 'assistant',
        content: result.answer || 'Analysis complete.',
        timestamp: new Date().toISOString(),
        sources: result.sources || [],
      };
      setMessages((prev) => [...prev, assistantMsg]);

      if (result.charts?.length) {
        setQueryCharts(result.charts);
        setRightPanel('charts');
      }

    } catch (err) {
      const errMsg = {
        role: 'assistant',
        content: `⚠️ ${err.message || 'Query failed. Please try again.'}`,
        timestamp: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, errMsg]);
    } finally {
      setQuerying(false);
    }
  }, [sessionId, querying]);

  const handleGeneratePPT = async () => {
    if (!analysis || pptLoading) return;
    setPptLoading(true);
    try {
      await generatePresentation(sessionId);
    } catch (err) {
      alert('PPT generation failed: ' + (err.message || 'Unknown error'));
    } finally {
      setPptLoading(false);
    }
  };

  const displayCharts = queryCharts.length ? queryCharts : charts;

  return (
    <div className="dashboard">
      {/* ── Top Navigation ──────────────────────────────────────────── */}
      <header className="navbar">
        <div className="navbar-brand">
          <div className="brand-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
              <path strokeLinecap="round" strokeLinejoin="round"
                d="M3.75 3v11.25A2.25 2.25 0 006 16.5h2.25M3.75 3h-1.5m1.5 0h16.5m0 0h1.5m-1.5 0v11.25A2.25 2.25 0 0118 16.5h-2.25m-7.5 0h7.5m-7.5 0l-1 3m8.5-3l1 3" />
            </svg>
          </div>
          <span className="brand-name">DATAFLOW</span>
        </div>

        <nav className="navbar-nav">
          <button
            className={`nav-btn ${activeTab === 'dashboard' ? 'nav-btn--active' : ''}`}
            onClick={() => setActiveTab('dashboard')}
          >
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
              <path strokeLinecap="round" strokeLinejoin="round"
                d="M3.75 6A2.25 2.25 0 016 3.75h2.25A2.25 2.25 0 0110.5 6v2.25a2.25 2.25 0 01-2.25 2.25H6a2.25 2.25 0 01-2.25-2.25V6zM3.75 15.75A2.25 2.25 0 016 13.5h2.25a2.25 2.25 0 012.25 2.25V18a2.25 2.25 0 01-2.25 2.25H6A2.25 2.25 0 013.75 18v-2.25zM13.5 6a2.25 2.25 0 012.25-2.25H18A2.25 2.25 0 0120.25 6v2.25A2.25 2.25 0 0118 10.5h-2.25a2.25 2.25 0 01-2.25-2.25V6zM13.5 15.75a2.25 2.25 0 012.25-2.25H18a2.25 2.25 0 012.25 2.25V18A2.25 2.25 0 0118 20.25h-2.25A2.25 2.25 0 0113.5 18v-2.25z" />
            </svg>
            Dashboard
          </button>
          <button
            className={`nav-btn ${activeTab === 'reports' ? 'nav-btn--active' : ''}`}
            onClick={() => setActiveTab('reports')}
          >
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
              <path strokeLinecap="round" strokeLinejoin="round"
                d="M19.5 14.25v-2.625a3.375 3.375 0 00-3.375-3.375h-1.5A1.125 1.125 0 0113.5 7.125v-1.5a3.375 3.375 0 00-3.375-3.375H8.25m0 12.75h7.5m-7.5 3H12M10.5 2.25H5.625c-.621 0-1.125.504-1.125 1.125v17.25c0 .621.504 1.125 1.125 1.125h12.75c.621 0 1.125-.504 1.125-1.125V11.25a9 9 0 00-9-9z" />
            </svg>
            Reports
          </button>
        </nav>

        <div className="navbar-right">
          {analysis && <StatsBadge analysis={analysis} />}
          <button className="new-analysis-btn" onClick={() => {
            setCurrentFile(null);
            setAnalysis(null);
            setCharts([]);
            setRecommendations(null);
            setMessages([]);
            setQueryCharts([]);
          }}>
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path strokeLinecap="round" strokeLinejoin="round" d="M12 4.5v15m7.5-7.5h-15" />
            </svg>
            New Analysis
          </button>
          <div className="user-avatar">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
              <path strokeLinecap="round" strokeLinejoin="round"
                d="M15.75 6a3.75 3.75 0 11-7.5 0 3.75 3.75 0 017.5 0zM4.501 20.118a7.5 7.5 0 0114.998 0A17.933 17.933 0 0112 21.75c-2.676 0-5.216-.584-7.499-1.632z" />
            </svg>
          </div>
        </div>
      </header>

      {/* ── Main Layout ─────────────────────────────────────────────── */}
      {activeTab === 'dashboard' ? (
        <main className="dashboard-main">
          {/* LEFT COLUMN */}
          <aside className="left-col">
            <section className="panel panel--upload">
              <h2 className="panel-title">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
                  <path strokeLinecap="round" strokeLinejoin="round"
                    d="M3 16.5v2.25A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75V16.5m-13.5-9L12 3m0 0l4.5 4.5M12 3v13.5" />
                </svg>
                Upload File
              </h2>
              <FileUploader
                onUpload={handleUpload}
                uploading={uploading}
                uploadProgress={uploadProgress}
                currentFile={currentFile}
              />
              {uploadError && (
                <div className="error-banner">⚠️ {uploadError}</div>
              )}
              {analysis && (
                <button
                  onClick={handleGeneratePPT}
                  disabled={pptLoading}
                  style={{
                    marginTop: 12, width: '100%', padding: '9px 0',
                    background: pptLoading ? 'var(--bg-elevated)' : 'rgba(16,185,129,0.08)',
                    border: '1px solid rgba(16,185,129,0.3)',
                    borderRadius: 'var(--radius-md)',
                    color: pptLoading ? 'var(--text-muted)' : 'var(--accent-green)',
                    fontSize: 13, fontWeight: 600,
                    cursor: pptLoading ? 'not-allowed' : 'pointer',
                    display: 'flex', alignItems: 'center',
                    justifyContent: 'center', gap: 7,
                    transition: 'all 0.2s',
                  }}
                >
                  {pptLoading ? '⏳ Generating…' : '📊 Generate Presentation (.pptx)'}
                </button>
              )}
            </section>

            {/* Right panel switcher on mobile / below upload on desktop */}
            <div className="mobile-panel-tabs">
              <button className={`mobile-tab ${rightPanel === 'chat' ? 'mobile-tab--active' : ''}`}
                onClick={() => setRightPanel('chat')}>Chat</button>
              <button className={`mobile-tab ${rightPanel === 'charts' ? 'mobile-tab--active' : ''}`}
                onClick={() => setRightPanel('charts')}>Charts</button>
              <button className={`mobile-tab ${rightPanel === 'insights' ? 'mobile-tab--active' : ''}`}
                onClick={() => setRightPanel('insights')}>Insights</button>
            </div>
          </aside>

          {/* CENTER / MAIN PANEL */}
          <section className="center-col">
            <div className="center-tabs">
              <button
                className={`center-tab ${rightPanel === 'charts' ? 'center-tab--active' : ''}`}
                onClick={() => setRightPanel('charts')}
              >
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
                  <path strokeLinecap="round" strokeLinejoin="round"
                    d="M3 13.125C3 12.504 3.504 12 4.125 12h2.25c.621 0 1.125.504 1.125 1.125v6.75C7.5 20.496 6.996 21 6.375 21h-2.25A1.125 1.125 0 013 19.875v-6.75zM9.75 8.625c0-.621.504-1.125 1.125-1.125h2.25c.621 0 1.125.504 1.125 1.125v11.25c0 .621-.504 1.125-1.125 1.125h-2.25a1.125 1.125 0 01-1.125-1.125V8.625zM16.5 4.125c0-.621.504-1.125 1.125-1.125h2.25C20.496 3 21 3.504 21 4.125v15.75c0 .621-.504 1.125-1.125 1.125h-2.25a1.125 1.125 0 01-1.125-1.125V4.125z" />
                </svg>
                Visualizations
                {displayCharts.length > 0 && (
                  <span className="tab-badge">{displayCharts.length}</span>
                )}
              </button>
              <button
                className={`center-tab ${rightPanel === 'insights' ? 'center-tab--active' : ''}`}
                onClick={() => setRightPanel('insights')}
              >
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
                  <path strokeLinecap="round" strokeLinejoin="round"
                    d="M12 18v-5.25m0 0a6.01 6.01 0 001.5-.189m-1.5.189a6.01 6.01 0 01-1.5-.189m3.75 7.478a12.06 12.06 0 01-4.5 0m3.75 2.383a14.406 14.406 0 01-3 0M14.25 18v-.192c0-.983.658-1.823 1.508-2.316a7.5 7.5 0 10-7.517 0c.85.493 1.509 1.333 1.509 2.316V18" />
                </svg>
                AI Insights
              </button>
              <button
                className={`center-tab ${rightPanel === 'storyline' ? 'center-tab--active' : ''}`}
                onClick={() => setRightPanel('storyline')}
              >
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
                  <path strokeLinecap="round" strokeLinejoin="round"
                    d="M12 6.042A8.967 8.967 0 006 3.75c-1.052 0-2.062.18-3 .512v14.25A8.987 8.987 0 016 18c2.305 0 4.408.867 6 2.292m0-14.25a8.966 8.966 0 016-2.292c1.052 0 2.062.18 3 .512v14.25A8.987 8.987 0 0018 18a8.966 8.966 0 00-6 2.292m0-14.25v14.25" />
                </svg>
                Storyline
              </button>
            </div>

            <div className="center-panel-body">
              {rightPanel === 'charts' && (
                <ChartViewer charts={displayCharts} loading={uploading} file={currentFile} />
              )}
              {rightPanel === 'insights' && (
                <RecommendationsPanel
                  recommendations={recommendations}
                  loading={uploading}
                />
              )}
              {rightPanel === 'storyline' && (
                <StorylineViewer
                  sessionId={sessionId}
                  hasFile={!!currentFile && !uploading}
                />
              )}
            </div>
          </section>

          {/* RIGHT COLUMN — CHAT */}
          <aside className="right-col">
            <div className="center-tabs" style={{ justifyContent: 'flex-start' }}>
              <button
                className={`center-tab center-tab--active`}
                style={{ flex: 1 }}
              >
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
                  <path strokeLinecap="round" strokeLinejoin="round"
                    d="M20.25 8.511c.884.284 1.5 1.128 1.5 2.097v4.286c0 1.136-.847 2.1-1.98 2.193-.34.027-.68.052-1.02.072v3.091l-3-3c-1.354 0-2.694-.055-4.02-.163a2.115 2.115 0 01-.825-.242m9.345-8.334a2.126 2.126 0 00-.476-.095 48.64 48.64 0 00-8.048 0c-1.131.094-1.976 1.057-1.976 2.192v4.286c0 .837.46 1.58 1.155 1.951m9.345-8.334V6.637c0-1.621-1.152-3.026-2.76-3.235A48.455 48.455 0 0011.25 3c-2.115 0-4.198.137-6.24.402-1.608.209-2.76 1.614-2.76 3.235v6.226c0 1.621 1.152 3.026 2.76 3.235.577.075 1.157.14 1.74.194V21l4.155-4.155" />
                </svg>
                Insight AI
              </button>
            </div>
            <div className="chat-panel-body">
              <ChatInterface
                messages={messages}
                onSendMessage={handleSendMessage}
                loading={querying}
                hasFile={!!currentFile && !uploading}
                currentFile={currentFile}
              />
            </div>
          </aside>
        </main>
      ) : (
        <ReportsView analysis={analysis} charts={charts} recommendations={recommendations} />
      )}
    </div>
  );
}

// ── Reports Tab ──────────────────────────────────────────────────────────────
function ReportsView({ analysis, charts, recommendations }) {
  if (!analysis) {
    return (
      <motion.div className="empty-dashboard" initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
        <div className="empty-content">
          <div className="empty-illustration">
            <div className="ill-circle ill-circle-1" />
            <div className="ill-circle ill-circle-3"><svg className="ill-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" /><polyline points="14 2 14 8 20 8" /><line x1="16" y1="13" x2="8" y2="13" /><line x1="16" y1="17" x2="8" y2="17" /><polyline points="10 9 9 9 8 9" /></svg></div>
          </div>
          <h3 style={{ marginBottom: '8px' }}>No Reports Available</h3>
          <p className="text-muted">Upload and analyze a file on the Dashboard to generate detailed reports.</p>
        </div>
      </motion.div>
    );
  }

  const stats = analysis.statistics || {};
  const overview = analysis.summary || {};
  const missing = analysis.missing_values || {};

  return (
    <div className="reports-view">
      <div className="reports-header">
        <h1 className="reports-title">Analysis Report</h1>
        <span className="reports-file">{analysis.file_name}</span>
      </div>

      <div className="reports-grid">
        {/* Overview */}
        <div className="report-section">
          <h3 className="report-section-title">Dataset Overview</h3>
          <div className="report-table">
            <div className="report-row"><span>Total Rows</span><strong>{overview.total_rows?.toLocaleString()}</strong></div>
            <div className="report-row"><span>Total Columns</span><strong>{overview.total_columns}</strong></div>
            <div className="report-row"><span>Duplicate Rows</span><strong>{overview.duplicate_rows ?? 0}</strong></div>
            <div className="report-row"><span>Missing Data</span><strong>{missing.total_missing_percentage ?? 0}%</strong></div>
          </div>
        </div>

        {/* Statistics */}
        {Object.keys(stats).length > 0 && (
          <div className="report-section report-section--wide">
            <h3 className="report-section-title">Statistical Summary</h3>
            <div className="stats-table-wrapper">
              <table className="stats-table">
                <thead>
                  <tr>
                    <th>Column</th>
                    <th>Mean</th>
                    <th>Std Dev</th>
                    <th>Min</th>
                    <th>Max</th>
                    <th>Sum</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(stats).map(([col, s]) => (
                    <tr key={col}>
                      <td className="col-name">{col}</td>
                      <td>{s.mean != null ? Number(s.mean).toFixed(2) : '—'}</td>
                      <td>{s.std != null ? Number(s.std).toFixed(2) : '—'}</td>
                      <td>{s.min != null ? Number(s.min).toFixed(2) : '—'}</td>
                      <td>{s.max != null ? Number(s.max).toFixed(2) : '—'}</td>
                      <td>{s.sum != null ? Number(s.sum).toLocaleString(undefined, { maximumFractionDigits: 0 }) : '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* Recommendations Summary */}
        {recommendations && (
          <div className="report-section">
            <h3 className="report-section-title">AI Recommendations</h3>
            <RecommendationsPanel recommendations={recommendations} loading={false} />
          </div>
        )}
      </div>
    </div>
  );
}

// ── Helpers ──────────────────────────────────────────────────────────────────
function buildWelcomeMessage(filename, result) {
  const overview = result?.summary || {};
  const fileType = result?.file_type;

  if (fileType === 'structured') {
    return (
      `✅ **${filename}** has been analyzed successfully!\n\n` +
      `📊 **Dataset:** ${overview.total_rows?.toLocaleString() || 'N/A'} rows × ` +
      `${overview.total_columns || 'N/A'} columns\n\n` +
      `The charts and insights have been generated. Ask me anything about your data — ` +
      `trends, comparisons, anomalies, or business recommendations.`
    );
  } else {
    return (
      `✅ **${filename}** has been indexed successfully!\n\n` +
      `📄 Document ready for Q&A. Ask me any question about the content and ` +
      `I'll find the relevant sections and provide an answer.`
    );
  }
}
