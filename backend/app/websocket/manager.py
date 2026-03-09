from typing import Dict, List, Set, Any
from fastapi import WebSocket
import asyncio
import json

from app.websocket.events import (
    EventType,
    agent_thinking_event,
    tool_call_event,
    tool_result_event,
    agent_response_event,
    agent_status_event,
    round_complete_event,
    debate_complete_event,
    error_event,
    stream_token_event,
    agent_challenge_event,
    consensus_report_event,
    feedback_ack_event,
)
from app.agents.orchestrator import get_debate_orchestrator
from app.db.models import AgentResponse, Round, AgentRanking


class WebSocketManager:
    """
    Manages WebSocket connections for real-time debate streaming.
    Supports: thinking, tool calls, agent responses, streaming tokens,
    agent-to-agent challenges, consensus reports, and user feedback.
    """

    def __init__(self):
        # Map debate_id -> set of WebSocket connections
        self.active_connections: Dict[str, Set[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, debate_id: str):
        """Accept a new WebSocket connection."""
        await websocket.accept()

        if debate_id not in self.active_connections:
            self.active_connections[debate_id] = set()

        self.active_connections[debate_id].add(websocket)

        # Set up orchestrator callbacks for this debate
        self._setup_orchestrator_callbacks(debate_id)

    def disconnect(self, websocket: WebSocket, debate_id: str):
        """Remove a WebSocket connection."""
        if debate_id in self.active_connections:
            self.active_connections[debate_id].discard(websocket)
            if not self.active_connections[debate_id]:
                del self.active_connections[debate_id]

    async def broadcast(self, debate_id: str, message: Dict[str, Any]):
        """Broadcast a message to all connections for a debate."""
        if debate_id not in self.active_connections:
            return

        disconnected = set()
        for websocket in self.active_connections[debate_id]:
            try:
                await websocket.send_json(message)
            except Exception:
                disconnected.add(websocket)

        for ws in disconnected:
            self.active_connections[debate_id].discard(ws)

    async def send_to_socket(self, websocket: WebSocket, message: Dict[str, Any]):
        try:
            await websocket.send_json(message)
        except Exception as e:
            print(f"Error sending to WebSocket: {e}")

    def _setup_orchestrator_callbacks(self, debate_id: str):
        """Set up callbacks to stream orchestrator events to all connected clients."""
        orchestrator = get_debate_orchestrator()

        async def on_thinking(did: str, agent_id: str, thought: str):
            if did == debate_id:
                event = agent_thinking_event(did, agent_id, thought)
                await self.broadcast(did, event)

        async def on_tool_call(did: str, agent_id: str, tool: str, input: dict):
            if did == debate_id:
                event = tool_call_event(did, agent_id, tool, input)
                await self.broadcast(did, event)

        async def on_tool_result(did: str, agent_id: str, tool: str, result: str):
            if did == debate_id:
                event = tool_result_event(did, agent_id, tool, result)
                await self.broadcast(did, event)

        async def on_response(did: str, response: AgentResponse):
            if did == debate_id:
                event = agent_response_event(
                    did,
                    response.agent_id,
                    response.agent_name,
                    response.personality,
                    0,
                    response.response,
                    [{"title": s.title, "url": s.url} for s in response.sources],
                    response.confidence,
                )
                await self.broadcast(did, event)

        async def on_status(did: str, agent_id: str, status: str):
            if did == debate_id:
                event = agent_status_event(did, agent_id, status)
                await self.broadcast(did, event)

        async def on_round(did: str, round_num: int, round_data: Round):
            if did == debate_id:
                summary = f"Round {round_num} completed with {len(round_data.responses)} responses"
                event = round_complete_event(did, round_num, summary)
                await self.broadcast(did, event)

        async def on_complete(did: str, rankings: List[AgentRanking]):
            if did == debate_id:
                rankings_data = [
                    {
                        "agent_id": r.agent_id,
                        "agent_name": r.agent_name,
                        "personality": r.personality,
                        "rank": r.rank,
                        "score": r.score,
                        "votes_received": r.votes_received,
                    }
                    for r in rankings
                ]
                event = debate_complete_event(did, rankings_data)
                await self.broadcast(did, event)

        # Gap 5: Stream token callback
        async def on_stream_token(did: str, agent_id: str, token: str):
            if did == debate_id:
                event = stream_token_event(did, agent_id, token, is_final=False)
                await self.broadcast(did, event)

        # Gap 7: Agent challenge callback
        async def on_challenge(did: str, from_agent_id: str, to_agent_id: str, challenge: Dict):
            if did == debate_id:
                event = agent_challenge_event(did, from_agent_id, to_agent_id, challenge)
                await self.broadcast(did, event)

        # Gap 2: Consensus report callback
        async def on_consensus(did: str, report: Dict):
            if did == debate_id:
                event = consensus_report_event(did, report)
                await self.broadcast(did, event)

        # Register all callbacks with orchestrator
        orchestrator.on_agent_thinking = on_thinking
        orchestrator.on_agent_tool_call = on_tool_call
        orchestrator.on_agent_tool_result = on_tool_result
        orchestrator.on_agent_response = on_response
        orchestrator.on_agent_status_change = on_status
        orchestrator.on_round_complete = on_round
        orchestrator.on_debate_complete = on_complete
        orchestrator.on_stream_token = on_stream_token
        orchestrator.on_challenge = on_challenge
        orchestrator.on_consensus = on_consensus

    async def handle_message(self, debate_id: str, message: Dict[str, Any]):
        """Handle incoming WebSocket messages from clients."""
        event_type = message.get("type")
        orchestrator = get_debate_orchestrator()

        try:
            if event_type == EventType.START_ROUND.value:
                asyncio.create_task(orchestrator.run_round(debate_id))

            elif event_type == EventType.PAUSE_AGENT.value:
                agent_id = message.get("agent_id")
                if agent_id:
                    orchestrator.pause_agent(debate_id, agent_id)

            elif event_type == EventType.RESUME_AGENT.value:
                agent_id = message.get("agent_id")
                if agent_id:
                    orchestrator.resume_agent(debate_id, agent_id)

            elif event_type == EventType.STOP_AGENT.value:
                agent_id = message.get("agent_id")
                if agent_id:
                    orchestrator.stop_agent(debate_id, agent_id)

            elif event_type == EventType.END_DEBATE.value:
                asyncio.create_task(orchestrator.end_debate(debate_id))

            elif event_type == EventType.SUBMIT_FEEDBACK.value:
                # Gap 9: Handle feedback submitted via WebSocket
                await self._handle_feedback(debate_id, message, orchestrator)

            else:
                await self.broadcast(
                    debate_id,
                    error_event(debate_id, f"Unknown event type: {event_type}"),
                )

        except Exception as e:
            await self.broadcast(debate_id, error_event(debate_id, str(e)))

    async def _handle_feedback(self, debate_id: str, message: Dict, orchestrator):
        """Gap 9: Save user feedback to database."""
        try:
            from app.db.mongodb import MongoDB
            import uuid

            feedback_id = str(uuid.uuid4())
            feedback_doc = {
                "feedback_id": feedback_id,
                "debate_id": debate_id,
                "agent_id": message.get("agent_id"),
                "rating": message.get("rating"),          # 1-5 stars
                "helpful": message.get("helpful"),         # True/False
                "comment": message.get("comment", ""),
                "created_at": __import__("datetime").datetime.utcnow(),
            }

            db = MongoDB.get_db()
            await db.feedback.insert_one(feedback_doc)

            # Emit acknowledgement
            event = feedback_ack_event(debate_id, feedback_id)
            await self.broadcast(debate_id, event)

        except Exception as e:
            print(f"[Feedback] Save failed: {e}")

    def get_connection_count(self, debate_id: str) -> int:
        return len(self.active_connections.get(debate_id, set()))

    def get_all_debates(self) -> List[str]:
        return list(self.active_connections.keys())


# Global WebSocket manager instance
ws_manager = WebSocketManager()


def get_websocket_manager() -> WebSocketManager:
    return ws_manager
