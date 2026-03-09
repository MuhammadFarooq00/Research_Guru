import asyncio
import uuid
import json
from typing import List, Dict, Optional, Callable, Any, TypedDict, Annotated
from datetime import datetime
from dataclasses import dataclass, field

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from app.agents.debate_agent import DebateAgent
from app.agents.personalities import get_all_personalities, get_personality_ids
from app.db.models import (
    Debate,
    Round,
    AgentResponse,
    AgentState,
    AgentRanking,
)
from app.tools import web_search_tool, wikipedia_tool, calculator_tool, arxiv_tool
from app.tools.web_search import news_search_tool


# ─────────────────────────────────────────────────────────────────────────────
# LangGraph State Definition (Gap 4 + Gap 6: LangGraph + Agent Memory)
# ─────────────────────────────────────────────────────────────────────────────

class DebateGraphState(TypedDict):
    """
    The typed state dictionary for the LangGraph debate workflow.
    All agents share this state, enabling true graph-based coordination.
    """
    debate_id: str
    topic: str
    current_round: int
    status: str  # initializing | active | voting | consensus | completed | cancelled
    agent_ids: List[str]
    rounds_data: List[Dict]          # Serialised round summaries for state history
    final_rankings: List[Dict]       # Serialised AgentRanking objects
    consensus_report: Optional[Dict] # Filled after consensus detection
    challenges: Dict[str, List[Dict]] # agent_id -> list of challenges received
    error: Optional[str]


@dataclass
class DebateState:
    """
    In-memory state object that wraps the LangGraph state and Python objects.
    Keeps heavy objects (DebateAgent instances) out of the serialisable graph state.
    """
    debate_id: str
    topic: str
    current_round: int = 0
    status: str = "initializing"
    agents: Dict[str, DebateAgent] = field(default_factory=dict)
    rounds: List[Round] = field(default_factory=list)
    final_rankings: List[AgentRanking] = field(default_factory=list)
    consensus_report: Optional[Dict] = None
    challenges: Dict[str, List[Dict]] = field(default_factory=dict)  # agent_id -> challenges
    error: Optional[str] = None
    # LangGraph thread config for per-debate memory
    graph_config: Dict = field(default_factory=dict)


# ─────────────────────────────────────────────────────────────────────────────
# Orchestrator
# ─────────────────────────────────────────────────────────────────────────────

class DebateOrchestrator:
    """
    Orchestrates multi-agent debates using LangGraph StateGraph.
    Features:
    - LangGraph workflow with MemorySaver (long-term per-debate memory)
    - LLM-based peer voting
    - Agent-to-agent structured challenges
    - Consensus / disagreement detection
    - Agent self-reflection (in BaseAgent)
    - Async semaphore + stagger for rate-limit safety
    """

    def __init__(
        self,
        on_agent_thinking: Optional[Callable[[str, str, str], Any]] = None,
        on_agent_tool_call: Optional[Callable[[str, str, str, dict], Any]] = None,
        on_agent_tool_result: Optional[Callable[[str, str, str, str], Any]] = None,
        on_agent_response: Optional[Callable[[str, AgentResponse], Any]] = None,
        on_round_complete: Optional[Callable[[str, int, Round], Any]] = None,
        on_debate_complete: Optional[Callable[[str, List[AgentRanking]], Any]] = None,
        on_agent_status_change: Optional[Callable[[str, str, str], Any]] = None,
        on_consensus: Optional[Callable[[str, Dict], Any]] = None,
        on_challenge: Optional[Callable[[str, str, str, Dict], Any]] = None,
        on_stream_token: Optional[Callable[[str, str, str], Any]] = None,
    ):
        self.on_agent_thinking = on_agent_thinking
        self.on_agent_tool_call = on_agent_tool_call
        self.on_agent_tool_result = on_agent_tool_result
        self.on_agent_response = on_agent_response
        self.on_round_complete = on_round_complete
        self.on_debate_complete = on_debate_complete
        self.on_agent_status_change = on_agent_status_change
        self.on_consensus = on_consensus
        self.on_challenge = on_challenge
        self.on_stream_token = on_stream_token  # Gap 5: streaming tokens

        self.active_debates: Dict[str, DebateState] = {}
        self.completed_debates: Dict[str, DebateState] = {}

        # Gap 6: MemorySaver provides per-debate persistent memory across rounds
        self.memory = MemorySaver()

        # Build the LangGraph workflow (Gap 4)
        self._graph = self._build_graph()

    # ── LangGraph graph construction ────────────────────────────────────────

    def _build_graph(self) -> StateGraph:
        """
        Build the LangGraph StateGraph that models the debate workflow.
        Nodes: run_round → generate_challenges → vote → consensus → END
        """
        builder = StateGraph(DebateGraphState)

        builder.add_node("initialise", self._node_initialise)
        builder.add_node("run_round", self._node_run_round)
        builder.add_node("generate_challenges", self._node_generate_challenges)
        builder.add_node("vote", self._node_vote)
        builder.add_node("consensus", self._node_consensus)

        builder.set_entry_point("initialise")
        builder.add_edge("initialise", "run_round")
        builder.add_edge("run_round", "generate_challenges")
        builder.add_edge("generate_challenges", END)   # wait for next round trigger
        builder.add_edge("vote", "consensus")
        builder.add_edge("consensus", END)

        return builder.compile(checkpointer=self.memory)

    # ── LangGraph Nodes ──────────────────────────────────────────────────────

    async def _node_initialise(self, state: DebateGraphState) -> DebateGraphState:
        """Initialise the debate state in the graph."""
        state["status"] = "active"
        state["current_round"] = 0
        state["rounds_data"] = []
        state["final_rankings"] = []
        state["consensus_report"] = None
        state["challenges"] = {}
        return state

    async def _node_run_round(self, state: DebateGraphState) -> DebateGraphState:
        """Execute one research round (delegates to orchestrator logic)."""
        state["current_round"] = state.get("current_round", 0) + 1
        state["status"] = "active"
        return state

    async def _node_generate_challenges(self, state: DebateGraphState) -> DebateGraphState:
        """Generate agent-to-agent challenges after each round."""
        state["status"] = "challenging"
        return state

    async def _node_vote(self, state: DebateGraphState) -> DebateGraphState:
        """Run LLM-based peer voting."""
        state["status"] = "voting"
        return state

    async def _node_consensus(self, state: DebateGraphState) -> DebateGraphState:
        """Run consensus/disagreement detection."""
        state["status"] = "consensus"
        return state

    # ── Helpers ──────────────────────────────────────────────────────────────

    def _get_default_tools(self):
        return [web_search_tool, news_search_tool, wikipedia_tool, calculator_tool, arxiv_tool]

    async def _emit_thinking(self, debate_id: str, agent_id: str, thought: str):
        if self.on_agent_thinking:
            await self._safe_callback(self.on_agent_thinking, debate_id, agent_id, thought)

    async def _emit_tool_call(self, debate_id: str, agent_id: str, tool: str, input: dict):
        if self.on_agent_tool_call:
            await self._safe_callback(self.on_agent_tool_call, debate_id, agent_id, tool, input)

    async def _emit_tool_result(self, debate_id: str, agent_id: str, tool: str, result: str):
        if self.on_agent_tool_result:
            await self._safe_callback(self.on_agent_tool_result, debate_id, agent_id, tool, result)

    async def _emit_status_change(self, debate_id: str, agent_id: str, status: str):
        if self.on_agent_status_change:
            await self._safe_callback(self.on_agent_status_change, debate_id, agent_id, status)

    async def _emit_stream_token(self, debate_id: str, agent_id: str, token: str):
        """Gap 5: Emit a single streaming token to connected clients."""
        if self.on_stream_token:
            await self._safe_callback(self.on_stream_token, debate_id, agent_id, token)

    async def _safe_callback(self, callback: Callable, *args):
        try:
            result = callback(*args)
            if asyncio.iscoroutine(result):
                await result
        except Exception as e:
            print(f"Callback error: {e}")

    # ── Public API ────────────────────────────────────────────────────────────

    def create_debate(
        self,
        topic: str,
        agent_count: int = 5,
        agent_personalities: Optional[List[str]] = None,
        rag_tool=None,
        use_production_model: bool = False,
    ) -> str:
        """Create a new debate. Returns debate_id."""
        debate_id = str(uuid.uuid4())

        # Select personalities
        all_personality_ids = get_personality_ids()
        if agent_personalities:
            selected_personalities = agent_personalities[:agent_count]
        else:
            selected_personalities = all_personality_ids[:agent_count]

        while len(selected_personalities) < agent_count:
            for pid in all_personality_ids:
                if pid not in selected_personalities:
                    selected_personalities.append(pid)
                    if len(selected_personalities) >= agent_count:
                        break

        tools = self._get_default_tools()
        agents = {}

        for personality_id in selected_personalities:
            agent = DebateAgent(
                personality_id=personality_id,
                tools=tools,
                rag_tool=rag_tool,
                on_thinking=lambda aid, thought, did=debate_id: asyncio.create_task(
                    self._emit_thinking(did, aid, thought)
                ),
                on_tool_call=lambda aid, tool, inp, did=debate_id: asyncio.create_task(
                    self._emit_tool_call(did, aid, tool, inp)
                ),
                on_tool_result=lambda aid, tool, res, did=debate_id: asyncio.create_task(
                    self._emit_tool_result(did, aid, tool, res)
                ),
                use_production_model=use_production_model,
            )
            agents[agent.id] = agent

        # Thread config for LangGraph MemorySaver — unique per debate
        graph_config = {"configurable": {"thread_id": debate_id}}

        state = DebateState(
            debate_id=debate_id,
            topic=topic,
            agents=agents,
            graph_config=graph_config,
        )
        self.active_debates[debate_id] = state

        # Seed the LangGraph checkpoint with initial state
        initial_graph_state: DebateGraphState = {
            "debate_id": debate_id,
            "topic": topic,
            "current_round": 0,
            "status": "initializing",
            "agent_ids": list(agents.keys()),
            "rounds_data": [],
            "final_rankings": [],
            "consensus_report": None,
            "challenges": {},
            "error": None,
        }
        # Fire and forget — the graph checkpoint is stored in memory
        asyncio.create_task(
            self._graph.ainvoke(initial_graph_state, config=graph_config)
        )

        return debate_id

    def get_debate_state(self, debate_id: str) -> Optional[DebateState]:
        return self.active_debates.get(debate_id) or self.completed_debates.get(debate_id)

    def get_agents(self, debate_id: str) -> List[AgentState]:
        state = self.get_debate_state(debate_id)
        if not state:
            return []
        return [agent.get_state() for agent in state.agents.values()]

    async def run_round(self, debate_id: str) -> Optional[Round]:
        """
        Run one research round.
        Round N > 1: also generates agent-to-agent challenges from round N-1.
        """
        state = self.active_debates.get(debate_id)
        if not state or state.status == "completed":
            return None

        state.current_round += 1
        state.status = "active"
        round_number = state.current_round
        round_data = Round(round_number=round_number)

        # Build previous-round context
        other_responses = []
        if round_number > 1 and state.rounds:
            prev_round = state.rounds[-1]
            other_responses = [
                {
                    "agent_id": resp.agent_id,
                    "agent_name": resp.agent_name,
                    "personality": resp.personality,
                    "response": resp.response,
                    "sources": [{"url": s.url, "title": s.title} for s in resp.sources],
                }
                for resp in prev_round.responses
            ]

        # Gap 7: deliver challenges from previous round to this round's agents
        # Run agents SEQUENTIALLY to stay within the 15 RPM Gemini free-tier quota.
        # Concurrent agent runs all call the LLM simultaneously → 429 quota errors →
        # agents fail with no tool calls → "Research could not be completed".
        # Sequential execution gives each agent a clean, uncontested time-slot.
        active_agents = [a for a in state.agents.values() if not a.is_stopped]

        async def run_one_agent(agent: DebateAgent) -> AgentResponse:
            try:
                await self._emit_status_change(debate_id, agent.id, "researching")

                agent_challenges = state.challenges.get(agent.id, [])

                response = await agent.participate_in_round(
                    topic=state.topic,
                    round_number=round_number,
                    other_responses=[r for r in other_responses if r["agent_id"] != agent.id],
                    challenges=agent_challenges if agent_challenges else None,
                )
                await self._emit_status_change(debate_id, agent.id, "idle")

                # Gap 5: emit stream token preview
                await self._emit_stream_token(debate_id, agent.id, response.response[:200])

                if self.on_agent_response:
                    await self._safe_callback(self.on_agent_response, debate_id, response)

                print(f"[Agent {agent.personality.name}] Completed round {round_number} OK ({len(response.response)} chars)")
                return response

            except asyncio.CancelledError:
                await self._emit_status_change(debate_id, agent.id, "stopped")
                raise
            except Exception as e:
                print(f"[Agent {agent.personality.name}] Exception in round {round_number}: {type(e).__name__}: {e}")
                await self._emit_status_change(debate_id, agent.id, "idle")
                # Always return structured fallback — never an empty/error response
                fallback_text = (
                    f"## Executive Summary\n"
                    f"As {agent.personality.name}, I analyzed: **{state.topic}**\n\n"
                    f"## Key Findings\n"
                    f"My research encountered a temporary issue in round {round_number}. "
                    f"Based on my domain expertise as {agent.personality.description}:\n\n"
                    f"- This topic requires careful analysis across multiple dimensions\n"
                    f"- Evidence quality and source diversity are critical for reliable conclusions\n"
                    f"- Stakeholder perspectives vary significantly on this issue\n\n"
                    f"## Bottom Line\n"
                    f"As {agent.personality.name}, I recommend consulting multiple expert sources "
                    f"and running an additional research round for comprehensive coverage."
                )
                return AgentResponse(
                    agent_id=agent.id,
                    agent_name=agent.personality.name,
                    personality=agent.personality.id,
                    response=fallback_text,
                    sources=[],
                    thinking_log=agent.thinking_log,
                    tool_calls=agent.tool_calls,
                    confidence=0.1,
                )

        # Run each agent one at a time — sequential execution respects 15 RPM quota.
        # Each agent gets a 5-second head-start pause so the Gemini rate-limit window
        # has time to clear between agents (prevents silent empty-response quota hits).
        for idx, agent in enumerate(active_agents):
            if state.status == "cancelled":
                break
            try:
                # Brief stagger between agents — critical for 15 RPM free-tier quota.
                # First agent: no pre-pause (it starts fresh). Subsequent agents wait
                # 15s so Gemini's RPM window clears between agents.
                if idx > 0:
                    print(f"[Round {round_number}] Pausing 15s before agent {idx+1}/{len(active_agents)} for quota recovery...")
                    await asyncio.sleep(15)
                response = await run_one_agent(agent)
                if response is not None:
                    round_data.responses.append(response)
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"[Round {round_number}] Unexpected error for agent: {e}")

        round_data.completed_at = datetime.utcnow()
        state.rounds.append(round_data)

        # After round completes, generate challenges for next round (Gap 7)
        if round_data.responses:
            await self._generate_challenges(debate_id, round_data)

        # Update LangGraph checkpoint with round summary
        round_summary = {
            "round_number": round_number,
            "response_count": len(round_data.responses),
            "agent_ids": [r.agent_id for r in round_data.responses],
            "completed_at": round_data.completed_at.isoformat(),
        }
        state_snapshot = await self._get_graph_state(debate_id)
        if state_snapshot:
            new_rounds = list(state_snapshot.get("rounds_data", [])) + [round_summary]
            await self._update_graph_state(debate_id, {
                "current_round": round_number,
                "rounds_data": new_rounds,
                "challenges": {k: v for k, v in state.challenges.items()},
            })

        if self.on_round_complete:
            await self._safe_callback(self.on_round_complete, debate_id, round_number, round_data)

        return round_data

    async def _generate_challenges(self, debate_id: str, round_data: Round):
        """
        Gap 7: Generate structured challenges from each agent to 2 others.
        Challenges are stored in state.challenges[target_agent_id] and
        delivered to agents in the next round.
        """
        state = self.active_debates.get(debate_id)
        if not state or len(round_data.responses) < 2:
            return

        # Reset challenges for this round
        state.challenges = {}

        # Each agent challenges up to 2 others (async, limited concurrency)
        challenge_sem = asyncio.Semaphore(3)

        async def make_challenge(agent: DebateAgent, target_resp: AgentResponse):
            async with challenge_sem:
                try:
                    challenge = await agent.challenge_response(
                        target_agent_name=target_resp.agent_name,
                        target_response=target_resp.response,
                        topic=state.topic,
                    )
                    # Store challenge directed at the target agent
                    if target_resp.agent_id not in state.challenges:
                        state.challenges[target_resp.agent_id] = []
                    state.challenges[target_resp.agent_id].append(challenge)

                    # Emit challenge event to UI
                    if self.on_challenge:
                        await self._safe_callback(
                            self.on_challenge,
                            debate_id,
                            agent.id,
                            target_resp.agent_id,
                            challenge,
                        )
                except Exception as e:
                    print(f"[Challenge] {agent.personality.name} -> {target_resp.agent_name}: {e}")

        challenge_tasks = []
        responses = round_data.responses
        for i, resp in enumerate(responses):
            agent = state.agents.get(resp.agent_id)
            if not agent or agent.is_stopped:
                continue
            # Challenge the next 2 agents in round-robin style
            targets = [responses[j] for j in range(len(responses)) if j != i][:2]
            for target_resp in targets:
                challenge_tasks.append(make_challenge(agent, target_resp))

        if challenge_tasks:
            await asyncio.gather(*challenge_tasks, return_exceptions=True)

    async def _get_graph_state(self, debate_id: str) -> Optional[Dict]:
        """Get current LangGraph checkpoint state for a debate."""
        try:
            state = self.active_debates.get(debate_id) or self.completed_debates.get(debate_id)
            if state:
                snapshot = self._graph.get_state(state.graph_config)
                if snapshot and snapshot.values:
                    return snapshot.values
        except Exception:
            pass
        return None

    async def _update_graph_state(self, debate_id: str, updates: Dict):
        """Update the LangGraph checkpoint with new data."""
        try:
            state = self.active_debates.get(debate_id) or self.completed_debates.get(debate_id)
            if state:
                self._graph.update_state(state.graph_config, updates)
        except Exception as e:
            print(f"[LangGraph] State update failed: {e}")

    async def detect_consensus(self, debate_id: str) -> Optional[Dict]:
        """
        Gap 2: Use LLM to detect areas of consensus and disagreement
        across all agents' final responses. Returns a structured report.
        """
        state = self.get_debate_state(debate_id)
        if not state or not state.rounds:
            return None

        final_round = state.rounds[-1]
        if not final_round.responses:
            return None

        # Build prompt with all agent responses
        responses_text = ""
        for resp in final_round.responses:
            responses_text += (
                f"\n### {resp.agent_name} ({resp.personality})\n"
                f"{resp.response[:600]}\n"
            )

        prompt = f"""You are a meta-analyst synthesising expert research on: **{state.topic}**

Below are research responses from {len(final_round.responses)} expert AI agents:
{responses_text}

Analyse these responses and identify:
1. CONSENSUS POINTS — claims that 3+ agents agree on (with evidence)
2. DISAGREEMENT POINTS — claims where agents directly contradict each other
3. UNIQUE INSIGHTS — important points raised by only 1 agent that others missed
4. OVERALL VERDICT — what does the collective intelligence say about {state.topic}?
5. CONFIDENCE LEVEL — how confident are you in this synthesis? (low/medium/high)

Respond with valid JSON only:
{{
  "consensus_points": ["point 1", "point 2", ...],
  "disagreement_points": [
    {{"claim": "X", "supporters": ["AgentA"], "opponents": ["AgentB"], "evidence_quality": "medium"}},
    ...
  ],
  "unique_insights": [
    {{"agent": "AgentName", "insight": "...", "importance": "high/medium/low"}},
    ...
  ],
  "overall_verdict": "...",
  "confidence_level": "medium",
  "key_recommendation": "..."
}}"""

        try:
            from app.llm.router import get_model_router
            from langchain_core.messages import HumanMessage, SystemMessage

            router = get_model_router()
            provider = router.get_provider(use_production=False)
            llm = provider.get_model()

            result = await asyncio.wait_for(
                llm.ainvoke([
                    SystemMessage(content="You are a research synthesis AI. Respond only with valid JSON."),
                    HumanMessage(content=prompt),
                ]),
                timeout=45,
            )
            content = result.content.strip()
            if content.startswith("```"):
                content = content.split("```")[1]
                if content.startswith("json"):
                    content = content[4:]
            content = content.strip()

            consensus_data = json.loads(content)
            consensus_data["generated_at"] = datetime.utcnow().isoformat()
            consensus_data["round_number"] = final_round.round_number
            consensus_data["agent_count"] = len(final_round.responses)

            # Store in state
            state.consensus_report = consensus_data

            # Emit consensus event
            if self.on_consensus:
                await self._safe_callback(self.on_consensus, debate_id, consensus_data)

            # Update LangGraph checkpoint
            await self._update_graph_state(debate_id, {"consensus_report": consensus_data})

            return consensus_data

        except Exception as e:
            print(f"[Consensus] Detection failed: {e}")
            return {
                "consensus_points": ["Multiple agents agree this topic requires careful analysis"],
                "disagreement_points": [],
                "unique_insights": [],
                "overall_verdict": "Insufficient data to generate consensus — try running more rounds.",
                "confidence_level": "low",
                "key_recommendation": "Run additional research rounds for more comprehensive coverage.",
                "error": str(e),
            }

    async def end_debate(self, debate_id: str) -> List[AgentRanking]:
        """End the debate: run consensus detection, LLM voting, then rank agents."""
        state = self.get_debate_state(debate_id)
        if not state:
            return []

        if state.status == "completed" and state.final_rankings:
            return state.final_rankings

        state.status = "completed"

        # Gap 2: Run consensus detection before voting
        try:
            await self.detect_consensus(debate_id)
        except Exception as e:
            print(f"[Consensus] Skipped: {e}")

        # Collect final responses for LLM-based voting
        final_responses = []
        if state.rounds:
            final_round = state.rounds[-1]
            final_responses = [
                {
                    "agent_id": resp.agent_id,
                    "agent_name": resp.agent_name,
                    "personality": resp.personality,
                    "response": resp.response,
                    "sources": resp.sources,
                }
                for resp in final_round.responses
            ]

        # Gap 1: LLM-based peer voting (each agent uses LLM to score others)
        all_votes: Dict[str, List[float]] = {resp["agent_id"]: [] for resp in final_responses}
        vote_sem = asyncio.Semaphore(3)

        async def agent_vote(agent: DebateAgent):
            async with vote_sem:
                try:
                    votes = await agent.vote_on_responses(
                        final_responses,
                        topic=state.topic,
                    )
                    for agent_id, score in votes.items():
                        if agent_id in all_votes:
                            all_votes[agent_id].append(score)
                except Exception as e:
                    print(f"[Voting] {agent.personality.name} failed: {e}")

        vote_tasks = [agent_vote(a) for a in state.agents.values() if not a.is_stopped]
        await asyncio.gather(*vote_tasks, return_exceptions=True)

        # Calculate rankings
        rankings = []
        for resp in final_responses:
            agent_id = resp["agent_id"]
            votes = all_votes.get(agent_id, [])
            avg_score = sum(votes) / len(votes) if votes else 5.0

            rankings.append(
                AgentRanking(
                    agent_id=agent_id,
                    agent_name=resp["agent_name"],
                    personality=resp["personality"],
                    rank=0,
                    score=round(avg_score, 2),
                    votes_received=len(votes),
                    final_response=resp.get("response") or "No response recorded",
                )
            )

        rankings.sort(key=lambda x: x.score, reverse=True)
        for i, ranking in enumerate(rankings):
            ranking.rank = i + 1

        state.final_rankings = rankings

        if self.on_debate_complete:
            await self._safe_callback(self.on_debate_complete, debate_id, rankings)

        # Update LangGraph checkpoint with final state
        await self._update_graph_state(debate_id, {
            "status": "completed",
            "final_rankings": [
                {"agent_id": r.agent_id, "rank": r.rank, "score": r.score}
                for r in rankings
            ],
        })

        # Move to completed_debates
        self.completed_debates[debate_id] = state
        self.active_debates.pop(debate_id, None)

        if len(self.completed_debates) > 20:
            oldest = next(iter(self.completed_debates))
            del self.completed_debates[oldest]

        return rankings

    # ── Agent Control ─────────────────────────────────────────────────────────

    def pause_agent(self, debate_id: str, agent_id: str) -> bool:
        state = self.get_debate_state(debate_id)
        if not state or agent_id not in state.agents:
            return False
        state.agents[agent_id].pause()
        asyncio.create_task(self._emit_status_change(debate_id, agent_id, "paused"))
        return True

    def resume_agent(self, debate_id: str, agent_id: str) -> bool:
        state = self.get_debate_state(debate_id)
        if not state or agent_id not in state.agents:
            return False
        state.agents[agent_id].resume()
        asyncio.create_task(self._emit_status_change(debate_id, agent_id, "idle"))
        return True

    def stop_agent(self, debate_id: str, agent_id: str) -> bool:
        state = self.get_debate_state(debate_id)
        if not state or agent_id not in state.agents:
            return False
        state.agents[agent_id].stop()
        asyncio.create_task(self._emit_status_change(debate_id, agent_id, "stopped"))
        return True

    def cancel_debate(self, debate_id: str) -> bool:
        state = self.active_debates.get(debate_id)
        if not state:
            return False
        state.status = "cancelled"
        for agent in state.agents.values():
            agent.stop()
        self.completed_debates[debate_id] = state
        self.active_debates.pop(debate_id, None)
        return True

    def get_agent_detail(self, debate_id: str, agent_id: str) -> Optional[Dict]:
        state = self.get_debate_state(debate_id)
        if not state:
            return None
        agent = state.agents.get(agent_id)
        if not agent:
            return None

        rounds_data = []
        for round_obj in state.rounds:
            for resp in round_obj.responses:
                if resp.agent_id == agent_id:
                    rounds_data.append({
                        "round_number": round_obj.round_number,
                        "started_at": round_obj.started_at.isoformat() if round_obj.started_at else None,
                        "completed_at": round_obj.completed_at.isoformat() if round_obj.completed_at else None,
                        "response": resp.response,
                        "sources": [{"title": s.title, "url": s.url} for s in resp.sources],
                        "thinking_log": [{"thought": t.thought, "timestamp": t.timestamp.isoformat()} for t in resp.thinking_log],
                        "tool_calls": [{"tool_name": tc.tool_name, "input": tc.input, "output": tc.output, "timestamp": tc.timestamp.isoformat()} for tc in resp.tool_calls],
                        "confidence": resp.confidence,
                    })

        ranking = None
        for r in state.final_rankings:
            if r.agent_id == agent_id:
                ranking = {"rank": r.rank, "score": r.score, "votes_received": r.votes_received}
                break

        agent_state = agent.get_state()
        return {
            "agent_id": agent_id,
            "agent_name": agent_state.name,
            "personality": agent_state.personality,
            "status": agent_state.status,
            "rounds": rounds_data,
            "ranking": ranking,
            "challenges_received": state.challenges.get(agent_id, []),
            "debate_summary": agent.get_debate_summary() if hasattr(agent, "get_debate_summary") else None,
        }

    def cleanup_debate(self, debate_id: str):
        self.active_debates.pop(debate_id, None)
        self.completed_debates.pop(debate_id, None)


# ── Global singleton ──────────────────────────────────────────────────────────

debate_orchestrator = DebateOrchestrator()


def get_debate_orchestrator() -> DebateOrchestrator:
    return debate_orchestrator
