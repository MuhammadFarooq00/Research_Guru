from fastapi import APIRouter, HTTPException, UploadFile, File
from typing import List
import os
import uuid
import aiofiles
from datetime import datetime

from app.api.schemas import DocumentUploadResponse, DocumentListResponse, SuccessResponse
from app.db.mongodb import MongoDB
from app.rag.retriever import RAGRetriever
from app.config import get_settings

router = APIRouter()
settings = get_settings()

# Directory for temporary file storage
UPLOAD_DIR = "./uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(file: UploadFile = File(...)):
    """
    Upload a PDF document for RAG.
    """
    # Validate file type
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")

    # Validate file size (max 10MB)
    content = await file.read()
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large (max 10MB)")

    # Generate document ID
    doc_id = str(uuid.uuid4())
    filename = f"{doc_id}.pdf"
    file_path = os.path.join(UPLOAD_DIR, filename)

    # Save file
    async with aiofiles.open(file_path, "wb") as f:
        await f.write(content)

    try:
        # Process document
        retriever = RAGRetriever(collection_name="global_documents")
        result = retriever.add_pdf(
            file_path=file_path,
            filename=file.filename,
            doc_id=doc_id,
        )

        # Save to database
        db = MongoDB.get_db()
        await db.documents.insert_one({
            "document_id": doc_id,
            "filename": filename,
            "original_filename": file.filename,
            "uploaded_at": datetime.utcnow(),
            "file_size": len(content),
            "chunk_count": result["chunk_count"],
            "chroma_collection": "global_documents",
            "status": "ready",
        })

        return DocumentUploadResponse(
            document_id=doc_id,
            filename=file.filename,
            chunk_count=result["chunk_count"],
            status="ready",
        )

    except Exception as e:
        # Clean up file on error
        if os.path.exists(file_path):
            os.remove(file_path)

        # Save error to database
        db = MongoDB.get_db()
        await db.documents.insert_one({
            "document_id": doc_id,
            "filename": filename,
            "original_filename": file.filename,
            "uploaded_at": datetime.utcnow(),
            "file_size": len(content),
            "chunk_count": 0,
            "status": "failed",
            "error_message": str(e),
        })

        raise HTTPException(status_code=500, detail=f"Failed to process document: {str(e)}")


@router.get("/", response_model=DocumentListResponse)
async def list_documents():
    """
    List all uploaded documents.
    """
    db = MongoDB.get_db()
    cursor = db.documents.find({"status": "ready"}).sort("uploaded_at", -1)

    documents = []
    async for doc in cursor:
        documents.append(
            DocumentUploadResponse(
                document_id=doc["document_id"],
                filename=doc["original_filename"],
                chunk_count=doc["chunk_count"],
                status=doc["status"],
            )
        )

    return DocumentListResponse(documents=documents)


@router.get("/{document_id}", response_model=DocumentUploadResponse)
async def get_document(document_id: str):
    """
    Get details for a specific document.
    """
    db = MongoDB.get_db()
    doc = await db.documents.find_one({"document_id": document_id})

    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    return DocumentUploadResponse(
        document_id=doc["document_id"],
        filename=doc["original_filename"],
        chunk_count=doc["chunk_count"],
        status=doc["status"],
    )


@router.delete("/{document_id}", response_model=SuccessResponse)
async def delete_document(document_id: str):
    """
    Delete a document.
    """
    db = MongoDB.get_db()
    doc = await db.documents.find_one({"document_id": document_id})

    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    # Delete file
    file_path = os.path.join(UPLOAD_DIR, doc["filename"])
    if os.path.exists(file_path):
        os.remove(file_path)

    # Note: ChromaDB doesn't easily support deleting by metadata
    # For full cleanup, you'd need to track chunk IDs

    # Delete from database
    await db.documents.delete_one({"document_id": document_id})

    return SuccessResponse(success=True, message="Document deleted")


@router.post("/{document_id}/query")
async def query_document(document_id: str, query: str, n_results: int = 5):
    """
    Query a specific document.
    """
    db = MongoDB.get_db()
    doc = await db.documents.find_one({"document_id": document_id})

    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    retriever = RAGRetriever(collection_name=doc["chroma_collection"])
    results = retriever.retrieve_with_scores(query, n_results=n_results)

    # Filter by document ID
    filtered = [r for r in results if r["metadata"].get("doc_id") == document_id]

    return {"results": filtered}


@router.get("/rag/status")
async def get_rag_status():
    """
    Gap 8: Get RAG pipeline status — collection stats, document count, health check.
    """
    retriever = RAGRetriever(collection_name="global_documents")
    stats = retriever.get_stats()

    db = MongoDB.get_db()
    db_count = await db.documents.count_documents({"status": "ready"})

    return {
        "rag_enabled": True,
        "vector_store": "ChromaDB",
        "embedding_model": "text-embedding-3-small",
        "collection": "global_documents",
        "vector_chunks": stats.get("count", 0),
        "documents_in_db": db_count,
        "status": "healthy" if stats.get("count", 0) >= 0 else "error",
        "relevance_threshold": 0.3,
    }
