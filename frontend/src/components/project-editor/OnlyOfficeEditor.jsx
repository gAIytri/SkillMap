/**
 * PHASE 3: OnlyOffice Inline Editor Component
 *
 * This component replaces the PDF viewer with an inline DOCX editor.
 * Users can edit their resume directly like Google Docs.
 *
 * Features:
 * - Real-time DOCX editing
 * - Auto-save to backend
 * - No need to download/upload files
 * - Clean integration with OnlyOffice Document Server
 *
 * Safety: This is a NEW component - doesn't modify existing code.
 * Can be disabled by setting VITE_USE_ONLYOFFICE=false
 */

import React, { useState, useEffect, useRef } from 'react';
import { Box, CircularProgress, Alert, Typography } from '@mui/material';
import { DocumentEditor } from '@onlyoffice/document-editor-react';
import projectService from '../../services/projectService';
import '../../styles/onlyoffice-overrides.css';

const OnlyOfficeEditor = ({ projectId, documentType = 'resume', onDocumentChange }) => {
  const [config, setConfig] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const containerRef = useRef(null);
  const isInitialMount = useRef(true);

  useEffect(() => {
    // Load editor config when component mounts, projectId changes, or documentType changes
    // This will run every time the component remounts (e.g., when key changes)
    if (projectId) {
      console.log('[OnlyOffice] Loading config for project:', projectId, 'documentType:', documentType);

      // If not initial mount, this is a refresh
      if (!isInitialMount.current) {
        setIsRefreshing(true);
      }

      loadEditorConfig();
      isInitialMount.current = false;
    }

    // Cleanup function
    return () => {
      console.log('[OnlyOffice] Component unmounting');
    };
  }, [projectId, documentType]);

  const loadEditorConfig = async () => {
    try {
      // Only show loading spinner on initial load, not on refresh
      if (isInitialMount.current) {
        setLoading(true);
      }
      setError(null);
      // Clear config immediately to unmount old DocumentEditor cleanly
      setConfig(null);

      const editorConfig = await projectService.getOnlyOfficeConfig(projectId, documentType);
      setConfig(editorConfig);

    } catch (err) {
      console.error('[OnlyOffice] Failed to load config:', err);

      // Ensure config is cleared on error
      setConfig(null);

      // Check if this is a 404 (document not found)
      if (err.response?.status === 404) {
        // Set special error type for document not found
        setError('DOCUMENT_NOT_FOUND');
      } else {
        setError(
          err.response?.data?.detail ||
          err.message ||
          'Failed to load document editor. Please try again.'
        );
      }
    } finally {
      setLoading(false);
      setIsRefreshing(false);
    }
  };

  const handleDocumentReady = () => {
    console.log('[OnlyOffice] Document ready for editing');
  };

  const handleError = (event) => {
    console.error('[OnlyOffice] Editor error:', event);
    setError('Document editor error occurred. Please refresh the page.');
  };

  const handleDocumentStateChange = (event) => {
    console.log('[OnlyOffice] Document state changed:', event);
    if (onDocumentChange) {
      onDocumentChange(event);
    }
  };

  const handleSave = (event) => {
    console.log('[OnlyOffice] Document saved:', event);
  };

  if (loading) {
    return (
      <Box sx={{
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'center',
        alignItems: 'center',
        height: '100%',
        gap: 2
      }}>
        <CircularProgress size={60} />
        <Typography variant="body1" color="text.secondary">
          Loading document editor...
        </Typography>
      </Box>
    );
  }

  if (error) {
    // Handle document not found as a special case (not an error)
    if (error === 'DOCUMENT_NOT_FOUND') {
      const documentTypeLabel = documentType === 'resume' ? 'Resume' :
                                documentType === 'cover_letter' ? 'Cover Letter' : 'Email';

      return (
        <Box sx={{
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'center',
          alignItems: 'center',
          height: '100%',
          gap: 2,
          p: 4
        }}>
          <Box sx={{
            fontSize: '64px',
            opacity: 0.3,
            mb: 1
          }}>
            📄
          </Box>
          <Typography variant="h6" color="text.secondary" sx={{ fontWeight: 500 }}>
            No {documentTypeLabel} Yet
          </Typography>
          <Typography variant="body2" color="text.secondary" sx={{ textAlign: 'center', maxWidth: '400px' }}>
            This document hasn't been created yet. Use the chat to tailor your resume, and documents will be generated automatically.
          </Typography>
        </Box>
      );
    }

    // Regular errors
    return (
      <Box sx={{ p: 3 }}>
        <Alert severity="error" sx={{ mb: 2 }}>
          {error}
        </Alert>
        <Typography variant="body2" color="text.secondary">
          Try refreshing the page or contact support if the issue persists.
        </Typography>
      </Box>
    );
  }

  if (!config) {
    return (
      <Box sx={{ p: 3 }}>
        <Alert severity="warning">
          No editor configuration available.
        </Alert>
      </Box>
    );
  }

  return (
    <Box
      ref={containerRef}
      sx={{
        height: '100%',
        width: '100%',
        display: 'flex',
        flexDirection: 'column',
        overflow: 'hidden',
        bgcolor: '#f5f5f5',
        opacity: isRefreshing ? 0.7 : 1,
        transition: 'opacity 0.3s ease-in-out',
        position: 'relative'
      }}
    >
      {/* Subtle refreshing indicator */}
      {/* {isRefreshing && (
        <Box
          sx={{
            position: 'absolute',
            top: 0,
            left: 0,
            right: 0,
            height: '3px',
            bgcolor: '#29B770',
            animation: 'pulse 1.5s ease-in-out infinite',
            zIndex: 9999,
            '@keyframes pulse': {
              '0%, 100%': { opacity: 0.4 },
              '50%': { opacity: 1 }
            }
          }}
        />
      )} */}

      {/* Dedicated container for OnlyOffice to manage */}
      <div
        id={`onlyoffice-container-${projectId}`}
        style={{
          width: '100%',
          height: '100%',
          display: 'flex',
          flexDirection: 'column',
          overflow: 'hidden',
          position: 'relative'
        }}
      >
        <DocumentEditor
          key={`editor-${projectId}-${config.document?.key}`}
          id={`onlyoffice-editor-${projectId}`}
          documentServerUrl={import.meta.env.VITE_ONLYOFFICE_URL || "http://localhost:8080"}
          config={config}
          events_onDocumentReady={handleDocumentReady}
          events_onError={handleError}
          events_onDocumentStateChange={handleDocumentStateChange}
          events_onRequestSaveAs={handleSave}
          height="100%"
          width="100%"
        />
      </div>

      {/* Global style fix for OnlyOffice iframe positioning */}
      <style>{`
        #onlyoffice-container-${projectId} iframe {
          border: none;
          width: 100% !important;
          height: 100% !important;
          display: block;
        }

        /* Fix for document content positioning */
        #onlyoffice-container-${projectId} .asc-window.alert,
        #onlyoffice-container-${projectId} .asc-window.modal {
          z-index: 9999 !important;
        }
      `}</style>
    </Box>
  );
};

export default OnlyOfficeEditor;
