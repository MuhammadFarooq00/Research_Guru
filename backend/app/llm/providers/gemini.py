from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import BaseMessage
from typing import List, AsyncIterator, Optional

from app.config import get_settings

settings = get_settings()


class GeminiProvider:
    def __init__(self):
        self.model_name = "gemini-2.5-flash"
        self.llm = None
        self._initialize()

    def _initialize(self):
        if settings.google_api_key:
            # Gemini free tier: 15 RPM, 1.5M tokens/day
            # With sequential agent execution the quota pressure is much lower.
            # max_retries=3: LangChain will retry 429/503 with exponential backoff
            # automatically — this handles the occasional quota spike gracefully.
            self.llm = ChatGoogleGenerativeAI(
                model=self.model_name,
                google_api_key=settings.google_api_key,
                temperature=0.7,
                timeout=90,
                max_retries=3,
            )

    def is_available(self) -> bool:
        return self.llm is not None and bool(settings.google_api_key)

    async def generate(
        self,
        messages: List[BaseMessage],
        temperature: float = 0.7,
    ) -> str:
        if not self.is_available():
            raise RuntimeError("Gemini provider not configured")

        self.llm.temperature = temperature
        response = await self.llm.ainvoke(messages)
        return response.content

    async def stream(
        self,
        messages: List[BaseMessage],
        temperature: float = 0.7,
    ) -> AsyncIterator[str]:
        if not self.is_available():
            raise RuntimeError("Gemini provider not configured")

        self.llm.temperature = temperature
        async for chunk in self.llm.astream(messages):
            if chunk.content:
                yield chunk.content

    def get_model(self):
        return self.llm

    def estimate_cost(self, input_tokens: int, output_tokens: int) -> float:
        # Gemini 1.5 Flash is free tier for limited usage
        # Cost per 1M tokens (if paid): $0.075 input, $0.30 output
        return 0.0  # Free tier
