/**
 * Conversational Chat Panel - Clean Workflow
 *
 * Clean, minimal chat interface for resume tailoring.
 * 4 intents: INVALID, JOB_DESCRIPTION, RESUME_MODIFICATION, GENERAL_INQUIRY
 */

import React, { useState, useRef, useEffect } from 'react';
import {
  Box,
  TextField,
  IconButton,
  Typography,
  Button,
  CircularProgress,
  Checkbox,
  FormControlLabel
} from '@mui/material';
import CloseIcon from '@mui/icons-material/Close';
import SendIcon from '@mui/icons-material/Send';
import AutoAwesomeIcon from '@mui/icons-material/AutoAwesome';
import toast from 'react-hot-toast';
import chatService from '../../services/chatService';
import { useAuth } from '../../context/AuthContext';
const ChatPanel = ({ projectId, resumeJson, isOpen, onClose, onStartTailoring }) => {
  const [messages, setMessages] = useState([
    {
      role: 'bot',
      type: 'text',
      content: "Hi! Paste a job description and I'll analyze your resume match and suggest improvements."
    }
  ]);
  const [input, setInput] = useState('');
  const [isProcessing, setIsProcessing] = useState(false);
  const [currentProposal, setCurrentProposal] = useState(null);
  const [currentAnalysis, setCurrentAnalysis] = useState(null); // NEW: Store analysis result
  const [showActionButtons, setShowActionButtons] = useState(false);
  const [selectedDocuments, setSelectedDocuments] = useState({
    resume: true,        // checked by default
    coverLetter: false,
    recruiterEmail: false
  });
  const messagesEndRef = useRef(null);
  const [historyLoaded, setHistoryLoaded] = useState(false);

  // Load chat history when panel opens
  useEffect(() => {
    const loadChatHistory = async () => {
      if (isOpen && !historyLoaded) {
        try {
          console.log('[ChatPanel] Loading chat history for project:', projectId);
          const history = await chatService.getChatHistory(projectId);

          if (history && history.length > 0) {
            const formattedHistory = history.map(msg => ({
              role: msg.role,
              type: 'text',
              content: msg.content
            }));
            setMessages(formattedHistory);
            console.log('[ChatPanel] Loaded', history.length, 'messages from history');
          }

          setHistoryLoaded(true);
        } catch (error) {
          console.error('[ChatPanel] Failed to load chat history:', error);
        }
      }
    };

    loadChatHistory();
  }, [isOpen, projectId, historyLoaded]);

  // Auto-scroll to bottom when messages change
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSendMessage = async () => {
    if (!input.trim() || isProcessing) return;

    const userMessage = {
      role: 'user',
      type: 'text',
      content: input
    };

    setMessages((prev) => [...prev, userMessage]);
    const messageText = input;
    setInput('');
    setIsProcessing(true);
    setShowActionButtons(false); // Hide buttons when sending new message

    try {
      // Check if this is a JD (simple heuristic: > 100 characters)
      const isLikelyJD = messageText.length > 100;

      if (isLikelyJD) {
        console.log('[ChatPanel] Detected JD, using STREAMING analysis flow');

        // Add empty bot message for streaming content
        const botMessageIndex = messages.length + 1;
        setMessages((prev) => [...prev, {
          role: 'bot',
          type: 'text',
          content: '',
          isStreaming: true
        }]);

        let streamedContent = '';
        let proposalData = null;

        // Use STREAMING endpoint for analysis
        chatService.streamMessage(
          projectId,
          messageText,
          { has_proposal: false },
          // onChunk
          (chunk) => {
            // Check for proposal event
            if (chunk.includes('__EVENT__')) {
              try {
                const eventMatch = chunk.match(/__EVENT__(.*?)__END__/s);
                if (eventMatch) {
                  const event = JSON.parse(eventMatch[1]);
                  console.log('[ChatPanel] Received event:', event.type);

                  if (event.type === 'proposal_generated') {
                    proposalData = {
                      job_description: event.job_description,
                      visual_proposal: event.visual_proposal,
                      structured_analysis: event.structured_analysis  // ✅ NEW: Cache structured analysis!
                    };
                    console.log('[ChatPanel] Cached structured_analysis:', event.structured_analysis?.proposed_changes);
                  }

                  // Remove event from visible content
                  streamedContent += chunk.replace(/__EVENT__.*?__END__/s, '');
                } else {
                  streamedContent += chunk;
                }
              } catch (e) {
                console.error('[ChatPanel] Failed to parse event:', e);
                streamedContent += chunk.replace(/__EVENT__.*?__END__/s, '');
              }
            } else {
              streamedContent += chunk;
            }

            // Update streaming message
            setMessages((prev) => {
              const updated = [...prev];
              updated[botMessageIndex] = {
                ...updated[botMessageIndex],
                content: streamedContent,
                isStreaming: true
              };
              return updated;
            });
          },
          // onDone
          async () => {
            console.log('[ChatPanel] Analysis stream completed');

            // Mark streaming as complete
            setMessages((prev) => {
              const updated = [...prev];
              updated[botMessageIndex] = {
                ...updated[botMessageIndex],
                isStreaming: false
              };
              return updated;
            });

            // If we have a proposal, show buttons (analysis will happen when user clicks Proceed)
            if (proposalData) {
              console.log('[ChatPanel] Proposal received, showing action buttons');

              // Store the proposal WITH structured analysis for later use
              setCurrentProposal({
                job_description: messageText,
                visual_proposal: proposalData.visual_proposal,
                structured_analysis: proposalData.structured_analysis  // ✅ Cache for Proceed click!
              });
              console.log('[ChatPanel] Stored structured_analysis with',
                Object.keys(proposalData.structured_analysis?.proposed_changes || {}).length, 'sections');

              // Show action buttons
              setShowActionButtons(true);
            }

            setIsProcessing(false);
          },
          // onError
          (error) => {
            console.error('[ChatPanel] Analysis stream error:', error);
            setMessages((prev) => {
              const updated = [...prev];
              updated[botMessageIndex] = {
                role: 'bot',
                type: 'error',
                content: '❌ Something went wrong. Please try again.',
                isStreaming: false
              };
              return updated;
            });
            setIsProcessing(false);
          }
        );

      } else {
        // For short messages, use conversational streaming
        console.log('[ChatPanel] Short message, using conversational flow');

        const botMessageIndex = messages.length + 1;
        setMessages((prev) => [...prev, {
          role: 'bot',
          type: 'text',
          content: '',
          isStreaming: true
        }]);

        let streamedContent = '';
        let proposalData = null; // Track if we get an updated proposal

        chatService.streamMessage(
          projectId,
          messageText,
          {
            has_proposal: !!currentProposal,
            proposal: currentProposal
          },
          // onChunk
          (chunk) => {
            // Check for proposal_updated event
            if (chunk.includes('__EVENT__')) {
              try {
                const eventMatch = chunk.match(/__EVENT__(.*?)__END__/s);
                if (eventMatch) {
                  const event = JSON.parse(eventMatch[1]);
                  console.log('[ChatPanel] Received event:', event.type);

                  if (event.type === 'proposal_updated' || event.type === 'proposal_generated') {
                    proposalData = {
                      visual_proposal: event.visual_proposal,
                      structured_analysis: event.structured_analysis
                    };
                    console.log('[ChatPanel] Cached updated proposal:', event.structured_analysis?.proposed_changes);
                  }

                  // Remove event from visible content
                  streamedContent += chunk.replace(/__EVENT__.*?__END__/s, '');
                } else {
                  streamedContent += chunk;
                }
              } catch (e) {
                console.error('[ChatPanel] Failed to parse event:', e);
                streamedContent += chunk.replace(/__EVENT__.*?__END__/s, '');
              }
            } else {
              streamedContent += chunk;
            }

            setMessages((prev) => {
              const updated = [...prev];
              updated[botMessageIndex] = {
                ...updated[botMessageIndex],
                content: streamedContent,
                isStreaming: true
              };
              return updated;
            });
          },
          // onDone
          () => {
            console.log('[ChatPanel] Conversational stream completed');

            setMessages((prev) => {
              const updated = [...prev];
              updated[botMessageIndex] = {
                ...updated[botMessageIndex],
                isStreaming: false
              };
              return updated;
            });

            // If we received an updated proposal, show buttons again
            if (proposalData && proposalData.structured_analysis) {
              console.log('[ChatPanel] Updated proposal received, showing action buttons');
              setCurrentProposal(proposalData);
              setShowActionButtons(true);
            }

            setIsProcessing(false);
          },
          // onError
          (error) => {
            console.error('[ChatPanel] Stream error:', error);
            setMessages((prev) => {
              const updated = [...prev];
              updated[botMessageIndex] = {
                role: 'bot',
                type: 'error',
                content: '❌ Something went wrong. Please try again.',
                isStreaming: false
              };
              return updated;
            });
            setIsProcessing(false);
          }
        );
      }

    } catch (error) {
      console.error('[ChatPanel] Failed to send message:', error);
      setMessages((prev) => [...prev, {
        role: 'bot',
        type: 'error',
        content: '❌ Something went wrong. Please try again.'
      }]);
      setIsProcessing(false);
    }
  };

  // Helper function to format analysis message
  const formatAnalysisMessage = (analysis) => {
    const { job_summary, resume_score, proposed_changes } = analysis;

    let message = `**Job Summary:**\n${job_summary}\n\n`;
    message += `**Resume Match: ${resume_score}%**\n\n`;
    message += `**Proposed Changes:**\n\n`;

    for (const [section, change] of Object.entries(proposed_changes)) {
      const sectionName = section.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
      message += `**${sectionName}**\n${change}\n\n`;
    }

    return message;
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  const handleProceedWithChanges = async () => {
    if (!currentProposal || !currentProposal.visual_proposal) {
      toast.error('Please paste a job description first.');
      return;
    }

    console.log('[ChatPanel] Starting tailoring - Using CACHED structured analysis');

    setShowActionButtons(false);
    setIsProcessing(true);

    let progressMessageIndex = messages.length;

    try {
      // ✅ NEW: Use CACHED structured analysis from streaming (no duplicate API call!)
      // This saves ~$0.004 and 3-5 seconds per tailoring
      let analysis = currentProposal.structured_analysis;

      if (!analysis || !analysis.proposed_changes) {
        console.error('[ChatPanel] No structured analysis cached! Falling back to API call...');
        // Fallback: Call analyze API if cache missing (shouldn't happen normally)
        const analysisResult = await chatService.analyzeJDAndResume(
          currentProposal.job_description,
          resumeJson
        );
        analysis = analysisResult.analysis;
      }

      console.log('[ChatPanel] Using analysis:', analysis);
      console.log('[ChatPanel] Sections to tailor:', Object.keys(analysis.proposed_changes || {}));

      // Step 2: Show progress UI based on proposed changes
      const proposedChanges = analysis.proposed_changes || {};
      const sectionsToTailor = Object.keys(proposedChanges);

      console.log('[ChatPanel] Sections to tailor:', sectionsToTailor);

      progressMessageIndex = messages.length;

      // Show all sections as in_progress immediately (no artificial delays!)
      const initialProgress = sectionsToTailor.map(section => ({
        section,
        status: 'in_progress',
        displayName: section.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())
      }));

      setMessages((prev) => [...prev, {
        role: 'bot',
        type: 'tailoring_progress',
        content: 'Tailoring your resume...',
        sections: initialProgress
      }]);

      // Step 3: Execute authenticated parallel tailoring (saves to DB) - Start immediately!
      console.log('[ChatPanel] Step 2: Executing authenticated parallel tailoring');
      console.log('[ChatPanel] Selected documents:', selectedDocuments);
      const result = await chatService.executeParallelTailoring(
        projectId,
        currentProposal.job_description,
        analysis,
        selectedDocuments  // Send selected documents to backend
      );

      console.log('[ChatPanel] Tailoring complete:', result);

      // Mark all sections as completed with before/after data
      setMessages((prev) => {
        const updated = [...prev];
        if (updated[progressMessageIndex]) {
          const sectionsCopy = updated[progressMessageIndex].sections.map(section => {
            const sectionName = section.section;
            const before = resumeJson[sectionName];
            const after = result.tailored_resume[sectionName];

            return {
              ...section,
              status: 'completed',
              before: before,
              after: after
            };
          });
          updated[progressMessageIndex] = {
            ...updated[progressMessageIndex],
            content: 'Tailoring complete!',
            sections: sectionsCopy
          };
        }
        return updated;
      });

      // Update OnlyOffice with new resume
      if (onStartTailoring && result.tailored_resume) {
        console.log('[ChatPanel] Updating OnlyOffice with tailored resume');
        onStartTailoring(result.tailored_resume);
      }

      // Build success message based on what was generated
      const generatedDocs = [];
      if (result.tailored_resume) generatedDocs.push('Resume');
      if (result.cover_letter) generatedDocs.push('Cover Letter');
      if (result.recruiter_email) generatedDocs.push('Recruiter Email');

      const docsGenerated = generatedDocs.join(', ');

      let successContent = `✅ ${docsGenerated} generated successfully!\n\n`;
      successContent += `Performance:\n`;
      successContent += `• Sections updated: ${result.sections_updated?.length || sectionsToTailor.length}\n`;
      successContent += `• Time taken: ${result.duration_seconds || '~10'}s\n\n`;

      if (result.cover_letter) {
        successContent += `📄 Cover Letter is ready!\n`;
      }
      if (result.recruiter_email) {
        successContent += `📧 Recruiter Email is ready!\n`;
        successContent += `   Subject: ${result.recruiter_email.subject}\n\n`;
      }

      successContent += `You can now:\n`;
      successContent += `• Review the changes in your document\n`;
      successContent += `• Paste another job description\n`;
      successContent += `• Ask me questions about the tailoring`;

      // Show success message
      setMessages((prev) => [...prev, {
        role: 'bot',
        type: 'text',
        content: successContent
      }]);

      setIsProcessing(false);

      // Reset state for next tailoring
      setCurrentProposal(null);
      setCurrentAnalysis(null);

    } catch (error) {
      console.error('[ChatPanel] Tailoring failed:', error);

      // Mark as failed
      setMessages((prev) => {
        const updated = [...prev];
        if (updated[progressMessageIndex]) {
          updated[progressMessageIndex] = {
            ...updated[progressMessageIndex],
            content: '❌ Tailoring failed',
            type: 'error'
          };
        }
        return updated;
      });

      // User-friendly error message
      setMessages((prev) => [...prev, {
        role: 'bot',
        type: 'error',
        content: '❌ Tailoring failed. Please try again.'
      }]);

      setIsProcessing(false);
      setShowActionButtons(true);
    }
  };

  const handleUpdateProposal = () => {
    // Hide buttons and show input again
    setShowActionButtons(false);
    toast.info('Describe the changes you want to the proposed plan');
  };

  const handleTryDifferentJob = () => {
    // Show warning toast/modal
    toast(
      (t) => (
        <Box>
          <Typography variant="body2" sx={{ mb: 1 }}>
            This will clear the current proposal. You can paste a new job description or ask for other changes.
          </Typography>
          <Box sx={{ display: 'flex', gap: 1, justifyContent: 'flex-end' }}>
            <Button
              size="small"
              variant="outlined"
              onClick={() => toast.dismiss(t.id)}
            >
              Cancel
            </Button>
            <Button
              size="small"
              variant="contained"
              color="warning"
              onClick={() => {
                setCurrentProposal(null);
                setShowActionButtons(false);
                toast.dismiss(t.id);
                toast.success('Ready for something new!');
              }}
            >
              Clear & Continue
            </Button>
          </Box>
        </Box>
      ),
      {
        duration: 5000,
        position: 'top-center',
        style: {
          minWidth: '300px'
        }
      }
    );
  };

  return (
    <Box
      sx={{
        position: 'fixed',
        right: 0,
        top: 0,
        height: '100vh',
        width: '30%',
        minWidth: '400px',
        maxWidth: '600px',
        bgcolor: 'background.paper',
        boxShadow: '-4px 0 12px rgba(0,0,0,0.5)',
        display: 'flex',
        flexDirection: 'column',
        transform: isOpen ? 'translateX(0)' : 'translateX(100%)',
        transition: 'transform 0.3s ease-in-out',
        zIndex: 1200,
        borderLeft: '1px solid #072d1f'
      }}
    >
      {/* Header */}
      <Box
        sx={{
         padding:0.5,
         px:1,
     
          color: 'white',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          height:'33px',
      
        }}
      >
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
       
          <Typography variant="subtitle2" color='#072d1f'>SkillMap Tailoring Assistant</Typography>
        </Box>
        <IconButton onClick={onClose} >
          <CloseIcon  />
        </IconButton>
      </Box>

      {/* Messages */}
      <Box
        sx={{
          flex: 1,
          overflowY: 'auto',
          p: 2,
          display: 'flex',
          flexDirection: 'column',
        }}
      >
        {messages.map((message, index) => (
          <MessageBubble key={index} message={message} />
        ))}
        <div ref={messagesEndRef} />
      </Box>

      {/* Action Buttons (shown after proposal) */}
      {showActionButtons && (
        <Box
          sx={{
            p: 1.5,
            borderTop: '1px solid #e0e0e0',
            bgcolor: '#f4f4f4',
            display: 'flex',
            flexDirection: 'column',
            gap: 0.75
          }}
        >
          {/* Document Selection Checkboxes */}
          <Box
            sx={{
              display: 'flex',
              alignItems: 'center',
              gap: 1,
              mb: 0.5,
              flexWrap: 'wrap'
            }}
          >
            <FormControlLabel
              control={
                <Checkbox
                  checked={selectedDocuments.resume}
                  onChange={(e) => setSelectedDocuments(prev => ({ ...prev, resume: e.target.checked }))}
                  size="small"
                  sx={{
                    color: '#072d1f',
                    '&.Mui-checked': { color: '#072d1f' },
                    py: 0
                  }}
                />
              }
              label="Resume"
              sx={{
                m: 0,
                '& .MuiFormControlLabel-label': {
                  fontSize: '0.8rem',
                  fontWeight: 500
                }
              }}
            />
            <FormControlLabel
              control={
                <Checkbox
                  checked={selectedDocuments.coverLetter}
                  onChange={(e) => setSelectedDocuments(prev => ({ ...prev, coverLetter: e.target.checked }))}
                  size="small"
                  sx={{
                    color: '#072d1f',
                    '&.Mui-checked': { color: '#072d1f' },
                    py: 0
                  }}
                />
              }
              label="Cover Letter"
              sx={{
                m: 0,
                '& .MuiFormControlLabel-label': {
                  fontSize: '0.8rem',
                  fontWeight: 500
                }
              }}
            />
            <FormControlLabel
              control={
                <Checkbox
                  checked={selectedDocuments.recruiterEmail}
                  onChange={(e) => setSelectedDocuments(prev => ({ ...prev, recruiterEmail: e.target.checked }))}
                  size="small"
                  sx={{
                    color: '#072d1f',
                    '&.Mui-checked': { color: '#072d1f' },
                    py: 0
                  }}
                />
              }
              label="Recruiter Email"
              sx={{
                m: 0,
                '& .MuiFormControlLabel-label': {
                  fontSize: '0.8rem',
                  fontWeight: 500
                }
              }}
            />
          </Box>

          {/* Button 1: Proceed with proposed changes */}
          <Button
            variant="contained"
            fullWidth
            size="small"
            onClick={handleProceedWithChanges}
            sx={{
              bgcolor: '#072d1f',
              color: 'white',
              textTransform: 'none',
              fontSize: '0.875rem',
              fontWeight: 600,
              py: 0.75,
              
            }}
          >
             Proceed with proposed changes - start tailoring
          </Button>

          {/* Button 2: Update Proposed changes */}
          <Button
            variant="contained"
            fullWidth
            size="small"
            onClick={handleUpdateProposal}
            sx={{
              textTransform: 'none',
              fontSize: '0.875rem',
              bgcolor: '#072d1f',
              color: 'white',
              py: 0.75,
      
            }}
          >
             Update Proposed changes
          </Button>

          {/* Button 3: Try Something Else */}
          <Button
            variant="contained"
            fullWidth
            size="small"
            onClick={handleTryDifferentJob}
            sx={{
              textTransform: 'none',
              fontSize: '0.875rem',
              bgcolor: '#072d1f',
              color: 'white',
              py: 0.75,
     
            }}
          >
             Try Something Else
          </Button>
        </Box>
      )}

      {/* Input Area (hidden when buttons are shown) */}
      {!showActionButtons && (
        <Box
          sx={{
            p: 1,
            
 
          }}
        >
          <Box sx={{ display: 'flex', gap: 1, alignItems:'center'}}>
            <TextField
              fullWidth
              multiline
              maxRows={4}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Paste job description or ask a question..."
              disabled={isProcessing}
              borderColor='primary.dark'
              size="small"
             

            />
            <IconButton
              onClick={handleSendMessage}
              disabled={!input.trim() || isProcessing}
              color="primary"
              sx={{
                height:'40px',
                width:'40px',
                color: 'white',
                 bgcolor: 'primary.dark' ,
             
              }}
            >
              {isProcessing ? <CircularProgress size={10} color="inherit" /> : <SendIcon size={10} />}
            </IconButton>
          </Box>
        </Box>
      )}
    </Box>
  );
};

// Section Progress Item Component (with expandable before/after)
const SectionProgressItem = ({ section }) => {
  const [isExpanded, setIsExpanded] = React.useState(false);

  // Smart formatter based on section type
  const formatSectionValue = (value, sectionName) => {
    // String sections (summary) - show as-is
    if (typeof value === 'string') {
      return (
        <Box sx={{ whiteSpace: 'pre-wrap', fontSize: '0.9rem', lineHeight: 1.6 }}>
          {value}
        </Box>
      );
    }

    // Array sections - check if it's skills or experience/projects
    if (Array.isArray(value)) {
      // Skills array format: [{category: "...", skills: [...]}]
      if (value.length > 0 && value[0].category && value[0].skills) {
        return (
          <Box>
            {value.map((item, idx) => (
              <Box key={idx} sx={{ mb: 1.5 }}>
                <Typography sx={{ fontWeight: 600, fontSize: '0.9rem', color: '#1976d2', mb: 0.5 }}>
                  {item.category}:
                </Typography>
                <Typography sx={{ fontSize: '0.85rem', color: '#444', pl: 2 }}>
                  {Array.isArray(item.skills) ? item.skills.join(', ') : item.skills}
                </Typography>
              </Box>
            ))}
          </Box>
        );
      }

      // Experience/Projects array format: [{company/name, title, bullets}]
      return (
        <Box>
          {value.map((item, idx) => (
            <Box key={idx} sx={{ mb: 2, pb: 2, borderBottom: idx < value.length - 1 ? '1px solid #e0e0e0' : 'none' }}>
              {/* Job/Project header */}
              <Typography sx={{ fontWeight: 600, fontSize: '0.95rem', mb: 1, color: '#1976d2' }}>
                {item.company || item.name} {item.title && `- ${item.title}`}
              </Typography>

              {/* Bullets */}
              {item.bullets && item.bullets.map((bullet, bidx) => (
                <Box key={bidx} sx={{ display: 'flex', gap: 1, mb: 0.5 }}>
                  <Typography sx={{ color: '#666', fontSize: '0.85rem' }}>•</Typography>
                  <Typography sx={{ fontSize: '0.85rem', lineHeight: 1.5, color: '#444' }}>
                    {bullet}
                  </Typography>
                </Box>
              ))}
            </Box>
          ))}
        </Box>
      );
    }

    // Object sections (skills dict format) - show category-by-category
    if (typeof value === 'object' && value !== null) {
      const entries = Object.entries(value);

      return (
        <Box>
          {entries.map(([category, skills], idx) => (
            <Box key={idx} sx={{ mb: 1.5 }}>
              <Typography sx={{ fontWeight: 600, fontSize: '0.9rem', color: '#1976d2', mb: 0.5 }}>
                {category}:
              </Typography>
              <Typography sx={{ fontSize: '0.85rem', color: '#444', pl: 2 }}>
                {Array.isArray(skills) ? skills.join(', ') : skills}
              </Typography>
            </Box>
          ))}
        </Box>
      );
    }

    // Fallback
    return <Box sx={{ fontSize: '0.85rem' }}>{String(value)}</Box>;
  };

  return (
    <Box
      sx={{
        mb: 1,
        p: 1.5,
        bgcolor: "#98c7ac",
        borderRadius: 1,
   
        transition: 'all 0.3s ease'
      }}
    >
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
        {/* Status icon */}
        {section.status === 'pending' && (
          <Box sx={{ width: 20, height: 20, borderRadius: '50%', bgcolor: '#bdbdbd' }} />
        )}
        {section.status === 'in_progress' && (
          <CircularProgress size={20} sx={{ color: '#072d1f' }} />
        )}
        {section.status === 'completed' && (
          <Box sx={{ color: '#072d1f', fontSize: '20px' }}>✓</Box>
        )}

        {/* Section name */}
        <Typography
          variant="body2"
          sx={{
            flex: 1,
            fontWeight: section.status === 'in_progress' ? 600 : 400,
            color: '#072d1f'
          }}
        >
          {section.status === 'in_progress' && 'Tailoring '}
          {section.status === 'completed' && 'Rewrote '}
          {section.displayName.toLowerCase()}
        </Typography>

        {/* Expand/collapse button for completed sections */}
        {section.status === 'completed' && section.before && section.after && (
          <IconButton
            size="small"
            onClick={() => setIsExpanded(!isExpanded)}
            sx={{ color: '#072d1f' }}
          >
            {isExpanded ? '▲' : '▼'}
          </IconButton>
        )}
      </Box>

      {/* Expandable before/after content */}
      {isExpanded && section.before && section.after && (
        <Box sx={{ mt: 2, pl: 2 }}>
          {/* Before */}
          <Typography
            variant="caption"
            sx={{
              display: 'block',
              color: '#666',
              fontWeight: 600,
              mb: 1,
              textTransform: 'uppercase',
              fontSize: '0.7rem',
              letterSpacing: '0.5px'
            }}
          >
            Before:
          </Typography>
          <Box
            sx={{
              p: 2,
              bgcolor: '#f9f9f9',
              borderRadius: 1,
              mb: 2,
              border: '1px solid #e0e0e0'
            }}
          >
            {formatSectionValue(section.before, section.section)}
          </Box>

          {/* Arrow */}
          <Box sx={{ textAlign: 'center', my: 1.5 }}>
            <Typography sx={{ color: '#29B770', fontSize: '1.5rem', fontWeight: 'bold' }}>↓</Typography>
          </Box>

          {/* After */}
          <Typography
            variant="caption"
            sx={{
              display: 'block',
              color: '#2e7d32',
              fontWeight: 600,
              mb: 1,
              textTransform: 'uppercase',
              fontSize: '0.7rem',
              letterSpacing: '0.5px'
            }}
          >
            After:
          </Typography>
          <Box
            sx={{
              p: 2,
              bgcolor: '#f1f8f4',
              borderRadius: 1,
              border: '2px solid #29B770'
            }}
          >
            {formatSectionValue(section.after, section.section)}
          </Box>
        </Box>
      )}
    </Box>
  );
};

// Message Component
const MessageBubble = ({ message }) => {
  const isUser = message.role === 'user';
  const isError = message.type === 'error';
  const isStreaming = message.isStreaming;
  const isTailoringProgress = message.type === 'tailoring_progress';
  const [isExpanded, setIsExpanded] = React.useState(false);

  // Check if message contains proposal markers
  const hasProposalMarkers = !isUser && message.content.includes('__PROPOSAL_START__');

  // Split content into conversation and proposal parts
  let conversationPart = '';
  let proposalPart = '';

  if (hasProposalMarkers) {
    const parts = message.content.split('__PROPOSAL_START__');
    conversationPart = parts[0] || '';
    const proposalWithEnd = parts[1] || '';
    proposalPart = proposalWithEnd.split('__PROPOSAL_END__')[0] || '';
  }

  // Determine if message is long (needs collapse)
  const isLongMessage = message.content.length > 200;
  const previewText = isLongMessage && !isExpanded && isUser
    ? message.content.substring(0, 150) + '...'
    : message.content;

  return (
    <Box
      sx={{
        pb: 1.5,
        mb: 1.5,
        borderBottom: '1px solid #f0f0f0'
      }}
    >
      {/* Role label */}
      <Typography
        variant="caption"
        sx={{
          fontWeight: 600,
          color: '#2e7d32',
          textTransform: 'uppercase',
          fontSize: '0.7rem',
          letterSpacing: '0.5px',
          display: 'block',
          mb: 0.5
        }}
      >
        {isUser ? "You" : 'SkillMap AI'}
      </Typography>

      {/* User messages */}
      {isUser ? (
        <Box
          sx={{
            p: 1,
            px:1.5,
            bgcolor: '#072d1f',
            borderRadius: 2,
            border: '1px solid #e0e0e0',
           
          }}
        >
          <Typography
            variant="body2"
            sx={{
              whiteSpace: 'pre-wrap',
              lineHeight: 1.6,
              color: '#f4f4f4',
              fontSize: '0.9rem'
            }}
          >
            {previewText}
          </Typography>

          {/* Expand/Collapse button */}
          {isLongMessage && (
            <Button
              size="small"
              onClick={() => setIsExpanded(!isExpanded)}
              sx={{
                height:'10px',
                textTransform: 'none',
                fontSize: '0.75rem',
                color: '#ffffff'
              }}
            >
              {isExpanded ? 'Show less' : 'Show more'}
            </Button>
          )}
        </Box>
      ) : isTailoringProgress ? (
        /* Tailoring Progress Message */
        <Box>
          <Typography variant="body1" sx={{ mb: 1, fontWeight: 600 }}>
            {message.content}
          </Typography>

          {/* Section progress list */}
          {message.sections && message.sections.map((section, idx) => (
            <SectionProgressItem key={idx} section={section} />
          ))}
        </Box>
      ) : (
        /* AI messages */
        hasProposalMarkers ? (
          /* Message with conversation + proposal */
          <>
            {/* Conversation part - normal text */}
            {conversationPart && (
              <Typography
                variant="body1"
                sx={{
                  whiteSpace: 'pre-wrap',
                  lineHeight: 1.7,
                  color: 'text.primary',
                  fontSize: '0.95rem',
                 
                  '& strong': {
                    fontWeight: 700,
                    color: '#1a1a1a'
                  }
                }}
              >
                {conversationPart.split('\n').map((line, i) => {
                  const parts = line.split(/(\*\*.*?\*\*)/g);
                  return (
                    <span key={i}>
                      {parts.map((part, j) => {
                        if (part.startsWith('**') && part.endsWith('**')) {
                          return <strong key={j}>{part.slice(2, -2)}</strong>;
                        }
                        return <span key={j}>{part}</span>;
                      })}
                      {i < conversationPart.split('\n').length - 1 && <br />}
                    </span>
                  );
                })}
              </Typography>
            )}

            {/* Proposal part - blue bubble */}
            {proposalPart && (
              <Box
                sx={{
                  px: 1,
                  bgcolor: '#98C7AC',
                  borderRadius: 2,
         
            
                }}
              >
                <Typography
                  variant="body1"
                  sx={{
                    whiteSpace: 'pre-wrap',
                    lineHeight: 1.5,
                    color: 'text.primary',
                    fontSize: '0.9rem',
                    '& strong': {
                      fontWeight: 700,
                      color: '#072d1f'
                    }
                  }}
                >
                  {proposalPart.split('\n').map((line, i) => {
                    const parts = line.split(/(\*\*.*?\*\*)/g);
                    return (
                      <span key={i}>
                        {parts.map((part, j) => {
                          if (part.startsWith('**') && part.endsWith('**')) {
                            return <strong key={j}>{part.slice(2, -2)}</strong>;
                          }
                          return <span key={j}>{part}</span>;
                        })}
                        {i < proposalPart.split('\n').length - 1 && <br />}
                      </span>
                    );
                  })}
                  {isStreaming && (
                    <span
                      style={{
                        display: 'inline-block',
                        width: '2px',
                        height: '10px',
                        backgroundColor: '#666',
                        marginLeft: '2px',
                        animation: 'blink 1s infinite'
                      }}
                    />
                  )}
                </Typography>
              </Box>
            )}
          </>
        ) : (
          /* Regular AI messages: Flat text */
          <Typography
            variant="body1"
            sx={{
              whiteSpace: 'pre-wrap',
              lineHeight: 1.7,
              color: isError ? '#d32f2f' : 'text.primary',
              fontSize: '0.95rem',
              '& strong': {
                fontWeight: 700,
                color: '#1a1a1a'
              }
            }}
          >
            {message.content.split('\n').map((line, i) => {
              const parts = line.split(/(\*\*.*?\*\*)/g);
              return (
                <span key={i}>
                  {parts.map((part, j) => {
                    if (part.startsWith('**') && part.endsWith('**')) {
                      return <strong key={j}>{part.slice(2, -2)}</strong>;
                    }
                    return <span key={j}>{part}</span>;
                  })}
                  {i < message.content.split('\n').length - 1 && <br />}
                </span>
              );
            })}
            {isStreaming && (
              <span
                style={{
                  display: 'inline-block',
                  width: '2px',
                  height: '10px',
                  backgroundColor: '#666',
                  marginLeft: '2px',
                  animation: 'blink 1s infinite'
                }}
              />
            )}
          </Typography>
        )
      )}

      {/* CSS for blinking cursor */}
      <style>{`
        @keyframes blink {
          0%, 49% { opacity: 1; }
          50%, 100% { opacity: 0; }
        }
      `}</style>
    </Box>
  );
};

export default ChatPanel;
