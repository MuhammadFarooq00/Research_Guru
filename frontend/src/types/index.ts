// Agent Types
export interface AgentPersonality {
  id: string;
  name: string;
  description: string;
  color: string;
  icon: string;
  research_style: string;
  debate_style: string;
}

export interface AgentState {
  id: string;
  name: string;
  personality: string;
  status: 'idle' | 'researching' | 'thinking' | 'responding' | 'paused' | 'stopped';
  current_round: number;
}

// Source and Response Types
export interface Source {
  title: string;
  url: string;
  snippet?: string;
}

export interface ThinkingStep {
  thought: string;
  timestamp: string;
}

export interface ToolCall {
  tool_name: string;
  input: Record<string, unknown>;
  output?: string;
  timestamp: string;
}

export interface AgentResponse {
  agent_id: string;
  agent_name: string;
  personality: string;
  response: string;
  sources: Source[];
  thinking_log: ThinkingStep[];
  tool_calls: ToolCall[];
  confidence: number;
  timestamp: string;
}

// Round and Debate Types
export interface Round {
  round_number: number;
  started_at: string;
  completed_at?: string;
  responses: AgentResponse[];
}

export interface AgentRanking {
  agent_id: string;
  agent_name: string;
  personality: string;
  rank: number;
  score: number;
  votes_received: number;
  final_response?: string;
}

export interface Debate {
  debate_id: string;
  topic: string;
  status: 'initializing' | 'active' | 'paused' | 'completed' | 'cancelled';
  agent_count: number;
  agents: AgentState[];
  rounds: Round[];
  current_round: number;
  final_rankings: AgentRanking[];
}

// WebSocket Event Types
export type EventType =
  | 'agent_thinking'
  | 'tool_call'
  | 'tool_result'
  | 'agent_response'
  | 'agent_status'
  | 'round_complete'
  | 'debate_complete'
  | 'error'
  | 'ping'
  | 'stream_token'
  | 'agent_challenge'
  | 'consensus_report'
  | 'feedback_ack';

export interface WebSocketEvent {
  type: EventType;
  debate_id: string;
  data: Record<string, unknown>;
  timestamp: string;
}

export interface AgentThinkingEvent {
  type: 'agent_thinking';
  debate_id: string;
  data: {
    agent_id: string;
    thought: string;
  };
  timestamp: string;
}

export interface ToolCallEvent {
  type: 'tool_call';
  debate_id: string;
  data: {
    agent_id: string;
    tool: string;
    input: Record<string, unknown>;
  };
  timestamp: string;
}

export interface ToolResultEvent {
  type: 'tool_result';
  debate_id: string;
  data: {
    agent_id: string;
    tool: string;
    result: string;
    sources?: string[];
  };
  timestamp: string;
}

export interface AgentStatusEvent {
  type: 'agent_status';
  debate_id: string;
  data: {
    agent_id: string;
    status: AgentState['status'];
  };
  timestamp: string;
}

// API Request/Response Types
export interface StartDebateRequest {
  topic: string;
  agent_count: number;
  agent_personalities?: string[];
  document_ids?: string[];
  use_production_model: boolean;
  num_rounds?: number;
}

export interface StartDebateResponse {
  debate_id: string;
  topic: string;
  agents: AgentState[];
  websocket_url: string;
}

export interface DebateStatusResponse {
  debate_id: string;
  topic: string;
  status: string;
  current_round: number;
  agents: AgentState[];
  rounds: Round[];
}

// Document Types
export interface Document {
  document_id: string;
  filename: string;
  chunk_count: number;
  status: 'processing' | 'ready' | 'failed';
}
