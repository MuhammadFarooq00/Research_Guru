from typing import List, Dict, Any, Optional
from langchain_core.tools import Tool

from app.rag.vector_store import get_vector_store
from app.rag.document_processor import get_document_processor, DocumentChunk


class RAGRetriever:
    """
    RAG retriever that combines document processing and vector search.
    """

    def __init__(self, collection_name: str = "debate_documents"):
        self.collection_name = collection_name
        self.vector_store = get_vector_store()
        self.document_processor = get_document_processor()

    def add_pdf(self, file_path: str, filename: str, doc_id: str = None) -> Dict[str, Any]:
        """
        Process and add a PDF to the vector store.
        Returns information about the processed document.
        """
        # Process the PDF
        chunks = self.document_processor.process_pdf(
            file_path=file_path,
            filename=filename,
            doc_id=doc_id,
        )

        # Add to vector store
        count = self.vector_store.add_chunks(self.collection_name, chunks)

        return {
            "filename": filename,
            "doc_id": doc_id or chunks[0].metadata["doc_id"] if chunks else None,
            "chunk_count": count,
            "collection": self.collection_name,
        }

    def add_text(self, text: str, filename: str = "text_input", doc_id: str = None) -> Dict[str, Any]:
        """
        Process and add raw text to the vector store.
        """
        chunks = self.document_processor.process_text(
            text=text,
            filename=filename,
            doc_id=doc_id,
        )

        count = self.vector_store.add_chunks(self.collection_name, chunks)

        return {
            "filename": filename,
            "doc_id": doc_id or chunks[0].metadata["doc_id"] if chunks else None,
            "chunk_count": count,
            "collection": self.collection_name,
        }

    def retrieve(
        self,
        query: str,
        n_results: int = 5,
        doc_id: Optional[str] = None,
        min_relevance: float = 0.3,  # Gap 8: filter out low-relevance results
    ) -> str:
        """
        Retrieve relevant document chunks for a query.
        Filters results by relevance score (cosine distance < 1 - min_relevance).
        Returns formatted string with results.
        """
        print(f"[RAG] Retrieving from collection '{self.collection_name}' with query: '{query}'")

        # Check if the collection has any data first
        stats = self.get_stats()
        if stats.get("count", 0) == 0:
            return "No documents have been uploaded yet. Use web_search or wikipedia instead."

        where = None
        if doc_id:
            where = {"doc_id": doc_id}

        try:
            results = self.vector_store.query(
                collection_name=self.collection_name,
                query_text=query,
                n_results=n_results,
                where=where,
            )
            print(f"[RAG] Got {len(results)} raw results")
        except Exception as e:
            print(f"[RAG] Query error: {e}")
            return f"Document search encountered an error: {str(e)}"

        if not results:
            print(f"[RAG] No results found!")
            return "No relevant information found in the documents. Try different search terms or use web_search."

        # Filter by relevance score (Gap 8: quality filtering)
        # ChromaDB cosine distance: 0 = identical, 2 = opposite
        # distance < 0.7 = reasonably relevant (cosine similarity > 0.3)
        relevant_results = [
            r for r in results
            if r.get("distance", 1.0) < (1.0 - min_relevance + 0.7)
        ]

        if not relevant_results:
            relevant_results = results[:2]  # Always return top 2 even if low relevance

        # Format results with relevance scores
        formatted = []
        for i, result in enumerate(relevant_results, 1):
            metadata = result["metadata"]
            distance = result.get("distance", 0)
            relevance_pct = max(0, int((1.0 - distance / 2.0) * 100))
            source_info = (
                f"[{metadata.get('filename', 'Unknown')}, "
                f"Page {metadata.get('page_number', '?')}, "
                f"Relevance: {relevance_pct}%]"
            )

            formatted.append(
                f"**Source {i}** {source_info}:\n{result['content']}\n"
            )

        return "\n---\n".join(formatted)

    def retrieve_with_scores(
        self,
        query: str,
        n_results: int = 5,
    ) -> List[Dict[str, Any]]:
        """
        Retrieve results with similarity scores.
        """
        return self.vector_store.query(
            collection_name=self.collection_name,
            query_text=query,
            n_results=n_results,
        )

    def get_stats(self) -> Dict[str, Any]:
        """Get statistics about the document collection."""
        return self.vector_store.get_collection_stats(self.collection_name)

    def clear(self) -> bool:
        """Clear all documents from the collection."""
        return self.vector_store.delete_collection(self.collection_name)

    def create_tool(self) -> Tool:
        """
        Create a LangChain tool for this retriever.
        """
        # Use a wrapper to ensure clean single-string-arg interface for LangChain
        retriever = self

        def _search_documents(query: str) -> str:
            """Search uploaded documents for relevant information."""
            print(f"[RAG Tool] Called with query: '{query}'")
            try:
                result = retriever.retrieve(query)
                print(f"[RAG Tool] Result length: {len(result)}")
                return result
            except Exception as e:
                print(f"[RAG Tool] Error: {e}")
                return f"Document search error: {str(e)}"

        return Tool(
            name="search_documents",
            description="""IMPORTANT: Search through uploaded documents for relevant information.
USE THIS TOOL FIRST before web_search or wikipedia when documents have been uploaded.
The user has uploaded documents that contain information directly relevant to this debate topic.
Input should be a search query - try broad terms first (e.g., "main topics", "key points", "summary"), then specific terms.
This tool searches the actual content of uploaded PDFs and documents.""",
            func=_search_documents,
        )


def create_debate_retriever(debate_id: str) -> RAGRetriever:
    """
    Create a retriever for a specific debate.
    Uses a unique collection name per debate.
    """
    collection_name = f"debate_{debate_id}"
    return RAGRetriever(collection_name=collection_name)
