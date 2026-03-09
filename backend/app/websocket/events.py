from enum import Enum
from typing import Any, Dict, Optional, List
from datetime import datetime
from pydantic import BaseModel


class EventType(str, Enum):
    # Server -> Client events
    AGENT_THINKING = "agent_thinking"
    TOOL_CALL = "tool_call"
    TOOL_RESULT = "tool_result"
    AGENT_RESPONSE = "agent_response"
    AGENT_STATUS = "agent_status"
    ROUND_COMPLETE = "round_complete"
    DEBATE_COMPLETE = "debate_complete"
    ERROR = "error"
    # New advanced events
    STREAM_TOKEN = "stream_token"         # Gap 5: real-time token streaming
    AGENT_CHALLENGE = "agent_challenge"   # Gap 7: agent-to-agent challenges
    CONSENSUS_REPORT = "consensus_report" # Gap 2: consensus detection result
    FEEDBACK_ACK = "feedback_ack"         # Gap 9: feedback acknowledgement

    # Client -> Server events
    START_ROUND = "start_round"
    PAUSE_AGENT = "pause_agent"
    RESUME_AGENT = "resume_agent"
    STOP_AGENT = "stop_agent"
    END_DEBATE = "end_debate"
    SUBMIT_FEEDBACK = "submit_feedback"   # Gap 9: user submits feedback


class WebSocketEvent(BaseModel):
    type: EventType
    debate_id: str
    data: Dict[str, Any]
    timestamp: datetime = None

    def __init__(self, **data):
        if "timestamp" not in data or data["timestamp"] is None:
            data["timestamp"] = datetime.utcnow()
        super().__init__(**data)


def create_event(event_type: EventType, debate_id: str, **kwargs) -> Dict[str, Any]:
    """Create a WebSocket event dictionary."""
    return {
        "type": event_type.value,
        "debate_id": debate_id,
        "data": kwargs,
        "timestamp": datetime.utcnow().isoformat(),
    }


# Event creators for common events

def agent_thinking_event(debate_id: str, agent_id: str, thought: str) -> Dict[str, Any]:
    return create_event(
        EventType.AGENT_THINKING,
        debate_id,
        agent_id=agent_id,
        thought=thought,
    )


def tool_call_event(
    debate_id: str,
    agent_id: str,
    tool: str,
    input: Dict[str, Any],
) -> Dict[str, Any]:
    return create_event(
        EventType.TOOL_CALL,
        debate_id,
        agent_id=agent_id,
        tool=tool,
        input=input,
    )


def tool_result_event(
    debate_id: str,
    agent_id: str,
    tool: str,
    result: str,
    sources: Optional[List[str]] = None,
) -> Dict[str, Any]:
    return create_event(
        EventType.TOOL_RESULT,
        debate_id,
        agent_id=agent_id,
        tool=tool,
        result=result,
        sources=sources or [],
    )


def agent_response_event(
    debate_id: str,
    agent_id: str,
    agent_name: str,
    personality: str,
    round_number: int,
    response: str,
    sources: List[Dict[str, str]],
    confidence: float,
) -> Dict[str, Any]:
    return create_event(
        EventType.AGENT_RESPONSE,
        debate_id,
        agent_id=agent_id,
        agent_name=agent_name,
        personality=personality,
        round=round_number,
        response=response,
        sources=sources,
        confidence=confidence,
    )


def agent_status_event(
    debate_id: str,
    agent_id: str,
    status: str,
) -> Dict[str, Any]:
    return create_event(
        EventType.AGENT_STATUS,
        debate_id,
        agent_id=agent_id,
        status=status,
    )


def round_complete_event(
    debate_id: str,
    round_number: int,
    summary: str,
) -> Dict[str, Any]:
    return create_event(
        EventType.ROUND_COMPLETE,
        debate_id,
        round=round_number,
        summary=summary,
    )


def debate_complete_event(
    debate_id: str,
    rankings: List[Dict[str, Any]],
) -> Dict[str, Any]:
    return create_event(
        EventType.DEBATE_COMPLETE,
        debate_id,
        rankings=rankings,
    )


def error_event(
    debate_id: str,
    message: str,
    code: Optional[str] = None,
) -> Dict[str, Any]:
    return create_event(
        EventType.ERROR,
        debate_id,
        message=message,
        code=code,
    )


def stream_token_event(
    debate_id: str,
    agent_id: str,
    token: str,
    is_final: bool = False,
) -> Dict[str, Any]:
    """Gap 5: Real-time streaming token event."""
    return create_event(
        EventType.STREAM_TOKEN,
        debate_id,
        agent_id=agent_id,
        token=token,
        is_final=is_final,
    )


def agent_challenge_event(
    debate_id: str,
    from_agent_id: str,
    to_agent_id: str,
    challenge_data: Dict[str, Any],
) -> Dict[str, Any]:
    """Gap 7: Agent-to-agent structured challenge event."""
    return create_event(
        EventType.AGENT_CHALLENGE,
        debate_id,
        from_agent_id=from_agent_id,
        to_agent_id=to_agent_id,
        challenge=challenge_data,
    )


def consensus_report_event(
    debate_id: str,
    report: Dict[str, Any],
) -> Dict[str, Any]:
    """Gap 2: Consensus/disagreement detection result event."""
    return create_event(
        EventType.CONSENSUS_REPORT,
        debate_id,
        report=report,
    )


def feedback_ack_event(
    debate_id: str,
    feedback_id: str,
    message: str = "Thank you for your feedback!",
) -> Dict[str, Any]:
    """Gap 9: Feedback acknowledgement event."""
    return create_event(
        EventType.FEEDBACK_ACK,
        debate_id,
        feedback_id=feedback_id,
        message=message,
    )
