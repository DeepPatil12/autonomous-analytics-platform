import React, { useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import Sidebar from '../components/Sidebar';
import CommandPalette from '../components/CommandPalette';
import { useStore } from '../store/useStore';
import { Download, ChevronRight, FileText, CheckCircle2 } from 'lucide-react';
import html2canvas from 'html2canvas';
import jsPDF from 'jspdf';
import { Search } from 'lucide-react';

export default function Reports() {
  const navigate = useNavigate();
  const { theme, setCommandPaletteOpen } = useStore();
  const reportRef = useRef(null);
  const isLight = theme === 'light';

  const handleDownloadPDF = async () => {
    const element = reportRef.current;
    if (!element) return;
    
    // Simple notification logic can be inserted here setup by Zustand or a toast lib
    try {
      const canvas = await html2canvas(element, { scale: 2, useCORS: true });
      const imgData = canvas.toDataURL('image/png');
      const pdf = new jsPDF('p', 'mm', 'a4');
      
      const pdfWidth = pdf.internal.pageSize.getWidth();
      const pdfHeight = (canvas.height * pdfWidth) / canvas.width;
      
      pdf.addImage(imgData, 'PNG', 0, 0, pdfWidth, pdfHeight);
      pdf.save('DataSage_Report.pdf');
    } catch (err) {
      console.error("Failed to generate PDF", err);
    }
  };

  const cardStyle = isLight 
    ? 'bg-surface shadow-neumorph-light p-6 rounded-2xl' 
    : 'bg-surface border border-borderBase p-6 rounded-2xl';

  return (
    <div className="flex h-screen overflow-hidden bg-background">
      <Sidebar />
      <CommandPalette />

      <main className="flex-1 flex flex-col relative overflow-y-auto">
        <header className={`sticky top-0 z-20 px-8 py-5 flex items-center justify-between backdrop-blur-md ${isLight ? 'bg-background/80 border-b border-borderBase' : 'bg-background/50 border-b border-borderBase/50'}`}>
          <div className="flex items-center gap-2 text-sm">
            <span className="text-textMuted font-medium">Workspace</span>
            <ChevronRight className="w-4 h-4 text-borderBase" />
            <span className="font-semibold text-textMain cursor-pointer hover:text-primary" onClick={() => navigate('/dashboard')}>Active Project</span>
            <ChevronRight className="w-4 h-4 text-borderBase" />
            <span className="font-semibold text-textMain">Reports</span>
          </div>
          <div className="flex items-center gap-4">
            <button 
              onClick={() => setCommandPaletteOpen(true)}
              className={`flex items-center gap-3 px-4 py-2 rounded-xl text-sm font-medium transition-all ${
                isLight ? 'bg-surface shadow-neumorph-light hover:shadow-neumorph-light-inset text-textMuted' : 'bg-surface border border-borderBase text-textMuted hover:text-textMain'
              }`}
            >
              <Search className="w-4 h-4" /> <kbd className="hidden sm:inline-block text-xs opacity-50 font-mono">Ctrl K</kbd>
            </button>
            <button 
              onClick={handleDownloadPDF}
              className={`flex items-center gap-2 px-5 py-2.5 rounded-xl font-bold transition-all text-sm ${
                isLight 
                ? 'bg-primary text-white shadow-lg hover:bg-primaryHover' 
                : 'bg-primary text-white hover:bg-primaryHover'
              }`}
            >
              <Download className="w-4 h-4" /> Generate PDF Report
            </button>
          </div>
        </header>

        <div className="flex-1 p-8 overflow-y-auto w-full flex justify-center">
          <div ref={reportRef} className={`max-w-5xl w-full space-y-6 pb-20 ${isLight ? 'text-textMain' : 'text-white'}`}>
            
            {/* 1. Header */}
            <div className="mb-10 pb-6 border-b border-borderBase/50 flex justify-between items-end">
              <div>
                <h1 className="text-4xl font-extrabold tracking-tight mb-2">Q3 Financial Analysis</h1>
                <p className="text-textMuted flex items-center gap-2"><FileText className="w-4 h-4"/> Dataset: Q3_Revenue_Final.csv • 04/20/2026</p>
              </div>
              <div className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-green-500/10 text-green-500 text-sm font-bold border border-green-500/20">
                <CheckCircle2 className="w-4 h-4" /> Status: Validated
              </div>
            </div>

            {/* 2. Dataset Overview Card */}
            <div className={cardStyle}>
              <h3 className="text-lg font-bold mb-4">Dataset Overview</h3>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
                <div>
                  <p className="text-xs text-textMuted font-bold uppercase mb-1">Total Rows</p>
                  <p className="font-mono text-2xl font-bold text-primary">12,500</p>
                </div>
                <div>
                  <p className="text-xs text-textMuted font-bold uppercase mb-1">Columns</p>
                  <p className="font-mono text-2xl font-bold text-cyan-500">24</p>
                </div>
                <div>
                  <p className="text-xs text-textMuted font-bold uppercase mb-1">Missing Info</p>
                  <p className="font-mono text-2xl font-bold text-red-400">1.2%</p>
                </div>
                <div>
                  <p className="text-xs text-textMuted font-bold uppercase mb-1">Duplicates</p>
                  <p className="font-mono text-2xl font-bold">0</p>
                </div>
              </div>
            </div>

            {/* 3. Statistical Summary */}
            <div className={cardStyle}>
              <h3 className="text-lg font-bold mb-4">Statistical Summary</h3>
              <div className="overflow-x-auto rounded-xl border border-borderBase/50">
                <table className="w-full text-left text-sm">
                  <thead className={`text-xs uppercase bg-black/5 ${isLight ? 'text-textMuted' : 'text-textMuted'}`}>
                    <tr>
                      <th className="px-6 py-4 font-bold border-b border-borderBase/50 sticky top-0 bg-surface">Metric Name</th>
                      <th className="px-6 py-4 font-bold border-b border-borderBase/50 sticky top-0 bg-surface">Mean</th>
                      <th className="px-6 py-4 font-bold border-b border-borderBase/50 sticky top-0 bg-surface">Median</th>
                      <th className="px-6 py-4 font-bold border-b border-borderBase/50 sticky top-0 bg-surface">Max</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr className="border-b border-borderBase/30">
                      <td className="px-6 py-3 font-medium">Revenue</td>
                      <td className="px-6 py-3 font-mono">$4,352</td>
                      <td className="px-6 py-3 font-mono">$3,900</td>
                      <td className="px-6 py-3 font-mono">$42,100</td>
                    </tr>
                    <tr>
                      <td className="px-6 py-3 font-medium">Profit Margin</td>
                      <td className="px-6 py-3 font-mono">22.4%</td>
                      <td className="px-6 py-3 font-mono">20.1%</td>
                      <td className="px-6 py-3 font-mono">48.9%</td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>

            {/* 4. AI Recommendations */}
            <div className={`p-8 rounded-2xl border-2 border-primary/20 ${isLight ? 'bg-primary/5' : 'bg-primary/5'}`}>
              <h2 className="text-2xl font-bold text-primary mb-6">DataSage AI Recommendations</h2>
              
              <div className="space-y-6">
                <div>
                  <h4 className="text-sm font-bold uppercase tracking-wider mb-2">Strategic Summary</h4>
                  <p className="text-sm leading-relaxed">Overall growth in Q3 is strong, driven heavily by enterprise renewals. However, user acquisition costs (CAC) in the European market have spiked 14% month-over-month.</p>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  <div>
                    <h4 className="text-sm font-bold uppercase tracking-wider text-green-500 mb-3">Opportunities</h4>
                    <ul className="space-y-2 text-sm">
                      <li className="flex items-start gap-2"><span className="text-green-500 mt-0.5">•</span> Upsell Tier 2 customers showing >80% usage capacity.</li>
                      <li className="flex items-start gap-2"><span className="text-green-500 mt-0.5">•</span> Focus marketing spend on North America where conversion is +5%.</li>
                    </ul>
                  </div>

                  <div>
                    <h4 className="text-sm font-bold uppercase tracking-wider text-red-400 mb-3">Risk Factors</h4>
                    <ul className="space-y-2 text-sm">
                      <li className="flex items-start gap-2"><span className="text-red-400 mt-0.5">•</span> Increasing churn detected in accounts sized &lt; 50 employees.</li>
                      <li className="flex items-start gap-2"><span className="text-red-400 mt-0.5">•</span> Over-reliance on two primary data providers.</li>
                    </ul>
                  </div>
                </div>

                <div className="pt-4 border-t border-primary/20">
                  <h4 className="text-sm font-bold uppercase tracking-wider text-primary mb-3">Immediate Next Steps</h4>
                  <ol className="list-decimal list-inside space-y-2 text-sm font-medium">
                    <li>Launch retention campaign for small accounts before EOQ.</li>
                    <li>Audit ad-spend in EU regions specifically targeting CPC networks.</li>
                  </ol>
                </div>
              </div>
            </div>

            {/* 5. Visualizations Section */}
            <div>
              <h3 className="text-lg font-bold mb-4 mt-8">Visualizations</h3>
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <div className={`${cardStyle} flex flex-col items-center justify-center min-h-[300px]`}>
                  <p className="text-textMuted text-sm italic mb-4">Chart rendering pending generic data injection...</p>
                  <button className="px-4 py-2 border border-borderBase rounded-lg text-xs font-semibold hover:border-primary text-primary transition-colors">
                    Ask DataSage to Explain Chart
                  </button>
                </div>
                <div className={`${cardStyle} flex flex-col items-center justify-center min-h-[300px]`}>
                  <p className="text-textMuted text-sm italic mb-4">Trend graph visualization placeholder</p>
                  <button className="px-4 py-2 border border-borderBase rounded-lg text-xs font-semibold hover:border-primary text-primary transition-colors">
                    Ask DataSage to Explain Chart
                  </button>
                </div>
              </div>
            </div>

          </div>
        </div>
      </main>
    </div>
  );
}
