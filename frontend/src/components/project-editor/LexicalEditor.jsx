import React, { useState, useEffect } from 'react';
import { Box, CircularProgress, Alert, Button, Typography } from '@mui/material';
import { LexicalComposer } from '@lexical/react/LexicalComposer';
import { RichTextPlugin } from '@lexical/react/LexicalRichTextPlugin';
import { ContentEditable } from '@lexical/react/LexicalContentEditable';
import { HistoryPlugin } from '@lexical/react/LexicalHistoryPlugin';
import { ListPlugin } from '@lexical/react/LexicalListPlugin';
import { OnChangePlugin } from '@lexical/react/LexicalOnChangePlugin';
import { LexicalErrorBoundary } from '@lexical/react/LexicalErrorBoundary';
import { HeadingNode, QuoteNode } from '@lexical/rich-text';
import { ListNode, ListItemNode } from '@lexical/list';
import { $generateHtmlFromNodes, $generateNodesFromDOM } from '@lexical/html';
import { useLexicalComposerContext } from '@lexical/react/LexicalComposerContext';
import { $getRoot } from 'lexical';

import { docxToHtml } from '../../utils/docxConverter';
import { htmlToDocx, downloadDocx } from '../../utils/htmlToDocx';
import projectService from '../../services/projectService';
import ToolbarPlugin from './LexicalToolbar';
import '../../styles/lexical-editor.css';

/**
 * Plugin to set initial HTML content
 */
function InitialContentPlugin({ html }) {
  const [editor] = useLexicalComposerContext();

  useEffect(() => {
    if (html) {
      editor.update(() => {
        const parser = new DOMParser();
        const dom = parser.parseFromString(html, 'text/html');
        const nodes = $generateNodesFromDOM(editor, dom);
        const root = $getRoot();
        root.clear();
        root.append(...nodes);
      });
    }
  }, [html, editor]);

  return null;
}

/**
 * Lexical Editor Component
 * Replaces OnlyOffice with lightweight, controlled DOCX editing
 * Font: Calibri only (enforced via CSS)
 * Font Size: 11pt-18pt (user adjustable)
 */
const LexicalEditor = ({ projectId, documentType = 'resume' }) => {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [saving, setSaving] = useState(false);
  const [initialHtml, setInitialHtml] = useState('');
  const [currentHtml, setCurrentHtml] = useState('');

  useEffect(() => {
    loadDocument();
  }, [projectId, documentType]);

  const loadDocument = async () => {
    try {
      setLoading(true);
      setError(null);

      console.log('[LexicalEditor] Loading document for project:', projectId);

      // Try to download the DOCX
      try {
        const docxBlob = await projectService.downloadProjectDOCX(projectId);
        console.log('[LexicalEditor] DOCX loaded, size:', docxBlob.size, 'bytes');

        // Convert DOCX to HTML
        const html = await docxToHtml(docxBlob);
        console.log('[LexicalEditor] Converted to HTML, length:', html.length);

        setInitialHtml(html);
        setCurrentHtml(html);
      } catch (err) {
        // If DOCX doesn't exist (404), start with empty document
        if (err.response?.status === 404) {
          console.log('[LexicalEditor] No DOCX found, starting with empty document');
          const emptyHtml = '<p>Start editing your resume here...</p>';
          setInitialHtml(emptyHtml);
          setCurrentHtml(emptyHtml);
        } else {
          throw err;
        }
      }

      setLoading(false);
    } catch (err) {
      console.error('[LexicalEditor] Failed to load document:', err);
      setError(err.message || 'Failed to load document');
      setLoading(false);
    }
  };

  const handleSave = async () => {
    try {
      setSaving(true);
      console.log('[LexicalEditor] Saving document...');

      // Convert current HTML to DOCX
      const docxBlob = await htmlToDocx(currentHtml);
      console.log('[LexicalEditor] Converted to DOCX, size:', docxBlob.size, 'bytes');

      // Upload to backend
      const formData = new FormData();
      formData.append('file', docxBlob, `${documentType}.docx`);
      formData.append('document_type', documentType);

      const response = await fetch(`/api/projects/${projectId}/upload-docx`, {
        method: 'POST',
        body: formData,
        credentials: 'include',
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || 'Failed to save document');
      }

      console.log('[LexicalEditor] ✅ Document saved successfully');
      alert('Document saved successfully!');
    } catch (err) {
      console.error('[LexicalEditor] Save error:', err);
      alert(`Failed to save document: ${err.message}`);
    } finally {
      setSaving(false);
    }
  };

  const handleDownload = async () => {
    try {
      console.log('[LexicalEditor] Downloading document...');
      const docxBlob = await htmlToDocx(currentHtml);
      downloadDocx(docxBlob, `resume_${projectId}.docx`);
      console.log('[LexicalEditor] ✅ Document downloaded');
    } catch (err) {
      console.error('[LexicalEditor] Download error:', err);
      alert(`Failed to download document: ${err.message}`);
    }
  };

  const editorConfig = {
    namespace: 'SkillMapEditor',
    theme: {
      paragraph: 'editor-paragraph',
      heading: {
        h1: 'editor-heading-h1',
        h2: 'editor-heading-h2',
        h3: 'editor-heading-h3',
      },
      list: {
        ul: 'editor-list-ul',
        ol: 'editor-list-ol',
        listitem: 'editor-listitem',
      },
      text: {
        bold: 'editor-text-bold',
        italic: 'editor-text-italic',
        underline: 'editor-text-underline',
      },
    },
    nodes: [HeadingNode, QuoteNode, ListNode, ListItemNode],
    onError: (error) => {
      console.error('[LexicalEditor] Editor error:', error);
    },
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

  return (
    <Box sx={{ height: '100%', display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
      {/* Save/Download Buttons */}
      <Box sx={{
        p: 2,
        borderBottom: '1px solid #e0e0e0',
        display: 'flex',
        gap: 2,
        bgcolor: '#fff'
      }}>
        <Button
          variant="contained"
          onClick={handleSave}
          disabled={saving}
          sx={{ textTransform: 'none' }}
        >
          {saving ? 'Saving...' : 'Save'}
        </Button>
        <Button
          variant="outlined"
          onClick={handleDownload}
          sx={{ textTransform: 'none' }}
        >
          Download DOCX
        </Button>
        <Typography variant="caption" sx={{ ml: 'auto', alignSelf: 'center', color: '#666' }}>
          Font: Calibri only | Size: Adjustable (11pt-18pt)
        </Typography>
      </Box>

      {/* Lexical Editor */}
      <Box sx={{ flex: 1, overflow: 'auto', bgcolor: '#f5f5f5', p: 3 }}>
        <LexicalComposer initialConfig={editorConfig}>
          <div className="editor-container">
            <ToolbarPlugin />
            <div className="editor-inner">
              <RichTextPlugin
                contentEditable={<ContentEditable className="editor-input" />}
                placeholder={<div className="editor-placeholder">Start typing your resume...</div>}
                ErrorBoundary={LexicalErrorBoundary}
              />
              <HistoryPlugin />
              <ListPlugin />
              <OnChangePlugin onChange={(editorState) => {
                editorState.read(() => {
                  const html = $generateHtmlFromNodes(editorState._editor);
                  setCurrentHtml(html);
                });
              }} />
              <InitialContentPlugin html={initialHtml} />
            </div>
          </div>
        </LexicalComposer>
      </Box>
    </Box>
  );
};

export default LexicalEditor;
