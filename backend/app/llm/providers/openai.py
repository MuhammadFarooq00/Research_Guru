from langchain_openai import ChatOpenAI
from langchain_core.messages import BaseMessage
from typing import List, AsyncIterator

from app.config import get_settings

settings = get_settings()


class OpenAIProvider:
    def __init__(self):
        self.model_name = "gpt-4o-mini"  # Cost-effective option
        self.llm = None
        self._initialize()

    def _initialize(self):
        if settings.openai_api_key:
            self.llm = ChatOpenAI(
                model=self.model_name,
                api_key=settings.openai_api_key,
                temperature=0.7,
                streaming=True,
                timeout=90,        # Match Gemini: 90s per LLM call
                max_retries=1,     # One retry on transient network errors
            )

    def is_available(self) -> bool:
        return self.llm is not None and bool(settings.openai_api_key)

    async def generate(
        self,
        messages: List[BaseMessage],
        temperature: float = 0.7,
    ) -> str:
        if not self.is_available():
            raise RuntimeError("OpenAI provider not configured")

        self.llm.temperature = temperature
        response = await self.llm.ainvoke(messages)
        return response.content

    async def stream(
        self,
        messages: List[BaseMessage],
        temperature: float = 0.7,
    ) -> AsyncIterator[str]:
        if not self.is_available():
            raise RuntimeError("OpenAI provider not configured")

        self.llm.temperature = temperature
        async for chunk in self.llm.astream(messages):
            if chunk.content:
                yield chunk.content

    def get_model(self):
        return self.llm

    def estimate_cost(self, input_tokens: int, output_tokens: int) -> float:
        # GPT-4o-mini pricing (as of 2024)
        # $0.15 per 1M input tokens, $0.60 per 1M output tokens
        input_cost = (input_tokens / 1_000_000) * 0.15
        output_cost = (output_tokens / 1_000_000) * 0.60
        return input_cost + output_cost
