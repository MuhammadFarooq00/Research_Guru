# AgentFamily: Multi-Agent Debate & Research System

> **A real-time collaborative AI debate platform where multiple agents with distinct personalities research, argue, and refine answers through structured debate rounds.**

---

## Project Vision

AgentFamily is designed to demonstrate **all core concepts of Agentic AI** in a single, impressive application. Multiple AI agents with unique personalities debate topics in real-time, with full transparency into their reasoning, tool usage, and decision-making processes.

**Perfect for demonstrating:**
- Multi-agent collaboration and competition
- Real-time agent monitoring and control
- RAG (Retrieval-Augmented Generation)
- MCP (Model Context Protocol) integration
- Cost-aware model routing
- Human-in-the-loop controls

---

## Core Features

### 1. Multi-Agent Debate System
- **Configurable agent count**: Select 3-7 agents per debate
- **Distinct personalities**: Each agent has a unique research style and perspective
  - **The Skeptic**: Questions everything, demands evidence
  - **The Optimist**: Focuses on positive outcomes and possibilities
  - **The Analyst**: Data-driven, loves statistics and facts
  - **The Historian**: References past events and patterns
  - **The Devil's Advocate**: Always presents counter-arguments
  - **The Synthesizer**: Combines and reconciles different viewpoints
  - **The Futurist**: Focuses on implications and future scenarios

### 2. Live Monitoring Dashboard
- **Grid layout**: Each agent displayed in its own card
- **Real-time updates**: WebSocket-powered live streaming
- **Full chain-of-thought visibility**: See exactly what each agent is thinking
- **Tool call transparency**: Every search, calculation, and action is logged
- **Individual agent controls**: Pause, resume, or stop specific agents
- **Progress indicators**: See which debate round and stage each agent is in

### 3. RAG Integration
- **PDF document upload**: Agents can reference uploaded documents
- **Vector search**: ChromaDB for semantic document retrieval
- **Source attribution**: All claims linked to original sources
- **Context injection**: Relevant document chunks provided to agents

### 4. MCP Server Integration
- **Extensible tool system**: Add new capabilities via MCP protocol
- **Built-in tools**:
  - Web search (DuckDuckGo)
  - Wikipedia lookup
  - ArXiv paper search
  - Calculator
  - Code execution (sandboxed Python)
- **Custom MCP servers**: Easy to add domain-specific tools

### 5. Model Router (Cost-Aware)
- **Development/Testing**: Google Gemini Free API
- **Production debates**: OpenAI GPT-4 (your API key)
- **Automatic fallback**: If one provider fails, switch to another
- **Token tracking**: Monitor costs per debate session

### 6. Debate Flow
```
┌─────────────────────────────────────────────────────────────────┐
│                        USER INPUT                                │
│  [Topic/Question] + [Optional: PDF Documents] + [Agent Count]   │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    INITIALIZATION PHASE                          │
│  • Parse topic and extract key concepts                         │
│  • If PDF provided: chunk, embed, store in ChromaDB             │
│  • Initialize selected agents with their personalities          │
│  • Set up WebSocket connections for live streaming              │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                  ROUND 1: INDEPENDENT RESEARCH                   │
│  Each agent (in parallel):                                      │
│  • Searches web for relevant information                        │
│  • Queries RAG if documents provided                            │
│  • Forms initial position with sources                          │
│  • Streams thinking process to UI in real-time                  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                  ROUND 2+: DEBATE & CRITIQUE                     │
│  Each agent (in parallel):                                      │
│  • Reviews other agents' positions                              │
│  • Identifies agreements and disagreements                      │
│  • Researches counter-arguments                                 │
│  • Refines own position based on new information                │
│  • Optionally concedes points or strengthens arguments          │
└─────────────────────────────────────────────────────────────────┘
                              │
                    [User triggers next round
                     or ends debate]
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      FINAL OUTPUT                                │
│  • All agent responses ranked by quality metrics                │
│  • Voting/scoring by agents on each other's responses           │
│  • Full debate history with sources                             │
│  • Export options (PDF, Markdown, JSON)                         │
└─────────────────────────────────────────────────────────────────┘
```

---

## Agentic AI Concepts Coverage

| Agentic Concept            | Covered | Implementation                           |
| -------------------------- | ------- | ---------------------------------------- |
| Autonomous goal execution  | ✅      | Each agent independently pursues research |
| Multi-agent collaboration  | ✅      | Agents read and respond to each other     |
| Role specialization        | ✅      | 7 distinct agent personalities            |
| Planning & decomposition   | ✅      | Agents break down complex topics          |
| Tool use (actions)         | ✅      | MCP tools: search, calculate, code, etc.  |
| Environment interaction    | ✅      | Web search, document reading, APIs        |
| Memory (short-term)        | ✅      | Debate context maintained per session     |
| Memory (long-term)         | ✅      | ChromaDB for RAG/document memory          |
| Reflection / self-critique | ✅      | Agents critique their own and others' work|
| Replanning after failure   | ✅      | LangGraph conditional edges for retries   |
| Human-in-the-loop          | ✅      | User controls rounds, can pause agents    |
| Cost-aware reasoning       | ✅      | Model router selects appropriate model    |
| Parallel execution         | ✅      | All agents run concurrently               |
| Real-time streaming        | ✅      | WebSocket streams thoughts live           |
| Source attribution         | ✅      | All claims linked to sources              |
| Transparency               | ✅      | Full chain-of-thought visibility          |

---

## Tech Stack

### Frontend (React + TypeScript)
```
├── Framework: React 18 + Vite
├── State Management: Zustand (lightweight, simple)
├── UI Components: Tailwind CSS + shadcn/ui
├── Real-time: Socket.io-client
├── Markdown: react-markdown + syntax highlighting
├── Charts: Recharts (for metrics/voting visualization)
└── File Upload: react-dropzone
```

### Backend (FastAPI + Python)
```
├── Framework: FastAPI (async, fast, automatic docs)
├── Agent Orchestration: LangGraph
├── LLM Integration: LangChain
├── Vector Database: ChromaDB
├── Document Database: MongoDB
├── PDF Processing: PyPDF2 + pdfplumber
├── Embeddings: sentence-transformers (free, local)
├── WebSocket: FastAPI WebSocket + Socket.io
├── MCP Server: mcp-python-sdk
└── Web Search: duckduckgo-search
```

### LLM Providers
```
├── Primary (Testing): Google Gemini 1.5 Flash (Free tier)
├── Production: OpenAI GPT-4o-mini / GPT-4 (Your API key)
├── Fallback: Groq Llama 3 (Free tier)
└── Embeddings: all-MiniLM-L6-v2 (Local, free)
```

### Infrastructure
```
├── Database: MongoDB (local or Atlas free tier)
├── Vector Store: ChromaDB (local, file-based)
├── Cache: In-memory (Redis optional for scale)
└── Deployment: Docker Compose (optional)
```

---

## Project Structure

```
complex_agentic_project/
│
├── frontend/                     # React Application
│   ├── src/
│   │   ├── components/
│   │   │   ├── AgentCard.tsx           # Individual agent display
│   │   │   ├── AgentGrid.tsx           # Grid layout for all agents
│   │   │   ├── DebateControls.tsx      # Start/pause/stop controls
│   │   │   ├── TopicInput.tsx          # Topic entry + file upload
│   │   │   ├── ThinkingStream.tsx      # Chain-of-thought display
│   │   │   ├── ToolCallLog.tsx         # Tool usage visualization
│   │   │   ├── SourcesList.tsx         # Sources attribution
│   │   │   ├── VotingPanel.tsx         # Final ranking display
│   │   │   └── ExportButton.tsx        # Export debate results
│   │   │
│   │   ├── stores/
│   │   │   ├── debateStore.ts          # Main debate state
│   │   │   ├── agentStore.ts           # Agent states
│   │   │   └── settingsStore.ts        # User preferences
│   │   │
│   │   ├── hooks/
│   │   │   ├── useWebSocket.ts         # WebSocket connection
│   │   │   ├── useDebate.ts            # Debate flow control
│   │   │   └── useAgentStream.ts       # Per-agent streaming
│   │   │
│   │   ├── types/
│   │   │   └── index.ts                # TypeScript interfaces
│   │   │
│   │   ├── utils/
│   │   │   └── api.ts                  # API client
│   │   │
│   │   ├── App.tsx
│   │   └── main.tsx
│   │
│   ├── package.json
│   ├── tailwind.config.js
│   ├── tsconfig.json
│   └── vite.config.ts
│
├── backend/                      # FastAPI Application
│   ├── app/
│   │   ├── main.py                     # FastAPI app entry
│   │   ├── config.py                   # Configuration
│   │   │
│   │   ├── agents/
│   │   │   ├── __init__.py
│   │   │   ├── base_agent.py           # Base agent class
│   │   │   ├── personalities.py        # Agent personality definitions
│   │   │   ├── debate_agent.py         # Main debate agent logic
│   │   │   └── orchestrator.py         # LangGraph orchestration
│   │   │
│   │   ├── tools/
│   │   │   ├── __init__.py
│   │   │   ├── web_search.py           # DuckDuckGo search
│   │   │   ├── wikipedia.py            # Wikipedia lookup
│   │   │   ├── arxiv.py                # ArXiv paper search
│   │   │   ├── calculator.py           # Math calculations
│   │   │   ├── code_executor.py        # Sandboxed Python
│   │   │   └── rag_retriever.py        # Document retrieval
│   │   │
│   │   ├── mcp/
│   │   │   ├── __init__.py
│   │   │   ├── server.py               # MCP server implementation
│   │   │   └── tools_registry.py       # Tool registration
│   │   │
│   │   ├── llm/
│   │   │   ├── __init__.py
│   │   │   ├── router.py               # Model router logic
│   │   │   ├── providers/
│   │   │   │   ├── gemini.py           # Google Gemini
│   │   │   │   ├── openai.py           # OpenAI
│   │   │   │   └── groq.py             # Groq (fallback)
│   │   │   └── embeddings.py           # Local embeddings
│   │   │
│   │   ├── rag/
│   │   │   ├── __init__.py
│   │   │   ├── document_processor.py   # PDF parsing & chunking
│   │   │   ├── vector_store.py         # ChromaDB operations
│   │   │   └── retriever.py            # Semantic search
│   │   │
│   │   ├── db/
│   │   │   ├── __init__.py
│   │   │   ├── mongodb.py              # MongoDB connection
│   │   │   └── models.py               # Data models
│   │   │
│   │   ├── websocket/
│   │   │   ├── __init__.py
│   │   │   ├── manager.py              # WebSocket manager
│   │   │   └── events.py               # Event definitions
│   │   │
│   │   └── api/
│   │       ├── __init__.py
│   │       ├── routes/
│   │       │   ├── debate.py           # Debate endpoints
│   │       │   ├── agents.py           # Agent management
│   │       │   ├── documents.py        # Document upload
│   │       │   └── export.py           # Export results
│   │       └── schemas.py              # Pydantic schemas
│   │
│   ├── requirements.txt
│   └── .env.example
│
├── docker-compose.yml            # Optional: containerized setup
├── .gitignore
└── README.md                     # This file
```

---

## API Endpoints

### Debate Management
```
POST   /api/debate/start          # Start a new debate
POST   /api/debate/{id}/round     # Trigger next round
POST   /api/debate/{id}/end       # End debate and get results
GET    /api/debate/{id}/status    # Get current debate status
DELETE /api/debate/{id}           # Cancel debate
```

### Agent Control
```
GET    /api/agents                # List available agent personalities
POST   /api/agents/{id}/pause     # Pause specific agent
POST   /api/agents/{id}/resume    # Resume paused agent
POST   /api/agents/{id}/stop      # Stop agent permanently
GET    /api/agents/{id}/state     # Get agent's current state
```

### Documents (RAG)
```
POST   /api/documents/upload      # Upload PDF for RAG
GET    /api/documents             # List uploaded documents
DELETE /api/documents/{id}        # Remove document
```

### Export
```
GET    /api/export/{debate_id}/pdf      # Export as PDF
GET    /api/export/{debate_id}/markdown # Export as Markdown
GET    /api/export/{debate_id}/json     # Export raw JSON
```

### WebSocket
```
WS     /ws/debate/{debate_id}     # Real-time debate stream
```

---

## WebSocket Event Types

```typescript
// Server -> Client Events
interface AgentThinking {
  type: 'agent_thinking';
  agentId: string;
  thought: string;
  timestamp: number;
}

interface ToolCall {
  type: 'tool_call';
  agentId: string;
  tool: string;
  input: object;
  timestamp: number;
}

interface ToolResult {
  type: 'tool_result';
  agentId: string;
  tool: string;
  result: string;
  sources?: string[];
  timestamp: number;
}

interface AgentResponse {
  type: 'agent_response';
  agentId: string;
  round: number;
  response: string;
  sources: Source[];
  confidence: number;
  timestamp: number;
}

interface RoundComplete {
  type: 'round_complete';
  round: number;
  summary: string;
  timestamp: number;
}

interface DebateComplete {
  type: 'debate_complete';
  rankings: AgentRanking[];
  timestamp: number;
}

interface AgentStatusChange {
  type: 'agent_status';
  agentId: string;
  status: 'researching' | 'thinking' | 'responding' | 'paused' | 'stopped';
  timestamp: number;
}

// Client -> Server Events
interface StartRound {
  type: 'start_round';
}

interface PauseAgent {
  type: 'pause_agent';
  agentId: string;
}

interface ResumeAgent {
  type: 'resume_agent';
  agentId: string;
}

interface EndDebate {
  type: 'end_debate';
}
```

---

## Data Models

### MongoDB Collections

```python
# debates collection
{
  "_id": ObjectId,
  "topic": str,
  "created_at": datetime,
  "status": "active" | "completed" | "cancelled",
  "agent_count": int,
  "agents": [
    {
      "id": str,
      "personality": str,
      "status": str
    }
  ],
  "rounds": [
    {
      "round_number": int,
      "started_at": datetime,
      "completed_at": datetime,
      "responses": [
        {
          "agent_id": str,
          "response": str,
          "sources": [str],
          "thinking_log": [str],
          "tool_calls": [object]
        }
      ]
    }
  ],
  "final_rankings": [
    {
      "agent_id": str,
      "rank": int,
      "score": float,
      "votes_received": int
    }
  ],
  "documents": [ObjectId]  # References to uploaded docs
}

# documents collection
{
  "_id": ObjectId,
  "filename": str,
  "uploaded_at": datetime,
  "chunk_count": int,
  "chroma_collection": str  # Reference to ChromaDB collection
}
```

---

## Implementation Phases

### Phase 1: Foundation (Backend Core)
1. FastAPI project setup with configuration
2. MongoDB connection and models
3. Basic LLM router (Gemini + OpenAI)
4. Single agent that can think and respond
5. WebSocket infrastructure

### Phase 2: Multi-Agent System
1. Agent personality definitions
2. LangGraph orchestration setup
3. Parallel agent execution
4. Inter-agent communication (reading others' responses)
5. Round management logic

### Phase 3: Tools & MCP
1. DuckDuckGo search tool
2. Wikipedia tool
3. Calculator tool
4. MCP server setup
5. Tool registry and dynamic loading

### Phase 4: RAG System
1. PDF upload and processing
2. Text chunking strategy
3. ChromaDB vector store setup
4. Embedding generation (local model)
5. Retrieval integration with agents

### Phase 5: Frontend Foundation
1. React + Vite + TypeScript setup
2. Tailwind + shadcn/ui configuration
3. Basic layout and routing
4. WebSocket connection hook
5. State management (Zustand)

### Phase 6: Live Monitoring UI
1. Agent card component
2. Grid layout for multiple agents
3. Real-time thinking stream
4. Tool call visualization
5. Progress indicators

### Phase 7: Debate Controls & Flow
1. Topic input with file upload
2. Agent selection interface
3. Round control buttons
4. Pause/resume/stop per agent
5. Debate history panel

### Phase 8: Final Output & Polish
1. Voting/ranking display
2. Export functionality (PDF, MD, JSON)
3. Error handling and loading states
4. Performance optimization
5. Final testing and bug fixes

---

## Environment Variables

```env
# Backend (.env)

# MongoDB
MONGODB_URI=mongodb://localhost:27017
MONGODB_DB_NAME=agent_arena

# ChromaDB
CHROMA_PERSIST_DIR=./chroma_data

# LLM Providers
GOOGLE_API_KEY=your_gemini_api_key
OPENAI_API_KEY=your_openai_api_key
GROQ_API_KEY=your_groq_api_key  # Optional fallback

# Model Selection
DEFAULT_MODEL=gemini  # gemini, openai, or groq
PRODUCTION_MODEL=openai

# Server
HOST=0.0.0.0
PORT=8000
DEBUG=true

# Frontend (.env)
VITE_API_URL=http://localhost:8000
VITE_WS_URL=ws://localhost:8000
```

---

## Getting Started

### Prerequisites
- Python 3.10+
- Node.js 18+
- MongoDB (local or Atlas)
- Google AI Studio API key (free)
- OpenAI API key (for production)

### Backend Setup
```bash
cd backend
python -m venv venv
source venv/bin/activate  # or `venv\Scripts\activate` on Windows
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your API keys
uvicorn app.main:app --reload
```

### Frontend Setup
```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

### Quick Start (Docker)
```bash
docker-compose up --build
```

---

## Key Differentiators for Presentation

1. **Full Transparency**: Unlike black-box AI, see exactly what each agent thinks
2. **Real-time Collaboration**: Watch agents debate live, not just see final output
3. **Human Control**: Pause, intervene, guide the debate at any point
4. **Source Attribution**: Every claim backed by verifiable sources
5. **Cost Efficiency**: Smart model routing minimizes API costs
6. **Extensible**: MCP integration allows adding any tool
7. **Personality-Driven**: Each agent brings unique perspective

---

## Demo Script (For Presentation)

1. **Start**: Show the clean UI, explain the concept (30 sec)
2. **Configure**: Select 5 agents, enter topic "Should AI be regulated?" (30 sec)
3. **Upload**: Add a PDF policy document for RAG (30 sec)
4. **Launch**: Start debate, show real-time thinking streams (2 min)
5. **Control**: Pause one agent, show individual control (30 sec)
6. **Round 2**: Trigger next round, show agents critiquing each other (2 min)
7. **Results**: End debate, show rankings and sources (1 min)
8. **Export**: Download as PDF (15 sec)
9. **Architecture**: Quick overview of tech stack (1 min)

**Total Demo Time: ~8-10 minutes**

---

## Success Metrics

- [ ] 5+ agents running in parallel without errors
- [ ] Real-time updates under 100ms latency
- [ ] RAG retrieval returning relevant chunks
- [ ] Full thinking chain visible for each agent
- [ ] User can pause/resume individual agents
- [ ] All responses include source citations
- [ ] Export generates clean, formatted output
- [ ] Debate completes within reasonable token budget

---

## Future Enhancements (Post-MVP)

- Voice input/output for topic entry
- Agent memory persistence across sessions
- Custom personality creation
- Multi-language support
- Collaborative human+AI debates
- Integration with Slack/Discord
- Mobile-responsive design
- Debate templates for common topics

---

## License

MIT License - Free to use, modify, and distribute.

---

**Built to demonstrate the full power of Agentic AI systems.**
