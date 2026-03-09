from fastapi import APIRouter, HTTPException
from typing import List

from app.api.schemas import (
    PersonalityResponse,
    AgentStateResponse,
    AgentControlRequest,
    SuccessResponse,
)
from app.agents.personalities import get_all_personalities, get_personality
from app.agents.orchestrator import get_debate_orchestrator
from app.llm.rate_limiter import get_all_rate_limit_status

router = APIRouter()


@router.get("/personalities", response_model=List[PersonalityResponse])
async def list_personalities():
    """
    Get all available agent personalities.
    """
    personalities = get_all_personalities()

    return [
        PersonalityResponse(
            id=p.id,
            name=p.name,
            description=p.description,
            color=p.color,
            icon=p.icon,
            research_style=p.research_style,
            debate_style=p.debate_style,
        )
        for p in personalities
    ]


@router.get("/personalities/{personality_id}", response_model=PersonalityResponse)
async def get_personality_details(personality_id: str):
    """
    Get details for a specific personality.
    """
    try:
        p = get_personality(personality_id)
        return PersonalityResponse(
            id=p.id,
            name=p.name,
            description=p.description,
            color=p.color,
            icon=p.icon,
            research_style=p.research_style,
            debate_style=p.debate_style,
        )
    except ValueError:
        raise HTTPException(status_code=404, detail="Personality not found")


@router.get("/{debate_id}", response_model=List[AgentStateResponse])
async def list_debate_agents(debate_id: str):
    """
    Get all agents for a specific debate.
    """
    orchestrator = get_debate_orchestrator()
    agents = orchestrator.get_agents(debate_id)

    if not agents:
        raise HTTPException(status_code=404, detail="Debate not found or no agents")

    return [
        AgentStateResponse(
            id=a.id,
            name=a.name,
            personality=a.personality,
            status=a.status,
            current_round=a.current_round,
        )
        for a in agents
    ]


@router.get("/{debate_id}/{agent_id}", response_model=AgentStateResponse)
async def get_agent_state(debate_id: str, agent_id: str):
    """
    Get the state of a specific agent.
    """
    orchestrator = get_debate_orchestrator()
    state = orchestrator.get_debate_state(debate_id)

    if not state:
        raise HTTPException(status_code=404, detail="Debate not found")

    agent = state.agents.get(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    agent_state = agent.get_state()
    return AgentStateResponse(
        id=agent_state.id,
        name=agent_state.name,
        personality=agent_state.personality,
        status=agent_state.status,
        current_round=agent_state.current_round,
    )


@router.get("/{debate_id}/{agent_id}/detail")
async def get_agent_detail(debate_id: str, agent_id: str):
    """
    Get full detail for a specific agent including all rounds, thinking steps, tool calls.
    """
    orchestrator = get_debate_orchestrator()
    detail = orchestrator.get_agent_detail(debate_id, agent_id)

    if not detail:
        raise HTTPException(status_code=404, detail="Agent or debate not found")

    return detail


@router.post("/{debate_id}/{agent_id}/pause", response_model=SuccessResponse)
async def pause_agent(debate_id: str, agent_id: str):
    """
    Pause a specific agent.
    """
    orchestrator = get_debate_orchestrator()

    if not orchestrator.pause_agent(debate_id, agent_id):
        raise HTTPException(status_code=404, detail="Agent or debate not found")

    return SuccessResponse(success=True, message="Agent paused")


@router.post("/{debate_id}/{agent_id}/resume", response_model=SuccessResponse)
async def resume_agent(debate_id: str, agent_id: str):
    """
    Resume a paused agent.
    """
    orchestrator = get_debate_orchestrator()

    if not orchestrator.resume_agent(debate_id, agent_id):
        raise HTTPException(status_code=404, detail="Agent or debate not found")

    return SuccessResponse(success=True, message="Agent resumed")


@router.post("/{debate_id}/{agent_id}/stop", response_model=SuccessResponse)
async def stop_agent(debate_id: str, agent_id: str):
    """
    Stop an agent permanently.
    """
    orchestrator = get_debate_orchestrator()

    if not orchestrator.stop_agent(debate_id, agent_id):
        raise HTTPException(status_code=404, detail="Agent or debate not found")

    return SuccessResponse(success=True, message="Agent stopped")


@router.post("/{debate_id}/{agent_id}/control", response_model=SuccessResponse)
async def control_agent(debate_id: str, agent_id: str, request: AgentControlRequest):
    """
    Control an agent with a specific action.
    """
    orchestrator = get_debate_orchestrator()

    actions = {
        "pause": orchestrator.pause_agent,
        "resume": orchestrator.resume_agent,
        "stop": orchestrator.stop_agent,
    }

    action_func = actions.get(request.action)
    if not action_func:
        raise HTTPException(status_code=400, detail="Invalid action")

    if not action_func(debate_id, agent_id):
        raise HTTPException(status_code=404, detail="Agent or debate not found")

    return SuccessResponse(success=True, message=f"Agent {request.action}d")


@router.get("/health/rate-limits")
async def get_rate_limits():
    """
    Get current rate limit status for all providers.
    Helps diagnose quota exceeded errors.
    """
    return get_all_rate_limit_status()