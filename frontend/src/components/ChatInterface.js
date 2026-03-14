/**
 * ChatInterface Component
 * AI-powered chat interface for querying uploaded files.
 * Supports markdown rendering, typing indicators, and source citations.
 */

import React, { useState, useRef, useEffect } from 'react';
import ReactMarkdown from 'react-markdown';
import './ChatInterface.css';

const SUGGESTED_QUERIES = [
  'Give me a summary of this dataset',
  'What are the key trends?',
  'Show me missing value analysis',
  'What are the top performing categories?',
  'Identify any anomalies or outliers',
  'What business recommendations do you have?',
  'Show correlation between columns',
];

function TypingIndicator() {
  return (
    <div className="message message--assistant message--typing">
      <div className="message-avatar message-avatar--ai">
        <span>AI</span>
      </div>
      <div className="message-bubble">
        <div className="typing-dots">
          <span /><span /><span />
        </div>
      </div>
    </div>
  );
}

function SourceCitations({ sources }) {
  if (!sources?.length) return null;
  return (
    <div className="message-sources">
      <span className="sources-label">📎 Sources</span>
      {sources.slice(0, 3).map((src, i) => (
        <div key={i} className="source-item">
          <span className="source-index">#{src.chunk_index ?? i + 1}</span>
          <span className="source-excerpt">{src.excerpt}</span>
          <span className="source-similarity">{Math.round((src.similarity || 0) * 100)}%</span>
        </div>
      ))}
    </div>
  );
}

function Message({ msg }) {
  const isUser = msg.role === 'user';
  return (
    <div className={`message message--${isUser ? 'user' : 'assistant'} animate-fade-in`}>
      {!isUser && (
        <div className="message-avatar message-avatar--ai">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path strokeLinecap="round" strokeLinejoin="round"
              d="M9.813 15.904L9 18.75l-.813-2.846a4.5 4.5 0 00-3.09-3.09L2.25 12l2.846-.813a4.5 4.5 0 003.09-3.09L9 5.25l.813 2.846a4.5 4.5 0 003.09 3.09L15.75 12l-2.846.813a4.5 4.5 0 00-3.09 3.09z" />
          </svg>
        </div>
      )}
      <div className="message-content">
        <div className="message-bubble">
          {isUser ? (
            <p className="message-text">{msg.content}</p>
          ) : (
            <div className="message-markdown">
              <ReactMarkdown>{msg.content}</ReactMarkdown>
            </div>
          )}
        </div>
        {msg.sources && <SourceCitations sources={msg.sources} />}
        {msg.timestamp && (
          <span className="message-time">
            {new Date(msg.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
          </span>
        )}
      </div>
      {isUser && (
        <div className="message-avatar message-avatar--user">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path strokeLinecap="round" strokeLinejoin="round"
              d="M15.75 6a3.75 3.75 0 11-7.5 0 3.75 3.75 0 017.5 0zM4.501 20.118a7.5 7.5 0 0114.998 0A17.933 17.933 0 0112 21.75c-2.676 0-5.216-.584-7.499-1.632z" />
          </svg>
        </div>
      )}
    </div>
  );
}

export default function ChatInterface({
  messages,
  onSendMessage,
  loading,
  hasFile,
  currentFile,
}) {
  const [input, setInput] = useState('');
  const bottomRef = useRef(null);
  const inputRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  const handleSend = () => {
    const trimmed = input.trim();
    if (!trimmed || loading || !hasFile) return;
    onSendMessage(trimmed);
    setInput('');
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleSuggest = (query) => {
    if (!hasFile || loading) return;
    onSendMessage(query);
  };

  return (
    <div className="chat-interface">
      {/* Header */}
      <div className="chat-header">
        <div className="chat-header-left">
          <div className="chat-avatar-ring">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
              <path strokeLinecap="round" strokeLinejoin="round"
                d="M9.813 15.904L9 18.75l-.813-2.846a4.5 4.5 0 00-3.09-3.09L2.25 12l2.846-.813a4.5 4.5 0 003.09-3.09L9 5.25l.813 2.846a4.5 4.5 0 003.09 3.09L15.75 12l-2.846.813a4.5 4.5 0 00-3.09 3.09z" />
            </svg>
          </div>
          <div>
            <h3 className="chat-title">Insight AI</h3>
            <div className={`chat-status ${hasFile ? 'chat-status--active' : ''}`}>
              <span className="chat-status-dot" />
              {hasFile ? 'Analyzing' : 'Waiting for file'}
            </div>
          </div>
        </div>
        {currentFile && (
          <div className="chat-file-badge">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" className="chat-file-icon">
              <path strokeLinecap="round" strokeLinejoin="round"
                d="M19.5 14.25v-2.625a3.375 3.375 0 00-3.375-3.375h-1.5A1.125 1.125 0 0113.5 7.125v-1.5a3.375 3.375 0 00-3.375-3.375H8.25m2.25 0H5.625c-.621 0-1.125.504-1.125 1.125v17.25c0 .621.504 1.125 1.125 1.125h12.75c.621 0 1.125-.504 1.125-1.125V11.25a9 9 0 00-9-9z" />
            </svg>
            <span>{currentFile.name}</span>
          </div>
        )}
      </div>

      {/* Messages Area */}
      <div className="chat-messages">
        {messages.length === 0 ? (
          <div className="chat-welcome">
            <div className="chat-welcome-icon">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1">
                <path strokeLinecap="round" strokeLinejoin="round"
                  d="M3.75 3v11.25A2.25 2.25 0 006 16.5h2.25M3.75 3h-1.5m1.5 0h16.5m0 0h1.5m-1.5 0v11.25A2.25 2.25 0 0118 16.5h-2.25m-7.5 0h7.5m-7.5 0l-1 3m8.5-3l1 3m0 0l.5 1.5m-.5-1.5h-9.5m0 0l-.5 1.5" />
              </svg>
            </div>
            <h3 className="chat-welcome-title">
              {hasFile ? `Analyzing ${currentFile?.name}` : 'Upload a file to begin'}
            </h3>
            <p className="chat-welcome-subtitle">
              {hasFile
                ? 'Ask any question about your data — I\'ll provide insights, statistics, and recommendations.'
                : 'I can analyze CSV, Excel, PDF, DOCX, and TXT files using AI.'}
            </p>
            {hasFile && (
              <div className="suggested-queries">
                <p className="suggested-label">Try asking:</p>
                <div className="suggested-chips">
                  {SUGGESTED_QUERIES.map((q, i) => (
                    <button key={i} className="suggested-chip" onClick={() => handleSuggest(q)}>
                      {q}
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>
        ) : (
          <>
            {messages.map((msg, i) => (
              <Message key={i} msg={msg} />
            ))}
            {loading && <TypingIndicator />}
          </>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Input Area */}
      <div className="chat-input-area">
        {!hasFile && (
          <div className="chat-input-overlay">
            Upload a file above to start chatting
          </div>
        )}
        <div className={`chat-input-wrapper ${!hasFile ? 'chat-input-wrapper--disabled' : ''}`}>
          <textarea
            ref={inputRef}
            className="chat-input"
            placeholder={hasFile ? `Ask a question about ${currentFile?.name || 'your file'}…` : 'Upload a file first…'}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            disabled={!hasFile || loading}
            rows={1}
            style={{ resize: 'none' }}
          />
          <button
            className={`chat-send-btn ${(!input.trim() || loading || !hasFile) ? 'chat-send-btn--disabled' : ''}`}
            onClick={handleSend}
            disabled={!input.trim() || loading || !hasFile}
            title="Send (Enter)"
          >
            {loading ? (
              <div className="send-spinner" />
            ) : (
              <svg viewBox="0 0 24 24" fill="currentColor">
                <path d="M3.478 2.405a.75.75 0 00-.926.94l2.432 7.905H13.5a.75.75 0 010 1.5H4.984l-2.432 7.905a.75.75 0 00.926.94 60.519 60.519 0 0018.445-8.986.75.75 0 000-1.218A60.517 60.517 0 003.478 2.405z" />
              </svg>
            )}
          </button>
        </div>
        <p className="chat-input-hint">Press Enter to send · Shift+Enter for new line</p>
      </div>
    </div>
  );
}
