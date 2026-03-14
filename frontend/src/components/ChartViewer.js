/**
 * ChartViewer Component
 * Renders Chart.js charts (line, bar, doughnut, heatmap) and KPI cards
 * from the backend's chart configuration JSON.
 */

import React, { useRef, useEffect, useState } from 'react';
import {
  Chart as ChartJS,
  CategoryScale, LinearScale, PointElement, LineElement,
  BarElement, ArcElement, Title, Tooltip, Legend, Filler,
} from 'chart.js';
import { Line, Bar, Doughnut } from 'react-chartjs-2';
import './ChartViewer.css';

ChartJS.register(
  CategoryScale, LinearScale, PointElement, LineElement,
  BarElement, ArcElement, Title, Tooltip, Legend, Filler
);

// ── Global Chart Defaults ──────────────────────────────────────────────────
ChartJS.defaults.color = '#94A3B8';
ChartJS.defaults.borderColor = 'rgba(255,255,255,0.06)';
ChartJS.defaults.font.family = "'DM Sans', sans-serif";

// ── KPI Cards ──────────────────────────────────────────────────────────────
function KPICards({ data }) {
  return (
    <div className="kpi-grid">
      {data.kpis.map((kpi, i) => (
        <div key={i} className="kpi-card" style={{ '--kpi-color': kpi.color }}>
          <div className="kpi-icon">{kpi.icon}</div>
          <div className="kpi-body">
            <div className="kpi-value">{kpi.value}</div>
            <div className="kpi-label">{kpi.label}</div>
          </div>
          <div className="kpi-glow" />
        </div>
      ))}
    </div>
  );
}

// ── Heatmap ─────────────────────────────────────────────────────────────────
function CorrelationHeatmap({ data }) {
  const labels = data.labels || [];
  const cells = data.data || [];
  if (!labels.length) return null;

  const getColor = (value) => {
    if (value === null || value === undefined) return 'rgba(255,255,255,0.04)';
    const v = Math.max(-1, Math.min(1, value));
    if (v > 0) {
      const intensity = Math.round(v * 200);
      return `rgba(59,130,246,${v * 0.9})`;
    } else {
      return `rgba(244,63,94,${Math.abs(v) * 0.9})`;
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
            {labels.map((colLabel) => {
              const cell = cells.find((c) => c.y === rowLabel && c.x === colLabel);
              const val = cell ? cell.v : null;
              return (
                <div
                  key={`${rowLabel}-${colLabel}`}
                  className="heatmap-cell"
                  style={{ background: getColor(val) }}
                  title={`${rowLabel} × ${colLabel}: ${val !== null ? val.toFixed(3) : 'N/A'}`}
                >
                  {val !== null ? (
                    <span className="heatmap-value">{val.toFixed(2)}</span>
                  ) : null}
                </div>
              );
            })}
          </React.Fragment>
        ))}
      </div>
      {/* Legend */}
      <div className="heatmap-legend">
        <span style={{ color: 'rgba(244,63,94,0.9)' }}>−1 Negative</span>
        <div className="heatmap-legend-bar" />
        <span style={{ color: 'rgba(59,130,246,0.9)' }}>+1 Positive</span>
      </div>
    </div>
  );
}

// ── Single Chart ─────────────────────────────────────────────────────────────
function SingleChart({ chart }) {
  const { type, title, labels, datasets, options, data } = chart;

  const baseOptions = {
    responsive: true,
    maintainAspectRatio: false,
    animation: { duration: 600, easing: 'easeInOutQuart' },
    plugins: {
      legend: {
        display: datasets?.length > 1,
        labels: { color: '#94A3B8', font: { size: 11 }, padding: 16, boxWidth: 12 },
      },
      tooltip: {
        backgroundColor: '#0D1424',
        titleColor: '#F1F5F9',
        bodyColor: '#94A3B8',
        borderColor: 'rgba(59,130,246,0.3)',
        borderWidth: 1,
        padding: 10,
        cornerRadius: 8,
      },
    },
    scales: ['line', 'bar'].includes(type) ? {
      x: {
        ticks: { color: '#475569', font: { size: 10 }, maxRotation: 45 },
        grid: { color: 'rgba(255,255,255,0.04)' },
      },
      y: {
        ticks: { color: '#475569', font: { size: 10 } },
        grid: { color: 'rgba(255,255,255,0.06)' },
        beginAtZero: true,
      },
    } : undefined,
    ...options,
  };

  const chartData = { labels: labels || [], datasets: datasets || [] };

  if (type === 'heatmap') return <CorrelationHeatmap data={chart} />;
  if (type === 'kpi_cards') return <KPICards data={chart} />;

  return (
    <div className="chart-canvas-wrapper">
      {type === 'line' && <Line data={chartData} options={baseOptions} />}
      {type === 'bar'  && <Bar  data={chartData} options={baseOptions} />}
      {type === 'doughnut' && (
        <Doughnut
          data={chartData}
          options={{
            ...baseOptions,
            scales: undefined,
            plugins: { ...baseOptions.plugins, legend: { display: true, position: 'right' } },
          }}
        />
      )}
    </div>
  );
}

// ── Main ChartViewer ──────────────────────────────────────────────────────────
export default function ChartViewer({ charts = [], loading = false }) {
  const [activeTab, setActiveTab] = useState(0);

  if (loading) {
    return (
      <div className="chart-viewer chart-viewer--loading">
        {[0, 1, 2].map((i) => (
          <div key={i} className="chart-skeleton skeleton" style={{ animationDelay: `${i * 0.15}s` }} />
        ))}
      </div>
    );
  }

  if (!charts.length) {
    return (
      <div className="chart-viewer chart-viewer--empty">
        <div className="chart-empty-icon">📊</div>
        <p className="chart-empty-title">No charts yet</p>
        <p className="chart-empty-hint">Upload a file to generate visualizations</p>
      </div>
    );
  }

  // Separate KPI cards from other charts
  const kpiChart = charts.find((c) => c.type === 'kpi_cards');
  const regularCharts = charts.filter((c) => c.type !== 'kpi_cards');

  return (
    <div className="chart-viewer">
      {/* KPI Cards always on top */}
      {kpiChart && (
        <div className="chart-section">
          <h4 className="chart-section-title">{kpiChart.title || 'Overview'}</h4>
          <KPICards data={kpiChart} />
        </div>
      )}

      {/* Charts */}
      {regularCharts.length > 0 && (
        <>
          {regularCharts.length > 1 && (
            <div className="chart-tabs">
              {regularCharts.map((chart, i) => (
                <button
                  key={i}
                  className={`chart-tab ${activeTab === i ? 'chart-tab--active' : ''}`}
                  onClick={() => setActiveTab(i)}
                >
                  {chartTypeIcon(chart.type)} {chart.title?.slice(0, 22) || `Chart ${i + 1}`}
                </button>
              ))}
            </div>
          )}

          <div className="chart-section">
            {regularCharts.map((chart, i) => (
              <div
                key={i}
                className={`chart-panel ${(regularCharts.length === 1 || activeTab === i) ? 'chart-panel--visible' : 'chart-panel--hidden'}`}
              >
                <h4 className="chart-section-title">{chart.title}</h4>
                <SingleChart chart={chart} />
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
}

function chartTypeIcon(type) {
  const icons = { line: '📈', bar: '📊', doughnut: '🍩', heatmap: '🌡️', kpi_cards: '💡' };
  return icons[type] || '📉';
}
