import React, { useState, useRef, useEffect } from 'react';
import { useNavigate, useLocation, useParams } from 'react-router-dom';
import { useStore } from '../store/useStore';
import { v4 as uuidv4 } from 'uuid';
import { 
  PlusCircle, MessageSquare, 
  Settings as SettingsIcon, LogOut, FileBarChart, Pin, Trash2, LayoutDashboard, Copy, Edit2, MoreVertical 
} from 'lucide-react';

export default function Sidebar() {
  const [deleteId, setDeleteId] = useState(null);
  const [activeMenu, setActiveMenu] = useState(null);
  const [editingId, setEditingId] = useState(null);
  const [editingTitle, setEditingTitle] = useState('');
  const menuRef = useRef(null);

  const navigate = useNavigate();
  const location = useLocation();
  const { id: urlWorkspaceId } = useParams();
  
  const { 
    theme, user, chats, activeChatId, 
    addChat, setActiveChat, logout, 
    togglePinChat, deleteChat, addToast, renameChat 
  } = useStore();
  
  const isLight = theme === 'light';

  // Make sure URL syncs with active chat
  useEffect(() => {
    if (urlWorkspaceId && chats.some(c => c.id === urlWorkspaceId) && activeChatId !== urlWorkspaceId) {
      setActiveChat(urlWorkspaceId);
    }
  }, [urlWorkspaceId, chats, activeChatId, setActiveChat]);

  // Close context menu on outside click
  useEffect(() => {
    const handleClickOutside = (e) => {
      if (menuRef.current && !menuRef.current.contains(e.target)) {
        setActiveMenu(null);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  const handleNewWorkspace = () => {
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

  const confirmDelete = (id) => {
    deleteChat(id);
    setDeleteId(null);
    setActiveMenu(null);
    addToast("Workspace deleted", "success");
    if (activeChatId === id) navigate('/dashboard');
  };

  const startRename = (chat) => {
    setEditingId(chat.id);
    setEditingTitle(chat.title);
    setActiveMenu(null);
  };

  const saveRename = (e) => {
    e.preventDefault();
    if (editingTitle.trim()) {
      renameChat(editingId, editingTitle.trim());
      addToast("Workspace renamed", "success");
    }
    setEditingId(null);
  };

  const copyLink = (chatId) => {
    const url = `${window.location.origin}/workspace/${chatId}`;
    navigator.clipboard.writeText(url);
    addToast("Link copied to clipboard", "success");
    setActiveMenu(null);
  };

  // Navigation handled statically now

  const sortedChats = [...chats].sort((a, b) => (b.pinned === a.pinned) ? 0 : a.pinned ? 1 : -1);

  return (
    <>
      {/* Delete Confirmation Modal */}
      {deleteId && (
        <div className="fixed inset-0 z-[100] bg-black/60 backdrop-blur-sm flex items-center justify-center p-4">
          <div className={`p-6 rounded-2xl max-w-sm w-full shadow-2xl border ${isLight ? 'bg-surface border-borderBase' : 'glass-panel border-white/10'}`}>
            <h3 className="text-xl font-bold mb-2">Delete Workspace?</h3>
            <p className="text-textMuted text-sm mb-6">Are you sure you want to delete this workspace and all its context? This cannot be undone.</p>
            <div className="flex gap-3">
              <button onClick={() => setDeleteId(null)} className="flex-1 py-2 font-semibold text-sm rounded-lg hover:bg-black/5 text-textMain border border-borderBase transition-colors">Cancel</button>
              <button onClick={() => confirmDelete(deleteId)} className="flex-1 py-2 font-semibold text-sm rounded-lg bg-red-500 hover:bg-red-600 text-white transition-colors">Delete Workspace</button>
            </div>
          </div>
        </div>
      )}

      <aside className={`h-full w-full flex flex-col z-40 relative group/sidebar ${
        isLight ? 'bg-surface border-r border-borderBase' : 'bg-background/95 backdrop-blur-md border-r border-borderBase'
      }`}>
        
        <div className="p-4 flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-tr from-cyan-500 to-blue-500 flex items-center justify-center text-white shrink-0 shadow-lg">
            <span className="font-bold text-lg leading-none">D</span>
          </div>
          <span className="font-extrabold tracking-tight text-xl bg-clip-text text-transparent bg-gradient-to-r from-textMain to-textMuted select-none">DataSage</span>
        </div>

        <div className="px-4 pb-2">
          <button 
            onClick={handleNewWorkspace}
            className={`w-full flex items-center justify-center gap-2 py-2.5 rounded-xl text-sm font-bold transition-all ${
              isLight 
                ? 'bg-primary text-white hover:bg-primaryHover' 
                : 'bg-primary/20 text-primary border border-primary/30 hover:bg-primary/30'
            }`}
          >
            <PlusCircle className="w-4 h-4" /> 
            <span>New Workspace</span>
          </button>
        </div>


        {/* Chat History */}
        <div className="flex-1 overflow-y-auto px-3 py-4 space-y-0.5 border-t border-borderBase/50 mt-2 relative">
          <p className="text-xs font-bold uppercase tracking-wider text-textMuted px-3 mb-2 select-none">Workspaces</p>
          
          {chats.length === 0 && (
             <div className="px-4 py-3 text-xs text-textMuted italic text-center opacity-70 border border-dashed rounded-lg border-borderBase mx-1 mt-2 pointer-events-none">
               Create a workspace to begin building contexts.
             </div>
          )}

          {sortedChats.map(chat => (
            <div key={chat.id} className="relative group/item">
              <div
                onClick={() => { setActiveChat(chat.id); navigate(`/workspace/${chat.id}`); }}
                onContextMenu={(e) => { e.preventDefault(); setActiveMenu(activeMenu === chat.id ? null : chat.id); }}
                className={`w-full flex items-center justify-between py-2 px-3 rounded-lg text-sm font-medium transition-all cursor-pointer ${
                  activeChatId === chat.id 
                    ? (isLight ? 'bg-primary/10 text-primary shadow-sm' : 'bg-primary/20 text-white shadow-sm border border-primary/20')
                    : 'text-textMuted hover:bg-black/5 hover:text-textMain'
                }`}
              >
                <div className="flex items-center gap-2 overflow-hidden flex-1">
                  {chat.pinned ? <Pin className="w-3.5 h-3.5 shrink-0 text-cyan-500 fill-cyan-500/20" /> : <MessageSquare className="w-3.5 h-3.5 shrink-0" />}
                  
                  {editingId === chat.id ? (
                     <form onSubmit={saveRename} className="flex-1 mr-2" onClick={e => e.stopPropagation()}>
                       <input 
                         autoFocus
                         onBlur={saveRename}
                         value={editingTitle}
                         onChange={(e) => setEditingTitle(e.target.value)}
                         className={`w-full bg-background border border-primary rounded px-2 py-0.5 text-textMain text-xs focus:outline-none`}
                       />
                     </form>
                  ) : (
                    <span className="truncate flex-1 select-none text-[13px]">{chat.title}</span>
                  )}
                </div>

                {/* 3 dot menu trigger */}
                {editingId !== chat.id && (
                  <button 
                    onClick={(e) => { e.stopPropagation(); setActiveMenu(activeMenu === chat.id ? null : chat.id); }}
                    className={`p-1 rounded-md transition-colors ${activeChatId === chat.id ? 'opacity-100' : 'opacity-0 group-hover/item:opacity-100'} hover:bg-black/10`}
                  >
                    <MoreVertical className="w-4 h-4" />
                  </button>
                )}
              </div>

              {/* Context Menu Dropdown */}
              {activeMenu === chat.id && (
                <div 
                  ref={menuRef}
                  className={`absolute right-2 top-8 z-50 w-48 rounded-xl shadow-xl border overflow-hidden p-1 ${
                    isLight ? 'bg-surface border-borderBase' : 'glass-panel border-white/10'
                  }`}
                >
                  <button onClick={() => startRename(chat)} className="w-full flex items-center gap-2 px-3 py-2 text-xs font-semibold hover:bg-primary/10 hover:text-primary transition-colors rounded-lg text-textMain">
                    <Edit2 className="w-3.5 h-3.5" /> Rename Workspace
                  </button>
                  <button onClick={() => { togglePinChat(chat.id); setActiveMenu(null); }} className="w-full flex items-center gap-2 px-3 py-2 text-xs font-semibold hover:bg-primary/10 hover:text-primary transition-colors rounded-lg text-textMain">
                    <Pin className="w-3.5 h-3.5" /> {chat.pinned ? 'Unpin Workspace' : 'Pin Workspace'}
                  </button>
                  <button onClick={() => copyLink(chat.id)} className="w-full flex items-center gap-2 px-3 py-2 text-xs font-semibold hover:bg-primary/10 hover:text-primary transition-colors rounded-lg text-textMain">
                    <Copy className="w-3.5 h-3.5" /> Copy Workspace Link
                  </button>
                  <div className="h-px bg-borderBase/50 my-1 mx-2"></div>
                  <button onClick={() => setDeleteId(chat.id)} className="w-full flex items-center gap-2 px-3 py-2 text-xs font-semibold hover:bg-red-500/10 hover:text-red-500 transition-colors rounded-lg text-red-500">
                    <Trash2 className="w-3.5 h-3.5" /> Delete Workspace
                  </button>
                </div>
              )}
            </div>
          ))}
        </div>

        {/* User Profile and Bottom Settings */}
        <div className="p-3 border-t border-borderBase bg-surface/30 mt-auto select-none space-y-2">
          {/* Bottom Settings Button */}
          <button
            onClick={() => navigate('/settings')}
            className={`w-full flex items-center px-3 py-2 rounded-lg text-sm font-medium transition-all ${
              location.pathname.includes('/settings')
                ? (isLight ? 'bg-background shadow-neumorph-light-inset text-primary' : 'bg-surface text-primary border border-borderBase text-white shadow-sm')
                : 'text-textMuted hover:text-textMain hover:bg-black/5'
            }`}
          >
            <SettingsIcon className="w-4 h-4" />
            <span className="ml-3 truncate">Platform Settings</span>
          </button>
          
          {user ? (
            <div className={`flex items-center justify-between w-full pt-1`}>
              <div className="flex items-center gap-3 min-w-0 pr-2">
                <img src={user.avatar?.length > 1 ? user.avatar : `https://ui-avatars.com/api/?name=${user.name}&background=random`} alt="Avatar" className="w-8 h-8 rounded-full border border-borderBase shrink-0" />
                <div className="min-w-0 flex-1">
                  <p className="text-sm font-bold truncate text-textMain leading-tight">{user.name}</p>
                  <p className="text-[10px] text-textMuted truncate">Free Plan</p>
                </div>
              </div>
              <button onClick={() => { logout(); navigate('/auth'); }} className="p-1.5 rounded-md text-textMuted hover:bg-black/5 hover:text-red-500 transition-all shrink-0" title="Log Out">
                <LogOut className="w-4 h-4" />
              </button>
            </div>
          ) : (
            <button
              onClick={() => navigate('/auth')}
              className="w-full py-2.5 rounded-lg border border-borderBase text-sm font-semibold hover:bg-background transition-colors"
            >
              Sign In
            </button>
          )}
        </div>
      </aside>
    </>
  );
}
