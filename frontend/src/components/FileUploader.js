/**
 * FileUploader Component
 * Drag-and-drop file upload with progress indicator and file type validation.
 */

import React, { useState, useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import { motion, AnimatePresence } from 'framer-motion';
import './FileUploader.css';

const SUPPORTED_TYPES = {
  'text/csv': ['.csv'],
  'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': ['.xlsx'],
  'application/vnd.ms-excel': ['.xls'],
  'application/pdf': ['.pdf'],
  'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
  'text/plain': ['.txt'],
};

const FILE_ICONS = {
  csv:  { icon: '📊', color: '#00E5FF', label: 'CSV Data' },
  xlsx: { icon: '📗', color: '#10B981', label: 'Excel Spreadsheet' },
  xls:  { icon: '📗', color: '#10B981', label: 'Excel Spreadsheet' },
  pdf:  { icon: '📄', color: '#FF7A18', label: 'PDF Document' },
  docx: { icon: '📝', color: '#7B61FF', label: 'Word Document' },
  txt:  { icon: '📃', color: '#94A3B8', label: 'Text File' },
};

function formatFileSize(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export default function FileUploader({ onUpload, uploading, uploadProgress, currentFile }) {
  const [dragError, setDragError] = useState('');

  const onDrop = useCallback((acceptedFiles, rejectedFiles) => {
    setDragError('');
    if (rejectedFiles.length > 0) {
      setDragError(`Unsupported file type. Please upload CSV, XLSX, PDF, DOCX, or TXT.`);
      return;
    }
    if (acceptedFiles.length > 0) {
      onUpload(acceptedFiles[0]);
    }
  }, [onUpload]);

  const { getRootProps, getInputProps, isDragActive, isDragReject } = useDropzone({
    onDrop,
    accept: SUPPORTED_TYPES,
    maxFiles: 1,
    maxSize: 50 * 1024 * 1024, // 50MB
    disabled: uploading,
  });

  const fileExt = currentFile
    ? currentFile.name.split('.').pop().toLowerCase()
    : null;
  const fileInfo = fileExt ? FILE_ICONS[fileExt] : null;

  return (
    <div className="file-uploader">
      {/* Current File Badge */}
      <AnimatePresence>
        {currentFile && !uploading && (
          <motion.div 
            className="current-file-badge"
            initial={{ opacity: 0, scale: 0.95, y: 10 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.95 }}
            transition={{ duration: 0.3 }}
          >
            <span className="current-file-icon">{fileInfo?.icon || '📁'}</span>
            <div className="current-file-info">
              <span className="current-file-name" title={currentFile.name}>{currentFile.name}</span>
              <span className="current-file-meta">
                {fileInfo?.label} · {formatFileSize(currentFile.size)}
              </span>
            </div>
            <span className="current-file-status">✓ Analyzed</span>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Dropzone */}
      <motion.div
        {...getRootProps()}
        className={[
          'dropzone',
          isDragActive && !isDragReject ? 'dropzone--active' : '',
          isDragReject ? 'dropzone--reject' : '',
          uploading ? 'dropzone--uploading' : '',
        ].filter(Boolean).join(' ')}
        whileHover={!uploading ? { scale: 1.02 } : {}}
        whileTap={!uploading ? { scale: 0.98 } : {}}
      >
        <input {...getInputProps()} />

        <AnimatePresence mode="wait">
          {uploading ? (
            <motion.div 
              key="uploading"
              className="upload-progress-container"
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -10 }}
            >
              <div className="upload-spinner-ring">
                <div className="upload-spinner-bg" />
                <div className="upload-spinner-fill" />
                <div className="upload-spinner-core" />
              </div>
              <div className="upload-progress-text">
                <span className="upload-label">Processing file…</span>
                <span className="upload-pct">{Math.round(uploadProgress)}%</span>
              </div>
              <div className="upload-progress-bar">
                <div
                  className="upload-progress-fill"
                  style={{ width: `${uploadProgress}%` }}
                />
              </div>
              <span className="upload-hint">AI agents are analyzing your data</span>
            </motion.div>
          ) : (
            <motion.div 
              key="idle"
              className="dropzone-content"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
            >
              {/* Subtle Floating Particles in Background */}
              <div className="particles-container">
                <motion.div className="particle" animate={{ y: [-10, 10, -10], opacity: [0.2, 0.6, 0.2] }} transition={{ repeat: Infinity, duration: 4, ease: "easeInOut" }} style={{ left: '10%', top: '20%' }} />
                <motion.div className="particle" animate={{ y: [-15, 15, -15], opacity: [0.3, 0.8, 0.3] }} transition={{ repeat: Infinity, duration: 5, ease: "easeInOut", delay: 1 }} style={{ left: '80%', top: '15%' }} />
                <motion.div className="particle" animate={{ y: [-10, 10, -10], opacity: [0.1, 0.5, 0.1] }} transition={{ repeat: Infinity, duration: 3, ease: "easeInOut", delay: 2 }} style={{ left: '20%', bottom: '20%' }} />
                <motion.div className="particle" animate={{ y: [-20, 20, -20], opacity: [0.2, 0.7, 0.2] }} transition={{ repeat: Infinity, duration: 6, ease: "easeInOut", delay: 0.5 }} style={{ left: '70%', bottom: '10%' }} />
              </div>

              <div className="dropzone-icon-ring">
                <svg className="dropzone-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
                  <path strokeLinecap="round" strokeLinejoin="round"
                    d="M3 16.5v2.25A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75V16.5m-13.5-9L12 3m0 0l4.5 4.5M12 3v13.5" />
                </svg>
              </div>
              <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '2px' }}>
                <p className="dropzone-title">
                  {isDragActive ? 'Drop dataset here' : 'Upload Business Data'}
                </p>
                <p className="dropzone-subtitle">
                  Drag & drop or <span className="dropzone-link">browse files</span>
                </p>
              </div>
              <div className="dropzone-types">
                {['csv', 'xlsx', 'pdf', 'docx'].map((ext) => (
                  <span key={ext} className="type-badge" style={{ '--badge-color': FILE_ICONS[ext]?.color }}>
                    {FILE_ICONS[ext]?.icon} {ext.toUpperCase()}
                  </span>
                ))}
              </div>
              <p className="dropzone-limit">Max 50 MB securely encrypted</p>
            </motion.div>
          )}
        </AnimatePresence>
      </motion.div>

      <AnimatePresence>
        {dragError && (
          <motion.div 
            className="upload-error"
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
          >
            <span>⚠️</span> {dragError}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
