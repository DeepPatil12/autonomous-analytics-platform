/**
 * FileUploader Component
 * Drag-and-drop file upload with progress indicator and file type validation.
 */

import React, { useState, useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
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
  csv:  { icon: '📊', color: '#10B981', label: 'CSV Data' },
  xlsx: { icon: '📗', color: '#10B981', label: 'Excel Spreadsheet' },
  xls:  { icon: '📗', color: '#10B981', label: 'Excel Spreadsheet' },
  pdf:  { icon: '📄', color: '#F43F5E', label: 'PDF Document' },
  docx: { icon: '📝', color: '#3B82F6', label: 'Word Document' },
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
      {currentFile && !uploading && (
        <div className="current-file-badge">
          <span className="current-file-icon">{fileInfo?.icon || '📁'}</span>
          <div className="current-file-info">
            <span className="current-file-name">{currentFile.name}</span>
            <span className="current-file-meta">
              {fileInfo?.label} · {formatFileSize(currentFile.size)}
            </span>
          </div>
          <span className="current-file-status">✓ Analyzed</span>
        </div>
      )}

      {/* Dropzone */}
      <div
        {...getRootProps()}
        className={[
          'dropzone',
          isDragActive && !isDragReject ? 'dropzone--active' : '',
          isDragReject ? 'dropzone--reject' : '',
          uploading ? 'dropzone--uploading' : '',
        ].filter(Boolean).join(' ')}
      >
        <input {...getInputProps()} />

        {uploading ? (
          <div className="upload-progress-container">
            <div className="upload-spinner" />
            <div className="upload-progress-text">
              <span className="upload-label">Processing file…</span>
              <span className="upload-pct">{uploadProgress}%</span>
            </div>
            <div className="upload-progress-bar">
              <div
                className="upload-progress-fill"
                style={{ width: `${uploadProgress}%` }}
              />
            </div>
            <span className="upload-hint">AI agents are analyzing your data</span>
          </div>
        ) : (
          <div className="dropzone-content">
            <div className="dropzone-icon-ring">
              <svg className="dropzone-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
                <path strokeLinecap="round" strokeLinejoin="round"
                  d="M3 16.5v2.25A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75V16.5m-13.5-9L12 3m0 0l4.5 4.5M12 3v13.5" />
              </svg>
            </div>
            <p className="dropzone-title">
              {isDragActive ? 'Drop your file here' : 'Upload Business File'}
            </p>
            <p className="dropzone-subtitle">
              Drag & drop or <span className="dropzone-link">browse</span>
            </p>
            <div className="dropzone-types">
              {Object.entries(FILE_ICONS).map(([ext, info]) => (
                <span key={ext} className="type-badge" style={{ '--badge-color': info.color }}>
                  {info.icon} {ext.toUpperCase()}
                </span>
              ))}
            </div>
            <p className="dropzone-limit">Max 50 MB · CSV, XLSX, PDF, DOCX, TXT</p>
          </div>
        )}
      </div>

      {dragError && (
        <div className="upload-error">
          <span>⚠️</span> {dragError}
        </div>
      )}
    </div>
  );
}
