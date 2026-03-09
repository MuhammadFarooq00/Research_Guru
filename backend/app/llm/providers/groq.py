from langchain_openai import ChatOpenAI
from langchain_core.messages import BaseMessage
from typing import List, AsyncIterator

from app.config import get_settings

settings = get_settings()


class GroqProvider:
    def __init__(self):
        self.model_name = "llama-3.1-70b-versatile"
        self.llm = None
        self._initialize()

    def _initialize(self):
        if settings.groq_api_key:
            # Use OpenAI-compatible API for Groq
            # Groq is very fast (tokens/sec >> OpenAI), 60s is generous
            self.llm = ChatOpenAI(
                model=self.model_name,
                api_key=settings.groq_api_key,
                base_url="https://api.groq.com/openai/v1",
                temperature=0.7,
                timeout=60,        # Explicit timeout — Groq rarely needs more than 30s
                max_retries=1,     # One retry on transient network errors
            )

    def is_available(self) -> bool:
        return self.llm is not None and bool(settings.groq_api_key)

    async def generate(
        self,
        messages: List[BaseMessage],
        temperature: float = 0.7,
    ) -> str:
        if not self.is_available():
            raise RuntimeError("Groq provider not configured")

        self.llm.temperature = temperature
        response = await self.llm.ainvoke(messages)
        return response.content

    async def stream(
        self,
        messages: List[BaseMessage],
        temperature: float = 0.7,
    ) -> AsyncIterator[str]:
        if not self.is_available():
            raise RuntimeError("Groq provider not configured")

        self.llm.temperature = temperature
        async for chunk in self.llm.astream(messages):
            if chunk.content:
                yield chunk.content

    def get_model(self):
        return self.llm

    def estimate_cost(self, input_tokens: int, output_tokens: int) -> float:
        # Groq free tier - no cost
        return 0.0
