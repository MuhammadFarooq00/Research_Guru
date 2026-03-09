from pydantic import BaseModel, Field
from typing import Optional, List, Literal
from datetime import datetime
from bson import ObjectId


class PyObjectId(str):
    @classmethod
    def __get_validators__(cls):
        yield cls.validate

    @classmethod
    def validate(cls, v):
        if isinstance(v, ObjectId):
            return str(v)
        if isinstance(v, str):
            return v
        raise ValueError("Invalid ObjectId")


class Source(BaseModel):
    title: str
    url: str
    snippet: Optional[str] = None


class ToolCall(BaseModel):
    tool_name: str
    input: dict
    output: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ThinkingStep(BaseModel):
    thought: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class AgentResponse(BaseModel):
    agent_id: str
    agent_name: str
    personality: str
    response: str
    sources: List[Source] = []
    thinking_log: List[ThinkingStep] = []
    tool_calls: List[ToolCall] = []
    confidence: float = 0.0
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class Round(BaseModel):
    round_number: int
    started_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    responses: List[AgentResponse] = []


class AgentState(BaseModel):
    id: str
    name: str
    personality: str
    status: Literal["idle", "researching", "thinking", "responding", "paused", "stopped"] = "idle"
    current_round: int = 0


class AgentRanking(BaseModel):
    agent_id: str
    agent_name: str
    personality: str
    rank: int
    score: float
    votes_received: int
    final_response: str


class Debate(BaseModel):
    id: Optional[PyObjectId] = Field(default=None, alias="_id")
    topic: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    status: Literal["initializing", "active", "paused", "completed", "cancelled"] = "initializing"
    agent_count: int
    agents: List[AgentState] = []
    rounds: List[Round] = []
    current_round: int = 0
    final_rankings: List[AgentRanking] = []
    document_ids: List[str] = []
    total_tokens_used: int = 0
    total_cost: float = 0.0

    class Config:
        populate_by_name = True
        json_encoders = {ObjectId: str}


class Document(BaseModel):
    id: Optional[PyObjectId] = Field(default=None, alias="_id")
    filename: str
    original_filename: str
    uploaded_at: datetime = Field(default_factory=datetime.utcnow)
    file_size: int
    chunk_count: int = 0
    chroma_collection: str
    status: Literal["processing", "ready", "failed"] = "processing"
    error_message: Optional[str] = None

    class Config:
        populate_by_name = True
        json_encoders = {ObjectId: str}


# Request/Response schemas for API
class StartDebateRequest(BaseModel):
    topic: str
    agent_count: int = Field(ge=3, le=7, default=5)
    agent_personalities: Optional[List[str]] = None
    document_ids: Optional[List[str]] = None
    use_production_model: bool = False


class StartDebateResponse(BaseModel):
    debate_id: str
    topic: str
    agents: List[AgentState]
    websocket_url: str


class DebateStatusResponse(BaseModel):
    debate_id: str
    status: str
    current_round: int
    agents: List[AgentState]
    rounds_completed: int


class AgentControlRequest(BaseModel):
    action: Literal["pause", "resume", "stop"]
