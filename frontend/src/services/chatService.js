/**
 * PHASE 4: Chat Service
 * API service for conversational chatbot with SSE streaming
 */
import api from './api';

const chatService = {
  /**
   * Stream chat message (SSE)
   * Returns a function to connect to EventSource
   */
  streamMessage: (projectId, message, context = {}, onChunk, onDone, onError) => {
    // Get auth token (stored as 'access_token')
    const token = localStorage.getItem('access_token');

    if (!token) {
      onError('Not authenticated. Please log in again.');
      return () => {};
    }

    // Create request payload
    const payload = {
      message: message,
      context: context
    };

    // Create EventSource with POST data
    // We need to use fetch with ReadableStream since EventSource doesn't support POST
    const streamWithFetch = async () => {
      try {
        const apiUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000';
        console.log('[ChatService] Streaming to:', `${apiUrl}/api/chat/projects/${projectId}/stream`);

        const response = await fetch(`${apiUrl}/api/chat/projects/${projectId}/stream`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${token}`
          },
          body: JSON.stringify(payload)
        });

        if (!response.ok) {
          throw new Error(`HTTP error! status: ${response.status}`);
        }

        const reader = response.body.getReader();
        const decoder = new TextDecoder();

        while (true) {
          const { value, done } = await reader.read();
          if (done) {
            onDone();
            break;
          }

          const chunk = decoder.decode(value);
          const lines = chunk.split('\n');

          for (const line of lines) {
            if (line.startsWith('data: ')) {
              const data = JSON.parse(line.substring(6));

              if (data.type === 'chunk') {
                onChunk(data.content);
              } else if (data.type === 'done') {
                onDone();
              } else if (data.type === 'error') {
                onError(data.message);
              }
            }
          }
        }
      } catch (error) {
        console.error('[ChatService] Stream error:', error);
        onError(error.message);
      }
    };

    streamWithFetch();

    // Return abort function
    return () => {
      // TODO: Implement abort
    };
  },
  /**
   * Analyze job description and get match score
   */
  analyzeJobDescription: async (projectId, jobDescription) => {
    const response = await api.post(`/api/chat/projects/${projectId}/analyze`, {
      job_description: jobDescription
    });
    return response.data;
  },

  /**
   * Propose changes based on analysis
   */
  proposeChanges: async (projectId, jobDescription, analysis) => {
    const response = await api.post(`/api/chat/projects/${projectId}/propose-changes`, {
      job_description: jobDescription,
      analysis: analysis
    });
    return response.data;
  },

  /**
   * Send conversational message
   */
  sendMessage: async (projectId, message, context = {}) => {
    const response = await api.post(`/api/chat/projects/${projectId}/message`, {
      message: message,
      context: context
    });
    return response.data;
  },

  /**
   * Get chat history (if implemented)
   */
  getChatHistory: async (projectId) => {
    const response = await api.get(`/api/chat/projects/${projectId}/history`);
    return response.data;
  },

  /**
   * Stream tailoring process with section-by-section progress
   */
  streamTailoring: (projectId, proposalText, onChunk, onDone, onError) => {
    // Get auth token
    const token = localStorage.getItem('access_token');

    if (!token) {
      onError('Not authenticated. Please log in again.');
      return () => {};
    }

    // Stream with fetch
    const streamWithFetch = async () => {
      try {
        const apiUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000';
        console.log('[ChatService] Starting tailoring stream for project:', projectId);

        const response = await fetch(`${apiUrl}/api/chat/projects/${projectId}/tailor-streaming`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${token}`
          },
          body: JSON.stringify({ proposal_text: proposalText })
        });

        if (!response.ok) {
          throw new Error(`HTTP error! status: ${response.status}`);
        }

        const reader = response.body.getReader();
        const decoder = new TextDecoder();

        while (true) {
          const { value, done } = await reader.read();
          if (done) {
            onDone();
            break;
          }

          const chunk = decoder.decode(value);
          const lines = chunk.split('\n');

          for (const line of lines) {
            if (line.startsWith('data: ')) {
              const data = JSON.parse(line.substring(6));

              if (data.type === 'chunk') {
                onChunk(data.content);
              } else if (data.type === 'done') {
                onDone();
              } else if (data.type === 'error') {
                onError(data.message);
              }
            }
          }
        }
      } catch (error) {
        console.error('[ChatService] Tailoring stream error:', error);
        onError(error.message);
      }
    };

    streamWithFetch();

    // Return abort function
    return () => {
      // TODO: Implement abort
    };
  },

  /**
   * NEW: Analyze JD and Resume (returns ONLY analysis, no tailoring)
   * This is lightweight - only 1 LLM call for analysis
   * Use this when user clicks "Proceed" to get structured analysis for tailoring
   */
  analyzeJDAndResume: async (jobDescription, resumeJson) => {
    const apiUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000';

    try {
      console.log('[ChatService] Analyzing JD and Resume (lightweight, no tailoring)...');

      // NEW: Use lightweight analyze-only endpoint (saves money!)
      const response = await fetch(`${apiUrl}/api/chat/analyze-only`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          job_description: jobDescription,
          resume_json: resumeJson
        })
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const result = await response.json();
      console.log('[ChatService] Analysis complete (lightweight):', result.analysis);

      return result; // Returns { analysis, performance } - NO tailored_resume!

    } catch (error) {
      console.error('[ChatService] Analysis failed:', error);
      throw error;
    }
  },

  /**
   * NEW: Execute parallel tailoring (authenticated)
   * Takes analysis result and executes focused tailoring in parallel
   * Optionally generates cover letter and recruiter email based on selected documents
   */
  executeParallelTailoring: async (projectId, jobDescription, analysis, selectedDocuments = null) => {
    const payload = {
      job_description: jobDescription,
      analysis: analysis
    };

    // Include selected documents if provided
    if (selectedDocuments) {
      payload.selected_documents = {
        resume: selectedDocuments.resume,
        cover_letter: selectedDocuments.coverLetter,
        recruiter_email: selectedDocuments.recruiterEmail
      };
    }

    const response = await api.post(`/api/chat/projects/${projectId}/tailor-parallel`, payload);
    return response.data;
  }
};

export default chatService;
