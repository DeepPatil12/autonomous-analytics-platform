/**
 * ChartViewer Component
 * Renders Chart.js charts (line, bar, doughnut, heatmap) and KPI cards
 * from the backend's chart configuration JSON.
 */

import React, { useState, useEffect } from 'react';
import {
  Chart as ChartJS,
  CategoryScale, LinearScale, PointElement, LineElement,
  BarElement, ArcElement, Title, Tooltip, Legend, Filler,
} from 'chart.js';
import { Line, Bar, Doughnut } from 'react-chartjs-2';
import { motion, AnimatePresence, useMotionValue, useTransform, animate } from 'framer-motion';
import './ChartViewer.css';

ChartJS.register(
  CategoryScale, LinearScale, PointElement, LineElement,
  BarElement, ArcElement, Title, Tooltip, Legend, Filler
);

// ── Global Chart Defaults ──────────────────────────────────────────────────
ChartJS.defaults.color = 'rgba(255, 255, 255, 0.6)';
ChartJS.defaults.borderColor = 'rgba(255, 255, 255, 0.05)';
ChartJS.defaults.font.family = "'Inter', sans-serif";

// ── Animated Counter ───────────────────────────────────────────────────────────
function AnimatedCounter({ value }) {
  const numMatches = String(value).match(/-?[\d,]+(\.\d+)?/);
  const count = useMotionValue(0);
  
  const numValue = numMatches ? parseFloat(numMatches[0].replace(/,/g, '')) : NaN;
  
  const rounded = useTransform(count, (latest) => {
    if (isNaN(numValue)) return value;
    const formatted = numValue % 1 === 0 ? latest.toFixed(0) : latest.toFixed(1);
    return String(value).replace(numMatches[0], formatted);
  });

  useEffect(() => {
    if (!isNaN(numValue)) {
      const controls = animate(count, numValue, { duration: 1.5, ease: "easeOut" });
      return controls.stop;
    } else {
      count.set(Number(value) || 0); // fallback
    }
  }, [numValue, count, value]);

  if (isNaN(numValue)) return <>{value}</>;
  return <motion.span>{rounded}</motion.span>;
}

// ── KPI Cards ──────────────────────────────────────────────────────────────
function KPICards({ data }) {
  if (!data?.kpis) return null;
  return (
    <motion.div 
      className="kpi-grid"
      initial="hidden"
      animate="show"
      variants={{
        hidden: { opacity: 0 },
        show: {
          opacity: 1,
          transition: { staggerChildren: 0.1 }
        }
      }}
    >
      {data.kpis.map((kpi, i) => {
        // Simple logic to add a faux trend arrow if none is defined but value looks positive/negative
        const isPositive = String(kpi.value).includes('+');
        const isNegative = String(kpi.value).includes('-');
        
        return (
          <motion.div 
            key={i} 
            className="kpi-card" 
            style={{ '--kpi-color': kpi.color || '#00E5FF' }}
            variants={{
              hidden: { opacity: 0, y: 20 },
              show: { opacity: 1, y: 0, transition: { type: 'spring', stiffness: 300, damping: 24 } }
            }}
            whileHover={{ y: -4 }}
          >
            <div className="kpi-icon">
              {kpi.icon}
              {/* Optional Trend Slide-in Arrow */}
              <motion.div 
                className="kpi-trend-arrow"
                initial={{ opacity: 0, x: -10 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: 0.5 }}
                style={{ 
                  position: 'absolute', top: -4, right: -4, fontSize: '12px', 
                  color: isNegative ? 'var(--accent-coral)' : (isPositive ? 'var(--accent-cyan)' : 'inherit')
                }}
              >
                {isNegative ? '↘' : (isPositive ? '↗' : '')}
              </motion.div>
            </div>
            <div className="kpi-body">
              <div className="kpi-value"><AnimatedCounter value={kpi.value} /></div>
              <div className="kpi-label">{kpi.label}</div>
            </div>
            <div className="kpi-glow" />
            <div className="kpi-shimmer" />
          </motion.div>
        );
      })}
    </motion.div>
  );
}

// ── Heatmap ─────────────────────────────────────────────────────────────────
function CorrelationHeatmap({ data }) {
  const labels = data.labels || [];
  const cells = data.data || [];
  if (!labels.length) return null;

  const getColor = (value) => {
    if (value === null || value === undefined) return 'rgba(255,255,255,0.02)';
    const v = Math.max(-1, Math.min(1, value));
    if (v > 0) {
      return `rgba(0, 229, 255, ${Math.max(0.1, v * 0.9)})`; // Primary Cyan
    } else {
      return `rgba(244, 63, 94, ${Math.max(0.1, Math.abs(v) * 0.9)})`; // Accent Coral
    }
  };

  return (
    <div className="heatmap-container">
      <div className="heatmap-grid" style={{ '--cols': labels.length }}>
        {/* Corner */}
        <div className="heatmap-cell heatmap-corner" />
        {/* Column headers */}
        {labels.map((l) => (
          <div key={`ch-${l}`} className="heatmap-header heatmap-col-header" title={l}>
            {l.length > 8 ? l.slice(0, 8) + '…' : l}
          </div>
        ))}
        {/* Rows */}
        {labels.map((rowLabel) => (
          <React.Fragment key={`row-${rowLabel}`}>
            <div className="heatmap-header heatmap-row-header" title={rowLabel}>
              {rowLabel.length > 10 ? rowLabel.slice(0, 10) + '…' : rowLabel}
            </div>
            {labels.map((colLabel, index) => {
              const cell = cells.find((c) => c.y === rowLabel && c.x === colLabel);
              const val = cell ? cell.v : null;
              return (
                <motion.div
                  key={`${rowLabel}-${colLabel}`}
                  className="heatmap-cell"
                  style={{ background: getColor(val) }}
                  title={`${rowLabel} × ${colLabel}: ${val !== null ? val.toFixed(3) : 'N/A'}`}
                  initial={{ opacity: 0, scale: 0.8 }}
                  animate={{ opacity: 1, scale: 1 }}
                  transition={{ delay: index * 0.02, duration: 0.3 }}
                >
                  {val !== null ? (
                    <span className="heatmap-value">{val.toFixed(2)}</span>
                  ) : null}
                </motion.div>
              );
            })}
          </React.Fragment>
        ))}
      </div>
      {/* Legend */}
      <div className="heatmap-legend">
        <span style={{ color: 'rgba(244, 63, 94, 0.9)', textShadow: '0 0 8px rgba(244, 63, 94, 0.4)' }}>−1 Negative</span>
        <div className="heatmap-legend-bar" />
        <span style={{ color: 'rgba(0, 229, 255, 0.9)', textShadow: '0 0 8px rgba(0, 229, 255, 0.4)' }}>+1 Positive</span>
      </div>
    </div>
  );
}

// ── Single Chart ─────────────────────────────────────────────────────────────
function SingleChart({ chart }) {
  const { type, labels, datasets, options } = chart;

  const baseOptions = {
    responsive: true,
    maintainAspectRatio: false,
    animation: { duration: 800, easing: 'easeOutQuart' },
    plugins: {
      legend: {
        display: datasets?.length > 1 || type === 'doughnut',
        position: 'top',
        labels: { color: 'rgba(255, 255, 255, 0.7)', font: { size: 11, family: 'Inter' }, padding: 16, boxWidth: 12, usePointStyle: true, pointStyle: 'circle' },
      },
      tooltip: {
        backgroundColor: 'rgba(11, 15, 25, 0.9)',
        titleColor: '#fff',
        bodyColor: 'rgba(255, 255, 255, 0.8)',
        borderColor: 'rgba(255, 255, 255, 0.1)',
        borderWidth: 1,
        padding: 12,
        cornerRadius: 8,
        titleFont: { family: 'Inter', size: 13, weight: '600' },
        bodyFont: { family: 'Inter', size: 12 },
        boxPadding: 4,
      },
    },
    scales: ['line', 'bar'].includes(type) ? {
      x: {
        ticks: { color: 'rgba(255, 255, 255, 0.5)', font: { size: 11, family: 'Inter' }, maxRotation: 45 },
        grid: { color: 'rgba(255, 255, 255, 0)', drawBorder: false }, // Hidden gridlines for cleaner look
      },
      y: {
        ticks: { color: 'rgba(255, 255, 255, 0.5)', font: { size: 11, family: 'Inter' } },
        grid: { color: 'rgba(255, 255, 255, 0.03)', drawBorder: false },
        beginAtZero: true,
      },
    } : undefined,
    ...options,
  };

  const chartData = { labels: labels || [], datasets: datasets || [] };

  if (type === 'heatmap') return <CorrelationHeatmap data={chart} />;
  if (type === 'kpi_cards') return <KPICards data={chart} />;

  return (
    <motion.div 
      className="chart-canvas-wrapper"
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5 }}
    >
      {type === 'line' && <Line data={chartData} options={baseOptions} />}
      {type === 'bar'  && <Bar  data={chartData} options={baseOptions} />}
      {type === 'doughnut' && (
        <Doughnut
          data={chartData}
          options={{
            ...baseOptions,
            scales: undefined,
            plugins: { ...baseOptions.plugins, legend: { display: true, position: 'right' } },
            cutout: '75%', // Premium thinner doughnut
          }}
        />
      )}
    </motion.div>
  );
}

// ── Main ChartViewer ──────────────────────────────────────────────────────────
export default function ChartViewer({ charts = [], loading = false, file = null }) {
  const [activeTab, setActiveTab] = useState(0);
  const [isExpanded, setIsExpanded] = useState(false);

  if (loading) {
    return (
      <div className="chart-viewer chart-viewer--loading">
        {[0, 1].map((i) => (
          <div key={i} className="chart-skeleton" style={{ animationDelay: `${i * 0.2}s` }} />
        ))}
      </div>
    );
  }

  if (!charts.length) {
    const isDocument = file && /\.(txt|pdf|docx|md)$/i.test(file.name);
    return (
      <motion.div 
        className="chart-viewer chart-viewer--empty"
        initial={{ opacity: 0, scale: 0.95 }}
        animate={{ opacity: 1, scale: 1 }}
      >
        <svg className="chart-empty-icon" viewBox="0 0 24 24" fill="none" stroke="var(--accent-purple)" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
          {isDocument ? (
             <><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/><polyline points="10 9 9 9 8 9"/></>
          ) : (
             <><rect x="3" y="3" width="18" height="18" rx="2" ry="2"></rect><line x1="3" y1="9" x2="21" y2="9"></line><line x1="9" y1="21" x2="9" y2="9"></line></>
          )}
        </svg>
        <p className="chart-empty-title">{isDocument ? 'Document Analysis Mode' : 'Awaiting Visualization Data'}</p>
        <p className="chart-empty-hint">{isDocument ? 'Statistical charts are only generated for tabular data (CSV/Excel). Switch to AI Insights or Storyline to explore this document.' : 'Charts will be automatically generated once AI analysis is complete.'}</p>
      </motion.div>
    );
  }

  // Separate KPI cards from other charts
  const kpiChart = charts.find((c) => c.type === 'kpi_cards');
  const regularCharts = charts.filter((c) => c.type !== 'kpi_cards');

  return (
    <div className="chart-viewer">
      {/* KPI Cards always on top */}
      {kpiChart && (
        <div className="chart-section" style={{ padding: '0', background: 'transparent', border: 'none', boxShadow: 'none' }}>
          <KPICards data={kpiChart} />
        </div>
      )}

      {/* Charts */}
      {regularCharts.length > 0 && (
        <>
          {regularCharts.length > 1 && (
            <div className="chart-tabs">
              {regularCharts.map((chart, i) => (
                <motion.button
                  key={i}
                  className={`chart-tab ${activeTab === i ? 'chart-tab--active' : ''}`}
                  onClick={() => setActiveTab(i)}
                  whileHover={{ scale: 1.05 }}
                  whileTap={{ scale: 0.95 }}
                >
                  {chartTypeIcon(chart.type)} {chart.title?.slice(0, 22) || `Chart ${i + 1}`}
                </motion.button>
              ))}
            </div>
          )}

          <motion.div 
            className={`chart-section ${isExpanded ? 'chart-section--expanded' : ''}`} 
            style={{ marginTop: regularCharts.length > 1 ? '-8px' : '0' }}
            layout
          >
            <button 
              className="chart-expand-btn" 
              onClick={() => setIsExpanded(!isExpanded)}
              data-tooltip={isExpanded ? "Collapse" : "Fullscreen Expand"}
            >
              <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                {isExpanded ? (
                  <><polyline points="4 14 10 14 10 20"/><polyline points="20 10 14 10 14 4"/><line x1="14" y1="10" x2="21" y2="3"/><line x1="3" y1="21" x2="10" y2="14"/></>
                ) : (
                  <><polyline points="15 3 21 3 21 9"/><polyline points="9 21 3 21 3 15"/><line x1="21" y1="3" x2="14" y2="10"/><line x1="3" y1="21" x2="10" y2="14"/></>
                )}
              </svg>
            </button>
            <AnimatePresence mode="wait">
              <motion.div
                key={activeTab}
                initial={{ opacity: 0, x: 10 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -10 }}
                transition={{ duration: 0.3 }}
                className="chart-panel chart-panel--visible"
              >
                <h4 className="chart-section-title">{regularCharts[activeTab]?.title}</h4>
                <SingleChart chart={regularCharts[activeTab]} />
              </motion.div>
            </AnimatePresence>
          </motion.div>
        </>
      )}
    </div>
  );
}

function chartTypeIcon(type) {
  const icons = { 
    line: <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"></polyline></svg>,
    bar: <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><line x1="18" y1="20" x2="18" y2="10"></line><line x1="12" y1="20" x2="12" y2="4"></line><line x1="6" y1="20" x2="6" y2="14"></line></svg>, 
    doughnut: <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M21.21 15.89A10 10 0 1 1 8 2.83"></path><path d="M22 12A10 10 0 0 0 12 2v10z"></path></svg>, 
    heatmap: <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><rect x="3" y="3" width="18" height="18" rx="2" ry="2"></rect><line x1="3" y1="9" x2="21" y2="9"></line><line x1="3" y1="15" x2="21" y2="15"></line><line x1="9" y1="3" x2="9" y2="21"></line><line x1="15" y1="3" x2="15" y2="21"></line></svg>
  };
  return icons[type] || icons.line;
}

