const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

interface ApiError {
  error: string;
  detail?: string;
}

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const error: ApiError = await response.json().catch(() => ({
      error: 'Unknown error',
      detail: response.statusText,
    }));
    throw new Error(error.detail || error.error);
  }
  return response.json();
}

// Debate API
export const debateApi = {
  async start(data: {
    topic: string;
    agent_count: number;
    agent_personalities?: string[];
    document_ids?: string[];
    use_production_model?: boolean;
  }) {
    const response = await fetch(`${API_BASE}/api/debate/start`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    return handleResponse(response);
  },

  async startRound(debateId: string) {
    const response = await fetch(`${API_BASE}/api/debate/${debateId}/round`, {
      method: 'POST',
    });
    return handleResponse(response);
  },

  async endDebate(debateId: string) {
    const response = await fetch(`${API_BASE}/api/debate/${debateId}/end`, {
      method: 'POST',
    });
    return handleResponse(response);
  },

  async autoRun(debateId: string, numRounds: number = 3) {
    const response = await fetch(
      `${API_BASE}/api/debate/${debateId}/auto-run?num_rounds=${numRounds}`,
      { method: 'POST' }
    );
    return handleResponse(response);
  },

  async getStatus(debateId: string) {
    const response = await fetch(`${API_BASE}/api/debate/${debateId}/status`);
    return handleResponse(response);
  },

  async cancel(debateId: string) {
    const response = await fetch(`${API_BASE}/api/debate/${debateId}`, {
      method: 'DELETE',
    });
    return handleResponse(response);
  },

  async getHistory(limit = 10, skip = 0) {
    const response = await fetch(
      `${API_BASE}/api/debate/history?limit=${limit}&skip=${skip}`
    );
    return handleResponse(response);
  },
};

// Agents API
export const agentsApi = {
  async getPersonalities() {
    const response = await fetch(`${API_BASE}/api/agents/personalities`);
    return handleResponse(response);
  },

  async getAgents(debateId: string) {
    const response = await fetch(`${API_BASE}/api/agents/${debateId}`);
    return handleResponse(response);
  },

  async pauseAgent(debateId: string, agentId: string) {
    const response = await fetch(
      `${API_BASE}/api/agents/${debateId}/${agentId}/pause`,
      { method: 'POST' }
    );
    return handleResponse(response);
  },

  async resumeAgent(debateId: string, agentId: string) {
    const response = await fetch(
      `${API_BASE}/api/agents/${debateId}/${agentId}/resume`,
      { method: 'POST' }
    );
    return handleResponse(response);
  },

  async stopAgent(debateId: string, agentId: string) {
    const response = await fetch(
      `${API_BASE}/api/agents/${debateId}/${agentId}/stop`,
      { method: 'POST' }
    );
    return handleResponse(response);
  },

  async getAgentDetail(debateId: string, agentId: string) {
    const response = await fetch(
      `${API_BASE}/api/agents/${debateId}/${agentId}/detail`
    );
    return handleResponse(response);
  },
};

// Documents API
export const documentsApi = {
  async upload(file: File) {
    const formData = new FormData();
    formData.append('file', file);

    const response = await fetch(`${API_BASE}/api/documents/upload`, {
      method: 'POST',
      body: formData,
    });
    return handleResponse(response);
  },

  async list() {
    const response = await fetch(`${API_BASE}/api/documents/`);
    return handleResponse(response);
  },

  async delete(documentId: string) {
    const response = await fetch(`${API_BASE}/api/documents/${documentId}`, {
      method: 'DELETE',
    });
    return handleResponse(response);
  },
};

// Consensus API
export const consensusApi = {
  async get(debateId: string) {
    const response = await fetch(`${API_BASE}/api/debate/${debateId}/consensus`);
    return handleResponse(response);
  },
};

// Feedback API
export const feedbackApi = {
  async submit(debateId: string, data: {
    agent_id?: string;
    rating?: number;
    helpful?: boolean;
    comment?: string;
    aspect?: string;
  }) {
    const response = await fetch(`${API_BASE}/api/debate/${debateId}/feedback`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ debate_id: debateId, ...data }),
    });
    return handleResponse(response);
  },

  async get(debateId: string) {
    const response = await fetch(`${API_BASE}/api/debate/${debateId}/feedback`);
    return handleResponse(response);
  },
};

// Export API
export const exportApi = {
  async getJson(debateId: string) {
    const response = await fetch(`${API_BASE}/api/export/${debateId}/json`);
    return response.blob();
  },

  async getMarkdown(debateId: string) {
    const response = await fetch(`${API_BASE}/api/export/${debateId}/markdown`);
    return response.blob();
  },

  async getPdf(debateId: string) {
    const response = await fetch(`${API_BASE}/api/export/${debateId}/pdf`);
    if (!response.ok) throw new Error('PDF export failed');
    return response.blob();
  },

  async getSummary(debateId: string) {
    const response = await fetch(`${API_BASE}/api/export/${debateId}/summary`);
    return handleResponse(response);
  },
};
