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
import { uploadFile, sendQuery, getChatHistory } from '../api';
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

export default function Dashboard() {
  const [sessionId] = useState(getOrCreateSessionId);
  const [activeTab, setActiveTab] = useState('dashboard'); // 'dashboard' | 'reports'
  const [isSidebarCollapsed, setIsSidebarCollapsed] = useState(false);

  // File & upload state
  const [currentFile, setCurrentFile]       = useState(null);
  const [uploading, setUploading]           = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [uploadError, setUploadError]       = useState('');

  // Analysis state
  const [analysis, setAnalysis]               = useState(null);
  const [charts, setCharts]                   = useState([]);
  const [recommendations, setRecommendations] = useState(null);
  const [queryCharts, setQueryCharts]         = useState([]);

  // Chat state
  const [messages, setMessages]   = useState([]);
  const [querying, setQuerying]   = useState(false);
  const [queryError, setQueryError] = useState('');

  // Mobile toggle state
  const [mobileView, setMobileView] = useState('main'); // 'main' | 'chat'

  // Load history on mount
  useEffect(() => {
    getChatHistory(sessionId)
      .then((data) => {
        if (data.messages?.length) {
          setMessages(data.messages);
        }
      })
      .catch(() => {}); // silent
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

  const displayCharts = queryCharts.length ? queryCharts : charts;

  return (
    <div className="dashboard">
      <div className="bg-mesh" />

      {/* ── 1. LEFT NAVIGATION RAIL ────────────────────────────────────────── */}
      <motion.nav 
        className={`left-rail ${isSidebarCollapsed ? 'left-rail--collapsed' : ''}`}
        initial={{ x: -280, opacity: 0 }}
        animate={{ x: 0, opacity: 1 }}
        transition={{ duration: 0.5, ease: 'easeOut' }}
      >
        <div className="brand">
          <div className="brand-left">
            <div className="brand-logo">
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                <polygon points="12 2 2 7 12 12 22 7 12 2"></polygon>
                <polyline points="2 17 12 22 22 17"></polyline>
                <polyline points="2 12 12 17 22 12"></polyline>
              </svg>
            </div>
            <span className="brand-text">DataFlow</span>
          </div>
          <button className="rail-toggle-btn" onClick={() => setIsSidebarCollapsed(!isSidebarCollapsed)}>
            <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ transform: isSidebarCollapsed ? 'rotate(180deg)' : 'none', transition: 'transform 0.3s' }}>
              <polyline points="15 18 9 12 15 6"></polyline>
            </svg>
          </button>
        </div>

        <div className="nav-menu">
          <motion.button whileTap={{ scale: 0.95 }} className={`nav-item ${activeTab === 'dashboard' ? 'active' : ''}`} onClick={() => { setActiveTab('dashboard'); setMobileView('main'); }}>
            {activeTab === 'dashboard' && <motion.div layoutId="nav-bg" className="nav-item-active-bg" />}
            <svg className="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><rect x="3" y="3" width="7" height="9" rx="1"/><rect x="14" y="3" width="7" height="5" rx="1"/><rect x="14" y="12" width="7" height="9" rx="1"/><rect x="3" y="16" width="7" height="5" rx="1"/></svg>
            <span className="nav-text">Dashboard</span>
          </motion.button>
          <motion.button whileTap={{ scale: 0.95 }} className={`nav-item ${activeTab === 'reports' ? 'active' : ''}`} onClick={() => { setActiveTab('reports'); setMobileView('main'); }}>
            {activeTab === 'reports' && <motion.div layoutId="nav-bg" className="nav-item-active-bg" />}
            <svg className="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/><polyline points="10 9 9 9 8 9"/></svg>
            <span className="nav-text">Reports</span>
          </motion.button>
          <motion.button whileTap={{ scale: 0.95 }} className={`nav-item ${mobileView === 'chat' ? 'active' : ''}`} onClick={() => setMobileView('chat')} style={{ display: 'none' /* Handled in CSS media query for mobile */ }}>
             <svg className="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>
             <span className="nav-text">AI Assistant</span>
          </motion.button>
        </div>

        <div className="rail-upload-widget">
          <FileUploader
            onUpload={handleUpload}
            uploading={uploading}
            uploadProgress={uploadProgress}
            currentFile={currentFile}
            error={uploadError}
          />
        </div>
      </motion.nav>

      {/* ── Main Layout Wrapper ────────────────────────────────────────────── */}
      <main className="main-content">
        
        {/* ── 2. TOP PRODUCT BAR ─────────────────────────────────────────── */}
        <motion.header 
          className="top-bar"
          initial={{ y: -72, opacity: 0 }}
          animate={{ y: 0, opacity: 1 }}
          transition={{ duration: 0.5, delay: 0.1, ease: 'easeOut' }}
        >
          <div className="search-wrapper">
            <svg className="search-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line>
            </svg>
            <input type="text" className="search-input" placeholder="Search analytics, charts, or ask AI..." />
          </div>

          <div className="top-bar-right">
            {analysis?.summary && (
              <div className="top-stats">
                <div className="top-stat-item">
                  <span className="top-stat-val">{analysis.summary.total_rows?.toLocaleString() || 0}</span>
                  <span className="top-stat-lbl">Rows</span>
                </div>
                <div className="top-stat-item">
                  <span className="top-stat-val">{analysis.summary.total_columns || 0}</span>
                  <span className="top-stat-lbl">Cols</span>
                </div>
              </div>
            )}
            <button className="btn-primary" onClick={() => {
              setCurrentFile(null); setAnalysis(null); setCharts([]); setRecommendations(null); setMessages([]); setQueryCharts([]); setActiveTab('dashboard');
            }}>
              <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
              New Analysis
            </button>
            <button className="icon-btn">
              <div className="notification-dot" />
              <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"></path><path d="M13.73 21a2 2 0 0 1-3.46 0"></path></svg>
            </button>
            <button className="avatar-btn">
              <div className="avatar-inner">
                <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" style={{color: 'var(--text-secondary)'}}><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path><circle cx="12" cy="7" r="4"></circle></svg>
              </div>
            </button>
          </div>
        </motion.header>

        <div className="content-area">
          {/* ── 3. MAIN ANALYTICS GRID ───────────────────────────────────── */}
          <div className="analytics-grid" style={{ display: mobileView === 'main' ? 'flex' : 'none' }}>
            <motion.div 
              className="greeting-sec"
              initial={{ y: 20, opacity: 0 }}
              animate={{ y: 0, opacity: 1 }}
              transition={{ delay: 0.2 }}
            >
              <h2 className="greeting-title">
                {activeTab === 'dashboard' ? 'Insight Dashboard' : 'Analysis Reports'}
              </h2>
              <p className="greeting-subtitle text-muted">
                {activeTab === 'dashboard' ? 'Overview of your uploaded data and generated visualizations.' : 'Detailed statistical analysis and metadata.'}
              </p>
            </motion.div>

            {activeTab === 'dashboard' ? (
              <>
                {(!currentFile && !analysis && !uploading) ? (
                  <motion.div 
                    className="empty-dashboard"
                    initial={{ scale: 0.95, opacity: 0 }}
                    animate={{ scale: 1, opacity: 1 }}
                    transition={{ delay: 0.3 }}
                  >
                    <div className="empty-content">
                      <div className="empty-illustration">
                        <div className="ill-circle ill-circle-1" />
                        <div className="ill-circle ill-circle-2" />
                        <div className="ill-circle ill-circle-3">
                           <svg className="ill-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path><polyline points="17 8 12 3 7 8"></polyline><line x1="12" y1="3" x2="12" y2="15"></line></svg>
                        </div>
                      </div>
                      <h3 style={{ marginBottom: '8px' }}>No Data Source Connected</h3>
                      <p className="text-muted" style={{ marginBottom: '24px' }}>Upload a dataset through the sidebar to start generating intelligent insights and visualizations automatically.</p>
                      <label className="btn-primary" style={{ display: 'inline-flex', cursor: 'pointer', maxWidth: '200px', margin: '0 auto' }}>
                        <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><rect x="3" y="3" width="18" height="18" rx="2" ry="2"></rect><circle cx="8.5" cy="8.5" r="1.5"></circle><polyline points="21 15 16 10 5 21"></polyline></svg>
                        Upload Dataset
                        {/* Hidden input to hack the file selector if needed, though we rely on FileUploader */}
                      </label>
                    </div>
                  </motion.div>
                ) : (
                  <motion.div 
                    className="grid-content"
                    initial={{ y: 20, opacity: 0 }}
                    animate={{ y: 0, opacity: 1 }}
                    transition={{ delay: 0.2 }}
                    style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}
                  >
                    <ChartViewer charts={displayCharts} loading={uploading} />
                    {(recommendations || uploading) && (
                       <RecommendationsPanel recommendations={recommendations} loading={uploading} />
                    )}
                  </motion.div>
                )}
              </>
            ) : (
              <ReportsView analysis={analysis} charts={charts} recommendations={recommendations} />
            )}
          </div>

          {/* ── 4. RIGHT AI ASSISTANT PANEL ─────────────────────────────── */}
          <motion.aside 
            className="right-panel"
            initial={{ x: 380, opacity: 0 }}
            animate={{ x: 0, opacity: 1 }}
            transition={{ duration: 0.5, delay: 0.2, ease: 'easeOut' }}
            style={{ display: (typeof window !== 'undefined' && window.innerWidth <= 900) ? (mobileView === 'chat' ? 'flex' : 'none') : 'flex' }}
          >
            <div className="panel-header">
              <div className="ai-icon-wrap">
                <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><polygon points="12 2 2 7 12 12 22 7 12 2"></polygon><polyline points="2 17 12 22 22 17"></polyline><polyline points="2 12 12 17 22 12"></polyline></svg>
              </div>
              <h2 className="panel-title">Insight AI</h2>
            </div>
            <div className="panel-body">
              <ChatInterface
                messages={messages}
                onSendMessage={handleSendMessage}
                loading={querying}
                hasFile={!!currentFile && !uploading}
                currentFile={currentFile}
              />
            </div>
          </motion.aside>
        </div>

      </main>
    </div>
  );
}

// ── Reports Tab ──────────────────────────────────────────────────────────────
function ReportsView({ analysis }) {
  if (!analysis) {
    return (
      <motion.div className="empty-dashboard" initial={{opacity:0}} animate={{opacity:1}}>
        <div className="empty-content">
          <div className="empty-illustration">
             <div className="ill-circle ill-circle-1" />
             <div className="ill-circle ill-circle-3"><svg className="ill-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/><polyline points="10 9 9 9 8 9"/></svg></div>
          </div>
          <h3 style={{marginBottom:'8px'}}>No Reports Available</h3>
          <p className="text-muted">Upload and analyze a file on the Dashboard to generate detailed reports.</p>
        </div>
      </motion.div>
    );
  }

  const stats = analysis.statistics || {};
  const overview = analysis.summary || {};
  const missing = analysis.missing_values || {};

  return (
    <motion.div className="reports-view" initial={{opacity:0}} animate={{opacity:1}}>
      <div className="glass-panel" style={{ padding: '24px', marginBottom: '24px' }}>
         <h3 style={{ marginBottom: '16px' }}>Dataset Overview</h3>
         <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '16px' }}>
            <div><p className="text-muted" style={{fontSize: '11px', textTransform: 'uppercase'}}>Total Rows</p><p className="numeric-data" style={{fontSize: '20px', fontWeight: 600}}>{overview.total_rows?.toLocaleString()}</p></div>
            <div><p className="text-muted" style={{fontSize: '11px', textTransform: 'uppercase'}}>Total Columns</p><p className="numeric-data" style={{fontSize: '20px', fontWeight: 600}}>{overview.total_columns}</p></div>
            <div><p className="text-muted" style={{fontSize: '11px', textTransform: 'uppercase'}}>Duplicates</p><p className="numeric-data" style={{fontSize: '20px', fontWeight: 600}}>{overview.duplicate_rows ?? 0}</p></div>
            <div><p className="text-muted" style={{fontSize: '11px', textTransform: 'uppercase'}}>Missing Data</p><p className="numeric-data" style={{fontSize: '20px', fontWeight: 600}}>{missing.total_missing_percentage ?? 0}%</p></div>
         </div>
      </div>

      {Object.keys(stats).length > 0 && (
        <div className="glass-panel" style={{ padding: '0', overflow: 'hidden' }}>
          <div style={{ padding: '20px 24px', borderBottom: '1px solid var(--glass-border)' }}>
             <h3 style={{fontSize: '14px', margin: 0}}>Statistical Summary</h3>
          </div>
          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '12px' }}>
              <thead>
                <tr>
                  <th style={{ padding: '12px 24px', borderBottom: '1px solid var(--glass-border)', color: 'var(--text-muted)', fontWeight: 600 }}>Feature</th>
                  <th style={{ padding: '12px 24px', borderBottom: '1px solid var(--glass-border)', color: 'var(--text-muted)', fontWeight: 600 }}>Mean</th>
                  <th style={{ padding: '12px 24px', borderBottom: '1px solid var(--glass-border)', color: 'var(--text-muted)', fontWeight: 600 }}>Std Dev</th>
                  <th style={{ padding: '12px 24px', borderBottom: '1px solid var(--glass-border)', color: 'var(--text-muted)', fontWeight: 600 }}>Min</th>
                  <th style={{ padding: '12px 24px', borderBottom: '1px solid var(--glass-border)', color: 'var(--text-muted)', fontWeight: 600 }}>Max</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(stats).map(([col, s]) => (
                  <tr key={col} style={{ borderBottom: '1px solid rgba(255,255,255,0.02)' }}>
                    <td style={{ padding: '12px 24px', fontWeight: 500 }}>{col}</td>
                    <td className="numeric-data" style={{ padding: '12px 24px' }}>{s.mean != null ? Number(s.mean).toFixed(2) : '—'}</td>
                    <td className="numeric-data" style={{ padding: '12px 24px' }}>{s.std != null ? Number(s.std).toFixed(2) : '—'}</td>
                    <td className="numeric-data" style={{ padding: '12px 24px' }}>{s.min != null ? Number(s.min).toFixed(2) : '—'}</td>
                    <td className="numeric-data" style={{ padding: '12px 24px' }}>{s.max != null ? Number(s.max).toFixed(2) : '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </motion.div>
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
