import React, { useState } from 'react';
import { useStore } from '../store/useStore';
import { Sparkles, TrendingUp, AlertTriangle, Presentation, Send, Bot } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import { sendQuery } from '../api';

export default function DataSageAssistant() {
  const { theme, activeChatId, chats, addMessage, settings } = useStore();
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [transientMessages, setTransientMessages] = useState([]); // Used when saveHistory is false
  
  const isLight = theme === 'light';
  const activeChat = chats.find(c => c.id === activeChatId);
  const sessionId = activeChat?.sessionId || 'default';

  // Choose the message source depending on whether history saving is enabled
  const displayMessages = settings.saveHistory ? (activeChat?.messages || []) : transientMessages;

  const sendAndReceive = async (queryText) => {
    if (!queryText.trim() || !activeChatId || loading) return;
    
    const userMsg = { role: 'user', content: queryText };
    
    if (settings.saveHistory) {
      addMessage(activeChatId, userMsg);
    } else {
      setTransientMessages(prev => [...prev, userMsg]);
    }
    
    setLoading(true);
    
    try {
      const modifier = settings.responseStyle === 'short' ? " [Please keep the response short and concise.]" : "";
      const result = await sendQuery(queryText + modifier, sessionId);
      
      const aiMsg = { role: 'ai', content: result.answer || '✅ Analysis complete.' };
      
      if (settings.saveHistory) {
        addMessage(activeChatId, aiMsg);
      } else {
        setTransientMessages(prev => [...prev, aiMsg]);
      }
    } catch (err) {
      const errMsg = { role: 'ai', content: `⚠️ Encountered an error: ${err.message || 'Server did not respond properly.'}` };
      if (settings.saveHistory) {
        addMessage(activeChatId, errMsg);
      } else {
        setTransientMessages(prev => [...prev, errMsg]);
      }
    } finally {
      setLoading(false);
    }
  };

  const handleSend = (e) => {
    e.preventDefault();
    const q = input;
    setInput('');
    sendAndReceive(q);
  };

  const handleQuickAction = (action) => {
    sendAndReceive(action);
  };

  return (
    <aside className={`w-full h-full flex flex-col z-10 ${
      isLight ? 'bg-surface border-borderBase' : 'bg-surface/50 border-borderBase backdrop-blur-md'
    }`}>
      {/* Header */}
      <div className="p-4 border-b border-borderBase/50 flex flex-col">
        <div className="flex items-center gap-2">
          <Sparkles className="w-5 h-5 text-primary" />
          <h3 className="font-semibold tracking-wide">DataSage AI</h3>
        </div>
        <div className="text-xs text-textMuted mt-1 flex justify-between">
          <span className="truncate">Session: {sessionId.substring(0,8)}...</span>
          <span>{settings.saveHistory ? 'History ON' : 'History OFF'}</span>
        </div>
      </div>

      {!activeChat && (
        <div className="flex-1 flex items-center justify-center p-6 text-center text-textMuted text-sm">
          Select or create a new workspace in the sidebar to start interacting with DataSage.
        </div>
      )}

      {activeChat && (
        <>
          {/* Messages Area */}
          <div className="flex-1 overflow-y-auto p-4 space-y-4">
            {displayMessages.length === 0 && (
              <div className={`p-4 rounded-xl text-sm ${isLight ? 'bg-background shadow-neumorph-light-inset text-textMuted' : 'bg-background/50 border border-borderBase text-textMuted'}`}>
                <p className="mb-3 font-medium text-textMain">I am DataSage AI. How can I help you analyze the datasets in this workspace?</p>
                
                {settings.autoSuggest && (
                  <>
                    <div className="space-y-2">
                      <p className="text-xs uppercase tracking-wider font-bold mb-1 mt-4">Suggested Queries</p>
                      <button disabled={loading} onClick={() => handleQuickAction('What is the core insight from this dataset?')} className="block w-full text-left px-3 py-2 rounded-lg bg-primary/10 text-primary hover:bg-primary/20 transition-colors text-xs disabled:opacity-50">
                        What is the core insight?
                      </button>
                      <button disabled={loading} onClick={() => handleQuickAction('Detect anomalies')} className="block w-full text-left px-3 py-2 rounded-lg bg-orange-500/10 text-orange-500 hover:bg-orange-500/20 transition-colors text-xs disabled:opacity-50">
                        Detect anomalies
                      </button>
                    </div>

                    <div className="space-y-2">
                      <p className="text-xs uppercase tracking-wider font-bold mb-1 mt-4">Quick Actions</p>
                      <div className="grid grid-cols-2 gap-2">
                        <button disabled={loading} onClick={() => handleQuickAction('Analyze Trends')} className="flex flex-col items-center justify-center p-2 rounded-lg border border-borderBase hover:border-primary text-xs gap-1 transition-all disabled:opacity-50">
                          <TrendingUp className="w-4 h-4 text-primary" /> Trends
                        </button>
                        <button disabled={loading} onClick={() => handleQuickAction('Detect Risk')} className="flex flex-col items-center justify-center p-2 rounded-lg border border-borderBase hover:border-red-500 text-xs gap-1 transition-all disabled:opacity-50">
                          <AlertTriangle className="w-4 h-4 text-red-500" /> Risks
                        </button>
                      </div>
                      <button disabled={loading} onClick={() => handleQuickAction('Forecast Next Quarter')} className="w-full flex items-center justify-center p-2 rounded-lg border border-borderBase hover:border-cyan-500 text-xs gap-2 transition-all disabled:opacity-50">
                        <Presentation className="w-4 h-4 text-cyan-500" /> Forecast
                      </button>
                    </div>
                  </>
                )}
              </div>
            )}

            {displayMessages.map((msg, idx) => (
              <div key={idx} className={`flex gap-3 text-sm flex-col ${msg.role === 'user' ? 'items-end' : 'items-start'}`}>
                <div className={`flex gap-2 w-[calc(100%-1rem)] sm:w-full ${msg.role === 'user' ? 'flex-row-reverse' : ''}`}>
                  <div className={`w-8 h-8 rounded-full flex items-center justify-center shrink-0 ${
                    msg.role === 'user' 
                      ? (isLight ? 'bg-background shadow-neumorph-light' : 'bg-surface border border-borderBase') 
                      : 'bg-primary text-white shadow-lg'
                  }`}>
                    {msg.role === 'user' ? 'U' : <Bot className="w-4 h-4" />}
                  </div>
                  <div className={`px-4 py-3 rounded-2xl ${
                    msg.role === 'user'
                      ? 'bg-primary text-white rounded-tr-sm'
                      : isLight 
                        ? 'bg-background shadow-neumorph-light rounded-tl-sm text-textMain' 
                        : 'bg-surface border border-borderBase rounded-tl-sm text-textMain'
                  }`}>
                    <ReactMarkdown className="prose prose-sm dark:prose-invert max-w-none">
                      {msg.content}
                    </ReactMarkdown>
                  </div>
                </div>
              </div>
            ))}
            {loading && (
              <div className="flex gap-3 text-sm">
                <div className="w-8 h-8 rounded-full bg-primary text-white shadow-lg flex items-center justify-center shrink-0">
                  <Bot className="w-4 h-4" />
                </div>
                <div className={`px-4 py-3 rounded-2xl rounded-tl-sm ${isLight ? 'bg-background shadow-neumorph-light' : 'bg-surface border border-borderBase'}`}>
                  <div className="flex items-center gap-1">
                    <div className="w-2 h-2 bg-textMuted rounded-full animate-bounce"></div>
                    <div className="w-2 h-2 bg-textMuted rounded-full animate-bounce" style={{animationDelay: '0.2s'}}></div>
                    <div className="w-2 h-2 bg-textMuted rounded-full animate-bounce" style={{animationDelay: '0.4s'}}></div>
                  </div>
                </div>
              </div>
            )}
          </div>

          {/* Sticky Input */}
          <div className="p-4 border-t border-borderBase bg-surface">
            <form onSubmit={handleSend} className="relative">
              <input 
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Ask query across datasets..."
                className={`w-full pl-4 pr-12 py-3 rounded-xl text-sm focus:outline-none transition-all ${
                  isLight 
                    ? 'bg-background shadow-neumorph-light-inset border-transparent focus:ring-2 focus:ring-primary/50' 
                    : 'bg-background/80 border border-borderBase focus:border-primary text-white'
                }`}
                disabled={loading}
              />
              <button 
                type="submit"
                disabled={!input.trim() || loading}
                className={`absolute right-2 top-2 p-1.5 rounded-lg transition-all ${
                  input.trim() && !loading
                    ? 'bg-primary text-white hover:bg-primaryHover' 
                    : 'bg-transparent text-textMuted'
                }`}
              >
                <Send className="w-4 h-4" />
              </button>
            </form>
            <div className="text-[10px] text-center text-textMuted mt-2">
              DataSage AI context includes all files in this workspace.
            </div>
          </div>
        </>
      )}
    </aside>
  );
}
