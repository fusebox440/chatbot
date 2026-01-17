"""
Vector Store Provider - Abstract Layer

Switches between ChromaDB (free mode) and Pinecone (production)
"""

import logging
from typing import List, Dict, Tuple, Any
from app.core.config import settings

logger = logging.getLogger(__name__)


class VectorStoreProvider:
    """Base vector store provider interface"""
    
    def add_documents(
        self,
        ids: List[str],
        embeddings: List[List[float]],
        documents: List[str],
        metadatas: List[Dict[str, Any]] = None
    ) -> None:
        """Add documents with embeddings to vector store"""
        raise NotImplementedError
    
    def query(
        self,
        embedding: List[float],
        top_k: int = 5,
        filters: Dict = None
    ) -> Tuple[List[str], List[float], List[Dict]]:
        """Query vector store and return document IDs, scores, and metadata"""
        raise NotImplementedError
    
    def delete_documents(self, ids: List[str]) -> None:
        """Delete documents from vector store"""
        raise NotImplementedError
    
    def get_stats(self) -> Dict:
        """Get vector store statistics"""
        raise NotImplementedError


class ChromaVectorStore(VectorStoreProvider):
    """Free vector store using ChromaDB"""
    
    def __init__(self, persist_directory: str = "./local_chroma"):
        """Initialize Chroma vector store"""
        import chromadb
        from chromadb.config import Settings as ChromaSettings
        
        logger.info(f"[FREE MODE] Initializing ChromaDB with persist_directory: {persist_directory}")
        
        settings_obj = ChromaSettings(
            chroma_db_impl="duckdb+parquet",
            persist_directory=persist_directory,
            anonymized_telemetry=False
        )
        
        self.client = chromadb.Client(settings_obj)
        self.collection = self.client.get_or_create_collection(
            name="medical_documents",
            metadata={"hnsw:space": "cosine"}
        )
        logger.info(f"[FREE MODE] ChromaDB collection ready: medical_documents")
    
    def add_documents(
        self,
        ids: List[str],
        embeddings: List[List[float]],
        documents: List[str],
        metadatas: List[Dict[str, Any]] = None
    ) -> None:
        """Add documents to Chroma"""
        if metadatas is None:
            metadatas = [{"source": "unknown"} for _ in ids]
        
        self.collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas
        )
        logger.info(f"[FREE MODE] Added {len(ids)} documents to Chroma")
    
    def query(
        self,
        embedding: List[float],
        top_k: int = 5,
        filters: Dict = None
    ) -> Tuple[List[str], List[float], List[Dict]]:
        """Query Chroma"""
        results = self.collection.query(
            query_embeddings=[embedding],
            n_results=top_k,
            where=filters
        )
        
        # Format results to match expected output
        ids = results["ids"][0] if results["ids"] else []
        distances = results["distances"][0] if results["distances"] else []
        documents = results["documents"][0] if results["documents"] else []
        metadatas = results["metadatas"][0] if results["metadatas"] else []
        
        # Convert distances to similarity scores (0-1)
        # Chroma returns distances, we need similarity
        similarities = [1 - (d / 2) for d in distances]  # Cosine distance to similarity
        
        return ids, similarities, metadatas
    
    def delete_documents(self, ids: List[str]) -> None:
        """Delete documents from Chroma"""
        self.collection.delete(ids=ids)
        logger.info(f"[FREE MODE] Deleted {len(ids)} documents from Chroma")
    
    def get_stats(self) -> Dict:
        """Get Chroma statistics"""
        count = self.collection.count()
        return {
            "total_documents": count,
            "provider": "chroma",
            "mode": "free"
        }


class PineconeVectorStore(VectorStoreProvider):
    """Production vector store using Pinecone"""
    
    def __init__(self, api_key: str = None, index_name: str = None):
        """Initialize Pinecone vector store"""
        import pinecone
        
        api_key = api_key or settings.PINECONE_API_KEY
        index_name = index_name or settings.PINECONE_INDEX_NAME
        environment = settings.PINECONE_ENVIRONMENT
        
        if not api_key or not index_name or not environment:
            raise ValueError("PINECONE_API_KEY, PINECONE_INDEX_NAME, and PINECONE_ENVIRONMENT required")
        
        logger.info(f"[PRODUCTION] Initializing Pinecone index: {index_name}")
        
        pinecone.init(api_key=api_key, environment=environment)
        self.index = pinecone.Index(index_name)
    
    def add_documents(
        self,
        ids: List[str],
        embeddings: List[List[float]],
        documents: List[str],
        metadatas: List[Dict[str, Any]] = None
    ) -> None:
        """Add documents to Pinecone"""
        if metadatas is None:
            metadatas = [{"source": "unknown"} for _ in ids]
        
        vectors = [
            (id_, embedding, metadata)
            for id_, embedding, metadata in zip(ids, embeddings, metadatas)
        ]
        
        self.index.upsert(vectors=vectors, batch_size=100)
        logger.info(f"[PRODUCTION] Upserted {len(ids)} documents to Pinecone")
    
    def query(
        self,
        embedding: List[float],
        top_k: int = 5,
        filters: Dict = None
    ) -> Tuple[List[str], List[float], List[Dict]]:
        """Query Pinecone"""
        results = self.index.query(
            vector=embedding,
            top_k=top_k,
            include_metadata=True,
            filter=filters
        )
        
        ids = [match["id"] for match in results["matches"]]
        scores = [match["score"] for match in results["matches"]]
        metadatas = [match.get("metadata", {}) for match in results["matches"]]
        
        return ids, scores, metadatas
    
    def delete_documents(self, ids: List[str]) -> None:
        """Delete documents from Pinecone"""
        self.index.delete(ids=ids)
        logger.info(f"[PRODUCTION] Deleted {len(ids)} documents from Pinecone")
    
    def get_stats(self) -> Dict:
        """Get Pinecone index statistics"""
        stats = self.index.describe_index_stats()
        return {
            "total_documents": stats.get("total_vector_count", 0),
            "provider": "pinecone",
            "mode": "production"
        }


def get_vector_store_provider() -> VectorStoreProvider:
    """Factory function to get appropriate vector store provider"""
    
    if settings.USE_FREE_MODE:
        logger.info("[FREE MODE] Initializing ChromaDB for vector storage")
        return ChromaVectorStore(persist_directory=settings.CHROMA_PERSIST_DIRECTORY)
    else:
        logger.info("[PRODUCTION] Initializing Pinecone for vector storage")
        return PineconeVectorStore(
            api_key=settings.PINECONE_API_KEY,
            index_name=settings.PINECONE_INDEX_NAME
        )


# Global vector store instance (lazy loaded)
_vector_store_provider: VectorStoreProvider = None


def get_vector_store() -> VectorStoreProvider:
    """Get singleton vector store provider"""
    global _vector_store_provider
    
    if _vector_store_provider is None:
        _vector_store_provider = get_vector_store_provider()
    
    return _vector_store_provider
