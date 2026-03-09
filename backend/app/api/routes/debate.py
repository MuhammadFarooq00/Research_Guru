from fastapi import APIRouter, HTTPException, BackgroundTasks
from typing import List
import asyncio
import uuid
from datetime import datetime

from app.api.schemas import (
    StartDebateRequest,
    StartDebateResponse,
    DebateStatusResponse,
    DebateCompleteResponse,
    AgentStateResponse,
    RoundResponse,
    AgentResponseData,
    SourceResponse,
    RankingResponse,
    SuccessResponse,
    ErrorResponse,
    ConsensusReportResponse,
    FeedbackRequest,
    FeedbackResponse,
)
from app.agents.orchestrator import get_debate_orchestrator
from app.db.mongodb import MongoDB
from app.db.models import Debate
from app.rag.retriever import RAGRetriever
from app.config import get_settings

router = APIRouter()
settings = get_settings()


@router.post("/start", response_model=StartDebateResponse)
async def start_debate(request: StartDebateRequest):
    """
    Start a new debate session.
    Creates agents and returns debate ID for WebSocket connection.
    """
    orchestrator = get_debate_orchestrator()

    # Create RAG retriever if documents provided
    # Documents are stored in 'global_documents' collection during upload
    rag_tool = None
    if request.document_ids:
        retriever = RAGRetriever(collection_name="global_documents")
        rag_tool = retriever.create_tool()

    # Create the debate
    debate_id = orchestrator.create_debate(
        topic=request.topic,
        agent_count=request.agent_count,
        agent_personalities=request.agent_personalities,
        rag_tool=rag_tool,
        use_production_model=request.use_production_model,
    )

    # Get agent states
    agents = orchestrator.get_agents(debate_id)
    agent_responses = [
        AgentStateResponse(
            id=a.id,
            name=a.name,
            personality=a.personality,
            status=a.status,
            current_round=a.current_round,
        )
        for a in agents
    ]

    # Save to database
    db = MongoDB.get_db()
    debate_doc = {
        "debate_id": debate_id,
        "topic": request.topic,
        "status": "initializing",
        "agent_count": request.agent_count,
        "agents": [a.model_dump() for a in agent_responses],
        "rounds": [],
        "document_ids": request.document_ids or [],
    }
    await db.debates.insert_one(debate_doc)

    return StartDebateResponse(
        debate_id=debate_id,
        topic=request.topic,
        agents=agent_responses,
        websocket_url=f"ws://localhost:{settings.port}/ws/debate/{debate_id}",
    )


@router.post("/{debate_id}/round", response_model=RoundResponse)
async def start_round(debate_id: str, background_tasks: BackgroundTasks):
    """
    Start the next debate round.
    Agents will research and respond in parallel.
    """
    orchestrator = get_debate_orchestrator()
    state = orchestrator.get_debate_state(debate_id)

    if not state:
        raise HTTPException(status_code=404, detail="Debate not found")

    if state.status == "completed":
        raise HTTPException(status_code=400, detail="Debate already completed")

    # Run the round
    round_data = await orchestrator.run_round(debate_id)

    if not round_data:
        raise HTTPException(status_code=500, detail="Failed to run round")

    # Update database
    db = MongoDB.get_db()
    await db.debates.update_one(
        {"debate_id": debate_id},
        {
            "$set": {"status": "active", "current_round": state.current_round},
            "$push": {
                "rounds": {
                    "round_number": round_data.round_number,
                    "started_at": round_data.started_at,
                    "completed_at": round_data.completed_at,
                    "responses": [r.model_dump() for r in round_data.responses],
                }
            },
        },
    )

    # Format response
    responses = [
        AgentResponseData(
            agent_id=r.agent_id,
            agent_name=r.agent_name,
            personality=r.personality,
            response=r.response,
            sources=[SourceResponse(title=s.title, url=s.url) for s in r.sources],
            confidence=r.confidence,
            timestamp=r.timestamp,
        )
        for r in round_data.responses
    ]

    return RoundResponse(
        round_number=round_data.round_number,
        started_at=round_data.started_at,
        completed_at=round_data.completed_at,
        responses=responses,
    )


async def _run_auto_debate_bg(debate_id: str, num_rounds: int, orchestrator, db):
    """
    Background coroutine: run num_rounds sequentially then end the debate.
    Runs entirely in the background so the HTTP request returns immediately.
    The frontend polls /status and listens to WebSocket debate_complete event.
    """
    try:
        for _ in range(num_rounds):
            state = orchestrator.get_debate_state(debate_id)
            if not state or state.status in ("completed", "cancelled"):
                break

            round_data = await orchestrator.run_round(debate_id)
            if not round_data:
                break

            # Persist each round immediately so /status shows live progress
            await db.debates.update_one(
                {"debate_id": debate_id},
                {
                    "$set": {"status": "active", "current_round": state.current_round},
                    "$push": {
                        "rounds": {
                            "round_number": round_data.round_number,
                            "started_at": round_data.started_at,
                            "completed_at": round_data.completed_at,
                            "responses": [r.model_dump() for r in round_data.responses],
                        }
                    },
                },
            )

        # End debate and generate final rankings
        rankings = await orchestrator.end_debate(debate_id)
        await db.debates.update_one(
            {"debate_id": debate_id},
            {
                "$set": {
                    "status": "completed",
                    "final_rankings": [r.model_dump() for r in rankings],
                }
            },
        )
    except Exception as e:
        print(f"[AutoRun] debate {debate_id} background task failed: {e}")
        # Best-effort: try to finalise so the UI doesn't hang forever
        try:
            state = orchestrator.get_debate_state(debate_id)
            if state and state.status != "completed":
                rankings = await orchestrator.end_debate(debate_id)
                await db.debates.update_one(
                    {"debate_id": debate_id},
                    {"$set": {"status": "completed", "final_rankings": [r.model_dump() for r in rankings]}},
                )
        except Exception:
            pass


@router.post("/{debate_id}/auto-run")
async def auto_run_debate(debate_id: str, num_rounds: int = 3, background_tasks: BackgroundTasks = None):
    """
    Kick off automatic multi-round research as a background task.
    Returns 202 immediately; the frontend polls /status or listens to the
    WebSocket debate_complete event to know when results are ready.
    """
    orchestrator = get_debate_orchestrator()
    state = orchestrator.get_debate_state(debate_id)

    if not state:
        raise HTTPException(status_code=404, detail="Debate not found")

    if state.status == "completed":
        raise HTTPException(status_code=400, detail="Debate already completed")

    db = MongoDB.get_db()
    background_tasks.add_task(_run_auto_debate_bg, debate_id, num_rounds, orchestrator, db)

    return {
        "debate_id": debate_id,
        "status": "running",
        "num_rounds": num_rounds,
        "message": f"Auto-run started ({num_rounds} rounds). Watch the agent panel — results appear automatically when done.",
    }


@router.post("/{debate_id}/end", response_model=DebateCompleteResponse)
async def end_debate(debate_id: str):
    """
    End the debate and calculate final rankings.
    """
    orchestrator = get_debate_orchestrator()
    state = orchestrator.get_debate_state(debate_id)

    if not state:
        raise HTTPException(status_code=404, detail="Debate not found")

    # End the debate and get rankings
    rankings = await orchestrator.end_debate(debate_id)

    # Update database
    db = MongoDB.get_db()
    await db.debates.update_one(
        {"debate_id": debate_id},
        {
            "$set": {
                "status": "completed",
                "final_rankings": [r.model_dump() for r in rankings],
            }
        },
    )

    ranking_responses = [
        RankingResponse(
            agent_id=r.agent_id,
            agent_name=r.agent_name,
            personality=r.personality,
            rank=r.rank,
            score=r.score,
            votes_received=r.votes_received,
            final_response=r.final_response,
        )
        for r in rankings
    ]

    return DebateCompleteResponse(
        debate_id=debate_id,
        topic=state.topic,
        status="completed",
        total_rounds=len(state.rounds),
        rankings=ranking_responses,
    )


@router.get("/{debate_id}/status", response_model=DebateStatusResponse)
async def get_debate_status(debate_id: str):
    """
    Get the current status of a debate.
    """
    orchestrator = get_debate_orchestrator()
    state = orchestrator.get_debate_state(debate_id)

    if not state:
        # Try to get from database
        db = MongoDB.get_db()
        debate_doc = await db.debates.find_one({"debate_id": debate_id})
        if not debate_doc:
            raise HTTPException(status_code=404, detail="Debate not found")

        return DebateStatusResponse(
            debate_id=debate_id,
            topic=debate_doc["topic"],
            status=debate_doc["status"],
            current_round=debate_doc.get("current_round", 0),
            agents=[AgentStateResponse(**a) for a in debate_doc["agents"]],
            rounds=[],  # Simplified for stored debates
        )

    agents = [
        AgentStateResponse(
            id=a.id,
            name=a.name,
            personality=a.personality,
            status=a.status,
            current_round=a.current_round,
        )
        for a in orchestrator.get_agents(debate_id)
    ]

    rounds = []
    for r in state.rounds:
        responses = [
            AgentResponseData(
                agent_id=resp.agent_id,
                agent_name=resp.agent_name,
                personality=resp.personality,
                response=resp.response,
                sources=[SourceResponse(title=s.title, url=s.url) for s in resp.sources],
                confidence=resp.confidence,
                timestamp=resp.timestamp,
            )
            for resp in r.responses
        ]
        rounds.append(
            RoundResponse(
                round_number=r.round_number,
                started_at=r.started_at,
                completed_at=r.completed_at,
                responses=responses,
            )
        )

    return DebateStatusResponse(
        debate_id=debate_id,
        topic=state.topic,
        status=state.status,
        current_round=state.current_round,
        agents=agents,
        rounds=rounds,
    )


@router.delete("/{debate_id}", response_model=SuccessResponse)
async def cancel_debate(debate_id: str):
    """
    Cancel an active debate.
    """
    orchestrator = get_debate_orchestrator()

    if not orchestrator.cancel_debate(debate_id):
        raise HTTPException(status_code=404, detail="Debate not found")

    # Update database
    db = MongoDB.get_db()
    await db.debates.update_one(
        {"debate_id": debate_id},
        {"$set": {"status": "cancelled"}},
    )

    return SuccessResponse(success=True, message="Debate cancelled")


@router.get("/history", response_model=List[DebateStatusResponse])
async def get_debate_history(limit: int = 10, skip: int = 0):
    """
    Get list of past debates.
    """
    db = MongoDB.get_db()
    cursor = db.debates.find().sort("created_at", -1).skip(skip).limit(limit)

    debates = []
    async for doc in cursor:
        debates.append(
            DebateStatusResponse(
                debate_id=doc["debate_id"],
                topic=doc["topic"],
                status=doc["status"],
                current_round=doc.get("current_round", 0),
                agents=[AgentStateResponse(**a) for a in doc["agents"]],
                rounds=[],
            )
        )

    return debates


# ── Gap 2: Consensus / Disagreement Detection ─────────────────────────────────

@router.get("/{debate_id}/consensus", response_model=ConsensusReportResponse)
async def get_consensus(debate_id: str):
    """
    Get or generate the consensus/disagreement analysis for a debate.
    Uses LLM to find what all agents agree and disagree on.
    """
    orchestrator = get_debate_orchestrator()
    state = orchestrator.get_debate_state(debate_id)

    if not state:
        raise HTTPException(status_code=404, detail="Debate not found")

    # Return cached consensus if already generated
    if state.consensus_report:
        return ConsensusReportResponse(debate_id=debate_id, **{
            k: v for k, v in state.consensus_report.items()
            if k != "error"
        })

    # Generate fresh consensus
    report = await orchestrator.detect_consensus(debate_id)

    if not report:
        raise HTTPException(status_code=400, detail="Not enough data to generate consensus — run at least one round first")

    return ConsensusReportResponse(
        debate_id=debate_id,
        consensus_points=report.get("consensus_points", []),
        disagreement_points=report.get("disagreement_points", []),
        unique_insights=report.get("unique_insights", []),
        overall_verdict=report.get("overall_verdict", ""),
        confidence_level=report.get("confidence_level", "medium"),
        key_recommendation=report.get("key_recommendation", ""),
        round_number=report.get("round_number", 0),
        agent_count=report.get("agent_count", 0),
        generated_at=report.get("generated_at"),
    )


# ── Gap 9: User Feedback / Quality Evaluation ─────────────────────────────────

@router.post("/{debate_id}/feedback", response_model=FeedbackResponse)
async def submit_feedback(debate_id: str, request: FeedbackRequest):
    """
    Submit user feedback on a debate or specific agent response.
    Stored in MongoDB for quality evaluation and model improvement.
    """
    feedback_id = str(uuid.uuid4())
    feedback_doc = {
        "feedback_id": feedback_id,
        "debate_id": debate_id,
        "agent_id": request.agent_id,
        "rating": request.rating,
        "helpful": request.helpful,
        "comment": request.comment,
        "aspect": request.aspect,
        "created_at": datetime.utcnow(),
    }

    db = MongoDB.get_db()
    await db.feedback.insert_one(feedback_doc)

    return FeedbackResponse(
        feedback_id=feedback_id,
        debate_id=debate_id,
    )


@router.get("/{debate_id}/feedback")
async def get_debate_feedback(debate_id: str):
    """Get aggregated feedback statistics for a debate."""
    db = MongoDB.get_db()
    cursor = db.feedback.find({"debate_id": debate_id})

    feedback_list = []
    total_rating = 0
    helpful_count = 0
    total_count = 0

    async for doc in cursor:
        total_count += 1
        if doc.get("rating"):
            total_rating += doc["rating"]
        if doc.get("helpful") is True:
            helpful_count += 1
        feedback_list.append({
            "feedback_id": doc["feedback_id"],
            "agent_id": doc.get("agent_id"),
            "rating": doc.get("rating"),
            "helpful": doc.get("helpful"),
            "comment": doc.get("comment"),
            "aspect": doc.get("aspect"),
        })

    avg_rating = round(total_rating / total_count, 2) if total_count > 0 else None
    helpful_pct = round(helpful_count / total_count * 100, 1) if total_count > 0 else None

    return {
        "debate_id": debate_id,
        "total_feedback": total_count,
        "average_rating": avg_rating,
        "helpful_percentage": helpful_pct,
        "feedback": feedback_list,
    }
