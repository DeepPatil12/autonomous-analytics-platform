import { create } from 'zustand';
import { persist } from 'zustand/middleware';

export const useStore = create(
  persist(
    (set) => ({
      // Theme State
      theme: 'dark', // 'light' | 'dark'
      toggleTheme: () => set((state) => ({ theme: state.theme === 'dark' ? 'light' : 'dark' })),
      
      // User Auth State
      user: null,
      login: (userData) => set({ user: userData }),
      logout: () => set({ user: null }),

      // Settings State
      settings: {
        density: 'comfortable', // 'compact' | 'comfortable'
        autoSuggest: true,
        saveHistory: true,
        responseStyle: 'detailed', // 'detailed' | 'short'
        aiSuggestions: true,
        dashboardWidgets: ['visualizations', 'insights', 'storyline']
      },
      updateSettings: (newSettings) => set((state) => ({ 
        settings: { ...state.settings, ...newSettings } 
      })),

      // Multi-chat State
      chats: [], // { id, title, sessionId: string, messages: [], datasets: [], pinned: boolean }
      activeChatId: null,
      
      addChat: (chat) => set((state) => ({ 
        chats: [{ ...chat, pinned: false, datasets: [] }, ...state.chats], 
        activeChatId: chat.id 
      })),
      setActiveChat: (chatId) => set({ activeChatId: chatId }),
      
      addMessage: (chatId, message) => set((state) => {
        if (!state.settings.saveHistory && message.role === 'ai') return state; // basic check
        return {
          chats: state.chats.map(c => c.id === chatId ? { ...c, messages: [...c.messages, message] } : c)
        }
      }),

      addDatasetToChat: (chatId, filename) => set((state) => ({
        chats: state.chats.map(c => c.id === chatId ? {
          ...c, 
          datasets: c.datasets.includes(filename) ? c.datasets : [...c.datasets, filename]
        } : c)
      })),

      saveWorkspaceAnalysis: (chatId, fileData, analysisResult) => set((state) => ({
        chats: state.chats.map(c => c.id === chatId ? {
          ...c,
          fileData,
          analysisResult,
          datasets: c.datasets.includes(fileData.name) ? c.datasets : [...c.datasets, fileData.name]
        } : c)
      })),

      togglePinChat: (chatId) => set((state) => ({
        chats: state.chats.map(c => c.id === chatId ? { ...c, pinned: !c.pinned } : c)
      })),
      
      deleteChat: (chatId) => set((state) => {
        const remaining = state.chats.filter(c => c.id !== chatId);
        return {
          chats: remaining,
          activeChatId: state.activeChatId === chatId ? (remaining[0]?.id || null) : state.activeChatId
        };
      }),

      renameChat: (chatId, title) => set((state) => ({
        chats: state.chats.map(c => c.id === chatId ? { ...c, title } : c)
      })),

      clearAllChats: () => set({ chats: [], activeChatId: null }),
      
      // Command Palette
      isCommandPaletteOpen: false,
      toggleCommandPalette: () => set((state) => ({ isCommandPaletteOpen: !state.isCommandPaletteOpen })),
      setCommandPaletteOpen: (isOpen) => set({ isCommandPaletteOpen: isOpen }),

      // Notifications (Toasts)
      toasts: [],
      addToast: (message, type = 'info') => set((state) => {
        const id = Date.now();
        setTimeout(() => state.removeToast(id), 3000);
        return { toasts: [...state.toasts, { id, message, type }] };
      }),
      removeToast: (id) => set((state) => ({
        toasts: state.toasts.filter(t => t.id !== id)
      })),
    }),
    {
      name: 'datasage-storage',
      partialize: (state) => ({ 
        theme: state.theme, 
        user: state.user, 
        settings: state.settings,
        chats: state.chats 
      })
    }
  )
);
