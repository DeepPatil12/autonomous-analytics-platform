import React from 'react';
import { useStore } from '../store/useStore';
import { Bar, Line, Pie, Doughnut, Scatter } from 'react-chartjs-2';
import { 
  Chart as ChartJS, 
  CategoryScale, LinearScale, PointElement, LineElement, BarElement, 
  ArcElement, Title, Tooltip, Legend 
} from 'chart.js';

ChartJS.register(
  CategoryScale, LinearScale, PointElement, LineElement, BarElement, 
  ArcElement, Title, Tooltip, Legend
);

export default function ChartViewer({ charts, loading }) {
  const { theme } = useStore();
  const isLight = theme === 'light';

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center py-20 text-textMuted">
        <div className="w-8 h-8 border-4 border-primary/20 border-t-primary rounded-full animate-spin mb-4"></div>
        <p>Generating visualizations...</p>
      </div>
    );
  }

  if (!charts || charts.length === 0) {
    return (
      <div className="text-center py-10 text-textMuted">
        No visualizations available. Please upload a structured dataset (CSV/XLSX).
      </div>
    );
  }

  const getChartColor = (index, type = 'bg') => {
    const colors = [
      'rgba(59, 130, 246, 0.8)',   // blue
      'rgba(16, 185, 129, 0.8)',   // green
      'rgba(139, 92, 246, 0.8)',   // purple
      'rgba(245, 158, 11, 0.8)',   // amber
      'rgba(236, 72, 153, 0.8)',   // pink
    ];
    const borderColors = [
      'rgba(59, 130, 246, 1)',
      'rgba(16, 185, 129, 1)',
      'rgba(139, 92, 246, 1)',
      'rgba(245, 158, 11, 1)',
      'rgba(236, 72, 153, 1)',
    ];
    return type === 'bg' ? colors[index % colors.length] : borderColors[index % borderColors.length];
  };

  const chartOptions = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        labels: { color: isLight ? '#64748b' : '#94a3b8' }
      }
    },
    scales: {
      x: {
        ticks: { color: isLight ? '#64748b' : '#94a3b8' },
        grid: { color: isLight ? 'rgba(0,0,0,0.05)' : 'rgba(255,255,255,0.05)' }
      },
      y: {
        ticks: { color: isLight ? '#64748b' : '#94a3b8' },
        grid: { color: isLight ? 'rgba(0,0,0,0.05)' : 'rgba(255,255,255,0.05)' }
      }
    }
  };

  const renderChart = (chartConfig, idx) => {
    // Determine type safely
    const rawType = chartConfig.type || chartConfig.chart_type || 'bar';
    const type = rawType.toLowerCase();
    const title = chartConfig.title || chartConfig.chart_title || `Analysis Chart ${idx + 1}`;
    
    if (type === 'kpi_cards') {
      return (
        <div key={idx} className="grid grid-cols-2 md:grid-cols-4 gap-4 w-full mb-2">
          {chartConfig.kpis?.map((kpi, i) => (
             <div key={i} className={`p-5 rounded-2xl border ${isLight ? 'bg-surface shadow-neumorph-light border-borderBase hover:shadow-neumorph-light-inset' : 'glass-panel border-white/5'} transition-all hover:scale-[1.02]`}>
                <div className="w-10 h-10 rounded-xl flex items-center justify-center text-lg shadow-sm mb-4 border border-white/10" style={{ backgroundColor: `${kpi.color}20`, color: kpi.color }}>
                  {kpi.icon}
                </div>
                <div className="font-extrabold text-2xl tracking-tight text-textMain mb-1">{kpi.value}</div>
                <div className="text-[10px] uppercase tracking-wider font-bold text-textMuted">{kpi.label}</div>
             </div>
          ))}
        </div>
      );
    }
    
    // Natively render heatmap correlations to bypass Chart.js missing extension
    if (type === 'heatmap' && Array.isArray(chartConfig.data)) {
      const labels = chartConfig.labels || [];
      return (
        <div key={idx} className={`p-6 rounded-2xl border ${isLight ? 'bg-surface shadow-neumorph-light border-borderBase' : 'bg-background border-borderBase'}`}>
          <h4 className="font-bold text-center mb-6 text-sm">{title}</h4>
          <div className="overflow-x-auto pb-4 flex justify-center">
            <table className="w-max text-center border-collapse text-sm mx-auto">
              <thead>
                <tr>
                  <th className="p-3 border-b border-borderBase/50 opacity-50"></th>
                  {labels.map((lbl, i) => (
                    <th key={i} className="p-3 border-b border-borderBase/50 text-xs text-textMuted font-bold">
                      <div className="-rotate-45 origin-left w-16">{lbl}</div>
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {labels.map((rowLabel, rId) => (
                  <tr key={rId}>
                    <td className="p-3 border-r border-borderBase/50 text-xs min-w-[120px] text-right text-textMuted font-bold">{rowLabel}</td>
                    {labels.map((colLabel, cId) => {
                      // The backend returns data: [{x: 'col1', y: 'col2', v: 0.9}, ...]
                      const cell = chartConfig.data.find(d => d.x === colLabel && d.y === rowLabel);
                      const rawVal = cell ? cell.v : (Array.isArray(chartConfig.data[rId]) ? chartConfig.data[rId][cId] : 0);
                      const numVal = parseFloat(rawVal) || 0;
                      // Intensity depends on correlation strength: highly negative = red, positive = blue.
                      const bg = numVal > 0 ? `rgba(59, 130, 246, ${Math.abs(numVal)})` : `rgba(239, 68, 68, ${Math.abs(numVal)})`;
                      const isHighContrast = Math.abs(numVal) > 0.5;
                      return (
                        <td key={cId} className="w-12 h-12 p-0 text-center relative border border-background">
                            <div className="w-full h-full flex items-center justify-center font-mono text-[10px] transition-transform hover:scale-110 cursor-pointer" style={{ backgroundColor: bg, color: isHighContrast ? 'white' : 'currentColor' }}>
                              {numVal.toFixed(2)}
                            </div>
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      );
    }
    
    // Fallback labels/datasets
    const labels = chartConfig.labels || chartConfig.data?.labels || ['Data 1', 'Data 2'];
    const datasets = chartConfig.datasets || chartConfig.data?.datasets || [];
    
    // Map missing styling for raw API data
    const enhancedDatasets = datasets.map((ds, i) => ({
      ...ds,
      backgroundColor: ds.backgroundColor || getChartColor(idx + i, 'bg'),
      borderColor: ds.borderColor || getChartColor(idx + i, 'border'),
      borderWidth: ds.borderWidth || 1,
    }));

    const data = { labels, datasets: enhancedDatasets };

    const Component = type === 'line' ? Line 
      : type === 'pie' ? Pie 
      : type === 'doughnut' ? Doughnut 
      : type === 'scatter' ? Scatter 
      : Bar;

    return (
      <div key={idx} className={`p-4 rounded-2xl border ${isLight ? 'bg-surface shadow-neumorph-light border-white/50' : 'bg-background border-borderBase'}`}>
        <h4 className="font-bold text-center mb-4 text-sm">{title}</h4>
        <div className="h-64 relative">
          <Component data={data} options={chartOptions} />
        </div>
      </div>
    );
  };

  return (
    <div className="grid grid-cols-1 gap-8">
      {charts.map((c, i) => renderChart(c, i))}
    </div>
  );
}
