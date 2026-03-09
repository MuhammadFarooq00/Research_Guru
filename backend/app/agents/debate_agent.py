import asyncio
import json
from typing import List, Optional, Callable, Any, Dict
from langchain_core.tools import BaseTool
from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.base_agent import BaseAgent
from app.db.models import AgentResponse


class DebateAgent(BaseAgent):
    """
    Specialized agent for participating in debates.
    Extends BaseAgent with debate-specific functionality.
    """

    def __init__(
        self,
        personality_id: str,
        tools: List[BaseTool],
        rag_tool: Optional[BaseTool] = None,
        on_thinking: Optional[Callable[[str, str], Any]] = None,
        on_tool_call: Optional[Callable[[str, str, dict], Any]] = None,
        on_tool_result: Optional[Callable[[str, str, str], Any]] = None,
        use_production_model: bool = False,
    ):
        # Add RAG tool if provided
        all_tools = list(tools)
        if rag_tool:
            all_tools.append(rag_tool)

        super().__init__(
            personality_id=personality_id,
            tools=all_tools,
            on_thinking=on_thinking,
            on_tool_call=on_tool_call,
            on_tool_result=on_tool_result,
            use_production_model=use_production_model,
        )

        self.rag_tool = rag_tool
        self.debate_history: List[AgentResponse] = []
        # Track received challenges from other agents
        self.received_challenges: List[Dict] = []

    async def participate_in_round(
        self,
        topic: str,
        round_number: int,
        other_responses: List[Dict] = None,
        challenges: List[Dict] = None,
    ) -> AgentResponse:
        """
        Participate in a debate round.
        challenges: structured challenges from other agents directed at this agent.
        """
        await self._emit_thinking(
            f"Round {round_number}: Preparing to {'research the topic' if round_number == 1 else 'respond to other agents'}"
        )

        # Store any incoming challenges for context-building
        if challenges:
            self.received_challenges.extend(challenges)

        response = await self.research_and_respond(
            topic, round_number, other_responses, challenges
        )
        self.debate_history.append(response)

        return response

    async def vote_on_responses(
        self,
        all_responses: List[Dict],
        topic: str = "",
    ) -> Dict[str, float]:
        """
        Use LLM to evaluate and score other agents' responses.
        Returns a dict mapping agent_id to score (0-10).
        Falls back to heuristic scoring if LLM evaluation fails.
        """
        votes = {}

        # Filter out own response
        others = [r for r in all_responses if r["agent_id"] != self.id]
        if not others:
            return votes

        # Build evaluation prompt
        responses_text = ""
        for i, resp in enumerate(others):
            source_count = len(resp.get("sources", []))
            resp_preview = resp.get("response", "")[:800]
            responses_text += (
                f"\n### Researcher {i+1}: {resp.get('agent_name', 'Unknown')} "
                f"(ID: {resp['agent_id'][:8]})\n"
                f"Sources cited: {source_count}\n"
                f"Response excerpt:\n{resp_preview}\n"
            )

        eval_prompt = f"""You are {self.personality.name} ({self.personality.description}).

You must evaluate the research responses from other expert researchers on the topic:
**{topic}**

{responses_text}

Rate each researcher on a scale of 0-10 based on:
- Accuracy and depth of analysis (0-4 points)
- Quality and number of sources (0-2 points)
- Relevance to the topic and actionable insights (0-2 points)
- Clarity and structure of response (0-2 points)

Respond ONLY with valid JSON in this exact format (no markdown, no explanation):
{{
  "scores": [
    {{"agent_id": "<first 8 chars of ID>", "score": 7.5, "reason": "brief reason"}},
    ...
  ]
}}"""

        try:
            provider = self.model_router.get_provider(use_production=False)
            llm = provider.get_model()

            result = await asyncio.wait_for(
                llm.ainvoke([
                    SystemMessage(content="You are a research quality evaluator. Respond only with valid JSON."),
                    HumanMessage(content=eval_prompt),
                ]),
                timeout=30,
            )

            content = result.content.strip()
            # Clean markdown code blocks if present
            if content.startswith("```"):
                content = content.split("```")[1]
                if content.startswith("json"):
                    content = content[4:]
            content = content.strip()

            parsed = json.loads(content)
            for item in parsed.get("scores", []):
                short_id = item.get("agent_id", "")
                score = float(item.get("score", 5.0))
                # Match short ID back to full agent ID
                for resp in others:
                    if resp["agent_id"].startswith(short_id) or resp["agent_id"][:8] == short_id:
                        votes[resp["agent_id"]] = min(max(score, 0.0), 10.0)
                        break

        except Exception as e:
            print(f"[{self.personality.name}] LLM voting failed: {e}, falling back to heuristic")
            # Heuristic fallback
            for resp in others:
                score = 5.0
                score += min(len(resp.get("sources", [])) * 0.5, 2.0)
                resp_len = len(resp.get("response", ""))
                if resp_len > 500:
                    score += 1.0
                if resp_len > 1000:
                    score += 0.5
                votes[resp["agent_id"]] = min(score, 10.0)

        return votes

    async def challenge_response(
        self,
        target_agent_name: str,
        target_response: str,
        topic: str,
    ) -> Dict:
        """
        Generate a structured challenge/critique of another agent's response.
        This enables true agent-to-agent communication.
        """
        challenge_prompt = f"""You are {self.personality.name} ({self.personality.description}).

Review this research response by {target_agent_name} on the topic: **{topic}**

THEIR RESPONSE:
{target_response[:600]}

As {self.personality.name}, identify:
1. One key point you AGREE with and why
2. One key claim you CHALLENGE or would refute with counter-evidence
3. One important angle they MISSED that your expertise covers

Be specific and constructive. Keep your challenge to 2-3 sentences each point.

Respond in JSON:
{{"agree": "...", "challenge": "...", "missed": "..."}}"""

        try:
            provider = self.model_router.get_provider(use_production=False)
            llm = provider.get_model()
            result = await asyncio.wait_for(
                llm.ainvoke([HumanMessage(content=challenge_prompt)]),
                timeout=25,
            )
            content = result.content.strip()
            if content.startswith("```"):
                content = content.split("```")[1]
                if content.startswith("json"):
                    content = content[4:]
            return {
                "from_agent": self.personality.name,
                "from_personality": self.personality.id,
                "challenge_data": json.loads(content.strip()),
            }
        except Exception as e:
            print(f"[{self.personality.name}] Challenge generation failed: {e}")
            return {
                "from_agent": self.personality.name,
                "from_personality": self.personality.id,
                "challenge_data": {
                    "agree": "I see some merit in this analysis.",
                    "challenge": "However, I would need more specific data to fully validate these claims.",
                    "missed": "The perspective from my expertise has not been fully addressed.",
                },
            }

    def get_debate_summary(self) -> str:
        """
        Get a summary of this agent's debate participation.
        """
        if not self.debate_history:
            return f"{self.personality.name} has not participated yet."

        summary = f"**{self.personality.name}** ({self.personality.description})\n\n"
        summary += f"Participated in {len(self.debate_history)} round(s).\n\n"

        for response in self.debate_history:
            summary += f"### Round {self.debate_history.index(response) + 1}\n"
            summary += f"{response.response[:500]}...\n" if len(response.response) > 500 else f"{response.response}\n"
            summary += f"Sources: {len(response.sources)}\n\n"

        return summary
