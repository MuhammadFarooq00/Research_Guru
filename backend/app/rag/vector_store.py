import os
from typing import List, Dict, Any, Optional
import chromadb
from chromadb.config import Settings as ChromaSettings

from app.config import get_settings
from app.llm.embeddings import get_embedding_service
from app.rag.document_processor import DocumentChunk

settings = get_settings()


class VectorStore:
    """
    Vector store using ChromaDB for document embeddings.
    """

    _instance = None
    _client = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if VectorStore._client is None:
            # Ensure directory exists
            os.makedirs(settings.chroma_persist_dir, exist_ok=True)

            # Initialize ChromaDB with persistence
            VectorStore._client = chromadb.PersistentClient(
                path=settings.chroma_persist_dir,
                settings=ChromaSettings(
                    anonymized_telemetry=False,
                ),
            )

        self.embedding_service = get_embedding_service()

    @property
    def client(self) -> chromadb.PersistentClient:
        return VectorStore._client

    def create_collection(self, name: str) -> chromadb.Collection:
        """Create or get a collection."""
        return self.client.get_or_create_collection(
            name=name,
            metadata={"hnsw:space": "cosine"},
        )

    def delete_collection(self, name: str) -> bool:
        """Delete a collection."""
        try:
            self.client.delete_collection(name)
            return True
        except Exception:
            return False

    def list_collections(self) -> List[str]:
        """List all collection names."""
        collections = self.client.list_collections()
        return [c.name for c in collections]

    def add_chunks(
        self,
        collection_name: str,
        chunks: List[DocumentChunk],
    ) -> int:
        """
        Add document chunks to a collection.
        Returns the number of chunks added.
        """
        if not chunks:
            return 0

        collection = self.create_collection(collection_name)

        # Prepare data for ChromaDB
        ids = [chunk.id for chunk in chunks]
        documents = [chunk.content for chunk in chunks]
        metadatas = [chunk.metadata for chunk in chunks]

        # Generate embeddings
        embeddings = self.embedding_service.embed_texts(documents)

        # Add to collection
        collection.add(
            ids=ids,
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas,
        )

        return len(chunks)

    def query(
        self,
        collection_name: str,
        query_text: str,
        n_results: int = 5,
        where: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Query the vector store for similar documents.
        Returns list of results with content, metadata, and distance.
        """
        try:
            collection = self.client.get_collection(collection_name)
        except Exception:
            return []

        # Generate query embedding
        query_embedding = self.embedding_service.embed_text(query_text)

        # Query the collection
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            where=where,
            include=["documents", "metadatas", "distances"],
        )

        # Format results
        formatted_results = []
        if results["documents"] and results["documents"][0]:
            for i, doc in enumerate(results["documents"][0]):
                formatted_results.append({
                    "content": doc,
                    "metadata": results["metadatas"][0][i] if results["metadatas"] else {},
                    "distance": results["distances"][0][i] if results["distances"] else 0,
                })

        return formatted_results

    def get_collection_stats(self, collection_name: str) -> Dict[str, Any]:
        """Get statistics for a collection."""
        try:
            collection = self.client.get_collection(collection_name)
            return {
                "name": collection_name,
                "count": collection.count(),
            }
        except Exception:
            return {
                "name": collection_name,
                "count": 0,
                "error": "Collection not found",
            }


# Singleton instance
vector_store = VectorStore()


def get_vector_store() -> VectorStore:
    return vector_store
