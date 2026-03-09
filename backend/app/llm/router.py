from typing import Literal, AsyncIterator, List, Optional
from langchain_core.messages import BaseMessage

from app.config import get_settings
from .providers.gemini import GeminiProvider
from .providers.openai import OpenAIProvider
from .providers.groq import GroqProvider
from .rate_limiter import enforce_rate_limit

settings = get_settings()

ProviderType = Literal["gemini", "openai", "groq"]


class ModelRouter:
    """
    Cost-aware model router that selects the appropriate LLM provider
    based on configuration and availability.
    """

    def __init__(self):
        self.providers = {
            "gemini": GeminiProvider(),
            "openai": OpenAIProvider(),
            "groq": GroqProvider(),
        }
        self.fallback_order = ["gemini", "groq", "openai"]
        self.total_tokens_used = 0
        self.total_cost = 0.0

    def get_available_providers(self) -> List[str]:
        return [name for name, provider in self.providers.items() if provider.is_available()]

    def get_provider(self, provider_name: Optional[ProviderType] = None, use_production: bool = False):
        """Get a specific provider or the default one."""
        # If use_production is set, use the production model
        if use_production:
            provider_name = settings.production_model

        if provider_name:
            provider = self.providers.get(provider_name)
            if provider and provider.is_available():
                return provider
            # If specified provider not available, fall through to defaults
            print(f"Provider {provider_name} not available, falling back to default")

        # Use default model from settings
        default = settings.default_model
        if self.providers[default].is_available():
            return self.providers[default]

        # Fallback to first available
        for name in self.fallback_order:
            if self.providers[name].is_available():
                return self.providers[name]

        raise RuntimeError("No LLM provider available. Please configure API keys.")

    async def generate(
        self,
        messages: List[BaseMessage],
        provider_name: Optional[ProviderType] = None,
        temperature: float = 0.7,
        use_production: bool = False,
    ) -> str:
        """Generate a response using the appropriate provider."""
        if use_production:
            provider_name = settings.production_model

        provider = self.get_provider(provider_name)
        
        # Enforce rate limit before making request
        provider_key = provider_name or settings.default_model
        await enforce_rate_limit(provider_key)
        
        return await provider.generate(messages, temperature)

    async def stream(
        self,
        messages: List[BaseMessage],
        provider_name: Optional[ProviderType] = None,
        temperature: float = 0.7,
        use_production: bool = False,
    ) -> AsyncIterator[str]:
        """Stream a response using the appropriate provider."""
        if use_production:
            provider_name = settings.production_model

        provider = self.get_provider(provider_name)
        
        # Enforce rate limit before making request
        provider_key = provider_name or settings.default_model
        await enforce_rate_limit(provider_key)
        
        async for chunk in provider.stream(messages, temperature):
            yield chunk

    def get_model(self, provider_name: Optional[ProviderType] = None, use_production: bool = False):
        """Get the LangChain model instance for use with agents."""
        if use_production:
            provider_name = settings.production_model

        provider = self.get_provider(provider_name)
        return provider.get_model()

    def estimate_cost(
        self,
        input_tokens: int,
        output_tokens: int,
        provider_name: Optional[ProviderType] = None,
    ) -> float:
        """Estimate cost for a given number of tokens."""
        provider = self.get_provider(provider_name)
        cost = provider.estimate_cost(input_tokens, output_tokens)
        self.total_tokens_used += input_tokens + output_tokens
        self.total_cost += cost
        return cost

    def get_usage_stats(self) -> dict:
        """Get total usage statistics."""
        return {
            "total_tokens_used": self.total_tokens_used,
            "total_cost": self.total_cost,
            "available_providers": self.get_available_providers(),
        }


# Global router instance
model_router = ModelRouter()


def get_model_router() -> ModelRouter:
    return model_router
