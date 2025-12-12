import api from './api';

const projectService = {
  // Get all projects
  getAllProjects: async () => {
    const response = await api.get('/api/projects');
    return response.data;
  },

  // Create new project
  createProject: async (projectData) => {
    const response = await api.post('/api/projects', projectData);
    return response.data;
  },

  // Get project by ID
  getProject: async (projectId) => {
    const response = await api.get(`/api/projects/${projectId}`);
    return response.data;
  },

  // Update project
  updateProject: async (projectId, projectData) => {
    const response = await api.put(`/api/projects/${projectId}`, projectData);
    return response.data;
  },

  // Delete project
  deleteProject: async (projectId) => {
    const response = await api.delete(`/api/projects/${projectId}`);
    return response.data;
  },

  // Download project PDF
  downloadProjectPDF: async (projectId) => {
    const response = await api.get(`/api/projects/${projectId}/pdf`, {
      responseType: 'blob',
    });
    return response.data;
  },

  // Download project DOCX
  downloadProjectDOCX: async (projectId) => {
    const response = await api.get(`/api/projects/${projectId}/docx`, {
      responseType: 'blob',
    });
    return response.data;
  },

  // Update section order
  updateSectionOrder: async (projectId, sectionOrder) => {
    const response = await api.put(`/api/projects/${projectId}/section-order`, {
      section_order: sectionOrder,
    });
    return response.data;
  },

  // Get cover letter for project
  getCoverLetter: async (projectId) => {
    const response = await api.get(`/api/projects/${projectId}/cover-letter`);
    return response.data;
  },

  // Get email for project
  getEmail: async (projectId) => {
    const response = await api.get(`/api/projects/${projectId}/email`);
    return response.data;
  },

  // PHASE 3: OnlyOffice Integration (NEW - can be disabled)
  // Get OnlyOffice editor configuration
  getOnlyOfficeConfig: async (projectId, documentType = 'resume') => {
    const response = await api.get(`/api/onlyoffice/config/${projectId}`, {
      params: { document_type: documentType }
    });
    return response.data;
  },

  // Direct tailoring with structured proposal (SIMPLE - no streaming!)
  tailorDirect: async (projectId, proposal) => {
    const response = await api.post(`/api/projects/${projectId}/tailor-direct`, {
      visual_proposal: proposal.visual_proposal,
      resume_json: proposal.resume_json
    });

    // Log only the enhanced JSON for inspection
    console.log('[projectService] ✅ Enhanced JSON:', response.data.tailored_json);

    return response.data;
  },
};

export default projectService;
