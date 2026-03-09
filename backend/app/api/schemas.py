from pydantic import BaseModel, Field
from typing import Optional, List, Literal
from datetime import datetime


# Request Schemas

class StartDebateRequest(BaseModel):
    topic: str = Field(..., min_length=5, max_length=500)
    agent_count: int = Field(default=5, ge=3, le=7)
    agent_personalities: Optional[List[str]] = None
    document_ids: Optional[List[str]] = None
    use_production_model: bool = False
    num_rounds: int = Field(default=1, ge=1, le=5)


class AgentControlRequest(BaseModel):
    action: Literal["pause", "resume", "stop"]


# Response Schemas

class SourceResponse(BaseModel):
    title: str
    url: str
    snippet: Optional[str] = None


class AgentStateResponse(BaseModel):
    id: str
    name: str
    personality: str
    status: str
    current_round: int = 0


class AgentResponseData(BaseModel):
    agent_id: str
    agent_name: str
    personality: str
    response: str
    sources: List[SourceResponse] = []
    confidence: float = 0.0
    timestamp: datetime


class RoundResponse(BaseModel):
    round_number: int
    started_at: datetime
    completed_at: Optional[datetime] = None
    responses: List[AgentResponseData] = []


class RankingResponse(BaseModel):
    agent_id: str
    agent_name: str
    personality: str
    rank: int
    score: float
    votes_received: int
    final_response: str


class StartDebateResponse(BaseModel):
    debate_id: str
    topic: str
    agents: List[AgentStateResponse]
    websocket_url: str


class DebateStatusResponse(BaseModel):
    debate_id: str
    topic: str
    status: str
    current_round: int
    agents: List[AgentStateResponse]
    rounds: List[RoundResponse] = []


class DebateCompleteResponse(BaseModel):
    debate_id: str
    topic: str
    status: str
    total_rounds: int
    rankings: List[RankingResponse]


class PersonalityResponse(BaseModel):
    id: str
    name: str
    description: str
    color: str
    icon: str
    research_style: str
    debate_style: str


class DocumentUploadResponse(BaseModel):
    document_id: str
    filename: str
    chunk_count: int
    status: str


class DocumentListResponse(BaseModel):
    documents: List[DocumentUploadResponse]


class ExportResponse(BaseModel):
    content: str
    filename: str
    content_type: str


class ErrorResponse(BaseModel):
    error: str
    detail: Optional[str] = None


class SuccessResponse(BaseModel):
    success: bool
    message: str


# Gap 2: Consensus/Disagreement detection
class ConsensusReportResponse(BaseModel):
    debate_id: str
    consensus_points: List[str] = []
    disagreement_points: List[dict] = []
    unique_insights: List[dict] = []
    overall_verdict: str = ""
    confidence_level: str = "medium"
    key_recommendation: str = ""
    round_number: int = 0
    agent_count: int = 0
    generated_at: Optional[str] = None


# Gap 9: User feedback
class FeedbackRequest(BaseModel):
    debate_id: str
    agent_id: Optional[str] = None          # If feedback is for a specific agent
    rating: Optional[int] = Field(None, ge=1, le=5)  # 1-5 stars
    helpful: Optional[bool] = None
    comment: Optional[str] = None
    aspect: Optional[str] = None            # "research_quality", "relevance", "clarity"


class FeedbackResponse(BaseModel):
    feedback_id: str
    debate_id: str
    message: str = "Thank you for your feedback!"
