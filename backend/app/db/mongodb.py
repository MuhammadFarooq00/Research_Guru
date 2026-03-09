from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from typing import Optional
import asyncio

from app.config import get_settings

settings = get_settings()


class MongoDB:
    client: Optional[AsyncIOMotorClient] = None
    db: Optional[AsyncIOMotorDatabase] = None
    connected: bool = False

    @classmethod
    async def connect(cls):
        try:
            cls.client = AsyncIOMotorClient(
                settings.mongodb_uri,
                serverSelectionTimeoutMS=5000  # 5 second timeout
            )
            cls.db = cls.client[settings.mongodb_db_name]

            # Test the connection
            await asyncio.wait_for(cls.client.admin.command('ping'), timeout=5.0)

            # Create indexes
            await cls.db.debates.create_index("created_at")
            await cls.db.debates.create_index("status")
            await cls.db.documents.create_index("uploaded_at")
            cls.connected = True
            print("MongoDB connected successfully")
        except Exception as e:
            print(f"Warning: MongoDB connection failed: {e}")
            print("Running in demo mode without database persistence")
            cls.connected = False
            cls.client = None
            cls.db = None

    @classmethod
    async def disconnect(cls):
        if cls.client:
            cls.client.close()
            cls.connected = False

    @classmethod
    def get_db(cls) -> Optional[AsyncIOMotorDatabase]:
        return cls.db

    @classmethod
    def is_connected(cls) -> bool:
        return cls.connected


async def get_database() -> Optional[AsyncIOMotorDatabase]:
    return MongoDB.get_db()
