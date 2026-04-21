import React, { useState, useEffect, useRef, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import Sidebar from '../components/Sidebar';
import DataSageAssistant from '../components/DataSageAssistant';
import CommandPalette from '../components/CommandPalette';
import ChartViewer from '../components/ChartViewer';
import RecommendationsPanel from '../components/RecommendationsPanel';
import StorylineViewer from '../components/StorylineViewer';
import { useStore } from '../store/useStore';
import { UploadCloud, FileText, ChevronRight, Search, BarChart3, Presentation, BookOpen, Sparkles, FolderPlus } from 'lucide-react';
import { useDropzone } from 'react-dropzone';
import { uploadFile, generatePresentation } from '../api';
import { v4 as uuidv4 } from 'uuid';

export default function Dashboard() {
  const { id: workspaceId } = useParams();
  const navigate = useNavigate();
  const { theme, setCommandPaletteOpen, activeChatId, chats, addDatasetToChat, settings, addToast, addChat, setActiveChat } = useStore();
  const [fileData, setFileData] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [analysisResult, setAnalysisResult] = useState(null);
  const [activeTab, setActiveTab] = useState('insights'); 
  const [pptLoading, setPptLoading] = useState(false);

  const isLight = theme === 'light';
  const activeChat = chats.find(c => c.id === workspaceId);
  const sessionId = activeChat?.sessionId;

  // Resizable Logic State
  const [sidebarWidth, setSidebarWidth] = useState(260);
  const [chatWidth, setChatWidth] = useState(380);

  // Load from localStorage on mount
  useEffect(() => {
    const savedSidebar = localStorage.getItem('datasage_sidebar_width');
    const savedChat = localStorage.getItem('datasage_chat_width');
    if (savedSidebar && !isNaN(Number(savedSidebar))) setSidebarWidth(Math.max(220, Math.min(350, Number(savedSidebar))));
    if (savedChat && !isNaN(Number(savedChat))) setChatWidth(Math.max(300, Math.min(500, Number(savedChat))));
  }, []);

  // Save to localStorage when widths change
  useEffect(() => {
    localStorage.setItem('datasage_sidebar_width', sidebarWidth.toString());
    localStorage.setItem('datasage_chat_width', chatWidth.toString());
  }, [sidebarWidth, chatWidth]);

  // Dragging states
  const [isDraggingSidebar, setIsDraggingSidebar] = useState(false);
  const [isDraggingChat, setIsDraggingChat] = useState(false);

  const handleMouseMove = useCallback((e) => {
    if (isDraggingSidebar) {
      const newWidth = Math.max(220, Math.min(350, e.clientX));
      setSidebarWidth(newWidth);
    } else if (isDraggingChat) {
      const newWidth = Math.max(300, Math.min(500, window.innerWidth - e.clientX));
      setChatWidth(newWidth);
    }
  }, [isDraggingSidebar, isDraggingChat]);

  const handleMouseUp = useCallback(() => {
    setIsDraggingSidebar(false);
    setIsDraggingChat(false);
  }, []);

  useEffect(() => {
    if (isDraggingSidebar || isDraggingChat) {
      document.addEventListener('mousemove', handleMouseMove);
      document.addEventListener('mouseup', handleMouseUp);
      // Disable text selection during drag
      document.body.style.userSelect = 'none';
    } else {
      document.removeEventListener('mousemove', handleMouseMove);
      document.removeEventListener('mouseup', handleMouseUp);
      document.body.style.userSelect = '';
    }
    return () => {
      document.removeEventListener('mousemove', handleMouseMove);
      document.removeEventListener('mouseup', handleMouseUp);
      document.body.style.userSelect = '';
    };
  }, [isDraggingSidebar, isDraggingChat, handleMouseMove, handleMouseUp]);


  // Sync workspace specifics local state when workspace changes
  useEffect(() => {
    if (activeChat) {
      setFileData(activeChat.fileData || null);
      setAnalysisResult(activeChat.analysisResult || null);
    } else {
      setFileData(null);
      setAnalysisResult(null);
    }
  }, [workspaceId, activeChat?.id]); // Only retrigger on actual ID change to avoid infinite loops if objects structurally change

  const handleCreateWorkspace = () => {
    const newSessionId = uuidv4();
    const newChatId = Date.now().toString();
    addChat({ 
      id: newChatId, 
      title: 'New Workspace', 
      sessionId: newSessionId,
      messages: [], 
      datasets: [],
      pinned: false 
    });
    addToast("New workspace created", "success");
    navigate(`/workspace/${newChatId}`);
  };

  const onDrop = async (acceptedFiles) => {
    const file = acceptedFiles[0];
    if (!file) return;
    
    if (!activeChat) {
       addToast("Please create a workspace first", "error");
       return;
    }

    setUploading(true);
    setUploadProgress(0);
    setFileData({ name: file.name, size: file.size, rows: '...', cols: '...' });

    try {
      const result = await uploadFile(file, sessionId, (pct) => setUploadProgress(pct));
      const r = result.result || result;
      const fileMeta = { 
        name: file.name, 
        size: file.size, 
        rows: r.summary?.total_rows?.toLocaleString() || 'N/A', 
        cols: r.summary?.total_columns || 'N/A' 
      };

      setAnalysisResult(r);
      setFileData(fileMeta);

      // Debug: log the recommendations structure
      if (process.env.NODE_ENV === 'development') {
        console.log('[Dashboard] Analysis result received:', {
          hasRecommendations: !!r.recommendations,
          recommendationKeys: r.recommendations ? Object.keys(r.recommendations) : [],
          insightCount: r.recommendations?.key_insights?.length,
          actionCount: r.recommendations?.action_plan?.length,
          oppCount: r.recommendations?.opportunities?.length,
          riskCount: r.recommendations?.risks_and_concerns?.length,
          meta: r.recommendations?._meta,
        });
      }
      
      // Persist to store (and localStorage) so the workspace instantly remembers if navigating away
      useStore.getState().saveWorkspaceAnalysis(activeChat.id, fileMeta, r);

      if (settings.dashboardWidgets.includes('insights')) setActiveTab('insights');
      else if (settings.dashboardWidgets.includes('visualizations')) setActiveTab('visualizations');
      else setActiveTab('storyline');

      addToast("File mapped uniquely to this workspace", "success");
    } catch (err) {
      console.error(err);
      addToast('Upload failed: ' + (err.message || 'Unknown error'), "error");
      setFileData(null);
    } finally {
      setUploading(false);
    }
  };

  const handleGeneratePPT = async () => {
    if (!analysisResult || pptLoading) return;
    setPptLoading(true);
    try {
      await generatePresentation(sessionId);
      addToast("PPTX Generated", "success");
    } catch (err) {
      addToast(err.message || 'PPT generation failed', "error");
    } finally {
      setPptLoading(false);
    }
  };

  const { getRootProps, getInputProps, isDragActive } = useDropzone({ onDrop });

  return (
    <div className="flex w-full h-screen overflow-hidden bg-background">
      <CommandPalette />
      
      {/* SIDEBAR PANEL */}
      <div 
        className="flex-none flex flex-col overflow-hidden" 
        style={{ width: `${sidebarWidth}px`, minWidth: '220px', maxWidth: '350px' }}
      >
        <Sidebar className="w-full h-full" />
      </div>

      {/* LEFT DRAG HANDLE */}
      <div 
        className={`w-1.5 hover:w-2 shrink-0 cursor-col-resize transition-colors group z-50 flex items-center justify-center ${isDraggingSidebar ? 'bg-primary' : isLight ? 'bg-borderBase' : 'bg-borderBase/50'} hover:bg-primary`}
        onMouseDown={(e) => { e.preventDefault(); setIsDraggingSidebar(true); }}
        onDoubleClick={() => setSidebarWidth(260)}
        title="Double-click to reset"
      >
        <div className={`h-8 w-1 rounded-full opacity-0 group-hover:opacity-100 transition-opacity bg-primary ${isDraggingSidebar && 'opacity-100'}`} />
      </div>

      {/* MAIN CONTENT WRAPPER */}
      <div className="flex-1 flex flex-col relative overflow-hidden" style={{ minWidth: '400px' }}>
        <header className={`sticky top-0 z-10 px-8 py-5 flex items-center justify-between backdrop-blur-md shrink-0 ${isLight ? 'bg-background/80 border-b border-borderBase' : 'bg-background/50 border-b border-borderBase/50'}`}>
          <div className="flex items-center gap-2 text-sm select-none">
            <span className="text-textMuted font-medium">Workspace</span>
            <ChevronRight className="w-4 h-4 text-borderBase block" />
            <span className="font-semibold text-textMain max-w-[200px] truncate block">{activeChat?.title || 'No active workspace'}</span>
          </div>
        </header>

        <div className="flex-1 overflow-y-auto w-full">
          <div className={`mx-auto w-full h-full space-y-8 ${settings.density === 'compact' ? 'px-4 py-6' : 'px-8 py-8'}`} style={{ maxWidth: 'min(100%, 1200px)' }}>
            
            {!activeChat ? (
              // EMPTY STATE
              <div className="flex flex-col items-center justify-center h-full text-center py-20 pb-40">
                <div className="w-24 h-24 mb-6 rounded-full flex items-center justify-center bg-primary/10 text-primary shadow-xl">
                  <FolderPlus className="w-10 h-10" />
                </div>
                <h3 className="text-3xl font-extrabold tracking-tight mb-2">Create a New Workspace!</h3>
                <p className="text-textMuted text-sm max-w-sm mb-8">
                  DataSage isolates datasets and chat context per workspace to prevent data cross-contamination. 
                </p>
                <button onClick={handleCreateWorkspace} className="px-8 py-3 rounded-xl bg-primary text-white font-bold tracking-wide shadow-[0_0_20px_rgba(59,130,246,0.4)] hover:scale-105 transition-all">
                  Start New Analysis Workspace
                </button>
              </div>
            ) : (
              // ACTIVE SECTION
              <>
                <div>
                  <h1 className="text-3xl font-extrabold tracking-tight mb-1">{activeChat.title}</h1>
                  <p className="text-textMuted text-sm">Upload business data into this localized workspace to begin analysis.</p>
                </div>

                {!fileData ? (
                  <div 
                    {...getRootProps()} 
                    className={`w-full flex justify-center border-2 border-dashed rounded-3xl cursor-pointer transition-all duration-300 ${settings.density === 'compact' ? 'p-8' : 'p-12 lg:p-20'} ${
                      isDragActive 
                        ? 'border-primary bg-primary/5 shadow-inner' 
                        : isLight ? 'border-borderBase hover:border-primary/50 hover:bg-surface shadow-neumorph-light-inset' : 'border-borderBase hover:border-textMuted bg-surface/30 hover:bg-surface/60'
                    }`}
                  >
                    <input {...getInputProps()} />
                    <div className="flex flex-col items-center text-center">
                      <div className="w-20 h-20 mb-6 rounded-full flex items-center justify-center bg-primary/10 text-primary shadow-md">
                        <UploadCloud className="w-10 h-10" />
                      </div>
                      <h3 className="text-xl font-bold mb-2">Lock Data to Workspace</h3>
                      <p className="text-textMuted text-sm max-w-sm mb-4 leading-relaxed">
                        Drag and drop files here. Existing workspace context: <br/><strong className="text-textMain font-mono text-xs">{activeChat.datasets?.join(', ') || 'None'}</strong>
                      </p>
                      {uploading && (
                        <div className="w-full max-w-xs mt-4">
                          <div className="h-2 w-full bg-borderBase rounded-full overflow-hidden">
                            <div className="h-full bg-primary transition-all shadow-[0_0_10px_rgba(59,130,246,0.8)]" style={{ width: `${uploadProgress}%` }}></div>
                          </div>
                          <p className="text-xs text-textMuted mt-2 font-mono">{uploadProgress}% processing...</p>
                        </div>
                      )}
                    </div>
                  </div>
                ) : (
                  <div className="space-y-6">
                      {/* File Header */}
                      <div className={`p-6 rounded-2xl flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 ${isLight ? 'bg-surface shadow-neumorph-light' : 'bg-surface border border-borderBase'}`}>
                        <div className="flex items-center gap-4">
                          <div className="w-12 h-12 rounded-xl bg-gradient-to-tr from-cyan-500 to-primary flex items-center justify-center text-white shrink-0 shadow-lg">
                            <FileText className="w-6 h-6" />
                          </div>
                          <div className="min-w-0 flex-1">
                            <h3 className="font-bold text-lg truncate" style={{ maxWidth: '200px' }}>{fileData.name}</h3>
                            <p className="text-xs text-textMuted truncate">Linked to Workspace • {(fileData.size / 1024).toFixed(1)} KB {uploading ? '• Analyzing' : '• Ready'}</p>
                          </div>
                        </div>
                        <div className="flex flex-wrap items-center gap-4">
                          <div className="flex gap-4">
                            <div className={`px-4 py-2 rounded-lg text-center ${isLight ? 'bg-background shadow-neumorph-light-inset' : 'bg-surface border border-borderBase shadow-inner'}`}>
                              <p className="text-[10px] text-textMuted font-bold uppercase tracking-wider">Entries</p>
                              <p className="font-mono text-primary font-bold text-sm tracking-tight">{fileData.rows}</p>
                            </div>
                          </div>
                          
                          {analysisResult && (
                            <button
                              onClick={handleGeneratePPT}
                              disabled={pptLoading}
                              className={`flex items-center gap-2 px-4 py-2.5 rounded-lg text-sm font-bold transition-all ${
                                pptLoading ? 'opacity-50 cursor-not-allowed' : 'hover:scale-105'
                              } ${isLight ? 'bg-green-500/10 text-green-600 border border-green-500/20' : 'bg-green-500/20 text-green-400 border border-green-500/30 shadow-[0_0_15px_rgba(34,197,94,0.15)]'}`}
                            >
                              <Presentation className="w-4 h-4"/>
                              {pptLoading ? 'Generating...' : 'Export PPTX'}
                            </button>
                          )}
                        </div>
                      </div>

                      {uploading ? (
                        <div className="py-24 flex flex-col items-center justify-center text-textMuted">
                          <div className="w-12 h-12 border-4 border-primary/20 border-t-primary rounded-full animate-spin mb-6"></div>
                          <p className="text-sm font-semibold tracking-wide text-textMain animate-pulse">Running advanced AI modeling on workspace data...</p>
                        </div>
                      ) : (
                        <>
                          {settings.dashboardWidgets.length > 0 && (
                            <div className="flex flex-wrap gap-2 items-center mb-8 pb-2">
                              <div className={`flex rounded-xl p-1 shrink-0 ${isLight ? 'bg-background shadow-neumorph-light-inset' : 'bg-background/80 border border-borderBase'}`}>
                                  {settings.dashboardWidgets.includes('visualizations') && (
                                    <button 
                                      onClick={() => setActiveTab('visualizations')}
                                      className={`flex items-center gap-2 px-4 py-2 text-[13px] font-bold rounded-lg transition-all ${
                                        activeTab === 'visualizations' 
                                          ? (isLight ? 'bg-surface shadow-neumorph-light text-primary' : 'bg-surface text-white shadow-md border border-borderBase')
                                          : 'text-textMuted hover:text-textMain'
                                      }`}
                                    >
                                      <BarChart3 className="w-4 h-4 whitespace-nowrap" /> 
                                      <span className="hidden sm:inline">Views</span>
                                    </button>
                                  )}
                                  {settings.dashboardWidgets.includes('insights') && (
                                    <button 
                                      onClick={() => setActiveTab('insights')}
                                      className={`flex items-center gap-2 px-4 py-2 text-[13px] font-bold rounded-lg transition-all ${
                                        activeTab === 'insights' 
                                          ? (isLight ? 'bg-surface shadow-neumorph-light text-primary' : 'bg-surface text-white shadow-md border border-borderBase')
                                          : 'text-textMuted hover:text-textMain'
                                      }`}
                                    >
                                      <Sparkles className="w-4 h-4 whitespace-nowrap" /> 
                                      <span className="hidden sm:inline">AI Insights</span>
                                    </button>
                                  )}
                                  {settings.dashboardWidgets.includes('storyline') && (
                                    <button 
                                      onClick={() => setActiveTab('storyline')}
                                      className={`flex items-center gap-2 px-4 py-2 text-[13px] font-bold rounded-lg transition-all ${
                                        activeTab === 'storyline' 
                                          ? (isLight ? 'bg-surface shadow-neumorph-light text-primary' : 'bg-surface text-white shadow-md border border-borderBase')
                                          : 'text-textMuted hover:text-textMain'
                                      }`}
                                    >
                                      <BookOpen className="w-4 h-4 whitespace-nowrap" /> 
                                      <span className="hidden sm:inline">Story Outline</span>
                                    </button>
                                  )}
                              </div>
                            </div>
                          )}

                          <div className="min-h-[400px]">
                            {activeTab === 'visualizations' && settings.dashboardWidgets.includes('visualizations') && (
                              <ChartViewer charts={analysisResult?.charts || []} loading={uploading} />
                            )}
                            {activeTab === 'insights' && settings.dashboardWidgets.includes('insights') && (
                              <RecommendationsPanel recommendations={analysisResult?.recommendations} loading={uploading} />
                            )}
                            {activeTab === 'storyline' && settings.dashboardWidgets.includes('storyline') && (
                              <StorylineViewer sessionId={sessionId} hasFile={!!fileData} />
                            )}
                            {settings.dashboardWidgets.length === 0 && (
                              <div className="text-center py-20 text-textMuted border border-dashed border-borderBase rounded-2xl">Dashboard widgets disabled. Adjust your Settings.</div>
                            )}
                          </div>
                        </>
                      )}
                  </div>
                )}
              </>
            )}
          </div>
        </div>
      </div>

      {/* RIGHT DRAG HANDLE */}
      <div 
        className={`w-1.5 hover:w-2 shrink-0 cursor-col-resize transition-colors group z-50 flex items-center justify-center ${isDraggingChat ? 'bg-primary' : isLight ? 'bg-borderBase' : 'bg-borderBase/50'} hover:bg-primary`}
        onMouseDown={(e) => { e.preventDefault(); setIsDraggingChat(true); }}
        onDoubleClick={() => setChatWidth(380)}
        title="Double-click to reset"
      >
        <div className={`h-8 w-1 rounded-full opacity-0 group-hover:opacity-100 transition-opacity bg-primary ${isDraggingChat && 'opacity-100'}`} />
      </div>

      {/* AI ASSISTANT PANEL */}
      <div 
        className="flex-none flex flex-col overflow-hidden"
        style={{ width: `${chatWidth}px`, minWidth: '300px', maxWidth: '500px' }}
      >
        <DataSageAssistant className="w-full h-full" />
      </div>

    </div>
  );
}
