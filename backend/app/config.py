from pydantic_settings import BaseSettings
from typing import Literal
from functools import lru_cache


class Settings(BaseSettings):
    # MongoDB
    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_db_name: str = "agent_arena"

    # ChromaDB
    chroma_persist_dir: str = "./chroma_data"

    # LLM Providers
    google_api_key: str = ""
    openai_api_key: str = ""
    groq_api_key: str = ""

    # Model Selection
    default_model: Literal["gemini", "openai", "groq"] = "gemini"
    production_model: Literal["gemini", "openai", "groq"] = "openai"

    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = True

    # CORS
    frontend_url: str = "http://localhost:5173"

    # Agent Settings
    max_agents: int = 7
    min_agents: int = 3
    default_agent_count: int = 5

    # Embedding Model (local, free)
    embedding_model: str = "all-MiniLM-L6-v2"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
