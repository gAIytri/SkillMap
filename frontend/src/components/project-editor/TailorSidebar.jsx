/**
 * TailorSidebar - OnlyOffice Document Switcher
 *
 * Simplified sidebar for ProjectTailor page
 * Allows switching between Resume, Cover Letter, and Email documents
 */

import { Box, Button, Typography, IconButton, Chip } from '@mui/material';
import ArrowBackIcon from '@mui/icons-material/ArrowBack';
import DescriptionIcon from '@mui/icons-material/Description';
import EmailIcon from '@mui/icons-material/Email';
import SendIcon from '@mui/icons-material/Send';
import SaveIcon from '@mui/icons-material/Save';
import AutoAwesomeIcon from '@mui/icons-material/AutoAwesome';
import { colorPalette } from '../../styles/theme';

const TailorSidebar = ({
  project,
  documentType,
  onDocumentTypeChange,
  onNavigateBack,
  isAutoSaving,
  onOpenChat, // PHASE 4: Chat trigger
}) => {
  return (
    <Box
      sx={{
        width: '30%',
      
         bgcolor: 'background.paper',
        boxShadow: '-4px 0 12px rgba(0,0,0,0.5)',
        display: 'flex',
        flexDirection: 'column',
        transition: 'transform 0.3s ease-in-out',
        zIndex: 1200,
        px:1
      }}
    >
      {/* Header with Back Button */}
      <Box sx={{ py: 1,gap:1,flexDirection:'column' }}>
        <IconButton onClick={onNavigateBack}>
          <ArrowBackIcon />
        </IconButton>
        <Chip
          label={project?.project_name}
          color="primary"
          size="small"
        />
      </Box>

      {/* Document Tabs */}
      <Box >
        <Typography
          variant="caption"
          sx={{
            px: 1,
            pb: 0.5,
            color: '#072d1f',
            fontWeight: 600,
            display: 'block',
            fontSize: '0.85rem',
          }}
        >
          DOCUMENTS
        </Typography>

        {/* Resume Button */}
      <Button
          fullWidth
          onClick={() => onDocumentTypeChange('resume')}
          sx={{
            position: 'relative',
            color: documentType === 'resume' ? '#fff' : colorPalette.primary.darkGreen,
            bgcolor: documentType === 'resume' ? colorPalette.primary.darkGreen : 'transparent',
            textTransform: 'none',
            fontFamily: 'Poppins, sans-serif',
            fontSize: '0.7rem',
            px: 1.5,
            py: 1,
            mb: 0.5,
            justifyContent: 'center',
            '&:hover': {
              bgcolor:
                documentType === 'resume'
                  ? colorPalette.primary.darkGreen
                  : 'rgba(76, 175, 80, 0.1)',
            },
          }}
        >
          {/* FIXED ICON */}
          <DescriptionIcon
            style={{
              position: 'absolute',
              left: 10,         // keeps icon on left
              fontSize: '1rem',
            }}
      />

      {/* CENTERED TEXT */}
      <span style={{ width: '100%', textAlign: 'center' }}>Resume</span>
    </Button>

        {/* Cover Letter Button */}
          <Button
                          fullWidth
                          onClick={() => onDocumentTypeChange('cover_letter')}
                          sx={{
                            position: 'relative',
                            color: documentType === 'cover_letter' ? '#fff' : colorPalette.primary.darkGreen,
                            bgcolor: documentType === 'cover_letter' ? colorPalette.primary.darkGreen : 'transparent',
                            textTransform: 'none',
                            fontFamily: 'Poppins, sans-serif',
                            fontSize: '0.7rem',
                            px: 1.5,
                            py: 1,
                            mb: 0.5,
                            justifyContent: 'center',
                            '&:hover': {
                              bgcolor:
                                documentType === 'cover_letter'
                                  ? colorPalette.primary.darkGreen
                                  : 'rgba(76, 175, 80, 0.1)',
                            },
                          }}
                        >
                          <EmailIcon
                            style={{
                              position: 'absolute',
                              left: 10,
                              fontSize: '1rem',
                            }}
                          />

                          <span style={{ width: '100%', textAlign: 'center' }}>Cover Letter</span>
            </Button>

        {/* Email Button */}
              <Button
                      fullWidth
                      onClick={() => onDocumentTypeChange('email')}
                      sx={{
                        position: 'relative',
                        color: documentType === 'email' ? '#fff' : colorPalette.primary.darkGreen,
                        bgcolor: documentType === 'email' ? colorPalette.primary.darkGreen : 'transparent',
                        textTransform: 'none',
                        fontFamily: 'Poppins, sans-serif',
                        fontSize: '0.7rem',
                        px: 1.5,
                        py: 1,
                        justifyContent: 'center',
                        '&:hover': {
                          bgcolor:
                            documentType === 'email'
                              ? colorPalette.primary.darkGreen
                              : 'rgba(76, 175, 80, 0.1)',
                        },
                      }}
                    >
                      <SendIcon
                        style={{
                          position: 'absolute',
                          left: 10,
                          fontSize: '1rem',
                        }}
                      />

                      <span style={{ width: '100%', textAlign: 'center' }}>Email</span>
              </Button>
      </Box>

      {/* PHASE 4: AI Tailor Button */}
      <Box sx={{py:1}}>


        <Button
          fullWidth
          onClick={onOpenChat}

          variant="contained"

          sx={{
            justifyContent: 'center',
            bgcolor: '#072d1f',
            color: '#fff',
            textTransform: 'none',
            fontFamily: 'Poppins, sans-serif',
            fontSize: '0.7rem',
            fontWeight: 600,
            px: 1.5,
            py: 1.5,
            '&:hover': {
              bgcolor: '#1565c0',
            },
   
            height:'100px'
          }}
        >
          Tailor Resume
        </Button>
      </Box>

      {/* Auto-save Status */}
      {isAutoSaving && (
        <Box sx={{ p: 3, borderBottom: '1px solid #e0e0e0', bgcolor: '#e8f5e9' }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
            <SaveIcon color="success" fontSize="small" />
            <Typography variant="body2" color="success.main" fontWeight={600}>
              Auto-saving...
            </Typography>
          </Box>
          <Typography variant="caption" color="text.secondary" sx={{ mt: 0.5, display: 'block' }}>
            Your edits are being saved automatically
          </Typography>
        </Box>
      )}

      {/* Spacer to push content if needed */}
      <Box sx={{ flex: 1 }} />
    </Box>
  );
};

export default TailorSidebar;
