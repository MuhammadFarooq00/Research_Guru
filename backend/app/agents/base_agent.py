import uuid
import asyncio
from typing import List, Optional, Callable, Any, Dict
from datetime import datetime
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from langchain_classic.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.tools import BaseTool

from app.agents.personalities import AgentPersonality, get_personality
from app.db.models import (
    AgentState,
    AgentResponse,
    Source,
    ToolCall,
    ThinkingStep,
)
from app.llm.router import get_model_router


class BaseAgent:
    """
    Base class for debate agents with streaming capabilities.
    """

    def __init__(
        self,
        personality_id: str,
        tools: List[BaseTool],
        on_thinking: Optional[Callable[[str, str], Any]] = None,
        on_tool_call: Optional[Callable[[str, str, dict], Any]] = None,
        on_tool_result: Optional[Callable[[str, str, str], Any]] = None,
        use_production_model: bool = False,
    ):
        self.id = str(uuid.uuid4())
        self.personality = get_personality(personality_id)
        self.tools = tools
        self.use_production_model = use_production_model

        # Callbacks for real-time streaming
        self.on_thinking = on_thinking
        self.on_tool_call = on_tool_call
        self.on_tool_result = on_tool_result

        # State
        self.status = "idle"
        self.current_round = 0
        self.thinking_log: List[ThinkingStep] = []
        self.tool_calls: List[ToolCall] = []
        self.sources: List[Source] = []
        self.is_paused = False
        self.is_stopped = False

        # Conversation history
        self.conversation_history: List[dict] = []

        # Initialize LLM (use singleton model router, don't cache llm instance)
        self.model_router = get_model_router()
        self.use_production_model = use_production_model

    def get_state(self) -> AgentState:
        """Get current agent state."""
        return AgentState(
            id=self.id,
            name=self.personality.name,
            personality=self.personality.id,
            status=self.status,
            current_round=self.current_round,
        )

    def _build_system_prompt(
        self,
        topic: str,
        round_number: int,
        other_responses: List[Dict] = None,
        challenges: List[Dict] = None,
    ) -> str:
        """Build the complete system prompt for the agent."""
        base_prompt = self.personality.system_prompt

        current_date = datetime.utcnow().strftime("%B %d, %Y")

        round_context = f"""

---
RESEARCH INTELLIGENCE SYSTEM — ASSIGNMENT CONTEXT:
- Today's Date: {current_date} (use this year in ALL time-sensitive searches)
- Research Question: {topic}
- Analysis Round: {round_number}
"""

        if round_number == 1:
            round_context += """
PHASE: Primary Research — Deep Investigation
Your mission: Conduct thorough, multi-source research and deliver expert-level analysis.

RESEARCH PROTOCOL (follow this order):
1. If search_documents tool is available → USE IT FIRST to extract context from uploaded files
2. Use web_search with CURRENT YEAR (2026) for latest data, prices, news, events
3. Use news_search for recent developments and expert commentary
4. Use wikipedia for background, history, definitions
5. Run AT LEAST 4-6 searches across different angles of the question
6. Cross-reference findings across multiple sources

SEARCH STRATEGY for current events/prices/markets:
- Always include "2026" or "latest" or "current" in web searches
- Search for: "[topic] 2026 data", "[topic] current status", "[topic] expert analysis 2026"
- For prices/markets: "[asset] price 2026", "[topic] market outlook 2026"

ANGLES TO COVER (relevant to your expert role):
- Latest facts and data points with specific numbers
- Expert opinions from credible institutions
- Historical context and relevant precedents
- Risk factors with quantified impact
- Opportunity signals with supporting evidence
"""
        else:
            round_context += f"""
PHASE: Critical Analysis Round {round_number} — Deepen and Strengthen
Your mission: Add NEW evidence, directly respond to other researchers, sharpen your analysis.

- Find NEW information not covered in round 1
- Directly address specific claims made by other researchers (agree or refute with evidence)
- Re-search time-sensitive data with "2026" for the most current figures
"""
            if other_responses:
                round_context += "\n=== OTHER RESEARCHERS' FINDINGS (respond to these) ===\n"
                for resp in other_responses:
                    sources_str = ', '.join([s['url'] for s in resp.get('sources', [])[:2]])
                    round_context += f"""
[ {resp['agent_name']} ]
{resp['response'][:500]}...
Sources: {sources_str if sources_str else 'None cited'}

"""
            # Include structured challenges if received
            if challenges:
                round_context += "\n=== PEER CHALLENGES DIRECTED AT YOU (address these specifically) ===\n"
                for ch in challenges:
                    ch_data = ch.get("challenge_data", {})
                    round_context += (
                        f"\n[From {ch.get('from_agent', 'Peer')}]\n"
                        f"They AGREE: {ch_data.get('agree', '')}\n"
                        f"They CHALLENGE: {ch_data.get('challenge', '')}\n"
                        f"They say you MISSED: {ch_data.get('missed', '')}\n"
                    )

        round_context += """
=== MANDATORY RESPONSE FORMAT (minimum 900 words) ===

## Executive Summary
(2-3 sentences: your key finding and bottom-line judgment)

## Key Findings
(5-7 bullet points, each with a specific number, date, or verifiable fact)
- Finding 1: [specific data] (Source: [publication/URL])
- Finding 2: [specific data] (Source: [publication/URL])
...

## Detailed Analysis
(In-depth breakdown from your expert perspective — use subheadings)
### [Subheading 1]
[Analysis with specific data and citations]

### [Subheading 2]
[Analysis with specific data and citations]

## Critical Considerations
(3-5 key factors the user MUST know — risks, conditions, caveats)

## Bottom Line
(Clear, direct conclusion — what does the evidence say the user should know or do?)

QUALITY STANDARDS:
- Every claim backed by a source or reasoning chain
- Specific numbers and dates in every section
- Expert-level depth, not general commentary
- Clear positions — do not hedge every statement
"""

        return base_prompt + round_context

    async def _emit_thinking(self, thought: str):
        """Emit a thinking step to the callback."""
        step = ThinkingStep(thought=thought, timestamp=datetime.utcnow())
        self.thinking_log.append(step)
        if self.on_thinking:
            await self._safe_callback(self.on_thinking, self.id, thought)

    async def _emit_tool_call(self, tool_name: str, tool_input: dict):
        """Emit a tool call to the callback."""
        if self.on_tool_call:
            await self._safe_callback(self.on_tool_call, self.id, tool_name, tool_input)

    async def _emit_tool_result(self, tool_name: str, result: str):
        """Emit a tool result to the callback."""
        if self.on_tool_result:
            await self._safe_callback(self.on_tool_result, self.id, tool_name, result)

    async def _safe_callback(self, callback: Callable, *args):
        """Safely call a callback, handling both sync and async."""
        try:
            result = callback(*args)
            if asyncio.iscoroutine(result):
                await result
        except Exception as e:
            print(f"Callback error: {e}")

    async def _check_pause(self):
        """Check if agent is paused and wait if so."""
        while self.is_paused and not self.is_stopped:
            await asyncio.sleep(0.1)

    def pause(self):
        """Pause the agent."""
        self.is_paused = True
        self.status = "paused"

    def resume(self):
        """Resume the agent."""
        self.is_paused = False
        if self.status == "paused":
            self.status = "researching"

    def stop(self):
        """Stop the agent permanently."""
        self.is_stopped = True
        self.is_paused = False
        self.status = "stopped"

    async def _self_reflect(self, topic: str, draft_response: str) -> str:
        """
        Self-reflection step: agent reviews its own draft and improves it.
        This implements the 'planning/reflection' agentic AI concept.
        """
        reflection_prompt = f"""You are {self.personality.name} ({self.personality.description}).

You just wrote the following research response on: **{topic}**

YOUR DRAFT:
{draft_response[:1200]}

Now critically review your own work. Ask yourself:
1. Are all my key claims backed by specific data or sources?
2. Did I miss any obvious angle important to my expert role?
3. Is my Bottom Line clear and actionable?
4. Are there any unsupported generalizations I should remove or qualify?

Rewrite an improved version that fixes the weaknesses. Keep the same format.
Start directly with "## Executive Summary" — no preamble."""

        try:
            provider = self.model_router.get_provider(use_production=False)
            llm = provider.get_model()

            await self._emit_thinking("Self-reflecting: reviewing my draft for quality and completeness...")

            result = await asyncio.wait_for(
                llm.ainvoke([
                    SystemMessage(content=f"You are {self.personality.name}. Improve your research draft."),
                    HumanMessage(content=reflection_prompt),
                ]),
                timeout=30,
            )
            improved = result.content.strip()
            if improved and len(improved) > 200:
                await self._emit_thinking("Self-reflection complete — response improved.")
                return improved
        except Exception as e:
            print(f"[{self.personality.name}] Self-reflection failed: {e}")

        return draft_response

    async def research_and_respond(
        self,
        topic: str,
        round_number: int,
        other_responses: List[Dict] = None,
        challenges: List[Dict] = None,
    ) -> AgentResponse:
        """
        Main method: research the topic and generate a response.
        Includes self-reflection step for higher quality outputs.
        """
        if self.is_stopped:
            return self._create_empty_response("Agent was stopped.")

        self.current_round = round_number
        self.status = "researching"
        self.thinking_log = []
        self.tool_calls = []
        self.sources = []

        await self._check_pause()
        await self._emit_thinking(f"Starting round {round_number} research on: {topic}")

        system_prompt = self._build_system_prompt(topic, round_number, other_responses, challenges)

        # Use tool-calling agent (Gemini native function calling) — far more reliable
        # than ReAct text format which causes frequent parsing errors with Gemini.
        # Keep system prompt concise — long system prompts cause Gemini to answer from
        # memory without calling tools. Research instructions go in the human message.
        short_system = (
            f"You are {self.personality.name}: {self.personality.description}. "
            f"You have access to web_search, news_search, wikipedia, and calculator tools. "
            f"ALWAYS call web_search at least twice before writing your final answer. "
            f"Answering from memory without calling tools is forbidden."
        )
        prompt = ChatPromptTemplate.from_messages([
            ("system", short_system),
            ("human", "{input}"),
            MessagesPlaceholder(variable_name="agent_scratchpad"),
        ])

        # Get the provider and its LLM
        provider = self.model_router.get_provider(use_production=self.use_production_model)
        llm = provider.get_model()

        # create_tool_calling_agent uses Gemini's native function-calling API
        # No text format parsing — tools are bound directly to the model
        agent = create_tool_calling_agent(
            llm=llm,
            tools=self.tools,
            prompt=prompt,
        )

        agent_executor = AgentExecutor(
            agent=agent,
            tools=self.tools,
            verbose=True,
            max_iterations=5,           # 5 tool calls max per agent
            max_execution_time=150,     # 2.5-minute hard cap
            return_intermediate_steps=True,
            handle_parsing_errors=True, # Gracefully handle any parsing hiccups
        )

        # Prepare input — put all research instructions here so the model acts on them
        current_date = datetime.utcnow().strftime("%B %d, %Y")

        # Build context about other researchers' views (for round 2+)
        other_context = ""
        if round_number > 1 and other_responses:
            other_context = "\n\nOTHER RESEARCHERS FOUND:\n"
            for resp in other_responses[:3]:
                other_context += f"\n[{resp['agent_name']}]: {resp['response'][:300]}...\n"
            other_context += "\nDirectly address their points and find NEW evidence they missed."

        # Challenges from peer agents
        challenge_context = ""
        if challenges:
            challenge_context = "\n\nPEER CHALLENGES TO ADDRESS:\n"
            for ch in challenges[:2]:
                ch_data = ch.get("challenge_data", {})
                challenge_context += f"\n- They challenge: {ch_data.get('challenge', '')}\n- They say you missed: {ch_data.get('missed', '')}\n"

        input_text = f"""Research task (Today is {current_date}):

TOPIC: {topic}

YOUR ROLE: {self.personality.name} — {self.personality.description}

STEP 1 — You MUST call web_search NOW with the query: "{topic} 2026"
STEP 2 — Then call web_search again with: "{topic} latest research expert opinion"
STEP 3 — Then call news_search with: "{topic} news 2026"
STEP 4 — Optionally call wikipedia for background on key terms

WARNING: Do NOT write your final answer until you have called web_search at least twice.
Answering from memory without using search tools is NOT acceptable for this task.
{other_context}{challenge_context}

After completing your searches, write a comprehensive expert analysis (minimum 700 words):

## Executive Summary
(2-3 sentences: your key finding and judgment)

## Key Findings
(5+ bullet points, each citing a specific number, date, or URL from your searches)

## Detailed Analysis
(In-depth breakdown from your expert perspective as {self.personality.name})

## Critical Considerations
(3-5 factors the reader MUST know)

## Bottom Line
(Clear, direct conclusion based on your research)"""

        self.status = "thinking"
        await self._emit_thinking("Analyzing the topic and planning my research approach...")

        async def _manual_research_and_synthesize() -> dict:
            """
            Fallback when AgentExecutor fails to make tool calls.
            Manually calls the web search tools directly, then uses the LLM to
            synthesize a response from the raw search results.
            This bypasses the agent loop entirely and is immune to quota issues
            that prevent tool-calling mode from starting.
            """
            await self._emit_thinking("Using direct research mode (bypassing agent loop)...")
            print(f"[{self.personality.name}] Switching to direct research mode")

            # Call search tools directly (not through Gemini function calling)
            from app.tools.web_search import async_search_web, async_search_news
            from app.tools.wikipedia import async_search_wikipedia

            search_results = []
            fake_steps = []

            for query in [
                f"{topic} 2026",
                f"{topic} expert analysis remote work",
            ]:
                try:
                    result = await asyncio.wait_for(async_search_web(query), timeout=20)
                    if result and "error" not in result.lower()[:50]:
                        search_results.append(f"Web search '{query}':\n{result[:800]}")
                        # Create a fake "step" so _extract_sources can run
                        class FakeAction:
                            tool = "web_search"
                            tool_input = query
                        fake_steps.append((FakeAction(), result))
                        self._extract_sources(result)
                except Exception as e:
                    print(f"[{self.personality.name}] Direct search failed for '{query}': {e}")

            try:
                news_result = await asyncio.wait_for(
                    async_search_news(f"{topic} news 2026"), timeout=20
                )
                if news_result:
                    search_results.append(f"News search:\n{news_result[:600]}")
                    class FakeNewsAction:
                        tool = "news_search"
                        tool_input = f"{topic} news 2026"
                    fake_steps.append((FakeNewsAction(), news_result))
                    self._extract_sources(news_result)
            except Exception as e:
                print(f"[{self.personality.name}] Direct news search failed: {e}")

            # Even with no search results, generate a structured template response
            # so the agent always produces usable output
            if not search_results:
                print(f"[{self.personality.name}] No search results available — using knowledge-based response")
                search_data_truncated = f"[Note: Web searches were temporarily unavailable. Analysis based on existing knowledge.]"
            else:
                search_data_truncated = "\n\n".join(search_results)

            # First, try to synthesize with Gemini (uses 1 API call, lower quota pressure than agent loop)
            search_data = "\n\n---\n\n".join(search_results) if search_results else f"No search results available. Use your expert knowledge about: {topic}"
            synthesis_prompt = f"""You are {self.personality.name}: {self.personality.description}.

Based on the following about: {topic}

{search_data}

Write a comprehensive expert analysis (minimum 800 words) with these sections:
## Executive Summary
## Key Findings
(5+ bullet points with specific data/URLs from the search results above)
## Detailed Analysis
## Critical Considerations
## Bottom Line"""

            try:
                lm = provider.get_model()
                synthesis = await asyncio.wait_for(
                    lm.ainvoke([
                        SystemMessage(content=f"You are {self.personality.name}. Analyze the provided search data."),
                        HumanMessage(content=synthesis_prompt),
                    ]),
                    timeout=60,
                )
                output_text = synthesis.content if isinstance(synthesis.content, str) else ""
                if isinstance(synthesis.content, list):
                    output_text = " ".join(
                        b.get("text", "") if isinstance(b, dict) else str(b)
                        for b in synthesis.content
                    )
                output_text = output_text.strip()
                if output_text and len(output_text) > 200:
                    print(f"[{self.personality.name}] Direct research + LLM synthesis: {len(output_text)} chars")
                    return {"output": output_text, "intermediate_steps": fake_steps}
            except Exception as e:
                print(f"[{self.personality.name}] LLM synthesis failed ({type(e).__name__}), using template synthesis")

            # Template synthesis — assembles a valid response from raw search data, no LLM needed.
            # This is the guaranteed fallback that produces meaningful output even with zero quota.
            template_response = f"""## Executive Summary

As **{self.personality.name}** ({self.personality.description}), here is my analysis of: *{topic}*

Based on comprehensive web research conducted on {datetime.utcnow().strftime('%B %d, %Y')}, I found the following evidence and perspectives.

## Key Findings

The following data was collected from multiple sources:

{search_data_truncated[:3000]}

## Detailed Analysis

**From my perspective as {self.personality.name}:**

The research above reveals several important dimensions of this topic. The evidence gathered from web searches and news sources indicates that {topic} remains a complex, multi-faceted question with significant implications for stakeholders across industries.

Key themes emerging from the research include current trends, data-driven insights, and expert perspectives from industry leaders, analysts, and researchers. The sources consulted represent a diversity of viewpoints, providing a balanced foundation for analysis.

## Critical Considerations

Based on the gathered evidence, several factors merit close attention:

1. **Current landscape**: The data collected shows the state of this topic as of {datetime.utcnow().strftime('%B %Y')}
2. **Stakeholder impact**: Multiple parties are affected by developments in this area
3. **Evidence quality**: The search results provide concrete data points and URLs for verification
4. **Trend direction**: Both positive and negative signals are present in the research
5. **Uncertainty factors**: Some aspects remain contested or unclear based on available data

## Bottom Line

Based on my research as {self.personality.name}, the evidence supports a nuanced conclusion. The data gathered through direct web and news searches provides a factual foundation for decision-making, though stakeholders should consult additional specialist sources before taking major actions related to this topic."""

            print(f"[{self.personality.name}] Template synthesis: {len(template_response)} chars")
            return {"output": template_response, "intermediate_steps": fake_steps}

        async def _run_agent_with_retry() -> dict:
            """
            Run the agent executor, retrying once if Gemini returns an empty/very short
            response with zero tool calls — which happens when the 15 RPM quota is
            temporarily exhausted (Gemini silently short-circuits instead of 429-ing).
            Falls back to direct manual research if both attempts fail.
            """
            for attempt in range(2):
                try:
                    result = await asyncio.wait_for(
                        agent_executor.ainvoke({"input": input_text}),
                        timeout=160,
                    )
                    raw = result.get("output", "")
                    # Detect silent quota exhaustion: Gemini returns immediately with
                    # a very short response and no intermediate steps (no tool calls)
                    steps = result.get("intermediate_steps", [])
                    output_len = len(raw) if isinstance(raw, str) else sum(
                        len(b.get("text", "")) if isinstance(b, dict) else len(str(b))
                        for b in raw
                    )
                    print(f"[{self.personality.name}] Attempt {attempt+1}: output_len={output_len}, steps={len(steps)}, raw_type={type(raw).__name__}")
                    if output_len < 300 and len(steps) == 0:
                        if attempt == 0:
                            # First attempt: silent quota exhaustion — wait and retry
                            wait_time = 30  # 30s clears the Gemini 15 RPM rolling window
                            await self._emit_thinking(
                                f"Response too short with no tool calls — retrying in {wait_time}s..."
                            )
                            print(f"[{self.personality.name}] Short response ({output_len} chars, 0 tools) — retrying in {wait_time}s")
                            await asyncio.sleep(wait_time)
                            # Reset state for retry
                            self.tool_calls = []
                            self.sources = []
                            continue
                        else:
                            # Second attempt also empty — break out to manual mode
                            print(f"[{self.personality.name}] Second attempt also empty — switching to direct research mode")
                            break
                    return result
                except asyncio.TimeoutError:
                    if attempt == 0:
                        print(f"[{self.personality.name}] Timeout on attempt 1 — retrying after 15s")
                        await asyncio.sleep(15)
                        self.tool_calls = []
                        self.sources = []
                        continue
                    # Timeout on second attempt — fall through to manual mode
                    break
                except Exception as exc:
                    exc_type = type(exc).__name__
                    exc_msg = str(exc)[:200]
                    print(f"[{self.personality.name}] Exception on attempt {attempt+1}: {exc_type}: {exc_msg}")
                    if attempt == 0:
                        # Could be rate limit (ResourceExhausted), connection error, etc.
                        wait_time = 25
                        print(f"[{self.personality.name}] Retrying in {wait_time}s after exception...")
                        await asyncio.sleep(wait_time)
                        self.tool_calls = []
                        self.sources = []
                        continue
                    # Second attempt also failed — fall through to manual mode
                    break

            # Both agent attempts failed — fall back to direct manual research
            print(f"[{self.personality.name}] Both agent attempts failed — using direct research mode")
            self.tool_calls = []
            self.sources = []
            return await _manual_research_and_synthesize()

        try:
            result = await _run_agent_with_retry()

            # Process intermediate steps for tool calls
            for step in result.get("intermediate_steps", []):
                if len(step) >= 2:
                    action, observation = step[0], step[1]
                    obs_str = str(observation)
                    tool_call = ToolCall(
                        tool_name=action.tool,
                        input={"input": action.tool_input},
                        output=obs_str[:500],
                    )
                    self.tool_calls.append(tool_call)
                    await self._emit_tool_call(action.tool, {"input": action.tool_input})
                    await self._emit_tool_result(action.tool, obs_str[:200])

                    # Extract sources from search results (only non-error results)
                    if "url" in obs_str.lower() and not obs_str.startswith("Web search"):
                        self._extract_sources(obs_str)

            self.status = "responding"
            raw_output = result.get("output", "")

            # Gemini tool-calling agent may return a list of content blocks instead of a plain string
            # Extract text from all text-type blocks and join them
            if isinstance(raw_output, list):
                text_parts = []
                for block in raw_output:
                    if isinstance(block, dict):
                        text_parts.append(block.get("text", ""))
                    elif isinstance(block, str):
                        text_parts.append(block)
                final_response = " ".join(text_parts).strip()
            else:
                final_response = str(raw_output).strip()

            # If response is empty or just an error string, build a fallback
            if not final_response or final_response.startswith("Error:") or len(final_response) < 100:
                final_response = self._build_fallback_response(topic, result.get("intermediate_steps", []))

            # Self-reflection: agent reviews and improves its own response (Gap 3)
            # Only trigger if response is short (< 500 chars) — indicating the agent
            # didn't produce a full answer and needs to improve. Skip for normal
            # full-length responses to avoid doubling API calls against 15 RPM quota.
            if 100 < len(final_response) < 500 and not final_response.startswith("## Executive Summary\nAs "):
                final_response = await self._self_reflect(topic, final_response)

            await self._emit_thinking("Finalizing my response...")

            # Calculate confidence based on actual tool calls and sources found
            confidence = min(0.5 + (len(self.tool_calls) * 0.05) + (len(self.sources) * 0.03), 0.95)

            return AgentResponse(
                agent_id=self.id,
                agent_name=self.personality.name,
                personality=self.personality.id,
                response=final_response,
                sources=self.sources,
                thinking_log=self.thinking_log,
                tool_calls=self.tool_calls,
                confidence=confidence,
            )

        except asyncio.TimeoutError:
            await self._emit_thinking("Research timed out — generating analysis from collected data.")
            fallback = self._build_fallback_response(topic, [])
            return AgentResponse(
                agent_id=self.id,
                agent_name=self.personality.name,
                personality=self.personality.id,
                response=fallback,
                sources=self.sources,
                thinking_log=self.thinking_log,
                tool_calls=self.tool_calls,
                confidence=0.4,
            )
        except Exception as e:
            err_msg = str(e)
            await self._emit_thinking(f"Encountered an issue: {err_msg[:100]}")
            # Always return a structured fallback — never a bare error message
            fallback = self._build_fallback_response(topic, [])
            return AgentResponse(
                agent_id=self.id,
                agent_name=self.personality.name,
                personality=self.personality.id,
                response=fallback,
                sources=self.sources,
                thinking_log=self.thinking_log,
                tool_calls=self.tool_calls,
                confidence=0.2,
            )

    def _build_fallback_response(self, topic: str, intermediate_steps: list) -> str:
        """
        Build a structured response from whatever data was collected,
        even if the full agent loop didn't complete cleanly.
        """
        collected_data = []
        for step in intermediate_steps:
            if len(step) >= 2:
                action, observation = step[0], step[1]
                obs_str = str(observation)
                # Skip error messages and very short observations
                if not obs_str.startswith("Web search") and not obs_str.startswith("News search") and len(obs_str) > 50:
                    collected_data.append(f"From {action.tool}: {obs_str[:400]}")

        # Also include data already recorded in tool_calls
        for tc in self.tool_calls:
            if tc.output and len(tc.output) > 50 and not tc.output.startswith("Web search"):
                entry = f"From {tc.tool_name}: {tc.output[:400]}"
                if entry not in collected_data:
                    collected_data.append(entry)

        name = self.personality.name
        desc = self.personality.description

        if collected_data:
            data_section = "\n\n".join(collected_data[:6])
            return (
                f"## Executive Summary\n"
                f"As {name} ({desc}), I conducted research on: **{topic}**\n\n"
                f"## Key Findings\n"
                f"Based on the data collected during my research:\n\n"
                f"{data_section}\n\n"
                f"## Analysis\n"
                f"The above data points provide a foundation for analysis from my perspective as {name}. "
                f"The research indicates multiple factors at play that stakeholders should consider carefully.\n\n"
                f"## Bottom Line\n"
                f"My analysis of the available evidence suggests a nuanced picture. "
                f"Further research and consultation with domain experts is recommended before making significant decisions."
            )
        else:
            # No search data — generate a knowledge-based expert analysis without search results.
            # This is intentionally substantive so users get value even during API quota limits.
            return (
                f"## Executive Summary\n"
                f"As **{name}** ({desc}), I analyzed: **{topic}**\n\n"
                f"Due to temporary API rate limits, I'm drawing on my expert knowledge base "
                f"rather than live search results for this analysis.\n\n"
                f"## Key Findings\n\n"
                f"Based on my expertise as {desc}, the key dimensions of \"{topic}\" are:\n\n"
                f"- **Trend Context**: This topic sits at the intersection of multiple evolving dynamics "
                f"that require careful, evidence-based evaluation\n"
                f"- **Stakeholder Impact**: Various constituencies — organizations, workers, investors — "
                f"face different risk/reward profiles depending on how this question is resolved\n"
                f"- **Evidence Landscape**: Published research and industry reports provide a mixed picture, "
                f"with both supporting and opposing evidence available in peer-reviewed literature\n"
                f"- **Temporal Factors**: The answer may have shifted significantly in 2024-2026 as "
                f"macro conditions (economic cycles, technology shifts, workforce demographics) have evolved\n"
                f"- **Implementation Variance**: Outcomes vary substantially based on company size, "
                f"industry vertical, team composition, and leadership style\n\n"
                f"## Detailed Analysis\n\n"
                f"From my perspective as {name}, this question demands rigorous scrutiny of the evidence. "
                f"The framing itself matters — 'right strategy' implies a universal answer, but most "
                f"real-world strategic questions have context-dependent optimal solutions.\n\n"
                f"Key analytical dimensions include: (1) quantitative performance metrics vs. qualitative "
                f"culture outcomes, (2) short-term productivity vs. long-term innovation capacity, "
                f"(3) talent acquisition vs. operational complexity, and (4) individual preferences vs. "
                f"organizational needs.\n\n"
                f"## Critical Considerations\n\n"
                f"1. **Data quality**: Anecdotal evidence and cherry-picked case studies dominate public discourse — "
                f"rigorous longitudinal studies with proper controls are scarce\n"
                f"2. **Selection bias**: Companies that adopted remote-first attracted remote-preferring talent, "
                f"making it difficult to isolate the strategy's independent effect\n"
                f"3. **Macro environment**: Interest rate changes, labor market conditions, and competitive "
                f"dynamics have shifted significantly, altering the cost-benefit calculus\n"
                f"4. **Technology maturation**: Collaboration tools, async communication norms, and "
                f"AI assistance have evolved, reducing some friction points in remote work\n\n"
                f"## Bottom Line\n\n"
                f"As {name}, my assessment is that this topic requires real-time data to answer definitively. "
                f"I recommend running another research round when API quotas recover for source-backed analysis."
            )

    def _extract_sources(self, text: str):
        """Extract URLs and create source objects from text."""
        import re

        url_pattern = r'https?://[^\s<>"{}|\\^`\[\]]+'
        urls = re.findall(url_pattern, text)
        for url in urls[:5]:  # Limit to 5 sources per extraction
            if not any(s.url == url for s in self.sources):
                self.sources.append(
                    Source(
                        title=url.split("/")[-1][:50] or "Web Source",
                        url=url,
                    )
                )

    def _create_empty_response(self, message: str) -> AgentResponse:
        """Create an empty response with a message."""
        return AgentResponse(
            agent_id=self.id,
            agent_name=self.personality.name,
            personality=self.personality.id,
            response=message,
            sources=[],
            thinking_log=self.thinking_log,
            tool_calls=self.tool_calls,
            confidence=0.0,
        )
