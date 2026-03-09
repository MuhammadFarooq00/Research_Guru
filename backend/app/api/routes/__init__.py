from .debate import router as debate_router
from .agents import router as agents_router
from .documents import router as documents_router
from .export import router as export_router

__all__ = ["debate_router", "agents_router", "documents_router", "export_router"]
