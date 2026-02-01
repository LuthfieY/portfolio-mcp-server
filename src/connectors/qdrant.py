"""
Qdrant Connector for MCP Server.
Provides access to Qdrant vector database for RAG operations.
"""

import logging
from typing import Any
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, Filter
from qdrant_client.http.exceptions import UnexpectedResponse

logger = logging.getLogger(__name__)


class QdrantConnector:
    """Connector for Qdrant vector database."""
    
    def __init__(self, url: str, api_key: str = None):
        """
        Initialize Qdrant connector.
        
        Args:
            url: Qdrant server URL
            api_key: Optional API key for authentication
        """
        self.url = url
        self.api_key = api_key
        self.client: QdrantClient | None = None
    
    def connect(self) -> None:
        """Establish connection to Qdrant."""
        try:
            self.client = QdrantClient(
                url=self.url,
                api_key=self.api_key if self.api_key else None
            )
            # Test connection
            collections = self.client.get_collections()
            logger.info(f"Connected to Qdrant: {self.url} ({len(collections.collections)} collections)")
        except Exception as e:
            logger.error(f"Failed to connect to Qdrant: {e}")
            raise
    
    def _ensure_connected(self) -> None:
        """Ensure Qdrant connection is established."""
        if self.client is None:
            raise RuntimeError("Qdrant not connected. Call connect() first.")
    
    # ==========================================
    # Resources (Read Operations)
    # ==========================================
    
    def list_collections(self) -> list[dict[str, Any]]:
        """
        List all collections in Qdrant.
        
        Returns:
            List of collection information
        """
        self._ensure_connected()
        try:
            collections = self.client.get_collections()
            return [{
                "name": col.name,
            } for col in collections.collections]
        except UnexpectedResponse as e:
            logger.error(f"Failed to list collections: {e}")
            return []
    
    def get_collection_info(self, collection_name: str) -> dict[str, Any]:
        """
        Get information about a collection.
        
        Args:
            collection_name: Name of the collection
            
        Returns:
            Collection information
        """
        self._ensure_connected()
        try:
            info = self.client.get_collection(collection_name)
            return {
                "name": collection_name,
                "vectors_count": info.vectors_count,
                "points_count": info.points_count,
                "status": info.status,
            }
        except UnexpectedResponse as e:
            logger.error(f"Failed to get collection info for {collection_name}: {e}")
            return {}
    
    def scroll_points(
        self,
        collection_name: str,
        limit: int = 10,
        with_vectors: bool = False
    ) -> list[dict[str, Any]]:
        """
        Scroll through points in a collection.
        
        Args:
            collection_name: Name of the collection
            limit: Maximum number of points to return
            with_vectors: Include vector data in response
            
        Returns:
            List of points
        """
        self._ensure_connected()
        try:
            points, _ = self.client.scroll(
                collection_name=collection_name,
                limit=limit,
                with_vectors=with_vectors,
                with_payload=True
            )
            
            return [{
                "id": str(point.id),
                "payload": point.payload,
                "vector": point.vector if with_vectors else None
            } for point in points]
        except UnexpectedResponse as e:
            logger.error(f"Failed to scroll points in {collection_name}: {e}")
            return []
    
    # ==========================================
    # Tools (Search & Write Operations)
    # ==========================================
    
    def search_vectors(
        self,
        collection_name: str,
        query_vector: list[float],
        limit: int = 5,
        score_threshold: float = 0.0
    ) -> list[dict[str, Any]]:
        """
        Search for similar vectors in a collection.
        
        Args:
            collection_name: Name of the collection
            query_vector: Query vector for similarity search
            limit: Maximum number of results
            score_threshold: Minimum similarity score
            
        Returns:
            List of search results with scores
        """
        self._ensure_connected()
        try:
            results = self.client.search(
                collection_name=collection_name,
                query_vector=query_vector,
                limit=limit,
                score_threshold=score_threshold
            )
            
            return [{
                "id": str(result.id),
                "score": result.score,
                "payload": result.payload
            } for result in results]
        except UnexpectedResponse as e:
            logger.error(f"Failed to search vectors in {collection_name}: {e}")
            return []
    
    def upsert_points(
        self,
        collection_name: str,
        points: list[dict[str, Any]]
    ) -> dict[str, Any]:
        """
        Upsert points into a collection.
        
        Args:
            collection_name: Name of the collection
            points: List of points to upsert (id, vector, payload)
            
        Returns:
            Upsert result
        """
        self._ensure_connected()
        try:
            point_structs = [
                PointStruct(
                    id=point["id"],
                    vector=point["vector"],
                    payload=point.get("payload", {})
                )
                for point in points
            ]
            
            result = self.client.upsert(
                collection_name=collection_name,
                points=point_structs
            )
            
            logger.info(f"Upserted {len(points)} points to {collection_name}")
            return {
                "success": True,
                "operation_id": result.operation_id,
                "status": result.status,
                "points_count": len(points)
            }
        except UnexpectedResponse as e:
            logger.error(f"Failed to upsert points to {collection_name}: {e}")
            raise
    
    def delete_points(
        self,
        collection_name: str,
        point_ids: list[str | int]
    ) -> dict[str, Any]:
        """
        Delete points from a collection.
        
        Args:
            collection_name: Name of the collection
            point_ids: List of point IDs to delete
            
        Returns:
            Delete result
        """
        self._ensure_connected()
        try:
            result = self.client.delete(
                collection_name=collection_name,
                points_selector=point_ids
            )
            
            logger.info(f"Deleted {len(point_ids)} points from {collection_name}")
            return {
                "success": True,
                "operation_id": result.operation_id,
                "status": result.status,
                "points_deleted": len(point_ids)
            }
        except UnexpectedResponse as e:
            logger.error(f"Failed to delete points from {collection_name}: {e}")
            raise
    
    def create_collection(
        self,
        collection_name: str,
        vector_size: int,
        distance: str = "Cosine"
    ) -> dict[str, Any]:
        """
        Create a new collection.
        
        Args:
            collection_name: Name for the new collection
            vector_size: Dimension of vectors
            distance: Distance metric (Cosine, Euclid, Dot)
            
        Returns:
            Creation result
        """
        self._ensure_connected()
        try:
            distance_map = {
                "Cosine": Distance.COSINE,
                "Euclid": Distance.EUCLID,
                "Dot": Distance.DOT
            }
            
            self.client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(
                    size=vector_size,
                    distance=distance_map.get(distance, Distance.COSINE)
                )
            )
            
            logger.info(f"Created collection: {collection_name}")
            return {
                "success": True,
                "collection_name": collection_name,
                "vector_size": vector_size,
                "distance": distance
            }
        except UnexpectedResponse as e:
            logger.error(f"Failed to create collection {collection_name}: {e}")
            raise
