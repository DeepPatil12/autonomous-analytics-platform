import React from 'react';
import { motion } from 'framer-motion';
import './Landing.css';

export default function Landing({ onGetStarted }) {
  return (
    <div className="landing-container">
      {/* Dynamic Background */}
      <div className="landing-bg" />

      {/* Navigation */}
      <motion.nav 
        className="landing-nav"
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.6 }}
      >
        <div className="landing-logo">
          <div className="landing-logo-icon">
            <svg viewBox="0 0 24 24" width="16" height="16" fill="currentColor">
              <path d="M12 2l9 4.5v7c0 5.25-3.66 10.08-9 11.5-5.34-1.42-9-6.25-9-11.5v-7L12 2z"/>
            </svg>
          </div>
          Insight AI
        </div>
        <div className="landing-nav-links">
          <a href="#features" className="landing-nav-link">Features</a>
          <a href="#solutions" className="landing-nav-link">Solutions</a>
          <a href="#pricing" className="landing-nav-link">Pricing</a>
        </div>
        <button className="landing-cta-btn" onClick={onGetStarted}>
          Launch App
        </button>
      </motion.nav>

      {/* Hero Content */}
      <main className="landing-hero">
        <motion.div 
          className="hero-badge"
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 0.5, delay: 0.1 }}
        >
          <span className="hero-badge-dot" />
          Insight AI v2.0 is now live
        </motion.div>

        <motion.h1 
          className="hero-title"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 0.2 }}
        >
          Unlock Data Intelligence <br />
          <span className="hero-title-gradient">Instantly</span>
        </motion.h1>

        <motion.p 
          className="hero-subtitle"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 0.3 }}
        >
          Upload any dataset, document, or spreadsheet. Our AI instantly analyzes, visualizes, and uncovers hidden business insights to drive your strategy.
        </motion.p>

        <motion.div 
          className="hero-buttons"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 0.4 }}
        >
          <button className="btn-primary" onClick={onGetStarted}>
            Start Analyzing
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <line x1="5" y1="12" x2="19" y2="12"></line>
              <polyline points="12 5 19 12 12 19"></polyline>
            </svg>
          </button>
          <button className="btn-secondary" onClick={onGetStarted}>
            Book Demo
          </button>
        </motion.div>

        {/* Floating UI Preview */}
        <motion.div 
          className="hero-preview"
          initial={{ opacity: 0, y: 40 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8, delay: 0.6, type: 'spring', damping: 25 }}
        >
          <div className="preview-header">
            <div className="preview-dot" />
            <div className="preview-dot" />
            <div className="preview-dot" />
          </div>
          <div className="preview-body">
            <motion.div 
              className="floating-element float-stat"
              animate={{ y: [0, -10, 0] }}
              transition={{ repeat: Infinity, duration: 4, ease: "easeInOut" }}
            >
              <div className="skeleton-line" style={{ width: '40%' }} />
              <div className="skeleton-line" style={{ width: '100%', height: '24px', margin: '12px 0' }} />
              <div className="skeleton-line" style={{ width: '80%' }} />
            </motion.div>
            
            <motion.div 
              className="floating-element float-chart"
              animate={{ y: [0, 15, 0] }}
              transition={{ repeat: Infinity, duration: 5, ease: "easeInOut", delay: 1 }}
            >
              <div className="skeleton-line" style={{ width: '30%', marginBottom: '16px' }} />
              <div className="skeleton-line" style={{ width: '100%', height: '60px' }} />
            </motion.div>

            <motion.div 
              className="floating-element float-chat"
              animate={{ y: [0, -15, 0] }}
              transition={{ repeat: Infinity, duration: 6, ease: "easeInOut", delay: 2 }}
            >
              <div style={{ display: 'flex', gap: '8px', alignItems: 'center', marginBottom: '12px' }}>
                <div style={{ width: '20px', height: '20px', borderRadius: '50%', background: 'var(--accent-cyan)' }} />
                <div className="skeleton-line" style={{ width: '40%', margin: 0 }} />
              </div>
              <div className="skeleton-line" style={{ width: '90%' }} />
              <div className="skeleton-line" style={{ width: '70%' }} />
            </motion.div>
          </div>
        </motion.div>
      </main>
    </div>
  );
}
