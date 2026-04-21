import React, { useEffect, useState, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { useStore } from '../store/useStore';
import { Command, UploadCloud, MessageSquarePlus, FileBarChart, Search, X } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';

export default function CommandPalette() {
  const navigate = useNavigate();
  const { isCommandPaletteOpen, setCommandPaletteOpen, addChat, theme } = useStore();
  const [search, setSearch] = useState('');
  const inputRef = useRef(null);
  
  const isLight = theme === 'light';

  useEffect(() => {
    const handleKeyDown = (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
        e.preventDefault();
        setCommandPaletteOpen(true);
      }
      if (e.key === 'Escape') {
        setCommandPaletteOpen(false);
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [setCommandPaletteOpen]);

  useEffect(() => {
    if (isCommandPaletteOpen) {
      setTimeout(() => inputRef.current?.focus(), 100);
    } else {
      setSearch('');
    }
  }, [isCommandPaletteOpen]);

  const actions = [
    {
      id: 'new-chat',
      label: 'New Chat Analysis',
      icon: <MessageSquarePlus className="w-4 h-4 text-primary" />,
      action: () => {
        addChat({ id: Date.now().toString(), title: 'New Analysis', messages: [], pinned: false });
        setCommandPaletteOpen(false);
      }
    },
    {
      id: 'upload-file',
      label: 'Upload New Dataset',
      icon: <UploadCloud className="w-4 h-4 text-cyan-500" />,
      action: () => {
        navigate('/dashboard');
        // Trigger generic file upload logic
        setCommandPaletteOpen(false);
      }
    },
    {
      id: 'open-reports',
      label: 'View Reports',
      icon: <FileBarChart className="w-4 h-4 text-purple-500" />,
      action: () => {
        navigate('/reports');
        setCommandPaletteOpen(false);
      }
    }
  ];

  const filteredActions = actions.filter(a => a.label.toLowerCase().includes(search.toLowerCase()));

  return (
    <AnimatePresence>
      {isCommandPaletteOpen && (
        <>
          <motion.div 
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={() => setCommandPaletteOpen(false)}
            className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50 transition-all"
          />
          <motion.div 
            initial={{ opacity: 0, scale: 0.95, y: -20 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.95, y: -20 }}
            className={`fixed top-[20%] left-1/2 -translate-x-1/2 w-[90%] max-w-lg z-50 overflow-hidden rounded-2xl border ${
              isLight ? 'bg-surface border-borderBase shadow-2xl' : 'glass-panel border-white/10 shadow-[0_0_50px_rgba(0,0,0,0.5)]'
            }`}
          >
            <div className="flex items-center px-4 py-3 border-b border-borderBase/50">
              <Search className="w-5 h-5 text-textMuted mr-3" />
              <input
                ref={inputRef}
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="What do you want to do?"
                className="flex-1 bg-transparent border-none outline-none text-textMain placeholder:text-textMuted"
              />
              <button onClick={() => setCommandPaletteOpen(false)} className="p-1 rounded-md hover:bg-black/10 text-textMuted transition-colors">
                <X className="w-4 h-4" />
              </button>
            </div>
            
            <div className="max-h-[300px] overflow-y-auto p-2">
              {filteredActions.length === 0 ? (
                <div className="px-4 py-8 text-center text-textMuted text-sm">
                  No actions found for "{search}"
                </div>
              ) : (
                <div className="space-y-1">
                  <div className="px-3 py-2 text-xs font-bold text-textMuted uppercase tracking-wider">Available Actions</div>
                  {filteredActions.map((action) => (
                    <button
                      key={action.id}
                      onClick={action.action}
                      className={`w-full flex items-center gap-3 px-3 py-3 rounded-xl text-left transition-all ${
                        isLight ? 'hover:bg-background shadow-none hover:shadow-neumorph-light-inset' : 'hover:bg-white/10'
                      }`}
                    >
                      <div className={`p-2 rounded-lg ${isLight ? 'bg-background shadow-neumorph-light' : 'bg-black/30'}`}>
                        {action.icon}
                      </div>
                      <span className="font-medium text-textMain">{action.label}</span>
                    </button>
                  ))}
                </div>
              )}
            </div>
            
            <div className={`px-4 py-2 border-t text-xs flex justify-between items-center ${isLight ? 'bg-background border-borderBase/50 text-textMuted' : 'bg-black/20 border-white/5 text-textMuted'}`}>
              <div className="flex gap-4">
                <span><kbd className="px-1 py-0.5 rounded border border-borderBase bg-surface/50 font-mono">↑</kbd> <kbd className="px-1 py-0.5 rounded border border-borderBase bg-surface/50 font-mono">↓</kbd> to navigate</span>
                <span><kbd className="px-1 py-0.5 rounded border border-borderBase bg-surface/50 font-mono">Enter</kbd> to select</span>
              </div>
              <span><kbd className="px-1 py-0.5 rounded border border-borderBase bg-surface/50 font-mono">Esc</kbd> to close</span>
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}
