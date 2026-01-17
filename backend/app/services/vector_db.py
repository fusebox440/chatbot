"""
Pinecone Vector Database Integration Service

Manages interactions with Pinecone for:
- Index creation and management
- Vector storage
- Semantic search
- Metadata filtering
- Vector updates and deletions
"""

import logging
from typing import List, Dict, Optional, Tuple
import os
from datetime import datetime

logger = logging.getLogger(__name__)


class PineconeVectorDB:
    """
    Pinecone vector database client.
    
    Configuration:
    - Index: medical-rag-production
    - Dimension: 3072 (text-embedding-3-large)
    - Metric: cosine similarity
    - Metadata: document_id, chunk_index, page_number, etc.
    """
    
    def __init__(
        self,
        api_key: str = None,
        environment: str = None,
        index_name: str = "medical-rag-production"
    ):
        """
        Initialize Pinecone client.
        
        Args:
            api_key: Pinecone API key (from environment if not provided)
            environment: Pinecone environment (e.g., "us-east-1-aws")
            index_name: Index name to use
        """
        self.api_key = api_key or os.getenv("PINECONE_API_KEY")
        self.environment = environment or os.getenv("PINECONE_ENVIRONMENT", "us-east-1-aws")
        self.index_name = index_name
        
        # Lazy import
        try:
            import pinecone
            self.pinecone = pinecone
            self.client = None
            self._init_client()
        except ImportError:
            logger.warning("Pinecone not available, using mock implementation")
            self.pinecone = None
            self.client = None
        
        logger.info(f"PineconeVectorDB initialized (index={index_name})")
    
    def _init_client(self):
        """Initialize Pinecone client connection."""
        try:
            if not self.api_key:
                raise ValueError("PINECONE_API_KEY not set")
            
            # Initialize Pinecone
            self.pinecone.init(api_key=self.api_key, environment=self.environment)
            
            # Get index
            self.client = self.pinecone.Index(self.index_name)
            
            logger.info(f"Connected to Pinecone index: {self.index_name}")
        
        except Exception as e:
            logger.warning(f"Failed to connect to Pinecone: {e}")
            self.client = None
    
    def create_index(
        self,
        index_name: str = None,
        dimension: int = 3072,
        metric: str = "cosine",
        shards: int = 1
    ) -> bool:
        """
        Create a new Pinecone index.
        
        Args:
            index_name: Index name
            dimension: Vector dimension (3072 for text-embedding-3-large)
            metric: Similarity metric (cosine, euclidean, dotproduct)
            shards: Number of shards for index
            
        Returns:
            True if successful
        """
        if not self.pinecone:
            logger.warning("Pinecone not available, cannot create index")
            return False
        
        index_name = index_name or self.index_name
        
        try:
            # Check if index exists
            if index_name in self.pinecone.list_indexes():
                logger.info(f"Index '{index_name}' already exists")
                return True
            
            # Create index
            self.pinecone.create_index(
                name=index_name,
                dimension=dimension,
                metric=metric,
                shards=shards
            )
            
            logger.info(f"Created Pinecone index: {index_name}")
            return True
        
        except Exception as e:
            logger.error(f"Failed to create index: {e}")
            return False
    
    def upsert_vectors(
        self,
        vectors: List[Tuple[str, List[float], Dict]],
        batch_size: int = 100
    ) -> int:
        """
        Upload vectors to Pinecone.
        
        Args:
            vectors: List of (id, embedding, metadata) tuples
            batch_size: Number of vectors per batch
            
        Returns:
            Number of vectors upserted
        """
        if not self.client:
            logger.warning("Pinecone client not available")
            return 0
        
        try:
            upserted_count = 0
            
            # Process in batches
            for i in range(0, len(vectors), batch_size):
                batch = vectors[i:i + batch_size]
                
                # Prepare batch data
                batch_data = [
                    (vec_id, embedding, metadata)
                    for vec_id, embedding, metadata in batch
                ]
                
                # Upsert to Pinecone
                self.client.upsert(vectors=batch_data)
                upserted_count += len(batch)
                
                logger.debug(f"Upserted batch {i//batch_size + 1}: {len(batch)} vectors")
            
            logger.info(f"Successfully upserted {upserted_count} vectors")
            return upserted_count
        
        except Exception as e:
            logger.error(f"Error upserting vectors: {e}")
            return 0
    
    def search(
        self,
        query_embedding: List[float],
        top_k: int = 10,
        filters: Dict = None,
        include_metadata: bool = True
    ) -> List[Dict]:
        """
        Search for similar vectors.
        
        Args:
            query_embedding: Query vector (3072-dimensional)
            top_k: Number of results to return
            filters: Metadata filters (optional)
            include_metadata: Include metadata in results
            
        Returns:
            List of results: {id, score, metadata}
        """
        if not self.client:
            logger.warning("Pinecone client not available")
            return []
        
        try:
            # Prepare query
            query_params = {
                "vector": query_embedding,
                "top_k": top_k,
                "include_metadata": include_metadata
            }
            
            # Add filters if provided
            if filters:
                query_params["filter"] = filters
            
            # Search
            results = self.client.query(**query_params)
            
            # Format results
            formatted_results = []
            for match in results.get("matches", []):
                formatted_results.append({
                    "id": match["id"],
                    "score": match["score"],
                    "metadata": match.get("metadata", {})
                })
            
            logger.debug(f"Search returned {len(formatted_results)} results")
            return formatted_results
        
        except Exception as e:
            logger.error(f"Search failed: {e}")
            return []
    
    def get_vectors(self, ids: List[str]) -> Dict:
        """
        Retrieve vectors by ID.
        
        Args:
            ids: List of vector IDs
            
        Returns:
            Dictionary mapping IDs to vector data
        """
        if not self.client:
            return {}
        
        try:
            vectors = self.client.fetch(ids=ids)
            logger.debug(f"Retrieved {len(vectors.get('vectors', {}))} vectors")
            return vectors.get("vectors", {})
        
        except Exception as e:
            logger.error(f"Error retrieving vectors: {e}")
            return {}
    
    def delete_vectors(self, ids: List[str]) -> int:
        """
        Delete vectors by ID.
        
        Args:
            ids: List of vector IDs to delete
            
        Returns:
            Number of vectors deleted
        """
        if not self.client:
            return 0
        
        try:
            # Delete in batches
            batch_size = 100
            deleted_count = 0
            
            for i in range(0, len(ids), batch_size):
                batch = ids[i:i + batch_size]
                self.client.delete(ids=batch)
                deleted_count += len(batch)
            
            logger.info(f"Deleted {deleted_count} vectors")
            return deleted_count
        
        except Exception as e:
            logger.error(f"Error deleting vectors: {e}")
            return 0
    
    def update_metadata(self, updates: List[Tuple[str, Dict]]) -> int:
        """
        Update metadata for existing vectors.
        
        Args:
            updates: List of (vector_id, new_metadata) tuples
            
        Returns:
            Number of vectors updated
        """
        if not self.client:
            return 0
        
        try:
            updated_count = 0
            
            for vec_id, metadata in updates:
                self.client.update(id=vec_id, set_metadata=metadata)
                updated_count += 1
            
            logger.debug(f"Updated metadata for {updated_count} vectors")
            return updated_count
        
        except Exception as e:
            logger.error(f"Error updating metadata: {e}")
            return 0
    
    def get_index_stats(self) -> Dict:
        """
        Get index statistics.
        
        Returns:
            Index stats including vector count, dimension, etc.
        """
        if not self.client:
            return {}
        
        try:
            stats = self.client.describe_index_stats()
            logger.debug(f"Index stats: {stats}")
            return stats
        
        except Exception as e:
            logger.warning(f"Could not retrieve index stats: {e}")
            return {}
    
    def namespace_stats(self, namespace: str = "") -> Dict:
        """
        Get statistics for a specific namespace.
        
        Args:
            namespace: Namespace name
            
        Returns:
            Namespace statistics
        """
        try:
            stats = self.get_index_stats()
            namespaces = stats.get("namespaces", {})
            return namespaces.get(namespace or "default", {})
        
        except Exception as e:
            logger.warning(f"Could not retrieve namespace stats: {e}")
            return {}
