/**
 * API Service
 * Centralized Axios instance with error handling for all backend calls.
 */

import axios from 'axios';

const BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: BASE_URL,
  timeout: 120000, // 2 min for large file processing
});

// ── Request interceptor ────────────────────────────────────────────────────
api.interceptors.request.use(
  (config) => {
    // Add session_id header if available
    const sessionId = localStorage.getItem('analytics_session_id');
    if (sessionId) config.headers['X-Session-ID'] = sessionId;
    return config;
  },
  (error) => Promise.reject(error)
);

// ── Response interceptor ───────────────────────────────────────────────────
api.interceptors.response.use(
  (response) => response,
  (error) => {
    const message =
      error.response?.data?.detail ||
      error.response?.data?.message ||
      error.message ||
      'An unexpected error occurred';
    return Promise.reject(new Error(message));
  }
);

// ── API Methods ────────────────────────────────────────────────────────────

/**
 * Upload a file for analysis.
 * @param {File} file
 * @param {string} sessionId
 * @param {function} onProgress - progress callback (0-100)
 */
export const uploadFile = async (file, sessionId, onProgress) => {
  const formData = new FormData();
  formData.append('file', file);
  if (sessionId) formData.append('session_id', sessionId);

  const response = await api.post('/api/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    onUploadProgress: (progressEvent) => {
      if (onProgress && progressEvent.total) {
        const pct = Math.round((progressEvent.loaded * 100) / progressEvent.total);
        onProgress(pct);
      }
    },
  });
  return response.data;
};

/**
 * Send a natural language query.
 * @param {string} query
 * @param {string} sessionId
 */
export const sendQuery = async (query, sessionId) => {
  const response = await api.post('/api/query', {
    query,
    session_id: sessionId,
    include_charts: true,
  });
  return response.data;
};

/**
 * Get chat history for a session.
 * @param {string} sessionId
 */
export const getChatHistory = async (sessionId) => {
  const response = await api.get(`/api/history?session_id=${sessionId}`);
  return response.data;
};

/**
 * Get analysis result by ID.
 * @param {string} analysisId
 */
export const getAnalysisResult = async (analysisId) => {
  const response = await api.get(`/api/results/${analysisId}`);
  return response.data;
};

/**
 * Get session status.
 * @param {string} sessionId
 */
export const getSessionStatus = async (sessionId) => {
  const response = await api.get(`/api/session/${sessionId}/status`);
  return response.data;
};

/**
 * Clear/reset a session.
 * @param {string} sessionId
 */
export const clearSession = async (sessionId) => {
  const response = await api.delete(`/api/session/${sessionId}`);
  return response.data;
};

/**
 * Health check.
 */
export const healthCheck = async () => {
  const response = await api.get('/health');
  return response.data;
};

export default api;

/**
 * Generate an AI storyline for the session's analysis.
 * @param {string} sessionId
 * @param {number} maxNodes
 */
export const generateStoryline = async (sessionId, maxNodes = 7) => {
  const response = await api.post('/api/storyline/generate', {
    session_id: sessionId,
    max_nodes: maxNodes,
  });
  return response.data;
};

/**
 * Generate and auto-download a .pptx presentation for the session.
 * @param {string} sessionId
 */
export const generatePresentation = async (sessionId) => {
  const response = await api.post(
    '/api/presentation/generate',
    { session_id: sessionId },
    { responseType: 'blob' }
  );
  const url = window.URL.createObjectURL(new Blob([response.data]));
  const link = document.createElement('a');
  link.href = url;
  const disposition = response.headers['content-disposition'] || '';
  const match = disposition.match(/filename[^;=\n]*=((['"]).*?\2|[^;\n]*)/);
  link.download = match ? match[1].replace(/['"]/g, '') : 'analytics_report.pptx';
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(url);
};