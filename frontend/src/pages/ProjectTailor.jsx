/**
 * ProjectTailor.jsx - OnlyOffice Inline Editor (PHASE 3 Testing)
 * 
 * This is a SEPARATE page from ProjectEditor.jsx for testing OnlyOffice integration.
 * 
 * Purpose:
 * - Clean testing ground for OnlyOffice inline editing
 * - Doesn't touch existing ProjectEditor implementation
 * - Shows generated DOCX in OnlyOffice for direct editing
 * 
 * Flow:
 * 1. Load project data
 * 2. Generate DOCX from resume_json (using existing service)
 * 3. Display in OnlyOffice editor
 * 4. Allow inline editing
 * 5. Auto-save changes back to backend
 */

import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  Box,
  Typography,
  CircularProgress,
  Alert,
  Button,
} from '@mui/material';
import ArrowBackIcon from '@mui/icons-material/ArrowBack';
import toast from 'react-hot-toast';
import OnlyOfficeEditor from '../components/project-editor/OnlyOfficeEditor';
import TailorSidebar from '../components/project-editor/TailorSidebar';
import ChatPanel from '../components/project-editor/ChatPanel'; // PHASE 4
import projectService from '../services/projectService';

const ProjectTailor = () => {
  const { projectId } = useParams();
  const navigate = useNavigate();

  const [project, setProject] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [documentChanged, setDocumentChanged] = useState(false);
  const [documentType, setDocumentType] = useState('resume'); // 'resume' | 'cover_letter' | 'email'
  const [editorKey, setEditorKey] = useState(0); // Force OnlyOffice reload

  // PHASE 4: Chat state
  const [isChatOpen, setIsChatOpen] = useState(false);

  // Load project data
  useEffect(() => {
    loadProject();
  }, [projectId]);

  const loadProject = async () => {
    try {
      setLoading(true);
      setError(null);
      
      const projectData = await projectService.getProject(projectId);
      setProject(projectData);
      
    } catch (err) {
      console.error('[ProjectTailor] Failed to load project:', err);
      setError(err.response?.data?.detail || 'Failed to load project');
      toast.error('Failed to load project');
    } finally {
      setLoading(false);
    }
  };

  const handleBack = () => {
    if (documentChanged) {
      const confirmed = window.confirm(
        'You have unsaved changes. Are you sure you want to go back?'
      );
      if (!confirmed) return;
    }
    navigate('/dashboard');
  };

  const handleDocumentTypeChange = (newType) => {
    console.log('[ProjectTailor] Switching document type:', documentType, '->', newType);

    if (documentChanged) {
      const confirmed = window.confirm(
        'You have unsaved changes. Switching documents will reload. Continue?'
      );
      if (!confirmed) return;
    }

    setDocumentType(newType);
    setDocumentChanged(false);
  };

  const handleDocumentChange = (event) => {
    console.log('[ProjectTailor] Document changed:', event);
    setDocumentChanged(true);
  };

  // PHASE 4: Chat handlers
  const handleOpenChat = () => {
    console.log('[ProjectTailor] Opening chat panel');
    setIsChatOpen(true);
  };

  const handleCloseChat = () => {
    console.log('[ProjectTailor] Closing chat panel');
    setIsChatOpen(false);
  };

  const handleStartTailoring = async (tailoredJson) => {
    try {
      console.log('[ProjectTailor] Starting tailoring, updating project state');

      // Update project state with enhanced JSON
      setProject(prev => ({
        ...prev,
        resume_json: tailoredJson
      }));

      // Force OnlyOffice to reload with new editorKey
      setEditorKey(prev => {
        console.log('[ProjectTailor] Incrementing editorKey from', prev, 'to', prev + 1);
        return prev + 1;
      });

    


    } catch (error) {
      console.error('Failed to update:', error);
      // Log error but no toast
    }
  };

  if (loading) {
    return (
      <Box sx={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        height: '100vh',
        gap: 2
      }}>
        <CircularProgress size={60} />
        <Typography variant="h6">Loading project...</Typography>
      </Box>
    );
  }

  if (error) {
    return (
      <Box sx={{ p: 4 }}>
        <Alert severity="error" sx={{ mb: 2 }}>
          {error}
        </Alert>
        <Button
          variant="contained"
          startIcon={<ArrowBackIcon />}
          onClick={() => navigate('/dashboard')}
        >
          Back to Dashboard
        </Button>
      </Box>
    );
  }

  if (!project) {
    return (
      <Box sx={{ p: 4 }}>
        <Alert severity="warning">Project not found</Alert>
        <Button
          variant="contained"
          startIcon={<ArrowBackIcon />}
          onClick={() => navigate('/dashboard')}
          sx={{ mt: 2 }}
        >
          Back to Dashboard
        </Button>
      </Box>
    );
  }

  return (
    <Box sx={{
      display: 'flex',
      height: '100vh',
      width: '100vw',
      bgcolor: '#f5f5f5',
      overflow: 'hidden',  // CRITICAL: Prevent page-level scrolling
      position: 'fixed',
      top: 0,
      left: 0
    }}>
      {/* Left Sidebar - TailorSidebar Component */}
      {/* Hide when chat is open */}
      {!isChatOpen && (
        <TailorSidebar
          project={project}
          documentType={documentType}
          onDocumentTypeChange={handleDocumentTypeChange}
          onNavigateBack={handleBack}
          isAutoSaving={documentChanged}
          onOpenChat={handleOpenChat} // PHASE 4
        />
      )}

      {/* Middle - OnlyOffice Editor */}
      {/* Adjust width based on chat state */}
      <Box
        sx={{
          width: '70%' ,
          height: '100vh',
          display: 'flex',
          flexDirection: 'column',
          overflow: 'hidden',
          position: 'relative',
          transition: 'width 0.3s ease-in-out'
        }}
      >
        <OnlyOfficeEditor
          key={`${editorKey}-${documentType}`}  // Force remount when key or documentType changes
          projectId={projectId}
          documentType={documentType}
          onDocumentChange={handleDocumentChange}
        />
      </Box>

      {/* PHASE 4: Right Side - ChatPanel (slides in) */}

      <ChatPanel
        projectId={projectId}
        resumeJson={project?.resume_json}
        isOpen={isChatOpen}
        onClose={handleCloseChat}
        onStartTailoring={handleStartTailoring}
      />
      </Box>

  );
};

export default ProjectTailor;
