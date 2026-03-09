import sys
import io

# Force UTF-8 stdout/stderr on Windows (prevents UnicodeEncodeError from emoji/special chars in logs)
if sys.stdout.encoding and sys.stdout.encoding.lower() not in ('utf-8', 'utf8'):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
if sys.stderr.encoding and sys.stderr.encoding.lower() not in ('utf-8', 'utf8'):
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.config import get_settings
from app.db.mongodb import MongoDB
from app.api.routes import debate_router, agents_router, documents_router, export_router
from app.websocket.manager import WebSocketManager

settings = get_settings()

# Global WebSocket manager
ws_manager = WebSocketManager()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await MongoDB.connect()
    if MongoDB.is_connected():
        print("Connected to MongoDB")
    else:
        print("Running without MongoDB - demo mode")
    yield
    # Shutdown
    await MongoDB.disconnect()
    print("Shutdown complete")


app = FastAPI(
    title="AgentFamily API",
    description="Multi-Agent Debate & Research System",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url, "http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(debate_router, prefix="/api/debate", tags=["Debate"])
app.include_router(agents_router, prefix="/api/agents", tags=["Agents"])
app.include_router(documents_router, prefix="/api/documents", tags=["Documents"])
app.include_router(export_router, prefix="/api/export", tags=["Export"])


@app.get("/")
async def root():
    return {
        "name": "AgentFamily API",
        "version": "1.0.0",
        "status": "running",
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


# WebSocket endpoint for debate streaming
from fastapi import WebSocket, WebSocketDisconnect
import asyncio


@app.websocket("/ws/debate/{debate_id}")
async def websocket_endpoint(websocket: WebSocket, debate_id: str):
    await ws_manager.connect(websocket, debate_id)
    try:
        while True:
            try:
                # Use receive with timeout to detect stale connections
                data = await asyncio.wait_for(
                    websocket.receive_json(),
                    timeout=300.0  # 5 minute timeout
                )
                await ws_manager.handle_message(debate_id, data)
            except asyncio.TimeoutError:
                # Send a ping to keep connection alive
                try:
                    await websocket.send_json({"type": "ping"})
                except Exception:
                    break
            except Exception as e:
                # Log and continue on message handling errors
                print(f"WebSocket message error: {e}")
                continue
    except WebSocketDisconnect:
        pass
    except Exception as e:
        print(f"WebSocket connection error: {e}")
    finally:
        ws_manager.disconnect(websocket, debate_id)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
    )
