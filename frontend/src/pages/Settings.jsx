import React, { useState } from 'react';
import { useStore } from '../store/useStore';
import Sidebar from '../components/Sidebar';
import CommandPalette from '../components/CommandPalette';
import { Settings as SettingsIcon, Layout, Monitor, MessageSquare, List, CheckCircle2 } from 'lucide-react';
import { motion } from 'framer-motion';

export default function Settings() {
  const { theme, toggleTheme, settings, updateSettings, clearAllChats, addToast } = useStore();
  const [activeTab, setActiveTab] = useState('appearance');
  const isLight = theme === 'light';

  const handleToggle = (key) => {
    updateSettings({ [key]: !settings[key] });
    addToast(`${key} updated`, 'success');
  };

  const handleClearChats = () => {
    if (window.confirm("Are you sure you want to clear all chat histories? This cannot be undone.")) {
      clearAllChats();
      addToast("All chat histories cleared successfully", "success");
    }
  };

  const tabs = [
    { id: 'appearance', label: 'Appearance', icon: <Monitor className="w-5 h-5"/> },
    { id: 'ai', label: 'AI Preferences', icon: <MessageSquare className="w-5 h-5"/> },
    { id: 'dashboard', label: 'Dashboard layout', icon: <Layout className="w-5 h-5"/> },
  ];

  return (
    <div className="flex h-screen overflow-hidden bg-background">
      <div className="flex-none w-64 md:w-[260px] h-full overflow-hidden hidden md:block">
        <Sidebar />
      </div>
      <CommandPalette />

      <main className="flex-1 flex flex-col relative overflow-y-auto w-full max-w-6xl mx-auto p-8">
        <div className="mb-8">
          <h1 className="text-3xl font-extrabold flex items-center gap-3">
            <SettingsIcon className="w-8 h-8 text-primary"/> Settings
          </h1>
          <p className="text-textMuted mt-1">Manage your workspace preferences, UI layouts, and AI configurations.</p>
        </div>

        <div className="flex flex-col md:flex-row gap-8">
          {/* Sidebar */}
          <aside className="w-full md:w-64 shrink-0 flex flex-col gap-2">
            {tabs.map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`flex items-center gap-3 px-4 py-3 rounded-xl transition-all font-medium text-sm ${
                  activeTab === tab.id 
                    ? (isLight ? 'bg-primary/5 text-primary border border-primary/20 shadow-neumorph-light-inset' : 'bg-primary/20 text-primary border border-primary/30')
                    : 'text-textMuted hover:bg-black/5 hover:text-textMain'
                }`}
              >
                {tab.icon} {tab.label}
              </button>
            ))}
          </aside>

          {/* Content Pane */}
          <div className="flex-1">
            <motion.div
              layout
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className={`p-8 rounded-2xl border min-h-[400px] ${
                isLight ? 'bg-surface shadow-neumorph-light border-borderBase' : 'glass-panel border-white/10'
              }`}
            >
              {activeTab === 'appearance' && (
                <div className="space-y-8">
                  <h3 className="text-xl font-bold border-b border-borderBase/50 pb-4">Appearance Settings</h3>
                  
                  {/* Theme Toggle */}
                  <div className="flex justify-between items-center p-4 rounded-xl border border-borderBase bg-background/50">
                     <div className="max-w-[70%]">
                        <div className="font-semibold text-sm">Application Theme</div>
                        <div className="text-xs text-textMuted">Switch between dark mode and light mode interfaces. Currently in <strong className="capitalize">{theme}</strong> mode.</div>
                     </div>
                     <button 
                       onClick={() => { toggleTheme(); addToast(`Theme changed to ${theme === 'dark' ? 'light' : 'dark'}`, "success"); }}
                       className={`px-4 py-2 rounded-lg text-sm font-bold transition-all ${
                         isLight 
                           ? 'bg-black text-white hover:bg-gray-800' 
                           : 'bg-white text-black hover:bg-gray-200'
                       }`}
                     >
                       Switch to {isLight ? 'Dark' : 'Light'} Mode
                     </button>
                  </div>

                  {/* Density Toggle */}
                  <div className="flex justify-between items-center p-4 rounded-xl border border-borderBase bg-background/50">
                     <div>
                        <div className="font-semibold text-sm">Layout Density</div>
                        <div className="text-xs text-textMuted">Compact mode reduces padding and font sizes.</div>
                     </div>
                     <select 
                       value={settings.density} 
                       onChange={(e) => { updateSettings({ density: e.target.value }); addToast("Density updated", "success"); }}
                       className="bg-surface border border-borderBase text-sm rounded-lg px-3 py-1.5 focus:outline-none"
                     >
                       <option value="comfortable">Comfortable</option>
                       <option value="compact">Compact</option>
                     </select>
                  </div>
                </div>
              )}

              {activeTab === 'ai' && (
                <div className="space-y-8">
                  <h3 className="text-xl font-bold border-b border-borderBase/50 pb-4">AI & Chat Preferences</h3>
                  
                  {/* Toggles */}
                  <div className="space-y-4">
                    <label className="flex items-center justify-between p-4 rounded-xl border border-borderBase bg-background/50 cursor-pointer hover:border-primary/50 transition-colors">
                      <div>
                        <div className="font-semibold text-sm">Auto Suggestions</div>
                        <div className="text-xs text-textMuted">DataSage will preemptively suggest questions based on uploaded data.</div>
                      </div>
                      <input type="checkbox" checked={settings.autoSuggest} onChange={() => handleToggle('autoSuggest')} className="w-5 h-5 accent-primary"/>
                    </label>

                    <label className="flex items-center justify-between p-4 rounded-xl border border-borderBase bg-background/50 cursor-pointer hover:border-primary/50 transition-colors">
                      <div>
                        <div className="font-semibold text-sm">Save Chat History</div>
                        <div className="text-xs text-textMuted">Retain chat history in your workspace across reloads.</div>
                      </div>
                      <input type="checkbox" checked={settings.saveHistory} onChange={() => handleToggle('saveHistory')} className="w-5 h-5 accent-primary"/>
                    </label>

                    <label className="flex items-center justify-between p-4 rounded-xl border border-borderBase bg-background/50 cursor-pointer hover:border-primary/50 transition-colors">
                      <div>
                        <div className="font-semibold text-sm">Enable Smart Analytics</div>
                        <div className="text-xs text-textMuted">Allow backend AI models to immediately run EDA profiling on new datasets.</div>
                      </div>
                      <input type="checkbox" checked={settings.aiSuggestions} onChange={() => handleToggle('aiSuggestions')} className="w-5 h-5 accent-primary"/>
                    </label>
                  </div>

                  {/* Select */}
                  <div className="flex justify-between items-center p-4 rounded-xl border border-borderBase bg-background/50">
                     <div>
                        <div className="font-semibold text-sm">Response Style</div>
                        <div className="text-xs text-textMuted">Determine how verbose the AI assistant should be.</div>
                     </div>
                     <select 
                       value={settings.responseStyle} 
                       onChange={(e) => { updateSettings({ responseStyle: e.target.value }); addToast("Response style saved", "success"); }}
                       className="bg-surface border border-borderBase text-sm rounded-lg px-3 py-1.5 focus:outline-none"
                     >
                       <option value="detailed">Detailed & Thorough</option>
                       <option value="short">Short & Concise</option>
                     </select>
                  </div>

                  {/* Danger Zone */}
                  <div className="mt-8 pt-8 border-t border-red-500/20">
                    <h4 className="text-red-500 font-bold mb-4 tracking-wider text-xs uppercase">Danger Zone</h4>
                    <button onClick={handleClearChats} className="px-4 py-2 border border-red-500 text-red-500 rounded-lg hover:bg-red-500 hover:text-white transition-colors text-sm font-semibold">
                      Clear All Chat History
                    </button>
                    <p className="text-xs text-textMuted mt-2">Permantently deletes all saved messages and workspace threads.</p>
                  </div>
                </div>
              )}

              {activeTab === 'dashboard' && (
                <div className="space-y-8">
                  <h3 className="text-xl font-bold border-b border-borderBase/50 pb-4">Dashboard Configuration</h3>
                  
                  <div className="space-y-4">
                     {['visualizations', 'insights', 'storyline'].map(widget => (
                       <label key={widget} className="flex items-center justify-between p-4 rounded-xl border border-borderBase bg-background/50 cursor-pointer hover:border-primary/50 transition-colors">
                         <div className="flex items-center gap-3">
                           <List className="w-5 h-5 text-textMuted"/>
                           <div>
                             <div className="font-semibold text-sm capitalize">{widget} Widget</div>
                             <div className="text-xs text-textMuted">Display this widget upon analyzing a dataset.</div>
                           </div>
                         </div>
                         <input 
                           type="checkbox" 
                           checked={settings.dashboardWidgets.includes(widget)} 
                           onChange={(e) => {
                             const newWidgets = e.target.checked 
                               ? [...settings.dashboardWidgets, widget]
                               : settings.dashboardWidgets.filter(w => w !== widget);
                             updateSettings({ dashboardWidgets: newWidgets });
                             addToast("Dashboard layout saved", "success");
                           }} 
                           className="w-5 h-5 accent-primary"
                         />
                       </label>
                     ))}
                  </div>

                </div>
              )}
            </motion.div>
          </div>
        </div>
      </main>
    </div>
  );
}
